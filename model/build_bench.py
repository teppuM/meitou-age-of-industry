# The Artisan's Bench: an original model on the game's own furniture sheet (props_atlas_regular, material furniture_atlas_modular, named by path in
# the record, so no game file ships). A plank bench with a tool panel and two shelves behind it, a potter's kick wheel joined to its left end,
# lanterns at three stages, bowls and cups, a vise, cloth and copper for the fine goods. Front is Blender -Y (the game's +Z).
# Vertex colour (Colour0) tints each piece and carries baked shade; Alpha0 blends the plain sheet (1) with its worn twin (0), as on the game's own furniture.
# Run: blender -b --factory-startup --python build_bench.py -- [export] [render]
import bpy, bmesh, math, os, random, sys, addon_utils
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
addon_utils.enable('bl_ext.user_default.kenshi_io_tools', default_set=True)
IMP = getattr(bpy.ops, 'import'); EXP = getattr(bpy.ops, 'export')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92), '/') + '/'
DATA = os.environ.get('KENSHI_PATH', 'C:/Program Files (x86)/Steam/steamapps/common/Kenshi').replace(chr(92), '/') + '/data/'   # Kenshi's folder
OUT = HERE + 'out/AgeOfIndustry/buildings/'
REN = HERE + 'model/renders/'
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['render']
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rnd = random.Random(7)
SW, SH = 512.0, 4096.0
# Regions of the sheet in pixels from its top left (x0, y0, x1, y1), a pixel or two inside each block's edge.
R = {'plate': (6, 6, 226, 480), 'band': (0, 988, 512, 1020), 'patch': (228, 524, 338, 604), 'flange': (90, 646, 228, 780),
     'board0': (2, 1538, 510, 1563), 'board1': (2, 1568, 510, 1592), 'board2': (2, 1597, 510, 1621), 'wood': (2, 1630, 510, 1788),
     'cloth': (4, 1798, 508, 2044), 'burlap': (4, 2110, 360, 2540), 'rust': (4, 2800, 508, 3066), 'blue': (4, 3206, 372, 3474),
     'clay': (6, 3500, 402, 3700), 'cream': (6, 3724, 400, 3976), 'grey': (418, 3724, 508, 4000), 'tan': (418, 3210, 508, 3700), 'grille': (66, 3996, 466, 4090)}
PARTS = []      # (name, verts, faces with uv and smooth flag, tint)


class Piece:
    """One closed solid: a bmesh with a UV per face corner, a tint, and how worn it is."""
    def __init__(self, name, tint=(1, 1, 1), wear=0.5):
        self.name, self.tint, self.wear = name, tint, wear
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap')
        PARTS.append(self)

    def on(self, region):
        """The worn sheet is blank white below 1792 pixels, so a piece laid there takes the plain sheet alone (Alpha0 1)."""
        if R[region][1] >= 1792: self.wear = None
        return self

    def move(self, at=(0, 0, 0), rot=(0, 0, 0)):
        m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
        bmesh.ops.transform(self.bm, matrix=m, verts=self.bm.verts[:]); return self


def region_uv(region, spans, density):
    """Picks a window of the region big enough for a piece's face (spans in units) at a density in pixels a unit, shrinking the density to fit."""
    x0, y0, x1, y1 = R[region]
    w, h = x1 - x0, y1 - y0
    d = min(density, w / max(spans[0], 1e-3), h / max(spans[1], 1e-3))
    ox = x0 + rnd.random() * max(0.0, w - spans[0] * d); oy = y0 + rnd.random() * max(0.0, h - spans[1] * d)
    return lambda u, v: ((ox + u * d) / SW, 1 - (oy + v * d) / SH)


def box(name, size, at, region, rot=(0, 0, 0), tint=(1, 1, 1), bevel=0.1, density=16, wear=0.72, cuts=0, jitter=0.0):
    """A chamfered block. The sheet's grain (its long way) runs along the block's longest side; cuts splits it along that side for the baked shade."""
    p = Piece(name, tint, wear).on(region); bm = p.bm
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if jitter: v.co += Vector([rnd.uniform(-jitter, jitter) for _ in range(3)])
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.3), segments=1, affect='EDGES')
    ax = max(range(3), key=lambda i: size[i])
    for k in range(1, cuts):
        co = Vector((0, 0, 0)); co[ax] = -size[ax] / 2 + size[ax] * k / cuts; no = Vector((0, 0, 0)); no[ax] = 1
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    maps = {}
    for f in bm.faces:
        n = max(range(3), key=lambda i: abs(f.normal[i])); s = f.normal[n] > 0
        if (n, s) not in maps:
            axes = [i for i in range(3) if i != n]
            if size[axes[1]] > size[axes[0]]: axes.reverse()
            maps[(n, s)] = (axes, region_uv(region, (size[axes[0]] + 0.02 + 2 * jitter, size[axes[1]] + 0.02 + 2 * jitter), density))
        axes, uv = maps[(n, s)]
        for l in f.loops:
            l[p.uv].uv = uv(l.vert.co[axes[0]] + size[axes[0]] / 2 + jitter, l.vert.co[axes[1]] + size[axes[1]] / 2 + jitter)
        f.smooth = False
    return p.move(at, rot)


def lathe(name, profile, at, region, seg=14, rot=(0, 0, 0), tint=(1, 1, 1), density=16, wear=0.5, wobble=0.0):
    """A turned solid from (radius, height) points, outside bottom to top and, for a vessel, down the inside. Open ends are closed by flat caps."""
    p = Piece(name, tint, wear).on(region); bm = p.bm; rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * (1 + wobble * math.sin(2 * a + z)) * math.cos(a), r * math.sin(a), z)) for a in [2 * math.pi * i / seg for i in range(seg)]])
    rmax = max(r for r, _ in profile); lengths = [0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]): lengths.append(lengths[-1] + math.hypot(r1 - r0, z1 - z0))
    uv = region_uv(region, (2 * math.pi * rmax, lengths[-1]), density)
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg; f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l[p.uv].uv = uv(2 * math.pi * rmax * a / seg, lengths[b])
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(ring[::-1] if flip else ring); f.smooth = False
        r = max(v.co.xy.length for v in ring); cap = region_uv(region, (2 * r + 0.02, 2 * r + 0.02), density)
        for l in f.loops: l[p.uv].uv = cap(l.vert.co.x + r, l.vert.co.y + r)
    return p.move(at, rot)


def rod(name, a, b, r, region='rust', seg=6, **k):
    a, b = Vector(a), Vector(b); d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    p = lathe(name, [(r, 0), (r, d.length)], (0, 0, 0), region, seg=seg, **k)
    bmesh.ops.transform(p.bm, matrix=Matrix.Translation(a) @ q, verts=p.bm.verts[:]); return p


def ring(name, at, major, minor, region='rust', rot=(0, 0, 0), arc=(0, 360), seg=14, sub=5, **k):
    """A hoop or handle: a tube bent round an arc in its own XZ plane."""
    p = Piece(name, k.get('tint', (1, 1, 1)), k.get('wear', 0.5)).on(region); bm = p.bm; full = arc[1] - arc[0] >= 360; rows = []
    for i in range(seg if full else seg + 1):
        t = math.radians(arc[0] + (arc[1] - arc[0]) * i / seg)
        rows.append([bm.verts.new(((major + minor * math.cos(s)) * math.cos(t), minor * math.sin(s), (major + minor * math.cos(s)) * math.sin(t))) for s in [2 * math.pi * j / sub for j in range(sub)]])
    uv = region_uv(region, (2 * math.pi * major, 2 * math.pi * minor), 16)
    n = len(rows)
    for i in range(n if full else n - 1):
        for j in range(sub):
            q = (j + 1) % sub; f = bm.faces.new((rows[i][j], rows[i][q], rows[(i + 1) % n][q], rows[(i + 1) % n][j])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): l[p.uv].uv = uv(2 * math.pi * major * a / seg, 2 * math.pi * minor * b / sub)
    if not full:
        for row in (rows[0][::-1], rows[-1]):
            f = bm.faces.new(row); cap = region_uv(region, (2 * minor, 2 * minor), 16)
            for l in f.loops: l[p.uv].uv = cap(minor, minor)
    return p.move(at, rot)


WOOD, DARKWOOD, STEEL, IRON = (.82, .72, .61), (.66, .56, .47), (.52, .50, .48), (1.0, .95, .90)
CLAY, BAKED, COPPER, LINEN = (.78, .66, .58), (.66, .51, .42), (.58, .52, .48), (.80, .74, .62)


def bowl(at, r=1.35, h=0.95, tint=BAKED, region='cream', seg=14):
    return lathe('bowl', [(r * .45, 0), (r * .5, .12), (r * .8, h * .42), (r, h), (r * .9, h), (r * .68, h * .46), (r * .3, .24)], at, region, seg=seg, tint=tint, wear=.2)


def cup(at, tint=BAKED, r=.55, h=1.15):
    return lathe('cup', [(r * .72, 0), (r * .9, h * .3), (r, h), (r * .82, h), (r * .7, h * .4), (r * .5, .2)], at, 'cream', seg=10, tint=tint, wear=.2)


def lantern(at, stage=3, turn=0.0):
    """A caged oil lantern: 1 the oil pot alone, 2 with the cage's bars, 3 finished with its glass, hood and handle."""
    x, y, z = at; m = (.55, .49, .40)
    lathe('oilpot', [(.95, 0), (1.0, .15), (1.0, .55), (.6, .85), (.34, .95)], at, 'plate', seg=12, tint=m)
    lathe('burner', [(.30, .9), (.30, 1.2), (.16, 1.25), (.16, 1.4)], at, 'plate', seg=8, tint=(.8, .7, .5))
    if stage >= 2:
        for k in range(4):
            a = math.radians(turn + 45 + 90 * k); c, s = math.cos(a), math.sin(a)
            rod('bar', (x + .86 * c, y + .86 * s, z + .5), (x + .80 * c, y + .80 * s, z + 2.75), .075, region='plate', tint=m, seg=5)
        ring('hoop', (x, y, z + 1.75), .86, .07, rot=(90, 0, 0), seg=12, sub=4, region='plate', tint=m)
    if stage >= 3:
        lathe('glass', [(.42, .95), (.66, 1.5), (.60, 2.2), (.40, 2.7)], at, 'grey', seg=10, tint=(.72, .74, .66), wear=.1)
        lathe('hood', [(.98, 2.7), (.94, 2.85), (.5, 3.2), (.42, 3.5), (.24, 3.55)], at, 'plate', seg=12, tint=m)
        ring('handle', (x, y, z + 3.1), .95, .06, rot=(0, 0, turn), arc=(0, 180), seg=10, sub=4, region='plate', tint=(.5, .48, .46))


TOP = 10.7      # the bench top, at the height the worker's hands work (12 to 13 with fingers down)
X0, X1, Y0, Y1 = -7.0, 18.0, -6.4, 6.4


def bench():
    # The top: four boards with uneven ends on a frame of dark posts.
    w = (Y1 - Y0) / 4
    for k in range(4):
        dx = [0.0, .35, -.25, .15][k]
        box('top', (X1 - X0 + rnd.uniform(-.3, .3), w - .07, 1.0), ((X0 + X1) / 2 + dx, Y0 + w * (k + .5), TOP - .5 + [0, .04, -.03, .02][k]), 'board%d' % (k % 3), tint=WOOD, bevel=.12, cuts=8, wear=.8, density=20)
    for x in (X0 + 1.2, X1 - 1.2):
        for y in (Y0 + 1.0, Y1 - 1.0):
            box('leg', (1.5, 1.5, TOP - 1), (x, y, (TOP - 1) / 2), 'wood', tint=DARKWOOD, bevel=.14, cuts=4)
            box('shoe', (1.8, 1.8, 1.1), (x, y, .55), 'rust', tint=IRON, bevel=.1)
        box('endrail', (1.0, Y1 - Y0 - 3.4, 1.4), (x, 0, TOP - 1.75), 'wood', tint=DARKWOOD, cuts=2)
        box('lowend', (1.0, Y1 - Y0 - 3.4, 1.2), (x, 0, 2.5), 'wood', tint=DARKWOOD, cuts=2)
    for y in (Y0 + 1.0, Y1 - 1.0): box('apron', (X1 - X0 - 3.8, .9, 1.5), ((X0 + X1) / 2, y, TOP - 1.78), 'wood', tint=DARKWOOD, cuts=6)
    for k in range(4): box('shelfboard', (X1 - X0 - 1.6, 2.35, .5), ((X0 + X1) / 2, -3.75 + 2.5 * k, 3.35), 'board%d' % ((k + 1) % 3), tint=(.70, .61, .52), bevel=.08, cuts=7, density=20)
    for x in (X0 + 1.2, X1 - 1.2): box('corner', (1.62, .14, 1.9), (x, Y0 + .20, TOP - 2.0), 'patch', tint=STEEL, bevel=.05, density=40)


def rack():
    # Steel posts bolted behind the top, the grille with hand tools, and two shelves of finished work.
    for x in (X0 + 1.0, X1 - 1.0):
        box('post', (.9, .9, 24 - 6.0), (x, Y1 + .32, 6.0 + 9.0), 'rust', tint=IRON, bevel=.1, cuts=6)
        for z in (15.55, 19.95): box('bracket', (.35, 3.3, .5), (x, Y1 - 1.7, z), 'rust', tint=IRON, bevel=.06)
    cx, wid = (X0 + X1) / 2, X1 - X0
    for z in (16.0, 20.4):
        for k in (0, 1): box('shelf', (wid + rnd.uniform(-.2, .2), 1.75, .42), (cx + rnd.uniform(-.1, .1), Y1 - .75 - 1.85 * k, z), 'board%d' % (k + (z > 18)), tint=WOOD, bevel=.07, cuts=6, density=20)
    box('toprail', (wid - 1.6, .6, .6), (cx, Y1 + .32, 23.7), 'rust', tint=IRON, bevel=.08, cuts=4)
    box('grille', (wid - 3.0, .16, 4.4), (cx, Y1 + .28, 13.2), 'grille', tint=(1, 1, 1), bevel=0, density=17, cuts=4)
    for z in (11.0, 15.4): box('grilleframe', (wid - 2.6, .4, .36), (cx, Y1 + .28, z), 'rust', tint=IRON, bevel=.06, cuts=4)
    y = Y1 + .02
    # Hand tools on the grille: a mallet, tongs, shears, a try square and a file.
    box('mallethead', (1.5, .7, .85), (-3.2, y - .30, 14.5), 'wood', tint=(.9, .72, .55), bevel=.1); rod('malletgrip', (-3.2, y - .3, 11.5), (-3.2, y - .3, 14.2), .19, 'wood', tint=WOOD)
    for s in (-1, 1):
        rod('tong', (.6 + s * .55, y - .2, 11.6), (.6 - s * .18, y - .2, 13.7), .12, region='plate', tint=STEEL); rod('tongjaw', (.6 - s * .18, y - .2, 13.65), (.6 + s * .22, y - .2, 14.9), .11, region='plate', tint=STEEL)
        ring('shearbow', (4.0 + s * .5, y - .16, 12.0), .42, .1, region='plate', tint=STEEL, seg=10, sub=4)
        box('blade', (.34, .1, 2.6), (4.0 - s * .1, y - .16 + s * .06, 13.6), 'plate', rot=(0, s * 7, 0), tint=(.8, .8, .8), bevel=.03)
    box('square', (.45, .16, 3.0), (7.6, y - .14, 13.3), 'wood', tint=WOOD, bevel=.05); box('squareblade', (2.3, .08, .5), (8.9, y - .14, 14.5), 'plate', tint=(.8, .8, .8), bevel=.02)
    for k, h in enumerate((2.5, 2.1, 2.8)):
        rod('chiselgrip', (12.0 + 1.05 * k, y - .22, 14.9), (12.0 + 1.05 * k, y - .22, 13.7), .22, 'wood', tint=WOOD); box('chisel', (.34, .1, h - 1), (12.0 + 1.05 * k, y - .22, 13.75 - (h - 1) / 2), 'plate', tint=(.75, .75, .75), bevel=.02)
    # Shelves: bowls and cups below, lanterns and jars above.
    z = 16.21; yy = Y1 - 1.6
    for k in range(3): bowl((-4.6, yy, z + .42 * k), 1.35, .95, tint=(BAKED, (.72, .56, .46), (.84, .66, .52))[k])
    bowl((-1.4, yy - .1, z), 1.3, .9, tint=(.70, .52, .42)); bowl((1.6, yy + .1, z), 1.5, 1.05, tint=(.84, .70, .56))
    for k, x in enumerate((4.3, 5.7, 7.0, 8.5)): cup((x, yy + (.45 if k % 2 else -.35), z), tint=(BAKED, (.70, .54, .44), (.86, .68, .54), (.76, .58, .46))[k])
    lathe('cuplid', [(.52, 0), (.55, .5), (.40, 1.15), (.38, 1.15)], (10.2, yy, z), 'cream', seg=10, tint=(.74, .56, .45), wear=.2)
    box('clothstack', (3.4, 2.5, .55), (14.2, yy, z + .28), 'cream', tint=(.42, .28, .24), bevel=.2, rot=(0, 0, 3)); box('clothstack2', (3.2, 2.4, .5), (14.3, yy, z + .80), 'tan', tint=(.62, .62, .60), bevel=.18, rot=(0, 0, -4))
    box('clothstack3', (3.1, 2.3, .5), (14.2, yy, z + 1.29), 'cream', tint=(.33, .37, .42), bevel=.18, rot=(0, 0, 2))
    z = 20.61
    lantern((-3.8, yy, z), 3, 10); lantern((-.6, yy + .2, z), 3, 55)
    lathe('jar', [(.9, 0), (1.25, .5), (1.3, 1.5), (.8, 2.2), (.72, 2.5), (.86, 2.65), (.6, 2.65), (.55, 2.2)], (3.4, yy, z), 'cream', seg=12, tint=(.70, .52, .42), wear=.3)
    lathe('jar2', [(.7, 0), (.95, .4), (.95, 1.1), (.6, 1.7), (.66, 1.85), (.45, 1.85), (.42, 1.5)], (5.9, yy + .2, z), 'cream', seg=12, tint=(.52, .50, .46), wear=.3)
    box('case', (4.6, 2.8, 1.9), (10.2, yy, z + .95), 'wood', tint=(.85, .62, .48), bevel=.12, cuts=3)
    for x in (8.7, 11.7): box('caseband', (.45, 2.92, 2.0), (x, yy, z + .96), 'band', tint=(.8, .7, .5), bevel=.05, density=14)
    box('caselatch', (.7, .14, .7), (10.2, yy - 1.45, z + 1.15), 'patch', tint=(.9, .75, .5), bevel=.03, density=40)
    lathe('rollcloth', [(.68, 0), (.72, .1), (.72, 3.3), (.68, 3.4)], (14.0, yy - .1, z + .72), 'cream', seg=12, rot=(0, 90, 6), tint=(.46, .37, .26), wear=.2)


def work():
    # On the top: a lantern half put together where the hands are, the vise, copper, a bowl of glaze, cloth for the fine goods.
    lantern((4.4, -2.9, TOP + .03), 2, 20)
    lathe('hoodloose', [(.98, 0), (.94, .15), (.5, .5), (.42, .8), (.24, .85)], (6.9, -3.9, TOP + .03), 'plate', seg=12, tint=(.55, .49, .40))
    ring('hoopaside', (1.8, -4.4, TOP + .10), .86, .08, rot=(90, 0, 0), seg=12, sub=4, region='plate', tint=(.55, .49, .40))
    box('visebase', (2.0, 2.2, .5), (15.7, -4.6, TOP + .28), 'plate', tint=STEEL, bevel=.1); box('visejaw', (1.9, .8, 1.7), (15.7, -4.2, TOP + 1.2), 'plate', tint=STEEL, bevel=.12)
    box('visejaw2', (1.9, .7, 1.5), (15.7, -5.8, TOP + 1.1), 'plate', tint=STEEL, bevel=.12); box('viseneck', (1.0, 1.6, .55), (15.7, -5.2, TOP + .62), 'plate', tint=STEEL, bevel=.06)
    rod('visescrew', (15.7, -7.5, TOP + .95), (15.7, -5.9, TOP + .95), .2, region='plate', tint=STEEL); rod('visebar', (14.7, -7.3, TOP + .75), (16.7, -7.3, TOP + 1.15), .11, region='plate', tint=STEEL)
    for k, (s, a) in enumerate((((3.6, 2.4), 6), ((3.3, 2.5), -9), ((3.5, 2.2), 3))): box('coppersheet', (s[0], s[1], .12), (10.8, 2.6, TOP + .11 + .13 * k), 'clay', tint=COPPER, bevel=.03, rot=(0, 0, a), wear=.1)
    lathe('copperpot', [(.7, 0), (.95, .3), (.9, 1.0), (.62, 1.5), (.78, 1.7), (.6, 1.7), (.5, 1.4)], (13.9, 1.5, TOP + .02), 'clay', seg=12, tint=COPPER, wear=.1)
    bowl((-.6, .8, TOP + .02), 1.3, .9, tint=(.62, .60, .56)); rod('brush', (-1.0, .5, TOP + .5), (.9, 1.6, TOP + 1.5), .09, 'wood', tint=WOOD)
    box('hammerhead', (1.4, .55, .55), (9.4, -4.2, TOP + .32), 'plate', tint=STEEL, bevel=.1, rot=(0, 0, 35)); rod('hammergrip', (9.5, -4.05, TOP + .3), (11.6, -2.6, TOP + .22), .17, 'wood', tint=WOOD)
    # A length of cloth from the top over the front edge.
    p = Piece('drape', (.44, .29, .25)).on('cream'); bm = p.bm; path = [(2.2, .06), (0, .07), (-2.4, .08), (-5.6, .09), (-6.45, .06), (-6.62, -.35), (-6.70, -1.8), (-6.62, -3.3)]
    cols = 7; rows = []; uv = region_uv('cream', (3.8, 11), 18); run = 0
    for i, (y, dz) in enumerate(path):
        if i: run += math.hypot(y - path[i - 1][0], dz - path[i - 1][1])
        hang = max(0, i - 4) / 3
        rows.append([(bm.verts.new((-4.7 + 3.4 * c / (cols - 1) + .12 * math.sin(i), y - .16 * hang * (1 + math.sin(c * 2.1)), TOP + dz + .05 * math.sin(c * 1.7 + i) + .05)), (3.6 * c / (cols - 1), run)) for c in range(cols)])
    for a, b in zip(rows, rows[1:]):
        for c in range(cols - 1):
            f = bm.faces.new([q[0] for q in (a[c], a[c + 1], b[c + 1], b[c])]); f.smooth = True
            for l, q in zip(f.loops, (a[c], a[c + 1], b[c + 1], b[c])): l[p.uv].uv = uv(*q[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.09)
    # Lower shelf: a bucket of water, a rolled bolt of cloth, a crate of stone.
    z = 3.62
    lathe('bucket', [(1.55, 0), (1.95, 3.2), (1.78, 3.2), (1.66, 2.5), (.5, 2.5)], (-3.0, -1.6, z), 'board1', seg=14, tint=WOOD, density=12)
    for h in (.5, 2.5): lathe('buckethoop', [(1.60 + h * .125, h - .02), (1.67 + h * .125, h), (1.70 + h * .125, h + .38), (1.63 + h * .125, h + .40)], (-3.0, -1.6, z), 'rust', seg=14, tint=IRON)
    lathe('bolt', [(1.0, 0), (1.08, .1), (1.08, 7.3), (1.0, 7.4)], (1.2, 2.4, z + 1.08), 'burlap', seg=14, rot=(0, 90, 0), tint=(1, .97, .9), wear=.2); lathe('bolt2', [(.9, 0), (.96, .1), (.96, 6.6), (.9, 6.7)], (1.5, .2, z + .96), 'cream', seg=14, rot=(0, 90, 2), tint=(.34, .38, .43), wear=.2)
    box('cratebase', (5.0, 5.6, .35), (12.9, -.6, z + .2), 'board0', tint=(.8, .66, .52), bevel=.05)
    for s in (-1, 1):
        for k in (0, 1):
            box('cratelong', (5.2, .3, 1.15), (12.9, -.6 + s * 2.75, z + .95 + 1.25 * k), 'board%d' % (k + 1), tint=(.72, .62, .52), bevel=.05, cuts=2); box('crateend', (.3, 5.2, 1.15), (12.9 + s * 2.45, -.6, z + .95 + 1.25 * k), 'board%d' % k, tint=(.72, .62, .52), bevel=.05, cuts=2)
    for k in range(9):
        a = k * 2.4; r = 1.5 if k else 0
        q = Piece('stone', (.80, .76, .70)).on('cream'); bmesh.ops.create_icosphere(q.bm, subdivisions=1, radius=1.0)
        s = rnd.uniform(.85, 1.25)
        for v in q.bm.verts: v.co = Vector((v.co.x * s, v.co.y * s * .85, v.co.z * s * .7)) * rnd.uniform(.82, 1.1)
        for f in q.bm.faces:
            f.smooth = False; m = region_uv('cream', (2.6, 2.6), 14); n = max(range(3), key=lambda i: abs(f.normal[i])); ax = [i for i in range(3) if i != n]
            for l in f.loops: l[q.uv].uv = m(l.vert.co[ax[0]] + 1.3, l.vert.co[ax[1]] + 1.3)
        q.move((12.9 + r * .9 * math.cos(a), -.6 + r * 1.1 * math.sin(a), z + 1.5 + .25 * (k % 3)), (rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)))


def wheel():
    # The kick wheel on the bench's left end: a frame, the heavy flywheel by the floor, the shaft, a splash tray, and a bowl on the head.
    cx, cy = -13.4, -.8; H = 8.3
    for x in (-18.6, -8.4):
        for y in (-5.9, 4.3):
            box('wleg', (1.2, 1.2, H), (x, y, H / 2), 'wood', tint=DARKWOOD, bevel=.12, cuts=3); box('wshoe', (1.45, 1.45, .9), (x, y, .45), 'rust', tint=IRON, bevel=.08)
        box('wside', (.8, 9.2, 1.3), (x, cy, H - .75), 'wood', tint=DARKWOOD, cuts=3); box('wlow', (.8, 9.2, .9), (x, cy, 3.6), 'wood', tint=DARKWOOD, cuts=3)
    for y in (-5.9, 4.3): box('wfront', (9.2, .8, 1.3), (cx - .1, y, H - .75), 'wood', tint=DARKWOOD, cuts=3)
    box('wbeam', (10.6, 1.1, .8), (cx, cy, 4.0), 'wood', tint=DARKWOOD, cuts=3)
    for k in range(4): box('wtop', (2.72, 11.6, .5), (-17.6 + 2.8 * k, cy, H + .25), 'board%d' % (k % 3), tint=WOOD, bevel=.08, cuts=4, density=20)
    lathe('tray', [(4.3, 0), (4.6, .15), (4.7, 1.5), (4.45, 1.5), (4.35, .4), (1.0, .4)], (cx, cy, H + .5), 'plate', seg=20, tint=(.62, .56, .50), density=14)
    lathe('head', [(2.9, 0), (3.05, .1), (3.05, .5), (2.9, .6)], (cx, cy, H + 1.35), 'plate', seg=20, tint=(.70, .66, .62), density=20)
    lathe('hub', [(1.0, 0), (.7, .9)], (cx, cy, H + .6), 'plate', seg=10, tint=STEEL)
    rod('shaft', (cx, cy, 1.0), (cx, cy, H + .3), .42, seg=10, region='plate', tint=STEEL)
    lathe('flywheel', [(4.2, 0), (4.45, .15), (4.45, 1.05), (4.2, 1.2)], (cx, cy, .75), 'cream', seg=22, tint=(.60, .56, .52), density=14)
    lathe('flyrim', [(4.44, .3), (4.56, .32), (4.56, .88), (4.44, .9)], (cx, cy, .75), 'rust', seg=22, tint=IRON)
    lathe('flyhub', [(1.3, 0), (1.3, .3), (.8, .8)], (cx, cy, 1.95), 'plate', seg=12, tint=STEEL)
    lathe('pivot', [(1.1, 0), (.6, .76)], (cx, cy, 0), 'plate', seg=10, tint=STEEL)
    lathe('wetbowl', [(.95, 0), (1.05, .2), (1.75, .9), (2.05, 1.75), (1.85, 1.8), (1.55, 1.0), (.7, .35)], (cx, cy, H + 1.95), 'cream', seg=18, tint=(.46, .33, .27), wear=.1, wobble=.012)
    p = box('clayblock', (1.9, 1.6, 1.25), (-17.0, 3.0, H + 1.12), 'cream', tint=(.42, .30, .25), bevel=.25, jitter=.1, wear=.1)
    lathe('slurry', [(.75, 0), (1.0, .3), (1.05, 1.2), (.9, 1.2), (.8, .8), (.4, .8)], (-9.6, 3.2, H + .5), 'cream', seg=12, tint=(.60, .48, .40), wear=.2)
    rod('sponge', (-9.9, -5.2, H + .72), (-8.6, -4.9, H + .72), .11, 'wood', tint=WOOD); box('rib', (1.5, .8, .12), (-17.7, -5.0, H + .58), 'wood', tint=WOOD, bevel=.04, rot=(0, 0, 20))


def join():
    """All pieces in one mesh, each face corner coloured: the piece's tint times shade baked by rays, and how much of the worn sheet shows."""
    bpy.context.view_layer.update()
    verts, faces, smooth, info, uvs = [], [], [], [], []
    for p in PARTS:
        bmesh.ops.triangulate(p.bm, faces=p.bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        p.bm.verts.index_update(); base = len(verts); verts += [v.co.copy() for v in p.bm.verts]
        for f in p.bm.faces:
            if f.calc_area() < 1e-6: print('THIN', p.name); continue
            faces.append([base + v.index for v in f.verts]); smooth.append(f.smooth); info.append(p); uvs.append([l[p.uv].uv.copy() for l in f.loops])
    me = bpy.data.meshes.new('aoi_artisans_bench'); me.from_pydata(verts, [], faces); me.validate(verbose=False)
    assert len(me.polygons) == len(faces), 'faces dropped'
    uv = me.uv_layers.new(name='UVMap'); cc = me.color_attributes.new('Colour0', 'BYTE_COLOR', 'CORNER'); ca = me.color_attributes.new('Alpha0', 'BYTE_COLOR', 'CORNER')
    ground = [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)]
    tree = BVHTree.FromPolygons([tuple(v) for v in verts] + ground, faces + [[len(verts) + i for i in (0, 1, 2, 3)]])
    dirs = []
    for k in range(28):
        z = (k + .5) / 28; a = k * 2.39996; r = math.sqrt(1 - z * z); dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    memo = {}
    for i, poly in enumerate(me.polygons):
        poly.use_smooth = smooth[i]; q = Vector((0, 0, 1)).rotation_difference(poly.normal); mid = poly.center
        for k, li in enumerate(poly.loop_indices):
            vi = me.loops[li].vertex_index; co = me.vertices[vi].co; uv.data[li].uv = uvs[i][k]
            key = (vi, tuple(round(c, 1) for c in poly.normal))
            if key not in memo:
                o = co.lerp(mid, .06) + poly.normal * .04; hit = 0
                for d in dirs:
                    h = tree.ray_cast(o, q @ d, 7.0)
                    if h[0] is not None: hit += 1 - h[3] / 7.0 * .7
                memo[key] = 1 - hit / len(dirs)
            shade = .44 + .56 * memo[key] ** .9; grime = .90 + .16 * noise.noise(co * .35); low = .78 + .22 * min(1, max(0, co.z) / 5)
            t = info[i].tint; v = [max(.06, min(1, c * shade * grime * low)) for c in t]      # stored darker: the game raises vertex colour to the power 1/2.2
            cc.data[li].color_srgb = (*[c ** 1.75 for c in v], 1); a = 1 if info[i].wear is None else max(0, min(1, 1 - info[i].wear + .45 * noise.noise(co * .5 + Vector((9, 3, 5))))); ca.data[li].color_srgb = (a, a, a, 1)
    me.set_sharp_from_angle(angle=math.radians(42))
    o = bpy.data.objects.new('aoi_artisans_bench', me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(bpy.data.materials.new('furniture_atlas_modular'))
    lo = [round(min(v.co[i] for v in me.vertices), 2) for i in range(3)]; hi = [round(max(v.co[i] for v in me.vertices), 2) for i in range(3)]
    print('MESH', len(me.polygons), 'triangles', len(me.vertices), 'points', lo, hi)
    return o


def look(o):
    """The furniture sheet as the game lays it: worn and regular blended by Alpha0, times Colour0."""
    m = o.data.materials[0]; m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    def tex(f, data=False):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(DATA + 'buildings/materials/' + f); t.image.alpha_mode = 'CHANNEL_PACKED'
        if data: t.image.colorspace_settings.name = 'Non-Color'
        return t
    def attr(n, power=.4545):
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = n; g = nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = power; nt.links.new(a.outputs['Color'], g.inputs[0]); return g
    mix = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(attr('Alpha0').outputs[0], mix.inputs[0]); nt.links.new(tex('props_atlas_worn_diffuse.dds').outputs[0], mix.inputs[1]); nt.links.new(tex('props_atlas_regular_diffuse.dds').outputs[0], mix.inputs[2])
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; nt.links.new(mix.outputs[0], mul.inputs[1]); nt.links.new(attr('Colour0', .2066).outputs[0], mul.inputs[2])
    nt.links.new(mul.outputs[0], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = .8
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('props_atlas_regular_normal.dds', True).outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])


def render(o):
    look(o); sc = bpy.context.scene
    before = set(bpy.data.objects); K = DATA + 'buildings/furniture/new_furniture01/'
    IMP.kenshi_ogre_objects(filepath=K + 'small_table1.mesh', import_animations=False, create_materials=True, cleanup_vertices='DEFAULT')   # the game's own table beside it, for colour and size
    for t in [q for q in bpy.data.objects if q not in before and q.type == 'MESH']: t.data.materials.clear(); t.data.materials.append(o.data.materials[0]); t.location = (27, 0, 0)
    before = set(bpy.data.objects)
    IMP.kenshi_ogre_objects(filepath=os.environ.get('AOI_WORKER', HERE + '../../tools/clothing-test/cache/hum/human_male.mesh'), import_animations=True, create_materials=True, cleanup_vertices='DEFAULT', import_shapekeys=False)
    new = [q for q in bpy.data.objects if q not in before]; arm = next(q for q in new if q.type == 'ARMATURE'); act = bpy.data.actions['use']; arm.animation_data.action = act
    if hasattr(act, 'slots') and len(act.slots): arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(16); skin = bpy.data.materials.new('skin'); skin.use_nodes = True; skin.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.25, .15, .10, 1)
    for q in new:
        if q.type == 'MESH':
            q.data.materials.clear(); q.data.materials.append(skin)
            if q.parent is None: q.parent = arm
    arm.rotation_euler.z = math.pi; arm.location = (4.4, -9.7, 0)
    bpy.ops.mesh.primitive_plane_add(size=300); g = bpy.data.materials.new('g'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .10, .08, 1); bpy.context.object.data.materials.append(g)
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 5; sun.angle = .05; so = bpy.data.objects.new('s', sun); so.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(so)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .7, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9; sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('CPU render', e)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = .8
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 50; cam.clip_end = 2000
    def shot(tag, eye, target, res, people):
        for q in new: q.hide_render = not people
        co.location = eye; co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = REN + tag + '.png'; bpy.ops.render.render(write_still=True)
    shot('bench_front', (-18, -62, 34), (3, 0, 10), (1500, 1000), False); shot('bench_worker', (38, -52, 26), (3, -2, 10), (1500, 1000), True)
    shot('bench_back', (-28, 58, 30), (1, 0, 10), (1300, 900), False); shot('bench_close', (2, -30, 24), (3, 2, 14), (1500, 1000), False); shot('bench_wheel', (-26, -26, 22), (-12, -1, 7), (1200, 900), False)


def export(o):
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    print('EXPORT', EXP.kenshi_ogre_objects(filepath=OUT + 'aoi_artisans_bench.mesh', export_version='V_1_10', tangent_format='TANGENT_4', export_colour=True), os.path.getsize(OUT + 'aoi_artisans_bench.mesh'))
    bpy.ops.rigidbody.world_add(); boxes = []
    for lo, hi in (((X0, Y0, 0), (X1, Y1, TOP)), ((X0, Y1 - 3.6, TOP), (X1, Y1 + .8, 23.9)), ((-19.2, -6.6, 0), (-7.0, 5.0, 10.3))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)]); b = bpy.context.object; b.name = 'aoi_artisans_bench_COL%d' % len(boxes); b.scale = [q - p for p, q in zip(lo, hi)]
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); bpy.ops.rigidbody.object_add(); b.rigid_body.type = 'PASSIVE'; b.rigid_body.collision_shape = 'BOX'; boxes.append(b)
    bpy.ops.object.select_all(action='DESELECT')
    for b in boxes: b.select_set(True)
    bpy.context.view_layer.objects.active = boxes[0]
    print('EXPORT', EXP.kenshi_physx_objects(filepath=OUT + 'aoi_artisans_bench_COL.xml', objects='SELECTED', transform='SCENE'))
    for b in boxes: bpy.data.objects.remove(b)


bench(); rack(); work(); wheel()
obj = join()
if 'export' in ARGS: export(obj)
if 'render' in ARGS: render(obj)
print('DONE')

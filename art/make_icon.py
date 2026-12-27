r"""Draws the mod's picture: age-of-industry.svg, then its PNG and JPEG (workshop\_AgeOfIndustry.img) through headless Edge. Run: python art/make_icon.py"""
import math, os, subprocess, tempfile
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92), '/')
INK, GOLD, CREAM = '#1a110d', '#e3b45a', '#eee5d2'
o = []
def rect(x, y, w, h, f=INK, r=0, **k): o.append('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"%s/>' % (x, y, w, h, r, f, ''.join(' %s="%s"' % (a.replace('_', '-'), b) for a, b in k.items())))
def path(d, f=INK, **k): o.append('<path d="%s" fill="%s"%s/>' % (d, f, ''.join(' %s="%s"' % (a.replace('_', '-'), b) for a, b in k.items())))
def gear(cx, cy, r, n, f):
    p = []
    for i in range(n):
        for q, s in ((-.30, .86), (-.18, 1), (.18, 1), (.30, .86)):
            a = 2 * math.pi * (i + q) / n; p.append('%.1f %.1f' % (cx + r * s * math.cos(a), cy + r * s * math.sin(a)))
    path('M' + ' L'.join(p) + 'Z M%g %g a%g %g 0 1 0 %g 0 a%g %g 0 1 0 -%g 0Z' % (cx - r * .5, cy, r * .5, r * .5, r, r * .5, r * .5, r), f, fill_rule='evenodd')
def bowl(x, y, w, h): path('M%g %g h%g c%g %g %g %g %g %g h%g c%g %g %g %g %g %gZ' % (x - w / 2, y - h, w, -w * .04, h * .7, -w * .22, h, -w * .32, h, -w * .28, -w * .10, 0, -w * .28, -h * .3, -w * .32, -h))
def cup(x, y, w, h): path('M%g %g h%g l%g %g h%gZ' % (x - w / 2, y - h, w, -w * .14, h, -w * .72))
def lantern(x, y, s, lit=True):
    if lit: o.append('<circle cx="%g" cy="%g" r="%g" fill="url(#glow)"/>' % (x, y - 44 * s, 92 * s))
    path('M%g %g a%g %g 0 0 1 %g 0' % (x - 20 * s, y - 84 * s, 20 * s, 26 * s, 40 * s), 'none', stroke=INK, stroke_width=4 * s)
    path('M%g %g l%g %g h%g l%g %gZ' % (x - 24 * s, y - 72 * s, 13 * s, -16 * s, 22 * s, 13 * s, 16 * s)); rect(x - 17 * s, y - 72 * s, 34 * s, 48 * s, '#ffcf6b' if lit else INK, 6 * s)
    for d in (-22, -2, 18): rect(x + d * s, y - 74 * s, 4 * s, 56 * s)
    rect(x - 26 * s, y - 24 * s, 52 * s, 24 * s, INK, 5 * s); rect(x - 24 * s, y - 50 * s, 48 * s, 4 * s)
o.append('<g opacity=".38">'); gear(512, 640, 300, 18, '#c8743a'); o.append('</g>')
B = 806                                     # the ground
rect(0, B, 1024, 218, '#120b09'); rect(0, B, 1024, 4, '#3a2015')
# bench: top, legs, low shelf, rack
rect(300, 640, 560, 22, INK, 4)
for x in (322, 812): rect(x, 660, 28, B - 660)
rect(330, 742, 500, 14)
for x in (330, 818): rect(x, 440, 14, 210)
rect(318, 540, 538, 12); rect(318, 440 + 0, 538, 10)
# lower shelf: bucket, bolts of cloth, crate
path('M372 742 l-8 -52 h62 l-8 52Z'); rect(474, 706, 130, 36, INK, 18); rect(500, 676, 110, 34, INK, 17); rect(680, 686, 108, 56, INK, 3)
# on the top: a lantern half built, the vise, a copper pot
lantern(560, 640, .82, False); path('M756 640 v-34 h-14 v-16 h60 v16 h-14 v34Z'); rect(724, 600, 90, 6, INK, 3)
bowl(650, 640, 62, 28); path('M392 640 c-14 -20 -8 -40 6 -48 v-10 h36 v10 c14 8 20 28 6 48Z')
# middle shelf: bowls and cups; top shelf: lit lanterns, a bottle, a case
for k in range(3): bowl(386, 540 - 13 * k, 70, 30)
bowl(476, 540, 78, 34)
for x in (548, 588, 628): cup(x, 540, 28, 36)
for k, w in enumerate((96, 88, 92)): rect(730 - w / 2, 526 - 15 * k, w, 14, INK, 5)
lantern(400, 440, 1.0); lantern(504, 440, 1.0)
path('M600 440 c-24 -14 -26 -44 -6 -58 c6 -5 8 -10 8 -18 v-10 h20 v10 c0 8 2 13 8 18 c20 14 18 44 -6 58Z'); rect(682, 386, 116, 54, INK, 5); rect(706, 382, 10, 60, '#3a2015'); rect(764, 382, 10, 60, '#3a2015')
# the potter's wheel
rect(120, 678, 156, 16, INK, 3)
for x in (130, 246): rect(x, 690, 20, B - 690)
rect(192, 690, 12, 90); rect(140, 770, 116, 20, INK, 8); rect(136, 652, 124, 26, INK, 5); rect(158, 640, 80, 12, INK, 4); bowl(198, 640, 84, 44)
# the stool a little to the right and a chimney far behind
svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c120f"/><stop offset=".42" stop-color="#4a2618"/><stop offset=".79" stop-color="#b8602f"/></linearGradient>
<radialGradient id="sun" cx=".5" cy=".66" r=".42"><stop offset="0" stop-color="#f0a860" stop-opacity=".75"/><stop offset="1" stop-color="#f0a860" stop-opacity="0"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#ffd98a" stop-opacity=".85"/><stop offset="1" stop-color="#ffb84a" stop-opacity="0"/></radialGradient>
<filter id="lift" x="-20%%" y="-20%%" width="140%%" height="150%%"><feDropShadow dx="0" dy="7" stdDeviation="5" flood-color="#000" flood-opacity=".7"/></filter></defs>
<rect width="1024" height="1024" fill="url(#sky)"/><rect width="1024" height="1024" fill="url(#sun)"/>%s
<g font-family="Georgia, 'Times New Roman', serif" font-weight="bold" text-anchor="middle" filter="url(#lift)" stroke="#170d09" stroke-width="10" paint-order="stroke" stroke-linejoin="round">
<text x="512" y="122" font-size="104" letter-spacing="6" fill="%s">AGE OF</text><text x="512" y="240" font-size="132" letter-spacing="4" fill="%s">INDUSTRY</text>
<text x="512" y="298" font-size="38" fill="%s">[ MeitouClient ]</text><text x="512" y="912" font-size="44" fill="%s">Make what you could only buy</text>
<text x="512" y="970" font-size="32" fill="%s">lanterns, pottery, luxury goods and more</text></g></svg>''' % ('\n'.join(o), CREAM, CREAM, GOLD, CREAM, GOLD)
open(ROOT + '/art/age-of-industry.svg', 'w', encoding='utf-8').write(svg)
png = ROOT + '/art/age-of-industry.png'
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--user-data-dir=' + t, '--window-size=1024,1024', '--screenshot=' + png, 'file:///' + ROOT + '/art/age-of-industry.svg'], capture_output=True, timeout=60)
im = Image.open(png).convert('RGB'); print(im.size)
os.makedirs(ROOT + '/workshop', exist_ok=True)
im.save(ROOT + '/workshop/_AgeOfIndustry.img', 'JPEG', quality=92)

using Meitou.Data;
using Meitou.Data.Fcs;
using Meitou.Modding;

namespace AgeOfIndustry;

/// <summary>
/// Makes each item of the mod craftable, unless some other mod already does. Runs in the late data pass, so it reads the game data as every
/// data mod and every code mod's first pass left it, whatever their place in the load order. A research of ours left with nothing to unlock
/// is taken out.
/// </summary>
static class Unlocks
{
    const string ModFile = "-AgeOfIndustry.mod";

    // Our own records (tools\aoiwriter writes them).
    const string BenchWork = "1" + ModFile, Bench = "3" + ModFile, Still = "5" + ModFile;
    const string ArtisanCrafts = "6" + ModFile, LuxuryCrafts = "7" + ModFile, FieldRations = "8" + ModFile;
    const string BloodrumDistillation = "9" + ModFile, Toolmaking = "10" + ModFile, HackStopperBlueprint = "11" + ModFile;

    // The game's benches and research.
    const string CookingStove = "43954-rebirth.mod", RoboticsBench = "42165-gamedata.base", LeatherBench = "2219-gamedata.base";
    const string BasicWeaponSmithing = "52323-rebirth.mod";

    // Materials.
    const string IronPlates = "42159-gamedata.base", Copper = "42158-gamedata.base", Fabrics = "584-gamedata.base";
    const string RawStone = "1515-gamedata.base", Water = "1914-gamedata.base";

    const string Bloodrum = "43316-rebirth.mod", IronStick = "2064-gamedata.base", SleevelessDustcoat = "62178-rebirth.mod";
    static readonly string[] HackStopper = ["64906-Newwworld.mod", "64907-Newwworld.mod"];

    // Where the armour blueprints come from: the two shop lists that sell the sleeved Dustcoat's, and the Reavers' leader.
    const string RareBlueprints = "56149-rebirth.mod", AshlanderStuff = "56185-rebirth.mod";
    const string ReaverHeadquarters = "95757-__december17.mod", Valamon = "95756-__december17.mod";

    /// <summary>The weight of the Hack Stopper blueprint in the rare blueprints list, whose other entries weigh 100: a small chance.</summary>
    const int HackStopperShopWeight = 20;

    /// <summary>
    /// An item made at a crafting bench: the bench's work record, the research of ours that unlocks it, and the ingredients (hundredths of an
    /// item each) it gets when it has none. The game prices an item with ingredients at their price plus 20 percent, so each recipe is sized to
    /// leave the item's price where it was.
    /// </summary>
    sealed record Craft(string Item, string Work, string Research, (string Id, int Hundredths)[] Ingredients, int Hours = 0);

    static readonly Craft[] Crafts =
    [
        new("43404-changes_otto.mod", RoboticsBench, Toolmaking, [(IronPlates, 150)]), // Tools: 240, now 243
        new("5348-gamedata.base", BenchWork, ArtisanCrafts, []), // Lantern: the game's own recipe, 1 Fabrics
        new("42316-changes_otto.mod", BenchWork, ArtisanCrafts, [(RawStone, 300), (Water, 170)]), // Ceramic Bowl: 180, now 180
        new("42319-changes_otto.mod", BenchWork, ArtisanCrafts, [(RawStone, 14)], Hours: 1), // Cup: 6, now 6
        new("585-gamedata.base", BenchWork, LuxuryCrafts, [(Fabrics, 100), (Copper, 75)]), // Luxury Goods: 240, now 237
        new("42337-changes_otto.mod", CookingStove, FieldRations, []), // Ration Pack: the game's own recipe, 1 Foodcube and 1 Dried Meat
    ];

    /// <summary>
    /// Each record of ours, the field naming the heading it is listed under in the build menu or the research page, and a record of the game's
    /// listed under the same one.
    /// </summary>
    static readonly (string Ours, string Field, string Theirs)[] Headings =
    [
        (Bench, "building category", "2929-gamedata.base"), // Clothing Bench
        (Still, "building category", "1936-gamedata.base"), // Rum Still
        (ArtisanCrafts, "category", "2025-gamedata.base"), // Fabric Manufacture
        (LuxuryCrafts, "category", "2025-gamedata.base"),
        (Toolmaking, "category", "2025-gamedata.base"),
        (FieldRations, "category", "1938-gamedata.base"), // Rum Brewing
        (BloodrumDistillation, "category", "1938-gamedata.base"),
        (HackStopperBlueprint, "category", "2933-gamedata.base"), // Simple Clothing Types
    ];

    /// <summary>
    /// Queues every change. See the class summary.
    /// </summary>
    public static void Apply(ModDataContext context)
    {
        var data = context.Data;
        var made = new Makeable(data);
        var left = new List<string>();
        var added = new List<string>();
        var kept = new HashSet<string>(StringComparer.Ordinal);

        foreach (var craft in Crafts)
        {
            if (data.Find(craft.Item) is not { } item || data.Find(craft.Work) is null) continue;
            if (made.Item(craft.Item) is { } by)
            {
                left.Add($"{item.BaseName.Trim()} ({by})");
                continue;
            }

            context.Edit(craft.Work).References["item crafts"] = [new FcsReference(craft.Item, 5, 0, 0)];
            context.Edit(craft.Research).References["enable item"] = [new FcsReference(craft.Item, 0, 0, 0)];
            if (craft.Ingredients.Length > 0 && item.ReferenceCount("ingredients") == 0)
            {
                var edit = context.Edit(craft.Item);
                edit.References["ingredients"] = [.. craft.Ingredients.Select(i => new FcsReference(i.Id, i.Hundredths, 0, 0))];
                if (craft.Hours > 0) edit.Ints["production time"] = craft.Hours;
            }

            kept.Add(craft.Research);
            if (craft.Work == BenchWork) kept.Add(ArtisanCrafts); // the research that gives the bench itself
            added.Add(item.BaseName.Trim());
        }

        if (kept.Contains(ArtisanCrafts))
            context.Edit(ArtisanCrafts).References["enable buildings"] = [new FcsReference(Bench, 0, 0, 0)];

        if (made.Item(Bloodrum) is { } distiller) left.Add($"Bloodrum ({distiller})");
        else if (data.Find(Bloodrum) is not null)
        {
            context.Edit(BloodrumDistillation).References["enable buildings"] = [new FcsReference(Still, 0, 0, 0)];
            kept.Add(BloodrumDistillation);
            added.Add("Bloodrum");
        }

        if (made.Weapon(IronStick) is { } smith) left.Add($"Iron Stick ({smith})");
        else if (data.Find(IronStick) is not null && data.Find(BasicWeaponSmithing) is not null)
        {
            context.Edit(BasicWeaponSmithing).References["enable weapon type"] = [new FcsReference(IronStick, 0, 0, 0)];
            added.Add("Iron Stick");
        }

        if (made.Armour(SleevelessDustcoat) is { } tailor) left.Add($"Sleeveless Dustcoat ({tailor})");
        else if (data.Find(SleevelessDustcoat) is not null)
        {
            OnBench(context, SleevelessDustcoat);
            // The weights the sleeved Dustcoat's blueprint has in the same two lists.
            Stock(context, RareBlueprints, "armour blueprints", SleevelessDustcoat, 100);
            Stock(context, AshlanderStuff, "armour blueprints", SleevelessDustcoat, 50);
            added.Add("Sleeveless Dustcoat");
        }

        if (UnlockHackStopper(context, made, left, added)) kept.Add(HackStopperBlueprint);

        foreach (var research in (string[])[ArtisanCrafts, LuxuryCrafts, FieldRations, BloodrumDistillation, Toolmaking, HackStopperBlueprint])
        {
            if (!kept.Contains(research) && data.Find(research) is not null) context.Remove(research);
        }

        foreach (var (ours, field, theirs) in Headings)
        {
            // Taken from the game's record, which is in the player's language by now: under the English word ours would get a heading of its own.
            if (data.Find(ours) is not { } record || data.Find(theirs) is not { } model) continue;
            if (record.Type is FcsRecordType.Research && !kept.Contains(ours)) continue;
            string heading = model.GetString(field, "");
            if (heading.Length > 0 && heading != record.GetString(field, "")) context.Edit(ours).Strings[field] = heading;
        }

        context.Log($"craftable now: {(added.Count > 0 ? string.Join(", ", added) : "nothing")}");
        if (left.Count > 0) context.Log($"left to other mods: {string.Join(", ", left)}");
    }

    /// <summary>
    /// One blueprint for the Hack Stopper pieces no other mod teaches: carried by the Reavers' leader (Valamon, or whoever a mod put at the
    /// head of his squad) and now and then sold where rare blueprints are. False when other mods teach every piece.
    /// </summary>
    static bool UnlockHackStopper(ModDataContext context, Makeable made, List<string> left, List<string> added)
    {
        var data = context.Data;
        var pieces = new List<FcsReference>();
        foreach (var piece in HackStopper)
        {
            if (data.Find(piece) is not { } record) continue;
            if (made.Armour(piece) is { } by)
            {
                left.Add($"{record.BaseName.Trim()} ({by})");
                continue;
            }

            OnBench(context, piece);
            pieces.Add(new FcsReference(piece, 0, 0, 0));
            added.Add(record.BaseName.Trim());
        }

        if (pieces.Count == 0) return false;
        context.Edit(HackStopperBlueprint).References["enable armour"] = pieces;
        Stock(context, RareBlueprints, "blueprints", HackStopperBlueprint, HackStopperShopWeight);

        var leaders = data.Find(ReaverHeadquarters)?.GetReferences("leader").Select(r => r.TargetStringId)
            .Where(id => data.Find(id) is { Type: FcsRecordType.Character }).ToList() ?? [];
        if (leaders.Count == 0) context.Log("the Reavers have no leader in this game data; the Hack Stopper blueprint is only sold");
        else
        {
            var leader = leaders.Contains(Valamon) ? Valamon : leaders[0];
            context.Edit(leader).References["blueprints"] = [new FcsReference(HackStopperBlueprint, 1, 0, 0)];
            if (leader != Valamon) context.Log($"the Hack Stopper blueprint goes to {data.Find(leader)!.BaseName.Trim()}, who leads the Reavers here");
        }

        return true;
    }

    /// <summary>
    /// Puts an armour on the leather bench when no bench of any mod makes it (the game's own already does).
    /// </summary>
    static void OnBench(ModDataContext context, string armour)
    {
        bool listed = context.Data.OfType(FcsRecordType.BuildingFunctionality).Any(f => Lists(f, "armour crafts", armour));
        if (!listed && context.Data.Find(LeatherBench) is not null)
            context.Edit(LeatherBench).References["armour crafts"] = [new FcsReference(armour, 0, 0, 0)];
    }

    static void Stock(ModDataContext context, string vendorList, string list, string entry, int weight)
    {
        if (context.Data.Find(vendorList) is null) return;
        context.Edit(vendorList).References[list] = [new FcsReference(entry, weight, 0, 0)];
    }

    static bool Lists(GameRecord record, string list, string id) => record.GetReferences(list).Any(r => r.TargetStringId == id);

    /// <summary>
    /// What a player can already make, by the merged data without our own records: each answer names the research, building or shop list that
    /// gives it, or is null.
    /// </summary>
    sealed class Makeable
    {
        readonly List<GameRecord> _research;
        readonly List<GameRecord> _work;
        readonly List<GameRecord> _vendorLists;
        readonly HashSet<string> _produced = new(StringComparer.Ordinal);

        public Makeable(GameDatabase data)
        {
            _research = [.. data.OfType(FcsRecordType.Research).Where(Foreign)];
            _work = [.. data.OfType(FcsRecordType.BuildingFunctionality).Where(Foreign)];
            _vendorLists = [.. data.OfType(FcsRecordType.VendorList)];

            // Everything the production buildings a research gives, or their upgrades, turn out.
            var open = new Stack<string>(_research.SelectMany(r => r.GetReferences("enable buildings")).Select(r => r.TargetStringId));
            var seen = new HashSet<string>(StringComparer.Ordinal);
            while (open.TryPop(out var id))
            {
                if (!seen.Add(id) || data.Find(id) is not { } building) continue;
                foreach (var next in building.GetReferences("upgrades to")) open.Push(next.TargetStringId);
                foreach (var work in building.GetReferences("functionality"))
                {
                    if (data.Find(work.TargetStringId) is not { } does) continue;
                    foreach (var output in does.GetReferences("produces")) _produced.Add(output.TargetStringId);
                }
            }
        }

        public string? Item(string id)
        {
            if (_produced.Contains(id)) return "a production building";
            return _work.Any(w => Lists(w, "item crafts", id)) ? Enabled("enable item", id) : null;
        }

        public string? Weapon(string id) => Enabled("enable weapon type", id);

        public string? Armour(string id) =>
            Enabled("enable armour", id) ?? _vendorLists.FirstOrDefault(v => v.GetReferences("armour blueprints")
                .Any(r => r.TargetStringId == id && r.Values.Value0 >= 0))?.BaseName.Trim();

        string? Enabled(string list, string id) => _research.FirstOrDefault(r => Lists(r, list, id))?.BaseName.Trim();

        static bool Foreign(GameRecord record) => !record.StringId.EndsWith(ModFile, StringComparison.Ordinal);
    }
}

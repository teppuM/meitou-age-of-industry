using Meitou.Content;
using Meitou.Data;
using Meitou.Data.Fcs;
using System.Numerics;

// Age of Industry's record writer: writes out\AgeOfIndustry\AgeOfIndustry.mod, the mod's own records only. Run after changing one:
//   aoiwriter [path]
// Record numbers are permanent (saves name buildings and finished research by them): add new ones at the end, never renumber.
// Nothing here touches a base-game record, and no research here says which item it unlocks: src\Unlocks.cs adds that at load, item by
// item, for whatever no other mod makes craftable already.
const string FileName = "AgeOfIndustry.mod";
string root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../"));
string path = args.Length > 0 ? args[0] : Path.Combine(root, "out/AgeOfIndustry/AgeOfIndustry.mod");
string descriptionFile = Path.Combine(root, "workshop/workshop-description.txt");

const string Book = "16855-nodes_otto1.mod", IronPlates = "42159-gamedata.base", BuildingMaterial = "580-gamedata.base";
const string RumStill = "1936-gamedata.base", RumWork = "1937-gamedata.base";
const string ClothingBench = "2929-gamedata.base", ClothingPart = "2930-gamedata.base", ClothingWork = "2931-gamedata.base";
const string CactusRum = "1015-gamedata.base", Hashish = "1230-gamedata.base", Bloodrum = "43316-rebirth.mod";
const string GenericUse = "43871-rebirth.mod", NodeUse = "1183-gamedata.base", FurnitureSheet = "3403-otto.mod";

var db = GameDatabase.Load(LoadOrder.BaseGame(GameInstall.Locate() ?? throw new InvalidOperationException("no Kenshi install (set KENSHI_PATH)")));
var mod = new FcsFile
{
    FileType = FcsFileType.V17,
    Version = 1,
    Author = "thenamejame",
    Description = File.Exists(descriptionFile) ? File.ReadAllText(descriptionFile).Replace("\r\n", "\n").TrimEnd() : "Age of Industry",
};
mod.Dependencies.AddRange(["gamedata.base", "Newwworld.mod", "Dialogue.mod", "rebirth.mod"]);

// 1 to 3: the artisan's bench: what it does, its part and the building. Its craft list is filled at load.
var benchWork = Copy(1, FcsRecordType.BuildingFunctionality, ClothingWork, "Artisan's Bench");
benchWork.Ints["stat used"] = 3; // labouring: the game has no skill for general crafts
benchWork.Ints["tech level"] = 0;
benchWork.References["animation"] = [new(GenericUse, 0, 0, 0)];
benchWork.References["consumes"] = [new(IronPlates, 5, 100, 0)]; // never drawn: every craft has its own ingredients

var benchPart = Copy(2, FcsRecordType.BuildingPart, ClothingPart, "Artisan's Bench");
benchPart.Filenames["phs or mesh"] = ".\\mods\\AgeOfIndustry\\buildings\\aoi_artisans_bench.mesh"; // model\build_bench.py
benchPart.Filenames["xml collision"] = ".\\mods\\AgeOfIndustry\\buildings\\aoi_artisans_bench_COL.xml";
benchPart.References["material"] = [new(FurnitureSheet, 0, 100, 0)];

var bench = Copy(3, FcsRecordType.Building, ClothingBench, "Artisan's Bench");
bench.Strings["Description"] = "A bench for lanterns, pottery and fine goods. Worked by hand, so it needs no power.";
bench.Strings["building group"] = "";
bench.Ints["power output"] = 0;
bench.Floats["building height"] = 25;
// Where the worker stands: at the half-built lantern, or a step to either side of it when someone is in the way. Unturned faces the bench.
bench.Instances.Add(Stand("usenode001", 4.4f, 9.9f));
bench.Instances.Add(Stand("usenode002", 9.5f, 9.9f));
bench.Instances.Add(Stand("usenode003", -1.0f, 10.2f));
bench.References["functionality"] = [new(benchWork.StringId, 0, 0, 0)];
bench.References["parts"] = [new(benchPart.StringId, 0, 100, 0)];
bench.References["construction"] = [new(BuildingMaterial, 2, 0, 0), new(IronPlates, 3, 0, 0)];

// 4 and 5: the Bloodrum still, built like the Rum Still. The game's own Bloodrum record already names its ingredients (one Cactus Rum, one
// Hashish) and an 8 hour production time, a third of a day, so an average worker makes 3 a day.
var stillWork = Copy(4, FcsRecordType.BuildingFunctionality, RumWork, "Bloodrum");
stillWork.Floats["production mult"] = 3;
stillWork.References["consumes"] = [new(CactusRum, 5, 100, 0), new(Hashish, 5, 100, 0)];
stillWork.References["produces"] = [new(Bloodrum, 5, 0, 0)];
stillWork.References["animation"] = [new(GenericUse, 0, 0, 0)];

var still = Copy(5, FcsRecordType.Building, RumStill, "Bloodrum Still");
still.Strings["Description"] = "A still for steeping cactus rum in hashish until it turns to bloodrum.";
still.Instances.AddRange(db.Find(RumStill)!.Instances.Values.Select(i => new FcsInstance { Id = i.Id, Target = i.Target, Position = i.Position, Rotation = i.Rotation }));
still.References["parts"] = Refs(RumStill, "parts");
still.References["sounds"] = Refs(RumStill, "sounds");
still.References["functionality"] = [new(stillWork.StringId, 0, 0, 0)];
still.References["construction"] = [new(IronPlates, 3, 0, 0)];

// 6 to 10: the research.
Research(6, "Artisan Crafts", "Crafting", 2, 4, 2, [], "Lanterns, bowls and cups: small things every settlement ends up buying from somebody else.");
Research(7, "Luxury Crafts", "Crafting", 3, 8, 4, ["6-" + FileName], "Fine cloth and polished copper, for people with more money than sense.");
Research(8, "Field Rations", "Farming", 3, 6, 4, ["43964-rebirth.mod"], "Foodcubes and dried meat pressed into one pack that feeds a traveler for longer than the two eaten apart.");
Research(9, "Bloodrum Distillation", "Farming", 3, 8, 8, ["1938-gamedata.base", "55235-rebirth.mod"], "Cactus rum steeped in hashish. Rich people buy it so their friends can see the bottle.");
Research(10, "Toolmaking", "Crafting", 3, 4, 2, ["43924-rebirth.mod"], "Our own tool packs, for breaking locks and cutting shackles.");

// 11: the blueprint that teaches both Hack Stopper pieces, priced as the two gear blueprints the game would make for them (6,231 and 3,115).
var hackStopper = Record(11, FcsRecordType.Research, "Hack Stopper Armor");
hackStopper.Bools["blueprint only"] = true;
hackStopper.Ints["level"] = 1;
hackStopper.Ints["time"] = 12;
hackStopper.Ints["money"] = 9300;
hackStopper.Floats["production mult"] = 1;
hackStopper.Floats["repeat mult"] = 1;
hackStopper.Strings["category"] = "Smithing";
hackStopper.Strings["description"] = "How the Reavers make their cage armor, the jacket and the pants both.";
hackStopper.References["blueprint item"] = [new("BLUEPRINT_ITEM_ARMOUR", 0, 0, 0)];

mod.NextId = 12;
FcsWriter.WriteFile(mod, path);
Console.WriteLine($"wrote {mod.Records.Count} records to {path}");

FcsRecord Record(int n, FcsRecordType type, string name)
{
    var r = new FcsRecord { RecordType = type, Name = name, StringId = $"{n}-{FileName}" };
    mod.Records.Add(r);
    return r;
}

FcsRecord Copy(int n, FcsRecordType type, string from, string name)
{
    var source = db.Find(from) ?? throw new InvalidOperationException($"{from} is not in the game data");
    var r = Record(n, type, name);
    foreach (var (k, v) in source.Bools) r.Bools[k] = v;
    foreach (var (k, v) in source.Ints) r.Ints[k] = v;
    foreach (var (k, v) in source.Floats) r.Floats[k] = v;
    foreach (var (k, v) in source.Vector3S) r.Vector3S[k] = v;
    foreach (var (k, v) in source.Vector4S) r.Vector4S[k] = v;
    foreach (var (k, v) in source.Strings) r.Strings[k] = v;
    foreach (var (k, v) in source.Filenames) r.Filenames[k] = v;
    return r;
}

FcsInstance Stand(string id, float x, float z) => new() { Id = id, Target = NodeUse, Position = new Vector3(x, 0, z), Rotation = Quaternion.Identity };

List<FcsReference> Refs(string from, string list) =>
    [.. db.Find(from)!.GetReferences(list).Select(r => new FcsReference(r.TargetStringId, r.Values.Value0, r.Values.Value1, r.Values.Value2))];

void Research(int n, string name, string category, int level, int hours, int books, string[] needs, string description)
{
    var r = Record(n, FcsRecordType.Research, name);
    r.Ints["level"] = level;
    r.Ints["time"] = hours;
    r.Floats["production mult"] = 1;
    r.Floats["repeat mult"] = 1;
    r.Strings["category"] = category;
    r.Strings["description"] = description;
    r.References["cost"] = [new(Book, books, 0, 0)];
    if (needs.Length > 0) r.References["requirements"] = [.. needs.Select(id => new FcsReference(id, 0, 0, 0))];
}

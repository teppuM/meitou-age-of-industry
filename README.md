> **Moved:** Age of Industry now lives in the shared [Kenshi Mods by Jame](https://github.com/teppuM/Kenshi-Mods-by-Jame/tree/main/age-of-industry) repository. Please report new issues on the [shared issue tracker](https://github.com/teppuM/Kenshi-Mods-by-Jame/issues) and find future releases on the [shared releases page](https://github.com/teppuM/Kenshi-Mods-by-Jame/releases).

# Age of Industry

A mod for [MeitouClient](https://meitou.kenshi.wiki) (0.36.0 or newer) that makes eleven base-game items craftable. Kenshi sells them, but no player can make them. The original Kenshi is not supported yet.

| Item | Made at | Learned from |
|---|---|---|
| Lantern, Ceramic Bowl, Cup | Artisan's Bench (new) | Research: Artisan Crafts |
| Luxury Goods | Artisan's Bench (new) | Research: Luxury Crafts |
| Tools | Robotics Bench | Research: Toolmaking |
| Ration Pack | Cooking Stove | Research: Field Rations |
| Bloodrum | Bloodrum Still (new) | Research: Bloodrum Distillation |
| Iron Stick | Weapon smithing benches | The game's Basic Weapon Smithing |
| Sleeveless Dustcoat | Leather Armour Crafting Bench | A blueprint, sold in Scraphouses, adventure shops and the armor shop in Mongrel |
| Hack Stopper Jacket and Pants | Leather Armour Crafting Bench | One blueprint, carried by the Reavers' leader and now and then sold in Scraphouses |

The recipes are sized so that every item keeps its usual price, give or take 3 cats.

## Beside other mods

Age of Industry looks at the finished game data after every other mod has loaded. If another mod already makes one of these items craftable, that item is left to it, whatever the load order, and only the rest are added. If a mod puts someone else in charge of the Reavers, that character carries the blueprint.

You can add it to a save you already have. If you have already been to Ark in that save, Valamon was created without the blueprint, so look for it in the Scraphouses instead.

## Install

Subscribe on the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3864449833), or download the zip from the [releases](https://github.com/teppuM/meitou-age-of-industry/releases), unpack the `AgeOfIndustry` folder into Kenshi's `mods` folder and switch the mod on in the launcher.

## Languages

English, Russian, French, Spanish and Simplified Chinese. The mod follows the language the game is set to.

## Reporting problems

Open an [issue](https://github.com/teppuM/meitou-age-of-industry/issues), or ask on the [MeitouClient Discord](https://discord.gg/DVAHH2n9DR).

## Building it

`src` is the code (which item goes where, and when to step aside), `tools/aoiwriter` writes the mod's own records, `model/build_bench.py` makes the Artisan's Bench in Blender. Public domain (the Unlicense).

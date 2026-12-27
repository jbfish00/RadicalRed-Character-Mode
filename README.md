# Character Mode for Pokemon Radical Red v4.1

<!-- player-docs:start -->
## Start here

- **[Player guide](docs/PLAYER_GUIDE.md)**: install or update, turn each feature on, and where to find everything in the game
- **[Everything that changed](docs/changes/README.md)** from the original hack: [moves](docs/changes/MOVES.md) · [abilities](docs/changes/ABILITIES.md) · [Pokémon](docs/changes/POKEMON.md) · [evolutions](docs/changes/EVOLUTIONS.md) · [TMs, tutors and egg moves](docs/changes/TMS_AND_EGG_MOVES.md)
- **Current release:** `radicalred_cm.bps`; the patched ROM's sha1 is `3fa14f2f398f1a615eb2eea5acb2f7e4eb6a7a89`. Build lines further down this page are a history of older releases.

<!-- player-docs:end -->

- **2026-12-26, your character everywhere:** riding, surfing, fishing, field moves, the Vs. Seeker, the battle back sprite with its throw, the trainer card, the town map, the Hall of Fame, the end credits and the start of an Elite Four battle now show your character, drawn in the game's own style (artists in `CREDITS.md`). This also fixes an error of the releases since October: in battle, most characters stood there as a **black shape** instead of a back sprite. A save from an older release works; nothing has to be chosen again.
- **2026-12-23, new and better character art:** every character you can pick now has a trainer picture and a walking sprite, and the weaker ones were redrawn or replaced (artists in `CREDITS.md`).

An opt-in game mode where you play as an iconic Pokemon character — a
protagonist, rival, gym leader, Elite Four member, champion, villain, or
anime cast member — and are restricted to catching and keeping only that
character's canon roster (as documented on Bulbapedia, expanded to full
evolution families). 210 characters, Generations 1 through 9.

Ported from the original Character Mode built for Pokemon ROWE.

## ▶️ How to turn Character Mode on

> **Character Mode is opt-in. Nothing in the game changes until you do this.**

1. Go to the **game console in your bedroom** — Player's House 2F, where you
   start a new game.
2. Interact with it. It asks *"Would you like to put in a cheat code?"* —
   answer **Yes**.
3. **Type your character's code** and confirm.

**Your code** is the character's name with spaces and punctuation removed —
`Cynthia`, `LtSurge`, `Red`. Case does not matter.
📋 **Full list: [Character codes](#character-codes)** (210 selectable).

**You will know it worked:** a confirmation message naming your character —
with their portrait beside it — and their signature starter at Lv. 5.

**To turn it back off:** enter the code **`CMDbgOff`** at the same console.

---

## ▶️ Solo Mode (new, 2026-11-30)

Instead of a character, play with **one Pokémon**: on a new game, before you have any Pokémon, type **`Solo`** at the
bedroom console's cheat-code prompt. Pick a Pokémon by its national Pokédex number (and a form where it has several),
and it joins you at Lv. 5. Only that Pokémon's family can battle: other Pokémon can travel with you but never fight
or gain EXP, every wild catch succeeds, and gifts go to the PC. Rules and details: [`docs/SOLO_MODE.md`](docs/SOLO_MODE.md);
every number and form: [`docs/SOLO_DEX.md`](docs/SOLO_DEX.md).

## What you need

- A **Pokemon Radical Red v4.1** ROM you obtained legally
  (SHA-1 must be `964f951a0fdaf209e4ea1344883ef0d557bb3a80` — see `rom.sha1`).
  This project distributes a patch only, never the ROM.
- [Flips](https://github.com/Alcaro/Flips) (or any BPS patcher).

## Applying the patch

```
flips --apply radicalred_cm.bps "radicalred 4.1.gba" radicalred_cm.gba
```

(Or use Flips' GUI / an online patcher like https://www.marcrobledo.com/RomPatcher.js/ —
select the BPS patch and your v4.1 ROM.)

## What happens after you activate

From then on, catching or receiving any Pokemon **not on your character's
roster is refused or sent to the PC**: a wild off-roster Pokémon can't be caught at all, and off-roster gifts, eggs and trades go to the PC. Everything
on-roster (including every evolution of a roster Pokemon) joins your party
normally.

Notes:
- Eggs are always exempt (they join the party; enforcement applies to
  hatched/caught/gifted Pokemon).
- Battle Frontier–style rental Pokemon are never blocked.
- Your first party slot is never blocked (soft-lock protection).
- All of Radical Red's own cheat codes still work unchanged.
- When you pick a character, their portrait is shown next to the
  confirmation message (all 210 have one since 2026-12-23).
- **HMs**: any party Pokémon can use a field move once the HM is in your bag
  and you have its badge. It needn't know or be able to learn the move. Radical
  Red already lets you Surf, Waterfall, Fly and Flash with just the HM; this
  adds the boulders, rocks and trees that still asked for a Pokémon that knows
  the move (e.g. the Cut tree in Viridian City and the Sevii Islands' rocks and
  boulders), and Dive. Only while Character Mode is on; Dig and Teleport (TMs)
  are unchanged.

## Meeting your character's Pokemon in the wild

Being restricted to a roster is no fun if the game never offers you one, so
Character Mode also seeds your character's Pokemon into wild encounters.
On every wild encounter — grass, caves, surfing, rock smash, headbutt,
sweet scent and every fishing rod:

- **~10%** of the time you meet a **non-legendary Pokemon from your
  character's roster** instead of the area's usual species, at the area's
  own level (the evolution stage is matched to that level, so you get a
  Bulbasaur early and a Venusaur late, not a level-5 Venusaur).
- **~1%** of the time, if your character has a **legendary** on their
  roster, you meet that instead. Each legendary is offered **until you
  catch it**, then it stops appearing. A character whose roster is
  *entirely* legendary (Cogita, Tobias) keeps theirs repeatable, or they
  would have nothing left to catch.
- The rest of the time the game's own encounter tables are untouched.

`ENCOUNTERS.md` lists exactly what each character can meet, with level
bands and effective rates.

## Quality-of-life rules (added 2026-10)

While Character Mode is on:
- **Every on-roster Pokémon is caught at 100%**, with any ball. **Off-roster wild Pokémon cannot be caught at all**
  (the ball is dodged or bounces off with no shakes). Gifts, eggs and trades keep their PC routing.
- **TMs are reusable.** Native to Radical Red.
- **Exp. Share, party-wide.** Every new game starts with the Exp. Share (Character Mode on or off), shared by the whole party.
- **Move relearner, any level** (Character Mode on or off, 2026-10-24): the relearner teaches every
  level-up move of the Pokémon, not only the ones up to its current level. He is the Move Maniac in a house in Cerulean
  City: win his Puzzle Battle once and the relearner is in the Pokémon menu too.
- **Battle animations off by default** (Character Mode on or off, 2026-10-28): a game with no save starts with
  battle animations off. Options turns them back on; an existing save keeps its own setting.
- **Instant HP bar** (every save, 2026-10-28; fixed 2026-11-14): the HP bar jumps straight to its new value in battle; a Pokémon with under 48 max HP no longer starts a battle with a nearly empty red bar.
- **Heal + PC anywhere** (every save, Character Mode on or off, 2026-11-11): START, then RIGHT to the second page,
  **Extras**: *Heal party* (a free full heal, any time outside battle) and *PC* (the Pokémon storage system) once you
  have a Pokémon, next to *Exp. Rate*.
- **EXP rate** (every save, Character Mode on or off, 2026-10-29): START, then RIGHT to the second page, **Extras** > Exp. Rate
  picks how much EXP battles give: x0.5, x1, x1.5, x2 or x3. An older save starts at x1. The second page (Dexnav, PC,
  Extras, Exit) is now always there; Dexnav and the PC still appear only once Radical Red unlocks them.
- **Your character on every screen**: walking, running, riding, surfing, fishing, field moves and the Vs. Seeker on the map; back sprite and throw in battle; trainer card, town map, Hall of Fame, end credits and Elite Four picture (2026-12-26). 11 characters wear Radical Red's own wardrobe costumes there. Link play keeps the game's own hero.

## Seeing your roster in-game

With Character Mode on, use the **game console in your bedroom** again. It
first asks **"View your Character Mode roster?"**:

- **Yes**: a screen headed with your character's name, listing their Pokémon
  one row per evolution family (the first stage is shown, and the whole family
  counts). The highlighted Pokémon's icon appears in a box beside the list.
  Scroll with Up/Down; A or B closes it.
- **No**: the console's normal cheat-code question.

With Character Mode off, the console works exactly as it always did.

## Why some characters aren't listed

238 characters exist in the data, but a character needs at least **six
fully-evolved Pokemon obtainable in this game** to make a playthrough
work — unless they own a legendary, which exempts them. **28 fall short
and are not offered**; their codes are rejected like any unknown code, and
they are left out of the tables below and out of `ROSTERS.md`. They keep
their internal slot, so a save that already selected one still works.

### Debug / utility codes

| Code | Effect |
|---|---|
| `CMDbgOff` | Turn Character Mode off (clears the flag and character selection) |
| `CMDbgGive1` | Test code: gives a Lv. 5 Pikachu (on-roster for Red → joins party) |
| `CMDbgGive2` | Test code: gives a Lv. 5 Pokemon that is **off the active character's roster** → goes to the PC. The species is derived at build time from that character's own allow-bitmap, so this always tests the enforcement path. |

## Known limitations

- **Wardrobe.** 11 characters that Radical Red's own bedroom wardrobe
  already dresses (Lucas, N, Ethan/"Gold", Alain, Nate, Lyra, Serena, Geeta,
  Cynthia, Cyrus, Marnie) put that full costume on when you activate them:
  walking, biking, surfing, fishing, battle back sprite and trainer card (only the
  small head on the town map is ours). The other 199 have pictures made for this
  project in all of those places. The wardrobe still works and can change your look
  afterwards; its "default" look is your character. No opponent's sprite is ever touched.

(In-game trades ARE enforced: Radical Red v4.1 has exactly one live in-game
trade — the Eternal Flower Floette console. It politely refuses while
Character Mode is on, unless you are playing as one of the four characters
whose roster actually includes that Floette — Shauna, Lysandre, Goh or
Tulip — in which case the trade proceeds normally.)

## Character codes

### Generation 1

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Red` | Red | protagonist | Pikachu |
| `Leaf` | Leaf | protagonist | Eevee |
| `Blue` | Blue | champion | Pidgey |
| `Lance` | Lance | champion | Dratini |
| `Lorelei` | Lorelei | elite4 | Lapras |
| `Bruno` | Bruno | elite4 | Machop |
| `Agatha` | Agatha | elite4 | Gastly |
| `Koga` | Koga | elite4 | Koffing |
| `Brock` | Brock | gymleader | Onix |
| `Misty` | Misty | gymleader | Staryu |
| `LtSurge` | Lt. Surge | gymleader | Pikachu |
| `Erika` | Erika | gymleader | Oddish |
| `Sabrina` | Sabrina | gymleader | Abra |
| `Blaine` | Blaine | gymleader | Growlithe |
| `Giovanni` | Giovanni | villain | Rhyhorn |
| `Ash` | Ash | anime | Pikachu |
| `Gary` | Gary | anime | Squirtle |
| `Ritchie` | Ritchie | anime | Pikachu |
| `Jessie` | Jessie | anime | Ekans |
| `James` | James | anime | Koffing |
| `Oak` | Oak | professor | random from roster |

### Generation 2

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Ethan` | Ethan | protagonist | Cyndaquil |
| `Kris` | Kris | protagonist | Totodile |
| `Lyra` | Lyra | protagonist | Chikorita |
| `Will` | Will | elite4 | Natu |
| `Karen` | Karen | elite4 | Eevee |
| `Janine` | Janine | gymleader | Spinarak |
| `Falkner` | Falkner | gymleader | Hoothoot |
| `Bugsy` | Bugsy | gymleader | Scyther |
| `Whitney` | Whitney | gymleader | Miltank |
| `Morty` | Morty | gymleader | Gastly |
| `Chuck` | Chuck | gymleader | Poliwag |
| `Jasmine` | Jasmine | gymleader | Onix |
| `Pryce` | Pryce | gymleader | Swinub |
| `Clair` | Clair | gymleader | Horsea |
| `Silver` | Silver | rival | Totodile |
| `Archer` | Archer | villain | Houndour |
| `Ariana` | Ariana | villain | Ekans |
| `Elm` | Elm | professor | random from roster |

### Generation 3

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Brendan` | Brendan | protagonist | Treecko |
| `May` | May | protagonist | Torchic |
| `Steven` | Steven | champion | Beldum |
| `Wallace` | Wallace | champion | Feebas |
| `Sidney` | Sidney | elite4 | Absol |
| `Phoebe` | Phoebe | elite4 | Duskull |
| `Glacia` | Glacia | elite4 | Spheal |
| `Drake` | Drake | elite4 | Bagon |
| `Roxanne` | Roxanne | gymleader | Nosepass |
| `Brawly` | Brawly | gymleader | Makuhita |
| `Wattson` | Wattson | gymleader | Electrike |
| `Flannery` | Flannery | gymleader | Torkoal |
| `Norman` | Norman | gymleader | Slakoth |
| `Winona` | Winona | gymleader | Swablu |
| `Tate` | Tate | gymleader | Solrock |
| `Liza` | Liza | gymleader | Lunatone |
| `Juan` | Juan | gymleader | Horsea |
| `Wally` | Wally | rival | Ralts |
| `Maxie` | Maxie | villain | Numel |
| `Archie` | Archie | villain | Carvanha |
| `Birch` | Birch | professor | random from roster |
| `Anabel` | Anabel | frontier | random from roster |
| `Tucker` | Tucker | frontier | random from roster |
| `Greta` | Greta | frontier | random from roster |
| `Spenser` | Spenser | frontier | random from roster |
| `Noland` | Noland | frontier | random from roster |
| `Lucy` | Lucy | frontier | random from roster |
| `Brandon` | Brandon | frontier | random from roster |

### Generation 4

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Lucas` | Lucas | protagonist | Turtwig |
| `Dawn` | Dawn | protagonist | Piplup |
| `Cynthia` | Cynthia | champion | Gible |
| `Aaron` | Aaron | elite4 | Skorupi |
| `Bertha` | Bertha | elite4 | Hippopotas |
| `Flint` | Flint | elite4 | Chimchar |
| `Lucian` | Lucian | elite4 | Bronzor |
| `Roark` | Roark | gymleader | Cranidos |
| `Gardenia` | Gardenia | gymleader | Budew |
| `Maylene` | Maylene | gymleader | Riolu |
| `CrasherWake` | Crasher Wake | gymleader | Buizel |
| `Fantina` | Fantina | gymleader | Misdreavus |
| `Byron` | Byron | gymleader | Shieldon |
| `Candice` | Candice | gymleader | Snorunt |
| `Volkner` | Volkner | gymleader | Shinx |
| `Barry` | Barry | rival | Piplup |
| `Cyrus` | Cyrus | villain | Sneasel |
| `Mars` | Mars | villain | Glameow |
| `Jupiter` | Jupiter | villain | Stunky |
| `Saturn` | Saturn | villain | Croagunk |
| `Paul` | Paul | anime | Elekid |
| `Zoey` | Zoey | anime | Glameow |
| `Nando` | Nando | anime | Budew |
| `Tobias` | Tobias | anime | Darkrai |
| `Rowan` | Rowan | professor | random from roster |
| `Palmer` | Palmer | frontier | random from roster |
| `Dahlia` | Dahlia | frontier | random from roster |
| `Darach` | Darach | frontier | random from roster |
| `Thorton` | Thorton | frontier | random from roster |

### Generation 5

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Hilbert` | Hilbert | protagonist | Oshawott |
| `Hilda` | Hilda | protagonist | Tepig |
| `Nate` | Nate | protagonist | random from roster |
| `Rosa` | Rosa | protagonist | Snivy |
| `Alder` | Alder | champion | Larvesta |
| `Iris` | Iris | champion | Axew |
| `Shauntal` | Shauntal | elite4 | Litwick |
| `Marshal` | Marshal | elite4 | Timburr |
| `Grimsley` | Grimsley | elite4 | Pawniard |
| `Caitlin` | Caitlin | elite4 | Gothita |
| `Cilan` | Cilan | gymleader | Pansage |
| `Chili` | Chili | gymleader | Pansear |
| `Cress` | Cress | gymleader | Panpour |
| `Lenora` | Lenora | gymleader | Patrat |
| `Burgh` | Burgh | gymleader | Sewaddle |
| `Elesa` | Elesa | gymleader | Blitzle |
| `Clay` | Clay | gymleader | Drilbur |
| `Skyla` | Skyla | gymleader | Ducklett |
| `Brycen` | Brycen | gymleader | Cubchoo |
| `Drayden` | Drayden | gymleader | Axew |
| `Cheren` | Cheren | gymleader | Lillipup |
| `Roxie` | Roxie | gymleader | Venipede |
| `Marlon` | Marlon | gymleader | Frillish |
| `Bianca` | Bianca | rival | Tepig |
| `Hugh` | Hugh | rival | random from roster |
| `N` | N | rival | Zorua |
| `Ghetsis` | Ghetsis | villain | Deino |
| `Colress` | Colress | villain | Klink |
| `Trip` | Trip | anime | Snivy |
| `Juniper` | Juniper | professor | random from roster |
| `Ingo` | Ingo | frontier | random from roster |

### Generation 6

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Calem` | Calem | protagonist | random from roster |
| `Serena` | Serena | protagonist | Fennekin |
| `Diantha` | Diantha | champion | Ralts |
| `Malva` | Malva | elite4 | Fletchling |
| `Siebold` | Siebold | elite4 | Clauncher |
| `Wikstrom` | Wikstrom | elite4 | Honedge |
| `Korrina` | Korrina | gymleader | Riolu |
| `Ramos` | Ramos | gymleader | Skiddo |
| `Clemont` | Clemont | gymleader | Helioptile |
| `Valerie` | Valerie | gymleader | Eevee |
| `Olympia` | Olympia | gymleader | Espurr |
| `Shauna` | Shauna | rival | Chespin |
| `Lysandre` | Lysandre | villain | Magikarp |
| `Alain` | Alain | anime | Charmander |
| `Sawyer` | Sawyer | anime | Treecko |
| `Sycamore` | Sycamore | professor | Gible |

### Generation 7

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Elio` | Elio | protagonist | Popplio |
| `Selene` | Selene | protagonist | Rowlet |
| `Kukui` | Kukui | champion | Litten |
| `Hau` | Hau | champion | Pichu |
| `Molayne` | Molayne | elite4 | Diglett |
| `Kahili` | Kahili | elite4 | Pikipek |
| `Acerola` | Acerola | elite4 | Sandygast |
| `Hala` | Hala | gymleader | Crabrawler |
| `Olivia` | Olivia | gymleader | Rockruff |
| `Nanu` | Nanu | gymleader | Meowth |
| `Hapu` | Hapu | gymleader | Mudbray |
| `Gladion` | Gladion | rival | Type: Null |
| `Guzma` | Guzma | villain | Wimpod |
| `Plumeria` | Plumeria | villain | Salandit |
| `Lusamine` | Lusamine | villain | Stufful |
| `Lillie` | Lillie (anime) | anime | Vulpix |
| `Kiawe` | Kiawe (anime) | anime | Turtonator |
| `Lana` | Lana (anime) | anime | Popplio |
| `Mallow` | Mallow (anime) | anime | Bounsweet |
| `Sophocles` | Sophocles | anime | Togedemaru |
| `SamsonOak` | Samson Oak | professor | random from roster |

### Generation 8

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Victor` | Victor | protagonist | random from roster |
| `Gloria` | Gloria | protagonist | random from roster |
| `Leon` | Leon | champion | Charmander |
| `Milo` | Milo | gymleader | Gossifleur |
| `Nessa` | Nessa | gymleader | Chewtle |
| `Kabu` | Kabu | gymleader | Sizzlipede |
| `Bea` | Bea | gymleader | Machop |
| `Allister` | Allister | gymleader | Gastly |
| `Melony` | Melony | gymleader | Lapras |
| `Piers` | Piers | gymleader | Zigzagoon |
| `Raihan` | Raihan | gymleader | Duraludon |
| `Hop` | Hop | rival | Wooloo |
| `Bede` | Bede | rival | Hatenna |
| `Marnie` | Marnie | rival | Morpeko |
| `Rose` | Rose | villain | Cufant |
| `Goh` | Goh | anime | Scorbunny |
| `Chloe` | Chloe | anime | Eevee |
| `Laventon` | Laventon | professor | random from roster |
| `Cerise` | Cerise | professor | random from roster |
| `Volo` | Volo | villain | Togepi |
| `Adaman` | Adaman | rival | random from roster |
| `Akari` | Akari | protagonist | random from roster |
| `Beni` | Beni | villain | random from roster |
| `Cogita` | Cogita | other | random from roster |
| `Irida` | Irida | rival | random from roster |
| `Kamado` | Kamado | villain | random from roster |
| `Lian` | Lian | warden | random from roster |
| `Rei` | Rei | protagonist | random from roster |
| `Zisu` | Zisu | galaxy | random from roster |

### Generation 9

| Type this code | Character | Role | Starter Pokemon |
|---|---|---|---|
| `Geeta` | Geeta | champion | Glimmet |
| `Nemona` | Nemona | champion | Pawmi |
| `Rika` | Rika | elite4 | Wooper |
| `Poppy` | Poppy | elite4 | Tinkatink |
| `Hassel` | Hassel | elite4 | Frigibax |
| `Katy` | Katy | gymleader | Teddiursa |
| `Brassius` | Brassius | gymleader | Bonsly |
| `Iono` | Iono | gymleader | Tadbulb |
| `Kofu` | Kofu | gymleader | Crabrawler |
| `Larry` | Larry | gymleader | Starly |
| `Ryme` | Ryme | gymleader | Toxel |
| `Tulip` | Tulip | gymleader | Flabébé |
| `Grusha` | Grusha | gymleader | Cetoddle |
| `Arven` | Arven | rival | Maschiff |
| `Penny` | Penny | rival | Eevee |
| `Sada` | Sada | professor | random from roster |
| `Turo` | Turo | professor | random from roster |

## For developers

`tools/inject_character_mode.py` rebuilds everything (shim, bitmaps,
selection scripts, patched ROM, BPS) from a pinned v4.1 ROM at
`rom/radicalred 4.1.gba`. Tests live in `tools/tests/`
(`shim_unit_test.py`, `run_boot_smoke.sh`, `verify_artifacts.py`).
See `CLAUDE.md` and `docs/ROUTINE_MAP.md` for the full reverse-engineering
record.

## Starter kit (2026-11-07)
Every new game (Character Mode on or off) starts with the Running Shoes, the Bicycle (the Cerulean bike shop then treats it as handed out), the Shiny Charm and the Oval Charm. Build 2026-11-07: `build/radicalred_cm.gba` sha1 `ef156ebfab44a72122ff3c05d69c440ca8a20d5c`, `build/radicalred_cm.bps` sha1 `72d934e2b71021c16e2447003c08a4324cfbf50c` (round trip checked). The kit comes with a new game only; an existing save keeps what it has. On My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over.

## Wild-intro roster hint (2026-11-08)
With Character Mode on, a wild Pokémon off your character's roster says so in its intro ("A wild X appeared! / It is not on your roster."), so you know before you throw a ball that it can't be caught. On-roster Pokémon say "destined for <NAME>!". This also fixes the "destined for" line, which never actually showed in battle before (RR's battles use their own copy of the intro text). Build 2026-11-08: `build/radicalred_cm.gba` sha1 `755571320e0a0c2b914bd49c989a3480d62f5a12`, `build/radicalred_cm.bps` sha1 `59ecbd7b58973250b4fc53028e5aef6445364f82` (round trip checked). Save-compatible: on My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over.

### Fix: instant HP bar drew low-max-HP bars red (2026-11-14)
The 2026-10-28 instant HP bar drew any Pokémon with under 48 max HP (most early-game Pokémon) as a nearly empty red bar at the start of a battle, and after every hit. The bar is now drawn at its real value and is still instant. Build 2026-11-14: `build/radicalred_cm.gba` sha1 `788266458b9594bf626b9708c19cba57eedd3473`, `build/radicalred_cm.bps` sha1 `968f71f94a908c434625a59fa6ac9f238867d590` (round trip checked; differs from the old patch in 5 bytes). Save-compatible: on My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over.

### Fix: a gift into an emptied party is never boxed (2026-11-20)
The roster check on gifts trusted the party count. A cutscene that empties the party for a loaner battle without updating that count (the shape that froze Gaia's Regigigas battle) would have sent an off-roster loaner to the PC and started the battle with no Pokémon. The check now looks at the party slots themselves. Build 2026-11-20: `build/radicalred_cm.gba` sha1 `b1f8c6ceaddeaf32ba827c19fde7c294ad7f34a7`, `build/radicalred_cm.bps` sha1 `b5d7b83260e8c0402bf1bf9f060e21f4f15130e0` (round trip checked). `shim_unit_test.py` 20/20 (new case: count 1, every slot blank -> give; the `CM_OLD_GIFTGATE=1` build fails exactly that case); full suite (verify, docs, every checker, negative test, guard and live layer) all pass. Save-compatible: on My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over.

### Roster change: the Pokémon Stadium games no longer count (2026-11-21)
A Pokémon that a character used only in *Pokémon Stadium* or *Pokémon Stadium 2* is no longer on that character's
roster. Anything they also have in a main-series game, the anime or the manga stays, and a whole evolution family stays
if any member does. 28 characters lose 171 families in all (Kanto and Johto gym leaders, the Elite Four, the rivals and
Team Rocket's executives). No character drops below the six-fully-evolved threshold here. The roster docs now show Eevee's evolutions as one "Eevee (any evolution)" entry; all of
them are still allowed in the game. Build 2026-11-21: `build/radicalred_cm.gba` sha1 `457e34cbc61b7c4aabd991604564e44ee2bee3ce`, `build/radicalred_cm.bps` sha1 `000341fe5cbb67e92c8e68c44916bb4743ad4b89` (round trip checked); full suite (verify, docs, every checker, negative test, guard and live layer) all pass. Save-compatible: on My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over. A Pokémon already in your party that is no longer on your roster is handled like any other off-roster Pokémon: Character Mode's party checks (leaving the PC, for example) move it to the PC.

Moves (2026-11-23): every move uses its best official version: the highest power, accuracy, PP, effect chance and priority any Pokémon game gave it (spin-offs such as Let's Go, Legends and Champions included), and its latest type (538 values raised, e.g. Fire Punch effect chance 10 -> 30; Comet Punch power 18 -> 30; Hydro Pump accuracy 80 -> 85; Roar priority -6 -> 0). Hack-specific values were never lowered. Moves also lose the Protect / Magic Coat / Snatch / Mirror Move flags that any generation dropped (for example Roar and Whirlwind go through Protect, Taunt can't be bounced or copied), and Surf hits only the foes. Critical hits (2026-11-24): the 25 moves here that any game gave a high critical-hit ratio (Slash, Razor Leaf, Crabhammer, Cross Chop, Night Slash, Stone Edge and the rest) get +2 critical-hit stages; the game's other high-crit moves keep +1. Build 2026-11-24: `build/radicalred_cm.gba` sha1 `b2ca3d9fbc6f5f1e86aed9edcb4b24c3701c3716`, `build/radicalred_cm.bps` sha1 `251a743a2a62196334273f19cdb5a4ee9b2a6d5f` (round trip checked; full suite incl. the crit live layer). Save-compatible: on My Boy!, keep the old ROM and save, and load the new ROM under the same file name so the `.sav` carries over.

Move and ability behaviour (2026-11-26): Double-Edge's recoil is 1/4; Astonish, Extrasensory, Needle Arm and Phantom Force never miss and do double damage against a Minimized target; sound moves no longer go through a Substitute; Protect, Detect and Endure keep a 1/8 chance from the fourth use in a row on (1, 1/2, 1/4, 1/8); Aerilate, Pixilate and Refrigerate are 1.3x (Galvanize shares that code and is 1.3x too); Parental Bond's second hit does 50%; High Jump Kick and Jump Kick crash for 1 HP; Gale Wings works at any HP; Heal Bell cures Soundproof Pokémon; Rest works under Leaf Guard in sun; Parting Shot always switches; Destiny Bond can be used twice in a row; Disguise costs no HP. Already that way here: contact abilities 1 time in 3, Transistor 1.5x, Intimidate not blocked by Inner Focus and the like, Payback doubling on a switch-in, Protean and Libero on every move. Build 2026-11-26: `build/radicalred_cm.gba` sha1 `5e7b19b9e8ad4efed17eb25656396c4402661e1f`, `build/radicalred_cm.bps` sha1 `fa8a2a89f645e69164013d4a5a1a391a781b8ae5` (round trip checked; full suite green, incl. the new `tools/tests/check_behaviour.py`). Save-compatible: keep the old save and give the new ROM the same file name.

Pokémon Legacy balance pass (2026-11-28): moves, base stats, abilities, learnsets and evolutions follow the Pokémon Legacy rebalance (pokemonlegacy.com), stacked on the best-version values above and never lowering what Radical Red already gives: 191 move values, 535 base stats, 174 ability slots, 4,104 learnset moves added and 3,752 learned earlier, 24 evolutions at a lower level and 28 new evolution routes (for example Kadabra, Machoke, Graveler and Haunter also evolve by level). Not written: Bergmite / Avalugg's hidden Filter (Radical Red can't give a species that ability) and, with it, Bergmite's Sturdy in slot 1 (it would have replaced Own Tempo with a second Sturdy). Full list: [`docs/changes/`](docs/changes/README.md). Build 2026-11-28: `build/radicalred_cm.gba` sha1 `cd7f5b03136d39955955cbbf7d981439696e8f57`, `build/radicalred_cm.bps` sha1 `01493c867974fb6063440177552278dc9542c8f3` (round trip checked; full suite pass). Save-compatible: keep your `.sav` and load the new ROM under the same file name.

Pokémon Legacy TM / tutor compatibility and egg moves (2026-11-29): Legacy's extra TM, HM and tutor compatibility is added (792 new species/move pairs, only for TMs / HMs / tutors Radical Red has), plus 1,881 Legacy egg moves (they show up in breeding and the move relearner). Nothing is removed. Build 2026-11-29: `build/radicalred_cm.gba` sha1 `e98d8820dcd41e44c493a6cbae89cb4abe8570d7`, `build/radicalred_cm.bps` sha1 `b3aa8bd2830a…` (round trip checked; full suite pass). Save-compatible.

Solo Mode (2026-11-30): type `Solo` at the bedroom console on a new game to play with one Pokémon of your choice and its
family (section above, `docs/SOLO_MODE.md`). Build 2026-11-30: `build/radicalred_cm.gba` sha1
`57890817b640…`, `build/radicalred_cm.bps` sha1 `57e86a27b38e…` (round trip checked; full suite pass, 50 steps incl.
`tools/tests/check_solo.py` and 12 live Solo layers; the `CM_NO_SOLO=1` control rebuilds the previous release `c4caf120`
byte for byte). Save-compatible (Solo is chosen on a new game only).

Move and ability behaviour, rounds 3-5 (2026-12-11 / 2026-12-21): round 3 = Disable, Encore and Taunt last their Gen IV
random length, Swallow and Moonlight / Morning Sun / Synthesis use their best version; round 4 = Sticky
Hold and Anger Point; round 5 = Magic Guard Pokémon are never fully paralysed or poisoned by Toxic Spikes (Gen IV), a failed
last turn of Thrash ends it without confusion (Gen III), Brick Break breaks screens through a Ghost's immunity (Gen III),
Explosion / Self-Destruct don't faint the user when they hit a Substitute (Gen I), Illuminate stops accuracy
drops and ignores raised evasion (Gen IX), and Arena Trap, Magnet Pull and Shadow Tag stop Ghost types and Shadow Tag
holders from switching too (Gen III). Full list: [`docs/changes/`](docs/changes/README.md). Build 2026-12-21:
`build/radicalred_cm.gba` sha1 `dfe49b4dab718dbcb02ec30e3b4d594d6b45329b`, `build/radicalred_cm.bps` sha1
`8f18a0dd0e03e20861ab6fadae40fc97fb1fe514` (round trip checked; full suite pass: 54 steps). Save-compatible: keep your `.sav` and load the new ROM under the same file name.

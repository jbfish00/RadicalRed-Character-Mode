# Radical Red with Character Mode: player guide

This patch adds Character Mode, Solo Mode, quality-of-life features and a move and Pokémon rebalance to Pokémon Radical Red
4.1 (a FireRed hack).

## Quick reference

| I want to... | Do this |
|---|---|
| Turn on Character Mode | Game console in your bedroom > Yes > type your character's code (`Cynthia`, `LtSurge`) |
| Turn Character Mode off | Same console, code `CMDbgOff` |
| Play Solo Mode | Same console on a new game, before you have any Pokémon: type `Solo` |
| See my roster | Same console with Character Mode on: answer Yes to "View your Character Mode roster?" |
| Heal anywhere | START, then RIGHT to the second page > Extras > Heal party |
| Open the PC anywhere | START, RIGHT > Extras > PC |
| Change the EXP rate | START, RIGHT > Extras > Exp. Rate (x0.5, x1, x1.5, x2, x3) |
| Relearn a level-up move | Beat the Move Maniac's Puzzle Battle once (a house in Cerulean City). After that it is also in the Pokémon menu |
| Teach an egg move | The egg-move tutor in a house in Fuchsia City, free |
| Find a move tutor | See the tutor table below; the nine tutors that used to charge money are free |
| Evolve a trade Pokémon alone | Use a Link Cable on it (Celadon Department Store, 4th floor), or level it up: see below |
| Buy evolution stones | Celadon Department Store, 4th floor |
| Use HMs without teaching them | With Character Mode on: have the HM and its badge |
| Turn battle animations back on | START > Options |

## Install and update

You need a **Pokémon Radical Red 4.1** ROM (sha1 `964f951a0fdaf209e4ea1344883ef0d557bb3a80`, crc32 `fba55dd8`). Only the patch
is shared, never the ROM.

1. Get the patch file `radicalred_cm.bps`.
2. Apply it with Flips, or with the online patcher at marcrobledo.com/RomPatcher.js.
3. Load the patched ROM in your emulator.

**Updating an existing save**

1. In the old game, use START > Save. An emulator savestate does not carry over to a new version, only the in-game save does.
2. Keep the old ROM and its `.sav` file as a backup.
3. Copy the `.sav` next to the new ROM and give it the new ROM's file name (`newgame.gba` needs `newgame.sav`).
4. Open the new ROM and choose Continue.

Character Mode can be switched on in a save you already have. Solo Mode and the starter kit (shoes, Bicycle, charms) need a
new game.

## Three ways to play

### Character Mode

1. Go to the game console in your bedroom and answer Yes to the cheat-code question.
2. Type the character's name without spaces or punctuation. Capitals don't matter. The README lists all 210 codes.
3. The game confirms with your character's name and gives you their signature Pokémon at Lv. 5.

You can then only catch and keep Pokémon from that character's roster. Whole evolution families count.

### Solo Mode

Start a new game, go to the same console before you get a Pokémon, and type `Solo`. Pick one Pokémon by its national Pokédex
number (Pikachu is 25). It joins you at Lv. 5.

| Key | Number picker |
|---|---|
| Up / Down | next / previous number |
| Right / Left | 10 forward / back |
| R / L | 100 forward / back |
| A | choose; a Pokémon with several forms opens a form list |
| B | cancel |

- Only that Pokémon's family (every evolution, pre-evolution and form) can battle. Others may travel with you, but they
  are never sent out and gain no EXP. If the whole family faints, you black out.
- Every wild catch succeeds, any species, any ball. Gifts, eggs and traded Pokémon go to the PC (you can take them out).
- A trainer's double battle is fought with one Pokémon if only one family member can fight. Two trainers at once become a
  1-against-2 battle.
- The Battle Frontier facilities, Safari Zone and link battles use your whole party.
- Typing a Character Mode code later ends Solo Mode.

### Neither

Don't use the console. You get Radical Red with the changes in the next section and no roster or catch rules.

## Changes in every save

- **New games** start with the Running Shoes, Bicycle, Exp. Share, Shiny Charm and Oval Charm.
- **Extras** on the second START page: free healing outside battle, the PC anywhere, and the EXP rate.
- **Exp. Share** covers the whole party.
- **The relearner** offers every level-up move, including ones above the Pokémon's level.
- **Move tutors and the egg-move tutor are free**, and the egg-move tutor teaches straight away, without the cry quiz.
- **HP bars** jump to the new value at once. Battle animations are off when no save exists yet; Options turns them on.
- **Moves**: power, accuracy, PP, added-effect chance and priority were raised to the best value any official game gave
  them, never lowered. 25 classic high-critical moves (Slash, Stone Edge, Night Slash and so on) crit more often.
- **Pokémon**: many base stats, abilities and level-up moves follow the Pokémon Legacy rebalance, on top of what the game
  already had.
- **Evolutions**: 24 happen at a lower level, and 28 new routes were added.
- **TMs, tutors and breeding**: 792 new TM, HM and tutor lessons and 1,881 new egg moves. Nothing was taken away.
- Many moves and abilities work differently: see the change lists at the end.

## Changes only with Character Mode on

- **On-roster Pokémon are always caught**, with any ball. Off-roster ones can't be caught.
- The battle intro tells you which is which: "destined for" your character, or "It is not on your roster."
- **Off-roster gifts, hatched eggs and link trades go to the PC.** Eggs may stay in your party until they hatch.
- **10% of wild encounters** are a Pokémon from your roster, at the area's level and the right evolution stage.
- **1% of wild encounters** are a legendary from your roster, if it has one, until you catch it.
- **HMs** work with any party Pokémon once you have the HM and the badge.
- **You look like your character in everything you do:** walking, running, riding, surfing, fishing, using a field move or
  the Vs. Seeker, and in battle, where your character throws the ball. The trainer card, the town map, the Hall of Fame, the
  end credits and the start of an Elite Four battle show your character too. In link battles and on link trainer cards you are
  the normal hero.

## Getting the most out of it

**Move tutors that used to charge money (all free)**

| Where | Moves |
|---|---|
| Cerulean City, a house | Fire Fang, Ice Fang, Thunder Fang |
| Pewter City Museum | Rock Polish |
| Vermilion City, Pokémon Fan Club | Flame Charge, Trailblaze, Power-Up Punch, Charge Beam, Work Up, Hone Claws |
| Celadon Department Store, 3rd floor | Play Rough |
| Fuchsia City, outdoors | Earth Power |
| Saffron City, a house | Alluring Voice, Focus Punch, Drill Run, Blaze Kick, Pain Split, Hex, Mystical Fire, Leaf Blade, Power Gem, Rock Blast, Pin Missile, Icicle Spear, Tail Slap, Body Slam, Foul Play, Psychic Fangs |
| Saffron City, Mr. Psychic's house | Liquidation |
| Cinnabar Island, Pokémon Lab | Phantom Force, Flare Blitz, Stored Power, Tailwind, Megahorn, Stealth Rock, Spikes, Toxic Spikes, Solar Beam, Solar Blade, Power Whip, Bug Buzz |
| Victory Road | Dragon Dance |

- **Unlock the relearner early.** Win the Puzzle Battle in Cerulean City and every Pokémon can pick up its new level-up
  moves from the Pokémon menu, even ones above its level.
- **Trade evolutions**: Kadabra and Haunter evolve at Lv. 42, Machoke and Graveler at Lv. 38, Boldore and Gurdurr at Lv. 40.
  The Link Cable works too.
- **Stones and items** on Celadon's 4th floor: Fire, Water, Thunder, Leaf, Sun, Moon, Ice, Dusk, Dawn and Shiny Stones, Link
  Cable, Prism Scale, King's Rock and Metal Coat.
- **TMs are never used up**, so teach them freely.
- **Building a roster team**: walk in any grass, cave or water and wait for the 10% roll. Before you throw a ball, read the
  intro. Your character's list of possible encounters is in `ENCOUNTERS.md`.

## Good to know

- 28 characters exist in the data but can't be chosen, because too few of their Pokémon evolve fully in this game.
- Some tutors still quote a price. You aren't charged.
- The Link Cable is sold in one shop only, on the 4th floor of the Celadon Department Store.
- The Floette trade is refused in Character Mode unless you play as Shauna, Lysandre, Goh or Tulip.
- In Solo Mode, HMs follow Radical Red's own rules. A few trees, rocks and boulders still need a Pokémon that knows the move.
- Trapping abilities stop you switching, but in Radical Red they never stop you running from a wild Pokémon.

## Full change lists

| What changed | Contents |
|---|---|
| [Moves](changes/MOVES.md) | 509 moves with new power, accuracy, PP, effect chance, priority or type; 33 that work differently; high-critical moves |
| [Abilities](changes/ABILITIES.md) | 16 abilities that work differently; 119 Pokémon with new abilities |
| [Pokémon](changes/POKEMON.md) | everything new per Pokémon, in one entry each (724 Pokémon) |
| [Evolutions](changes/EVOLUTIONS.md) | 28 new ways to evolve, 24 earlier evolution levels |
| [TMs, tutors and egg moves](changes/TMS_AND_EGG_MOVES.md) | 792 new TM / tutor pairings, 1881 new egg moves |

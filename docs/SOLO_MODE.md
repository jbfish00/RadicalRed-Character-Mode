# Solo Mode (2026-11-30)

A third way to play beside Character Mode and the plain game. Pick **one Pokémon by its national Pokédex
number**, get it at **Lv. 5**, and only that Pokémon's family may battle. Rulings:
`Character Hacks/game_plans/SOLO_MODE_PLAN.md` section 0. Every number and form: [`SOLO_DEX.md`](SOLO_DEX.md)
(generated at build time).

## How to play

On a new game, before you have any Pokémon, use the **game console in your bedroom**: answer Yes to "Would you like
to put in a cheat code?" and type **`Solo`** (`SOLO` and `solo` work too). The picker opens:

| key | number picker |
|---|---|
| Up / Down | next / previous number Radical Red has |
| Right / Left | +10 / -10 |
| R / L | +100 / -100 |
| A | choose (a number with several forms opens a form list: Alolan / Galarian / Hisuian forms, Rotom's appliances, Pikachu's caps and so on; B there goes back to the number) |
| B | cancel |

Numbers are the real national numbers (Pikachu is 025) and wrap at both ends. Radical Red's own species with no
national number get a letter id after 1025: X001 is Chillet. The chosen Pokémon joins your party at Lv. 5. The
starter Professor Oak gives you later goes to the PC, like every other gift.

The console refuses Solo Mode once you have a Pokémon, while Character Mode is on, or after Solo Mode is chosen.
Entering a Character Mode code later turns Character Mode on, and that ends Solo Mode (one mode per save).

## Rules in play

- **Only the family battles.** The family is every evolution and pre-evolution and every form (Eevee's family
  includes all its evolutions, and a Mega Evolution counts as its base Pokémon). Each battle is given a party of just
  the family's non-egg members, in party order. Other Pokémon you carry can't be sent out or switched in, and they
  gain no EXP. If the family is defeated, you black out. After the battle every Pokémon is back in its own slot, and a
  Pokémon that levelled up evolves in its own slot.
- **Every wild catch is guaranteed**, any species, any ball, any HP. A catch joins the party (the PC when it is full).
- **Gifts go straight to the PC** (you can withdraw them). The first Pokémon, into an empty party, still goes to
  the party.
- **Double battles:** a trainer who battles in doubles is fought as a **single battle** against the same team when
  fewer than two family members can fight (Complete FireRed Upgrade's own rule, applied to the family). A two-trainer
  battle you start by talking to them is a **1-vs-2 double** when only one family member can fight (user 2026-12-07):
  the battle's party is that one Pokémon, and the second player slot holds a fainted, hidden clone of it (so
  `HasEnoughMons` no longer refuses; a lone family member used to make the script refuse, and
  the two_alone case now becomes a single-sided double instead). The clone is never merged back and gains nothing.
  Exception: when two trainers spot you at once, the game decides on your whole party.
- The Battle Frontier facilities, link and recorded battles, the Safari Zone, the Old Man and Poké Dude tutorials,
  the Trainer Tower and mock battles keep the whole party. If no family member in the party can fight, a battle uses
  the whole party (as normal) rather than starting with nothing to send out.
- Battle-only forms (Megas, Gigantamax, Primal and the forms a battle switches) can't be picked: the game turns them
  back outside battle.
- Character Mode is off in a Solo save: no roster, roster screen, wild-intro roster line or roster encounters.
  Everything that applies to every save still does (EXP rate, Extras, free tutors). The "HMs from the bag" rule is
  for Character Mode only: Solo Mode follows Radical Red's own HM rules.

Gifts to the PC (2026-12-08, user ruling): `givemon` already went to the PC. A scripted egg (`giveegg`:
gScriptCmdTable[0x7A] -> `CM_SoloGiveEgg`, which runs ScriptGiveEgg's handler and boxes the new party slot) and a Daycare
egg (GiveEggFromDaycare's Memcpy literal 0x09088124 -> `CM_SoloEggCopy`: Solo on, a party, destination party slot 5 ->
`SendMonToPC`) are boxed too; full boxes leave them in the party. In-game trades: RR has one (the Florges for Eternal
Flower Floette console, map 2.11). It trades a Florges for a Floette of the same dex number, so in Solo it only swaps a
family member for a family member (a Solo save with no Florges cannot start it): nothing to box.

## Code

| piece | where |
|---|---|
| state | var 0x51F8 = the chosen species (0 = off); 0x51F9 / 0x51EC hold the battle copy's pointer for one battle. None of the three is a script var operand anywhere in the base ROM |
| tables | `../cfru-kit/tools/cfru_solo.py` from `tools/character_mode/rr_pokedex_donor/data.js` (national number, family base, form keys) |
| code | `src/solo_mode.c` at 0x08CA0000, tables and scripts from 0x08CA4000 (blank in the base, inside both gate BLs' reach) |
| console | the alias chain's last goto ("Invalid code.") -> the `Solo` check -> `callnative CM_SoloPickerOpen` -> `givemon VAR_SOLO, 5` |
| battle start | CB2_InitBattle's first BL (MoveSaveBlocks_ResetHeap, 0x0800FD9E) -> CheckHeap+32 trampoline -> `CM_SoloResetHeap`: the family copy BEFORE CFRU builds the battle |
| battle end | CFRU's end-of-battle pool word 0x09002748 -> `CM_SoloFinishBattle` (after CFRU's own `EndOfBattleThings`) |
| catch | `src/sure_catch.c` `CM_CatchOdds` (odds 255 in Solo); `CM_SoloCatchGate` on Cmd_givecaughtmon's BL 0x0907DD84 |
| gifts | `CM_SoloGiftGate` on ScriptGiveMon's BL 0x090777CE |
| doubles | `gSpecials[0x3D]` -> `CM_SoloHasEnoughMons` (the two FireRed double-trainer scripts: one living family member is enough; CFRU's two two-opponent scripts: one is enough, `CM_SoloBeginFirstTurn` then makes it a 1-vs-2 with a fainted clone) |

Controls: `CM_NO_SOLO=1` builds `build/radicalred_cm_nosolo.gba`, the previous release byte for byte (`c4caf120`).
Solo is the newest tier: every older control (`CM_NO_LEGACY_FORMS`, `CM_NO_COMPAT`, `CM_NO_LEGACY`, `CM_NO_BEHAVIOUR`,
...) drops it too, so each still equals its own previous release. `CM_SOLO_OLD_EVO=1` drops the level-up remap.
Behaviour cards round 3 (2026-12-11; edits tagged `"round": 3` in `tools/character_mode/behaviour_cards.json`) is
newer than Solo: `CM_NO_BEH3=1` builds `build/radicalred_cm_nobeh3.gba` (= the Solo release `2701e086`), `CM_NO_SOLO`
drops round 3 too, `check_solo.py` allows its bytes, and `check_behaviour.py` pins them as shipping vs `CM_NO_BEH3`.
Round 4 (2026-12-11, `"round": 4`: Sticky Hold, Anger Point) is newer still: `CM_NO_BEH4=1` builds
`build/radicalred_cm_nobeh4.gba` (= the round-3 release `afd7cc39`); `CM_NO_BEH3`, `CM_NO_SOLO` and the older controls drop it too.

## Verified

- Static: `tools/tests/check_solo.py`, 13 checks and 12 tampers, plus the shipping ROM differing from the
  `CM_NO_SOLO` build only in Solo's bytes. `verify_artifacts.py` (190) checks the rest through `solo_off_view`, and
  the Legacy / behaviour checkers run on the `CM_NO_SOLO` build.
- Live: `tools/tests/run_solo_e2e.sh`, 20 runs (incl. egg_on/off, eggcopy_on/off: the Daycare Memcpy literal through a test stub, a Pidgey as the egg) from the bedroom checkpoint (headless mGBA), each scene with Solo on
  and off:
  - picker: No. 026 -> form list -> Raichu-Alola given at Lv. 5; refused with a Pokémon already in the party
  - battle: party [Pidgey Lv10, Ivysaur Lv10] with Bulbasaur: the battle's party is Ivysaur alone, Pidgey gains no
    EXP, the party is [Pidgey, Ivysaur] afterwards (control: Pidgey leads and gains EXP)
  - evolution: Solo Caterpie, [Kakuna Lv10, Metapod Lv9]: Metapod reaches Lv10 and becomes Butterfree in slot 1,
    Kakuna stays (the no-remap control evolves Kakuna instead)
  - catch: wild Mewtwo Lv50 caught with the first Poké Ball (control: not caught)
  - gift: the second gift is boxed (control: party of 2)
  - doubles: party [Ivysaur] alone vs a doubles trainer: fought as a single (control: refused)

- Clone leak fix (2026-12-08): the fainted clone sits outside the party map (`b->n`), and a wild catch in the same battle is merged from `b->n + 1`, so the clone can't be copied back into your party as a stray Pokémon. `CM_SOLO_OLD_TWO=1` builds the old early-return (control).

Whiteout seen live 2026-12-20 (run_solo_e2e white_on/white_off: the family mon faints with Pidgey alive -> battle lost, whiteout heals all; off: no whiteout).
Not seen: a full-party catch going to the PC, a partner (tag) battle, a two-trainer battle
(neither the scripted refusal nor the sighting exception), a wild double battle (RR's scripted two-Pokémon wild battle
starts a single even with Solo off, so no live scene was found that produces one).

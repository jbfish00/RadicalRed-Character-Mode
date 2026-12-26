# Routine map

RE findings/anchors for this project — the project's "symbol table". Tag every entry CONFIRMED / STRING ANCHOR / LIKELY / UNKNOWN, and record ruled-out false leads explicitly so they aren't re-tried.

## CONFIRMED — text-rendering convention differs from vanilla FireRed/Unbound

Radical Red uses **mixed-case text**, not vanilla FRLG's ALL-CAPS convention:
- `"TRAINER"` (all caps): 0 hits. `"Trainer"` (mixed case, `--icase`): **360 hits**.
- `"POKEMON"` (all caps): 0 hits. `"Pokemon"` (mixed case): 5 hits. `"pokemon"` (lowercase): 1 hit.
- `"SAVE"` (all caps, exact case): 1 hit at file offset `0x0110004E`, decodes to a developer diagnostic string: *"WRONG SAVE TYPE! Please change to Flash 128k. Consult the Discord if you need help."* — confirms this is genuinely Radical Red's own custom content (not vanilla leftover text) and that it targets Flash 128k save type.

**Implication for all future `search_gametext.py` runs on this ROM: always pass `--icase`, or better, search for the expected mixed-case rendering directly** (e.g. `"Trainer"` not `"TRAINER"`) — plain vanilla-style all-caps queries will silently miss almost everything. This is a real divergence from both vanilla FRLG and Unbound's apparent text convention, worth remembering before assuming any porting the Unbound anchors 1:1.

## STRING ANCHOR — catch-message bank / battle strings table

- `"Gotcha"` (mixed-case) found at file offsets `0x3FD7A2` and `0x3FD7C0`, decoding to the expected "Gotcha!\n[name] was caught!" / nickname-prompt text.
- Both offsets are referenced exactly once each, from consecutive pointer-table slots `0x3FE338`/`0x3FE33C`.
- The surrounding region (`0x3FE200`–`0x3FE4FC` and likely beyond in both directions, not yet fully bounded) is an unbroken run of valid `0x08xxxxxx`/`0x09xxxxxx` pointers — the same `gBattleStringsTable`-shaped large contiguous pointer array Unbound found in its own ROM (there at `0x3FDF3C`–`0x3FE514`, ~374 entries).
- Per `docs/CFRU_CROSSWALK.md`, CFRU's public source (`src/catching.c`'s `atkF0_givecaughtmon`) explains exactly what consumes this table and calls `GiveMonToPlayer()` on success — strong converging evidence this is the real catch-completion path, though the exact function address in the compiled RR binary is not yet isolated (needs XREF work on the ~consecutive call sites referencing this table, same next step Unbound is on).
- Not yet bounded: full table start/end offsets (only ~190 entries dumped so far, `0x3FE200`-`0x3FE4FC`), and which of the (likely dozens of) referencing call sites is `atkF0_givecaughtmon` specifically vs. other generic battle-message users.

## CONFIRMED — CFRU's expanded ball roster is present in-ROM

`"Beast Ball"` (2 hits) and `"Dream Ball"` (2 hits) found as mixed-case text — corroborates that Radical Red carries CFRU's Gen 7+ ball additions (`catching.c`'s `GetBaseBallCatchOdds` references `BALL_TYPE_BEAST_BALL`, `BALL_TYPE_DREAM_BALL`, etc.), further supporting the CFRU-lineage hypothesis at the binary level, not just via community/web research.

## STRING ANCHOR — catch/PC message bank further confirmed

Additional hits within the same `0x3FD7xx`–`0x3FD9xx` region already identified above (see the Gotcha table entry):
- `"Box is full"` at `0x3FD87A`, decodes to `"The Box is full!\nYou can't catch any more!"` — the PC-full block ROWE/Unbound's `SendMonToPC`-fallback messaging maps to.
- `"sent to"` at `0x3FD80B`, decodes to `"[mon] was sent to\n[box] PC."` — the standard "party full, mon auto-boxed" message.
Both reinforce that this whole file region is the shared catch/PC battle-string bank (same conclusion as Unbound's, same relative ROM neighborhood — strong signal the underlying vanilla/CFRU battle-message table hasn't moved much across these two FireRed-based hacks).

## STRING ANCHOR — Mystery Gift

`"Mystery Gift"` (mixed-case): 10 hits; first at `0x1A6317` decodes to Mystery-Gift tutorial/explainer dialogue (*"...must know about the Mystery Gift. From now on, you should be receiving Mystery Gifts!"*) — this is NPC/tutorial dialogue, not necessarily the gift-delivery routine itself, but a solid anchor for locating the surrounding script (likely Professor Oak or an equivalent tutorial NPC). `"Wonder Card"` also found, 17 hits, first at `0x41E648` — not yet decoded/investigated further. Per `docs/CFRU_CROSSWALK.md`, the actual Mystery Gift delivery internals (`mevent.h`'s two opaque `sub_XXXXXXX` stubs) have no CFRU source — expect this to require the same blind XREF/pointer work as Unbound's approach once a delivery-relevant (not just tutorial) anchor is found.

## RULED OUT — false leads (don't re-try)

- `"Would you like to trade more Berry Powder for something else?"` (`0x1933BD`) — this is a **Berry Powder shop/exchange NPC**, not a Pokemon trade. Don't treat `"trade"` substring hits as Pokemon-trade-specific without decoding context first.
- `"Take good care of"` (`0x193CAE`) — decoded context mixes with Day Care ("That is merely an Egg!") dialogue; inconclusive whether this is genuine in-game Pokemon trade text or Day Care text reusing similar phrasing. Needs re-verification before treating as a trade anchor.
- `"your trade"` (`0x1BC8FA`) — decodes to Union Room/wireless-adapter trade UI text ("...start your trade... Trainer Card data will be overwritten"), not a standard in-game NPC trade script.
- No definitive in-game NPC-trade dialogue anchor found yet this session (tried "Would you like to trade", "I'll trade you" [apostrophe unsupported by charmap search], "Excellent! Take good care", "linked to trade", "wants to trade" — all misses or false positives above). Needs another pass, possibly searching for specific vanilla FRLG trade NPC names/species pairs once candidate trainers are identified another way (e.g. via `dump_all_strings.py` open-ended scan of a likely map/script region).

## STRING ANCHOR (promising but UNCONFIRMED positional mapping) — species name table / Pokedex flavor-text region

Found a species-name-containing region starting around file offset `0x014042D7` ("Bulbasaur"), immediately preceded by ~19 KB of Pokédex flavor-text entries (`0x01403B01`–`0x014042CA`, all decode cleanly as genuine dex flavor text, including entries mentioning Paldean lore — e.g. "ancient Paldea", "Pecharunt's control" — confirming Gen 9 Pokédex content really exists in this ROM). Sequential names decode correctly for a short stretch (`Bulbasaur`, `Ivysaur`, `Venusaur`, `Charmander`, `Charmeleon`, `Charizard`, `Squirtle`...), **and Gen 9 species names were independently confirmed present elsewhere in the ROM** (`Sprigatito`/`Floragato`/`Meowscrada`[10-char-truncated]/`Fuecoco`/`Crocalor`/`Skeledirge`/`Quaxly`/`Quaquaval`/`Gholdengo`/`Tinkaton`/`Armarouge`/`Koraidon`/`Miraidon` all found via direct text search, `0x01406xxx`–`0x01407xxx` region) — **this is solid confirmation Radical Red genuinely has the full Gen 1-9 species roster as real content**, not just Gen-9-flavored moves/abilities as the phrasing in earlier web research ambiguously suggested. This validates the user's full-Gen-1-9 roster scope choice.

**However: the simple "table index = species ID" hypothesis that worked for Unbound does NOT hold here on first attempt.** Walking forward from the confirmed `Bulbasaur` entry with naive 0xFF-delimited sequential indexing produces a mismatch almost immediately — variable numbers of blank (empty-string) entries are interspersed between real names in a pattern that doesn't obviously correspond to Dex order gaps (e.g. `Bulbasaur, "", Ivysaur, "", "", "", Venusaur, "", "", Charmander, Charmeleon, Charizard, "", Squirtle, "", "", Wartortle...` — inconsistent blank counts, not a fixed stride). Spot-checking known CFRU-donor indices (25=Pikachu, 150=Mewtwo, 906=Sprigatito, etc.) against this naive walk all mismatched. Possible explanations, not yet investigated: (a) this may not be the actual runtime species-name-by-ID table at all, but some other list (a UI list, a "recently seen" cache, a Pokédex-order-not-ID-order table) that merely happens to contain real species names; (b) the real table interleaves alternate-form name slots per base species inconsistently with what CFRU's own `species.h` ID scheme would predict; (c) the decode script's entry-boundary logic (splitting purely on `0xFF`) may be misinterpreting some other control byte as a boundary. **Do not trust this table for positional species-ID resolution without further work** — needs a next session's focused attention (walk more of the table by hand/script, compare directly against `tools/cfru_donor/include/constants/species.h`'s full ordered list rather than a handful of spot checks, and/or find corroborating evidence like a separate species-ID-indexed base-stats table with a more rigid fixed-size record format that's easier to walk reliably). Raw dump of the first 1400 naive-walk entries saved to scratchpad for reference in a future session (not committed to the repo — regenerate via the same technique if needed, or redo more carefully).

## CONFIRMED — the real base-stats table, found via CFRU's fixed pointer-redirect mechanism, solves species-ID resolution for the ENTIRE roster (Gen 1-9)

**Superseding the two entries below this one (kept for the record, but their table-location conclusions were wrong — see correction).**

CFRU doesn't just leave `gBaseStats`/`gEvolutionTable` as raw symbols — `include/new/rom_locs.h` reveals it accesses them through a **fixed pointer-redirect slot**: `#define gBaseStats ((struct BaseStats*) *((u32*) 0x80001BC))` — i.e. a 4-byte pointer *value* stored at a fixed vanilla ROM address (file offset `0x1BC`), which the compiled game code dereferences to find wherever the real table actually lives (CFRU repoints vanilla tables elsewhere in ROM and just overwrites this one fixed slot to point at the new location). **This is directly readable in the compiled Radical Red binary without any disassembly** — just read 4 bytes at file offset `0x1BC` and subtract `0x08000000`.

Doing exactly that: the pointer at file offset `0x1BC` resolves to file offset `0x17B98EC`. Verified this as the true, code-referenced base-stats table (28-byte stride, same `struct BaseStats` layout as before) exhaustively:

| Index | Species | Result |
|---|---|---|
| 0 | SPECIES_NONE | all-zero record, as expected |
| 1 | Bulbasaur | exact match |
| 2 | Ivysaur | exact match |
| 3 | Venusaur | exact match |
| 4 | Charmander | exact match |
| 7 | Squirtle | exact match |
| 25 | Pikachu | **exact vanilla match** (35,55,40,90,50,50,13,13,190) — this CORRECTS the earlier claim below that RR rebalances Pikachu; that conclusion was drawn from the wrong (decoy/leftover) table. |
| 150 | Mewtwo | exact match |
| 151 | Mew | exact match |
| 1259 | SPECIES_ENAMORUS_THERIAN (stock CFRU's last Gen 8 species) | plausible real stats, table is coherent through the whole stock CFRU range |
| 1293 | SPECIES_URSHIFU_RAPID_GIGA (stock CFRU's `NUM_SPECIES - 1`) | plausible real stats |
| 1294–1375 | **82 additional species beyond stock CFRU's own range** | all plausible, coherent Pokémon-stat-shaped records (real types ≤ ~18-23, sane HP/stat distributions, sane catch rates) — **this is Radical Red's own Gen 9 extension**, appended contiguously right after stock CFRU's species range |
| 1376 | — | all-zero (terminator/reserved slot) |
| 1377+ | — | clearly different, non-stat-shaped data (repeating pointer-like byte patterns) — table has ended |

**Conclusion: `table_base = 0x17B98EC`, `stride = 28` bytes, and Radical Red's `NUM_SPECIES = 1376`** (indices `0`–`1375`), with indices `1294`–`1375` being Radical Red's own 82-entry Gen 9 addition beyond stock CFRU's `NUM_SPECIES` of 1294. This is now a **fully reliable, byte-exact species-ID authority for the entire roster**, Gen 1 through Gen 9 — no need to depend on the ambiguous variable-length name table at all for *existence/index* purposes. `map_species.py` can use `SPECIES_*` constants directly from `tools/cfru_donor/include/constants/species.h` for Gen 1-8 (cross-validated against this table), and can enumerate/validate the 82 Gen-9-range indices (1294-1375) directly via this table once each index is matched to a real species name (still needed — see below).

**Transferable technique, worth reusing on Unbound too**: chasing CFRU's `rom_locs.h` fixed pointer-redirect slots (there are others besides `gBaseStats`) is a much higher-confidence, lower-effort technique than blind byte-pattern search or exhaustive text search — it works because the *slot address* is a CFRU-engine-level constant, not something Radical Red's own content could have moved, whereas the *target* it points to is naturally hack-specific and gets read out directly.

**Still needed**: matching each of the 82 Gen-9-range indices (1294-1375) to a real species name (see OPEN entry below).

## CONFIRMED — evolution table found the same way, EVOS_PER_MON=16 not stock CFRU's 5

The first attempt at `gEvolutionTable`'s fixed-pointer slot (`0x42F6C` per `rom_locs.h`) read all-zero data because it assumed stock CFRU's `EVOS_PER_MON=5` (40-byte block size) — **wrong assumption, not a wrong address**. Radical Red expanded this to **`EVOS_PER_MON=16`** (128-byte blocks, `16 * sizeof(struct Evolution)` where `struct Evolution` is 8 bytes: `u16 method, param, targetSpecies, unknown`) — the same expansion CFRU's own source comment flags DPE as using ("DPE has 16!!!"), so Radical Red apparently adopted the larger table too, likely to support more complex/precise evolution methods added in later generations.

With `table_base = 0x17CD9B0` (same target the pointer slot resolves to) and `stride = 128`, verified against known evolutions:

| Species | Found | Vanilla | Note |
|---|---|---|---|
| Bulbasaur (1) | EVO_LEVEL @ 16 → Ivysaur (2) | EVO_LEVEL @ 16 → Ivysaur | exact match |
| Ivysaur (2) | EVO_LEVEL @ **36** → Venusaur (3) | EVO_LEVEL @ 32 → Venusaur | **RR rebalance** — evolution level bumped from 32 to 36, target species correct. Plausible for a difficulty-focused hack (delayed evolutions are a common kaizo-hack pattern). |
| Charmander (4) | EVO_LEVEL @ 16 → Charmeleon (5) | same | exact match |
| Charmeleon (5) | EVO_LEVEL @ 36 → Charizard (6) | same | exact match |
| Squirtle (7) | EVO_LEVEL @ 16 → Wartortle (8) | same | exact match |
| Pikachu (25) | EVO_ITEM(7) param=96 → Raichu (26); **also** EVO_ITEM(7) param=99 → species **1022** | EVO_ITEM (Thunder Stone) → Raichu | Two evolution paths found — the second (different item param, target species 1022, a high/alt-form-range ID) is plausibly an Alolan Raichu / regional-form evolution path, consistent with Radical Red's confirmed regional-forms content. Not yet confirmed what species 1022 actually is (would need the same "match index to name" work as the Gen-9 range below). |

**This solves evolution-family-root reduction for the whole roster** (the mechanism `IsSpeciesAllowedForCharacter` needs to expand a roster entry to its full evolution family) — walk `gEvolutionTable[species]` (16 entries, 8 bytes each) at `table_base + species*128`, same as ROWE/Unbound's own evolution-walk logic, just with RR's own table location/stride.

## OLD FINDING (SUPERSEDED — kept for the record, do not reuse these conclusions)

<details>
<summary>Original (incorrect) base-stats table finding, based on a decoy/leftover table copy — click to expand</summary>

Following CFRU's `include/pokemon.h:510` `struct BaseStats` definition, searched the RR ROM for the raw byte sequences of several well-known vanilla base-stat records via plain substring search (not the pointer-redirect technique above) and found hits at file offset `0x2547A0` (computed `table_base=0x254784`). This looked plausible for indices 0-4, 7, 150, 151 but showed an apparent "Pikachu rebalance" (Def 30 vs vanilla 40, SpDef 40 vs vanilla 50) and implausible/garbage data starting around index 1290. **Both of those anomalies were artifacts of reading the wrong table** — `0x254784` is some other/leftover data in the ROM that happens to coincidentally match many vanilla base stats, not the table the compiled game code actually reads (confirmed by finding the REAL table via the pointer-redirect slot above, which shows unmodified vanilla Pikachu stats and coherent data all the way to index 1375). Lesson: prefer the fixed-pointer-redirect technique over raw byte-pattern search when both are available — pattern search can find decoy/dead data that happens to match.

</details>

## RESOLVED — all species names solved via an authoritative external donor, "1294-1375 = Gen 9" was WRONG

Species index **1022 confirmed as SPECIES_RAICHU_A (Alolan Raichu)** — cross-checked three ways: its base-stats record exactly matches real Alolan Raichu stats (HP60/Atk85/Def50/Spd110/SpAtk95/SpDef85, Electric/Psychic), CFRU's own `species.h` gives `SPECIES_RAICHU_A = 0x3FE` = 1022 exactly, and it showed up as Pikachu's second evolution target in the evolution-table finding below. This confirms the whole Gen 1-8 + alt-form index range (1-1293) matches CFRU's `species.h` numbering exactly, with no further per-species verification needed.

For the 82-entry "1294-1375" block and the rest of the roster, a background research agent found the authoritative source: **the community Radical Red Pokedex** (`dex.radicalred.net`, backed by `github.com/JwowSquared/Radical-Red-Pokedex`), which ships a full species database (`data.js`) with id, name, stats, type, evolutions, and a precomputed evolution-family-base (`ancestor`) field for every species in the ROM. Its stat/type tuples were cross-checked against all 82 of our independently-extracted 1294-1375 records — **all 82 matched exactly, byte-for-byte** — establishing it as authoritative rather than a guess.

**Important correction: indices 1294-1375 are NOT Radical Red's Gen 9 addition as originally assumed.** They're actually:
- **1294-1313 (20 entries)**: Hisuian forms, Origin formes, and other older-gen alternate forms (Voltorb/Electrode-Hisui, Typhlosion/Samurott/Decidueye-Hisui, Sneasler, Basculegion, Dialga/Palkia-Origin, Enamorus-Therian, Ursaluna, etc.) plus one Radical-Red-original custom form (Dhelmise-Sevii, part of RR's own "Sevii Forms" feature).
- **1314-1374 (60 entries)**: genuine Gen 9 Paldea additions, but only the *later* part of the Paldea dex (early/mid Paldea species like Nymble, Smoliv, Tandemaus, plus the Treasures of Ruin, Loyal Three-era Paradoxes, all four Ogerpon masks, and the Indigo Disk DLC wave).
- **Index 1375**: **"Chillet"** — not a real Pokemon at all, a joke/novelty **Palworld crossover** species Radical Red added (Ice/Dragon type, matching the extracted type bytes 15,16), confirmed via a third-party RR Pokedex mirror's own Chillet page.

**The actual Gen 9 starters and other early/mid-dex Paldea species are interspersed in the "normal" 1-1293 range**, much closer to National-Dex-adjacent order — e.g. **Sprigatito = species 921**, **Fuecoco = 924**, **Quaxly = 927**, **Koraidon = 1193**, **Miraidon = 1194**, **Gholdengo = 852**, **Tinkaton = 842**. This fully explains why the original vanilla-stat-pattern search for these species around index 1294+ found nothing — they were never there.

The full `data.js` donor is now checked into this project (`tools/character_mode/rr_pokedex_donor/data.js`, ~4.4 MB, provenance noted in `PROVENANCE.md` in that directory) and used directly by `map_species.py` as the primary species-ID/name source, superseding the `species.h`-derived-name-matching approach. **Result: 100% of the roster now resolves** (184 characters, 4652 species references, 0 unmatched, 0 empty rosters) — see the map_species.py section of `CLAUDE.md` for the full run summary.

## RULED OUT — sprite/trainer-pic tables are NOT reachable via CFRU's fixed-pointer-redirect trick

Checked whether the pointer-redirect technique that solved `gBaseStats`/`gEvolutionTable` (see the CONFIRMED entries above) also applies to sprite tables, since it would be far cheaper than Ghidra. Result: it doesn't, for two different reasons —

- `tools/cfru_donor/include/new/rom_locs.h` only exposes a **small, specific set** of tables as dynamic pointer-redirect slots: `gBaseStats`, `gEvolutionTable`, `gSpeciesNames`, `gItems`, `gMonIconPaletteIndices`, plus a few battle/script one-offs (`gBitTable`, `gGameVersion`/`gGameLanguage`, `SafariZoneEndScript`, `sBasePaletteGammaTypes`, `sTutorLearnsets` (commented out)). No sprite-related table is in this list at all.
- `gTrainerFrontPicTable`/`gTrainerFrontPicPaletteTable`/`gTrainerFrontPicCoords` (`src/defines_battle.h`) exist in CFRU's source, but as **hardcoded compile-time addresses** (e.g. `0x823957C`), not pointer-redirect slots — meaning even stock CFRU doesn't relocate this table dynamically; it's just linked at a fixed spot in CFRU's own build. Radical Red's actual compiled binary has no obligation to have this table at the same address, since (unlike the redirect-slot tables, whose *slot* address is an engine-level constant regardless of where the hack's own build relocated the *target*) this address is purely an artifact of CFRU's own linker layout, which Radical Red's developers may have changed simply by adding enough new content before or after it in the link order.
- No public CFRU source at all references `gObjectEventGraphicsInfoPointers` (the vanilla FireRed overworld-sprite table) — same blind-RE position as Mystery Gift/trade internals.

**Conclusion**: sprite/trainer-pic/OW-graphics table addresses need Ghidra's data-type analysis or manual structure hunting to confirm for real, same conclusion Unbound already reached for its own sprite tables (see `../Unbound-Character-Mode/docs/ROUTINE_MAP.md`). Not worth another blind-pattern-search attempt given the CFRU-crosswalk bet already came up empty for this specific table class. Full asset-coverage planning (which characters have candidate donor art at all, independent of ROM addresses) is done instead — see `docs/SPRITE_COVERAGE.md`.

## CONFIRMED — gBattleStringsTable's real base, via CFRU's own hardcoded compile-time constant (not a redirect slot, but correct anyway)

`src/defines_battle.h` gives `#define gBattleStringsTable ((u8**) 0x83FDF3C)` — a **hardcoded compile-time address**, the same class of constant that turned out NOT to be trustworthy for the sprite tables (see the RULED OUT entry above). Tested it directly anyway, since it costs nothing: `include/battle_string_ids.h` gives `STRINGID_GOTCHAPKMNCAUGHT = 267` and `BATTLESTRINGS_ID_ADDER = 12` (`src/battle_strings.c`: `gBattleStringsTable[stringID - BATTLESTRINGS_ID_ADDER]`), so table index `267 - 12 = 255`, and `table_base(0x3FDF3C) + 255*4 = 0x3FE338` — **exactly** the already-found "Gotcha" table slot. Cross-checked the adjacent slot too: `STRINGID_GOTCHAPKMNCAUGHT2 = 268` → index 256 → `0x3FE33C`, which also holds the exact expected pointer (`0x083FD7C0`, the second Gotcha string). **`table_base = 0x3FDF3C` is now CONFIRMED byte-exact**, not just a plausible string-anchor neighborhood.

**Methodological correction to the sprite-table RULED OUT entry above**: hardcoded CFRU compile-time addresses are NOT uniformly untrustworthy — this one held exactly, while the sprite ones (untested directly, only reasoned about) might too. Worth empirically testing `gTrainerFrontPicTable` (`0x823957C`) and friends the same cheap way (read the bytes, check for a plausible `struct CompressedSpriteSheet`/coords shape) before assuming Ghidra is required — the "compile-time address, not a redirect slot" property alone doesn't predict whether a given hack's build moved it; only checking does.

## CONFIRMED — BattleScript_SuccessBallThrow's real address, and the `catchpoke`/`trysetcaughtmondexflags` opcode-to-mnemonic mapping

`src/catching.c` gives another hardcoded fallback: `#define BattleScript_SuccessBallThrow ((u8*) 0x81D9A42)` (used when `CAPTURE_EXPERIENCE` is *not* defined — stock CFRU's own `src/config.h` *does* define it, which would normally mean stock CFRU itself doesn't use this address, so this could easily have been link-order noise for Radical Red's own build). Tested anyway: read 80 raw bytes at file offset `0x1D9A42` and cross-checked against the annotated stock assembly source (`assembly/battle_scripts/fainting_battle_scripts.s:79`, `BattleScript_SuccessBallThrow`/`BattleScript_PrintCaughtMonInfo`/`BattleScript_CaughtPokemonSkipNewDex` labels). **Two independent byte-exact matches**, at different offsets within the same 80-byte window:
- `printstring 0x10B` (`STRINGID_GOTCHAPKMNCAUGHT`) — raw bytes `10 0B 01` found at script offset `+0xF` (file offset `0x1D9A51`), exactly where the source predicts (right after a `jumpifhalfword`+`incrementgamestat` pair whose own encoded jump target, `50 9A 1D 08` = `0x081D9A50`, correctly points at the very next instruction — the `BattleScript_PrintCaughtMonInfo` label position).
- `printstring 0x10F` (`STRINGID_PKMNDATAADDEDTODEX`) — raw bytes `10 0F 01` found at script offset `+0x16` (file offset `0x1D9A58`), also matching the source's second `printstring` a few instructions later.
- A `trysetcaughtmondexflags` call (opcode `0xF1` + 4-byte target, found via `battle_script_macros.s:1375`: `.macro trysetcaughtmondexflags rom_address` / `.byte 0xf1`) targets `0x081D9A63` — which matches the source's own `goto 0x81D9A63` from the `BattleScript_CaughtPokemonSkipNewDex` label seen a few lines later in the same source file. Third independent confirmation.

**`BattleScript_SuccessBallThrow = file offset 0x1D9A42` is CONFIRMED for this ROM**, three independent ways, despite the `CAPTURE_EXPERIENCE` caveat that should have made this untrustworthy in theory — empirical testing beat reasoning about it in advance, same lesson as the entry above.

**Also confirmed via `battle_script_macros.s`**: the assembly mnemonic that calls `atkF0_givecaughtmon` is `catchpoke` (`.macro catchpoke` / `.byte 0xf0` — single byte, no operand, dispatched through `gBattleScriptingCommandsTable[0xF0]`, matching the `atkF0_` function-naming convention exactly). `assembly/data/battle_script_commands_table.s:257`: `.word atkF0_givecaughtmon @catchpoke` confirms the same mapping from the table-definition side.

**NOT yet confirmed**: exactly where within (or near) `BattleScript_SuccessBallThrow`/`BattleScript_BallThrow` the `catchpoke` (`0xF0`) byte actually sits, or `atkF0_givecaughtmon`'s real compiled ARM/Thumb function address. Two raw `0xF0` bytes were spotted further into the 80-byte dump (script offsets `+0x30`/`+0x3E`), but **do not trust these** — without decoding every preceding instruction's exact operand width, a stray `0xF0` byte is just as likely to be the low byte of some other instruction's 4-byte address operand (very plausible on a GBA ROM, where 4-byte literals are common) as a real standalone opcode. Manually eyeballing bytes without the full opcode table risks exactly this kind of false-positive resync error — didn't chase it further this session. `BattleScript_BallThrow` (`0x81D9A14`, another hardcoded constant, 46 bytes before `SuccessBallThrow`) was also dumped and contains a repeating `printstring`+`0xEF`(single-byte, unknown mnemonic) pattern across 4 messages (`0x0101`, `0x0102`, `0x0173`, `0x0101` again) — very plausibly the classic "Ball shook once/twice/three times..." animation+message loop, but not decoded further.

**Real next step to finish this**: `battle_script_macros.s` (1810 lines) and `assembly/data/battle_script_commands_table.s` (329 lines, ~256-entry `.word` list) together are a *complete* mnemonic-to-opcode-and-operand-width table for this whole scripting ISA — write a small Python decoder from these two files (same spirit as `map_species.py` parsing `species.h`) instead of hand-decoding hex dumps, then walk `BattleScript_BallThrow`→`BattleScript_SuccessBallThrow` properly. That decoder would also directly answer where `gBattleScriptingCommandsTable`'s real address is *if* the script interpreter's dispatch code can be found (still needs Ghidra/XREF for that specific piece — the mnemonic table alone doesn't give the table's ROM address, only the opcode-to-name mapping for reading script bytes once found).

## Ghidra project set up (infrastructure, no analysis run yet)

Copied Unbound's already-built Ghidra 12.0.2 + `pudii/gba-ghidra-loader` install (`tools/ghidra/`, 847 MB, gitignored) rather than reinstalling — same reuse pattern as the `armips`/`flips` binary copies. Imported the ROM headless (`analyzeHeadless ghidra_project RadicalRedCM -import "rom/radicalred 4.1.gba" -noanalysis`): loader correctly auto-detected `GBA Loader` / `ARM:LE:32:v4t:default`, matching Unbound's own result. **Deliberately did not run full-ROM auto-analysis** — Unbound's own experience (see `../Unbound-Character-Mode/docs/ROUTINE_MAP.md`) is that it times out on a 32MB ROM without completing and its `getReferencesTo()` then returns empty for regions it never reached. Copied Unbound's three proven Java scripts instead (`tools/ghidra_scripts/{FindXrefs,InspectRegions,DecompileFunc}.java`, already fixed there for an address-format bug — addresses need the `0x08` ROM-base prefix, e.g. `080CF068` not `000CF068`, or `toAddr()` silently resolves to an unmapped address) — these do targeted, fast, small-window disassembly/decompilation around specific known addresses instead. Not yet run against RadicalRed's own addresses this session (the raw-byte technique above got far enough without needing them yet); ready for a future session to point at `atkF0_givecaughtmon`'s dispatch table once that address is known some other way, or at the script-decoder's findings once written.

## CONFIRMED — gBattleScriptingCommandsTable, atkF0_givecaughtmon, and GiveMonToPlayer all located and verified. THE CATCH-HOOK SEARCH IS CLOSED.

**Technique**: `assembly/data/battle_script_commands_table.s` mixes CFRU-compiled symbols (`.word atkF0_givecaughtmon`) with **hardcoded vanilla handler addresses** (`.word 0x801fd51 @printstring`) for the 108 opcodes CFRU didn't replace. Searched the ROM for a 256-entry pointer table matching all 108 known vanilla values at their exact slot indices. Two candidates found — and the decoy-table lesson from the base-stats work repeated itself exactly:

| candidate | file offset | vanilla slots match | CFRU slots point into | code refs |
|---|---|---|---|---|
| A (decoy) | `0x25011C` | 108/108 | `0x0801-0x0802xxxx` (vanilla region — it's the ORIGINAL vanilla table, left in place, dead) | **0** |
| B (real) | `0x103EF20` | 107/108 | `0x09xxxxxx` (RR's injected-code half of the expanded 32MB ROM) | **5** (literal pools at `0x14C1C`, `0x15A28`, `0x15C6C`, `0x15C98`, `0x1D054` — the vanilla battle-interpreter code region) |

**`gBattleScriptingCommandsTable` (real) = file offset `0x103EF20` (ROM `0x0903EF20`).** Read out the catch-path slots:
- **`atkEF_handleballthrow` = `0x0907CFF1`** (Thumb; function entry file offset `0x107CFF0`)
- **`atkF0_givecaughtmon` = `0x0907DD45`** (file offset `0x107DD44`)
- **`atkF1_trysetcaughtmondexflags` = `0x0907DBD9`** (file offset `0x107DBD8`)

All three start with valid Thumb `push` prologues. **`atkF0_givecaughtmon` decompiled in Ghidra (new script `tools/ghidra_scripts/CreateAndDecompile.java`) and verified structurally against CFRU's `src/catching.c` source — every landmark matches**: the `IsRaidBattle() && FlagGet(0x930) && backupRaidMonItem` intro (so **`FLAG_BATTLE_FACILITY` = `0x930` in this ROM** — add to Phase 4's flag-exclusion list), the `GiveMonToPlayer(mon) != MON_GIVEN_TO_PARTY` gate into the box-full `MULTISTRING_CHOOSER` 0/2/+1 messaging, the `GAME_STAT_CAUGHT_TODAY` (`0x21`) increment-vs-reset branch pair, the `gBattleMons[bank] * 0x58` caught-species read, and the final `++gBattlescriptCurrInstr`.

**`GiveMonToPlayer` = `0x0907D791`** (file offset `0x107D790`) — the call `atkF0` gates on. Decompiled and verified **line-for-line** against CFRU's `src/catching.c:600`: three form-revert calls, `SetMonData` with `MON_DATA_OT_NAME=7`/`MON_DATA_OT_GENDER=0x31`/`MON_DATA_OT_ID=1` (gender/id at `gSaveBlock2+8`/`+10`, matching vanilla layout), the inlined `GetFreeSlotInPartyForMon` 6-slot × 100-byte party loop with `species==0` test at struct offset `0x20`, the `gMain.inBattle` (bit test via `<<0x1E`) `|| gBattleTypeFlags & BATTLE_TYPE_INGAME_PARTNER` (bit 22 via `<<9`) multi-battle PC-redirect, `CopyMon(dest, mon, 100)`, `gPlayerPartyCount = slot+1`, and the party-full fallback `TryRevertOriginFormes(mon, TRUE)` → `return SendMonToPC(mon)`. **This is THE Phase 4 enforcement choke point** (per `docs/CFRU_CROSSWALK.md`, both wild-catch and `ScriptGiveMon` flow through it — remember the Battle-Tower-rental caveat there before hooking naively).

**Byproduct addresses harvested** (from the confirmed decompilations' call sites and literal pools):
- `SendMonToPC` = `0x090B6E39` (tail call from GiveMonToPlayer)
- `LoadTargetPartyData` = `0x0907DBC9` (first call in atkF0)
- `IsRaidBattle` = `0x0908E0A9`
- `TryFormRevert` = `0x09099D8D`, `TryRevertMega` = `0x090A94E1`, `TryRevertGigantamax` = `0x0908D63D`, `TryRevertOriginFormes` = `0x0909A199`
- `CopyMon` = `0x08040B09` (vanilla FRLG address, unchanged)
- **RAM (all exact vanilla FireRed values — RR did NOT relocate the core RAM layout)**: `gPlayerParty` = `0x02024284`, `gPlayerPartyCount` = `0x02024029`, `gSaveBlock2Ptr` = `0x0300500C`, `gMain` = `0x030030F0` (`.inBattle` at `+0x439`), `gBattleTypeFlags` = `0x02022B4C`. **Phase 4's injected C can use pret/pokefirered's documented symbol addresses for these directly.**
- A cluster of what look like long-call trampolines/veneers around `0x0907E498`–`0x0907E4A0` (the decompiler shows `SetMonData`/`FlagGet`/`GetMonData`/`StringCopy`-shaped calls all routing through addresses 2-4 bytes apart there) — NOT yet individually mapped; don't cite specific addresses from this cluster without disassembling it properly first.

The originally-planned "walk the script bytes with a full opcode-width decoder" approach was **not needed** — matching the dispatch table's vanilla-pointer fingerprint was cheaper and gave the compiled function addresses directly (the script-side `catchpoke` position stopped mattering once `atkF0`'s function address was in hand).

## CONFIRMED — ScriptGiveMon located; and the technique that found it generalizes into a 539-entry symbol table

**`ScriptGiveMon` = `0x0907767D`** (Thumb; function entry file offset `0x107767C`). Found via CFRU's own hook-installation record: the `hooks` file in the CFRU source tree lists `ScriptGiveMon 80A011C 3` — CFRU (and RR, which kept the mechanism) installs each of its C functions by overwriting that vanilla address with a Thumb trampoline (`ldr rX,[pc,#0]; bx rX` + literal). Reading the ROM at `0xA011C` shows exactly that shape (`00 4B 18 47` + literal `0x0907767D`). Verified by decompiling the target: matches CFRU's `build_pokemon.c:4007` source structurally — `CreateMon(&mon, species, level, 32, ...)` (the fixed IV `0x20` literal is visible), `SetMonData(..., MON_DATA_HELD_ITEM=0xC, ...)`, the `customGivePokemon` param-gated block, ball-type set, and the tail `GiveMonToPlayer(&mon)` → `if (result < 2) SetMonPokedexFlags` → return. Additionally, one of `GiveMonToPlayer`'s six BL callers (below) sits at `0x090777CE`, *inside* this function — three independent confirmations total.

**`GiveMonToPlayer`'s complete caller inventory** (all six BL sites in the whole ROM, from a full-ROM Thumb-BL-target scan; plus one literal-pool trampoline):
- `0x0907DD84` — inside `atkF0_givecaughtmon` (wild catch — WILL be enforcement-gated)
- `0x090777CE` — inside `ScriptGiveMon` (scripted gifts/static encounters — WILL be gated)
- `0x090791E6`, `0x09079570`, `0x0907A040` — per CFRU `build_pokemon.c` source order, the Battle-Frontier rental-mon givers (`GiveRandomFrontierMonByTier`, `sp06A_GivePlayerFrontierMonByLoadedSpread`, `GivePlayerFrontierMonGivenSpecies`) — **must NOT be gated** (the Phase 4 rental caveat from `docs/CFRU_CROSSWALK.md`, now with concrete addresses). Not individually decompile-verified (identification is by source order within the confirmed build_pokemon.c compile unit — good enough for "don't touch these").
- `0x090BC1BE` — **RESOLVED (testing session): RR's own party-restore-from-save routine — must NOT be gated, and isn't.** The containing function (`0x090BC194`, disassembled via objdump; no CFRU source equivalent — this is RR-specific code) reads `gSaveBlock1Ptr` (`0x03005008`), copies the saved `playerPartyCount` (saveblock `+0x34`) into `gPlayerPartyCount`, then loops all 6 saved party slots (saveblock `+0x38 + 100*i`), memcpy'ing each 100-byte mon to a stack buffer and calling `GiveMonToPlayer` on it — i.e., vanilla `LoadPlayerParty` semantics reimplemented through `GiveMonToPlayer`. Gating it would strip the player's own already-owned party on save load. It also can't bypass enforcement: everything it re-gives was gated when originally acquired. Leaving this BL unpatched is definitively correct.
- Vanilla `GiveMonToPlayer` (`0x08040B15`) is itself a trampoline to the CFRU version (literal at `0x40B18`), so any vanilla-code caller still routes through the same choke point.

**Phase 4 hook design implication**: patch the two BL instructions at `0x0907DD84` and `0x090777CE` to call the injected roster-check shim (which tail-calls the real `GiveMonToPlayer` or reroutes) rather than hooking `GiveMonToPlayer` itself — the rental-mon callers then stay untouched by construction.

**The generalized win — `tools/resolve_cfru_hooks.py` + `docs/CFRU_HOOK_SYMBOLS.txt`**: parsing all 623 entries of CFRU's `hooks` file and reading each recorded vanilla address's trampoline literal resolved **539 CFRU functions to their real RR compiled addresses in one pass** — effectively a symbol table for the whole CFRU layer of this ROM, no disassembly needed. Sanity-checked two ways: `ScriptGiveMon` → `0x0907767D` (matches the decompile-verified address above) and `SendMonToPC` → `0x090B6E39` (independently matches the tail-call address extracted from `GiveMonToPlayer`'s decompilation). The 84 unresolved entries are non-trampoline hook types (mid-function byte patches), listed in the output file for the record. **Check this file FIRST before doing any future function-address RE** — most CFRU-layer functions are already in it.

## CONFIRMED — Radical Red's cheat-code entry system, fully decoded: the Character Mode selection vector

RR's new-game flow includes a **cheat-code NPC**: "Would you like to put in a cheat code?" → yes/no → `special 0x12C` opens a text-entry (naming) screen → an event-script chain compares the entered text against each known code → per-code handler sets a flag. The entire mechanism is plain Gen-3 event-script bytecode, decoded end-to-end:

- **Prompt script** at file `0x1050071`: `loadword 0, "Would you like to put in a cheat code?"; callstd 5` (yes/no); `compare 0x800D, 1; goto_if eq → 0x09050086; release; end`.
- **Entry + check chain** at `0x1050086`: `special 0x12C` (open code-entry screen); `waitstate`; then per code: `loadword 0, <codeString>; special 0x12D` (compare entered text vs loaded string, result → var `0x800D`, 0 = match); `compare 0x800D, 0; goto_if eq → <handler>`. Five codes registered: `Woyaopp` (handler `0x090500F3`, sets flag `0x1040`), `DexAll`, `SO2Toxic`, `TeamPreview`, `EZCatch` (handler `0x09050109`, sets flag `0x109D`).
- **No-match fallthrough**: `goto 0x09050811` at file offset **`0x10500EE`** → "Invalid code." message; release; end. **This 5-byte goto is the Character Mode insertion point**: repoint it into a free-space extension chain that checks 184 character names the exact same way (`loadword`/`special 0x12D`/`compare`/`goto_if` per name), with per-character handlers doing `setvar VAR_CHARACTER_ID, <index>; setflag FLAG_CHARACTER_MODE; <confirm msgbox>; release; end`, and the extension's own fallthrough continuing to the original `0x09050811`. Zero new UI code — the naming screen, comparator special, and message plumbing are all RR's own, already-working machinery.
- Handler shape verified by decoding Woyaopp's: `checkflag 0x1040; goto_if set → "already set" (0x09050135); loadword <"...has been set!">; callstd 6; setflag 0x1040; release; end`.

## CONFIRMED — expanded flag/var ranges, and free IDs chosen for Character Mode

CFRU's `src/save.c` (`GetExpandedFlagPointer`/`GetExpandedVarPointer`): with `SAVE_BLOCK_EXPANSION` (which RR demonstrably has — its cheat flags `0x1040`/`0x109D` are in the expanded range and persist), **flags `0x900`–`0x18FF`** live in `gExpandedFlags` and **vars `0x5000`–`0x51FF`** in `gExpandedVars`, both save-persistent. RR's own hooks (`ExpandedFlagsHook` @ vanilla `0x0806E5C0`, `ExpandedVarsHook` @ vanilla `0x0806E454`, per `docs/CFRU_HOOK_SYMBOLS.txt`) route the vanilla accessors through expanded storage — so injected code just calls vanilla `FlagGet`/`VarGet` and expanded IDs work transparently.

Surveyed actual usage in the ROM (byte-pattern scan for flag opcodes `0x29/0x2A/0x2B` and var opcodes `0x16/0x17/.../0x26` with in-range operands — false positives possible, but zero hits is strong evidence of non-use):
- **`FLAG_CHARACTER_MODE` = `0x18FE`** (zero hits; 115 free candidates existed in `0x1800`–`0x18FF`)
- **`VAR_CHARACTER_ID` = `0x51FD`** (zero hits; 1-based character index, 0 = none — mirrors ROWE's convention)

## Vanilla function addresses for Phase 4 (from CFRU's own `BPRE.ld` linker script — these are what CFRU itself links against, so they're authoritative for any CFRU-based hack)

`GetMonData` = `0x0803FBE9`, `SetMonData` = `0x0804037D`, `ZeroMonData` = `0x0803D995`, `FlagGet` = `0x0806E6D1`, `FlagSet` = `0x0806E681`, `VarGet` = `0x0806E569`, `VarSet` = `0x0806E585`, `CalculatePlayerPartyCount` = `0x08040C3D`, `CompactPartySlots` = `0x080937DD`, `StringCopy` = `0x8008D85` (all Thumb-bit-set). `SendMonToPC` is commented out in BPRE.ld (CFRU replaces it) — use RR's confirmed `0x090B6E39`.

## Phase 4 hook-design summary (all inputs now confirmed)

- **Enforcement semantics ported from ROWE** (`src/character_mode.c` + call sites there): gifts/statics → off-roster non-egg mons redirect to `SendMonToPC`; ROWE additionally ball-blocks wild catches of off-roster species inside `handleballthrow` — for RR v1, catches use the same PC-redirect shim instead (all vanilla "sent to Box" messaging then works automatically, since both `atkF0_givecaughtmon` and `ScriptGiveMon` already branch on `result != MON_GIVEN_TO_PARTY`).
- **Egg-hatch sweep (2026-09-03)**: the overworld step handler at `0x0806D704`
  `bl ShouldEggHatch` (`0x080463B8`, the CFRU donor address, the ROM's only
  direct BL to it) and runs the script at `0x081BF546`. Its tail
  (`0x081BF54F`: `special 0xC2; waitstate; 6B; end`) is overlaid with
  `goto 0x08C8F000`, an 11-byte replayed tail ending
  `callnative CM_SweepPartyToPC`. Checked before hooking: the entry has exactly
  **two** referents (`0x0806D71C` literal pool, `0x090B1BF0` a second table
  running the same script) and the interior has **zero** — via an UNALIGNED u32
  scan, because script pointers here are not word-aligned. `docs/GIFT_EGGS.md`,
  `tools/character_mode/egg_hook.py`.
- **Shim**: `CM_GiveMonToPlayerGated(mon)` — if `FlagGet(0x18FE)` and `VarGet(0x51FD)` selects a valid character and mon is non-egg and species bit is NOT set in the character's allowed-species bitmap → `return SendMonToPC(mon)`; else `return GiveMonToPlayer(mon)` (`0x0907D791`).
- **Patch sites**: the two BL instructions at `0x0907DD84` (catch) and `0x090777CE` (scripted gift) retarget to the shim. Thumb BL range is ±4MB: shim must live in the free block at ROM `0x08B71D04`+ (distance ~3.6MB from both sites — in range; the other big block would not be).
- **Allowed-species bitmaps**: 172 bytes × 184 characters (1376 bits each), precomputed by extending `emit_characters.py` — evolution-family-forward expansion over `data.js`'s evolution graph from each roster base id. O(1) lookup at catch time, no runtime evolution walking.

## Not yet started

The sixth-caller, cheat-entry-location, sprite-table, and in-game-trade TODOs are all resolved (see entries above/below). No enforcement gaps remain known.

## CONFIRMED — the in-game trade system, fully mapped; only ONE live trade exists, now gated

The long-open "trade anchor" search is closed. Chain of findings, each cross-verified:
- **`sInGameTrades` table = file `0x26CF8C`** (found by searching FRLG trade-mon nicknames; "Mimien" hit). Nine 60-byte vanilla-struct records, ALL customized by RR (give species / nickname / requested species): 1216 'Mimien'/63, 508 'Aphrodite'/1164, 1167 'ClubPnguin'/811, 1213 'Ch'ding'/948, 995 'spook'/789, 1169 'Gorochu'/810, **848 'Flowre'/779**, 494 'BestBirb'/198, 1153 'Revenant'/1150.
- The vanilla trade specials cluster at gSpecials[0xFC..0xFF] (`gSpecials` = file `0x15FD60`, 444 entries — vanilla address held, RR extended it in place). The script-side trade fingerprint is `specialvar 0x800D, 0x1B8` + `special 0x158` (party-selection UI; 0x158 alone is generic and used 16 places).
- **Only 4 scripts in the whole ROM carry the full trade fingerprint** (trade indices 1, 2, 3, 6 at files `0x161F91`, `0x161504`, `0x16C175`, `0x164B25`) — and a rigorous bounded map-walk (using per-group counts derived from header-array gaps; groups 1/2 are RR-relocated to `0x736E10`/`0x87296C4`) proves **trades 1/2/3's scripts are dead vanilla leftovers with zero real references**. Beware phantom results from unbounded group walks — overruns slide into adjacent groups' header arrays and fabricate convincing-looking maps/objects (this burned several intermediate conclusions this session).
- **The ONLY live trade: index 6** — Eternal Flower Floette (species 848, standalone form, `ancestor: 848`, evolves to nothing) 'Flowre' for the player's Florges (779). Wired as a **BG event** (console/sign-style, like the cheat entry) at tile (0,2) of **map 2.11** (0 objects, 1 warp, 1 BG event; events struct `0x3B4330`, header `0x3500BC`); script entry `0x08164B03`, pointer at **file `0x3B432C`** (BG struct +8).
- **Gated in the build** (`inject_character_mode.py`): the BG script pointer is retargeted to a 90-byte wrapper at `0x08C8E000` — flag off / char 0 / char >184 fall through to the original script; otherwise allowed only for characters whose bitmap permits species 848 (computed at build time — currently **zero** of 184, since Eternal Floette is canon-exclusive to AZ, who isn't a playable character), else a sign msgbox "Character Mode: this trade is not in your roster." Verified by `tools/tests/verify_artifacts.py` section 7 (pointer both directions, full wrapper decode, allow-list re-derived from bitmaps).

## CONFIRMED — the cheat-code entry point is the game console in the player's bedroom

Found by walking the real map-header tree (`gMapGroups` at vanilla `0x3526A8`, 43 groups) and checking every object/coord/BG-event and map-script pointer for targets inside the cheat-script blob: **map 4.1 (Pallet Town — Player's House 2F, the new-game starting room), BG event #0 at tile (6,5), kind 0, script `0x0905006F`**. The script decodes `lock; signmsg; loadword 0 "Would you like to put in a cheat code?"; callstd 5; compare 0x800D,1; goto_if eq -> 0x09050086 (the special-0x12C entry + check chain); release; end` — i.e., it's a sign-type interactable (the bedroom game console), not an NPC. No flag gate before the prompt, so it works any time the player interacts with it. Manual gameplay test path: new game → face the console at (6,5) → A → yes → type a code.

## CONFIRMED — trainer-pic ROM tables ARE at their stock CFRU/vanilla addresses (Phase 3 unblocked)

The v9 session's pessimism ("sprite tables need Ghidra") was wrong — empirical read of the CFRU `BPRE.ld` hardcoded addresses shows all three tables live and well-formed in this ROM:
- **`gTrainerFrontPicTable` = file `0x23957C`** — 148 entries of `{u32 lz-data ptr, u16 size=0x800, u16 tag}` with tags sequential 0..147, all pointers valid. Entry 0 already points into `0x093256A8` (RR's injected-art region) — RR edits this table **in place**, repointing individual slots at new art in free space; the same mechanism works for adding character pics.
- **`gTrainerFrontPicPaletteTable` = file `0x239A1C`** (per `BPRE.ld:381`) — 148 `{u32 pal ptr, u16 tag, u16 0}` entries, tags sequential, entry 0 also into the `0x09` region.
- **`gTrainerBackPicTable` = file `0x239E7C`** — 8+ well-formed entries checked, sequential tags.

(A first probe at `0x23A004` for the palette table read garbage — that address was misremembered, not evidence of relocation. Always pull the address from `tools/cfru_donor/BPRE.ld` rather than memory.)

## CONFIRMED — wild-encounter override hook sites (Phase 7)

Task: give a 10% chance for a random non-legendary roster member (level-fit
evolution stage) to replace the normal wild-encounter roll, covering
grass/cave, surfing, rock smash, and all fishing rod tiers, while leaving
static/scripted encounters untouched.

**`CreateWildMon(u16 species, u8 level, u8 monHeaderIndex, bool8 purgeParty)`
is the single function every wild-encounter table type funnels through**
(confirmed structurally against `tools/cfru_donor/src/wild_encounter.c`) —
but it is also called by scripted/legendary/ghost encounters, so hooking
its own address would have wrongly overridden those too (the same class of
mistake the catch-hook design already avoided for `GiveMonToPlayer`/Battle
Frontier rentals). The real fix is the same one used there: hook the
specific BL *call sites*, not the shared callee.

**Resolved `CreateWildMon`'s real compiled address via `resolve_cfru_hooks.py`'s
output (`docs/CFRU_HOOK_SYMBOLS.txt`)**: `CreateWildMon 80829FC 2` resolves to
**`0x090C292D`** (file offset `0x10C292C`) — verified as a real function
entry (`b5f0` = `push {r4,r5,r6,r7,lr}` immediately follows a `movs r2,#1`
GCC scheduled ahead of the push, matching source's early
`bool8 checkCuteCharm = TRUE;`).

**Full-ROM scan for Thumb BL instructions targeting `0x090C292C`** (same
encode/decode convention as `inject_character_mode.py`'s `thumb_bl()`)
found exactly **10 call sites**, matching all 10 static `CreateWildMon(...)`
call expressions found via `grep -rn "CreateWildMon("` across
`wild_encounter.c` (8 sites, including both `#ifdef FLAG_DOUBLE_WILD_BATTLE`
double-battle branches — proving that flag IS compiled into this ROM) and
`dexnav.c` (2 sites). Each was individually disassembled (`arm-none-eabi-objdump
-D -b binary -m arm -Mforce-thumb`, reading enough surrounding context to
find the real function entry and cross-check its argument-loading shapes
against source — literal pools interleaved with code repeatedly produced
misleading linear-disassembly artifacts this session; trust control-flow-
verified boundaries, not raw address order, a repeat of this project's
recurring "decoy data" lesson):

| site (file off) | containing function | args before the call | verdict |
|---|---|---|---|
| `0x108A9A0` | `dexnav.c` re-encounter #1 | `monHeaderIndex` = result of a `FindHeaderIndexWithLetter(species, unownLetter-1)` call | **EXCLUDE** — DexNav targets a species the player already chose, not a random roll |
| `0x108B3E0` | `dexnav.c` re-encounter #2 | same shape | **EXCLUDE** |
| `0x10BA058` | unidentified RR-custom scripted encounter | species from a single fixed global, level hardcoded `#15`, `monHeaderIndex=0`, `purgeParty=FALSE` | **EXCLUDE** — no wildMonIndex/table read at all, the signature of a scripted encounter |
| `0x10C2B28` | `TryGenerateSwarmMon` (confirmed via its `gSwarmTableLength==0` guard and `Random()%100 < 50` check) | species from `gSwarmTable[index].species` (struct+2), level/wildMonIndex/purgeParty all forwarded parameters | **EXCLUDE** — swarms aren't one of the four required table types |
| `0x10C2BA0` | `sp156_StartGhostBattle` (Old Man Marowak) | species/level from two fixed global addresses (`Var8004`/`Var8005`), `monHeaderIndex` **constant 0** | **EXCLUDE** — scripted |
| **`0x10C2FDA`** | **`TryGenerateWildMon`** (confirmed via its six-call `TryGetAbilityInfluencedWildMonIndex(wildMon, TYPE_*, ABILITY_*, ...)` chain matching source's Magnet Pull/Static/Lightning Rod/Flash Fire/Harvest/Storm Drain checks exactly, and its `FlagGet(0x910)` double-battle gate) | species from `wildMonInfo->wildPokemon[wildMonIndex].species` (struct+2, computed index), level = `ChooseWildMonLevel()` result, `monHeaderIndex` = wildMonIndex (variable), `purgeParty=TRUE` | **HOOKED** — primary land/water/rock-smash/headbutt/sweet-scent call (all of `RockSmashWildEncounter`/`HeadbuttWildEncounter`/`SweetScentWildEncounter`/`StartRandomWildEncounter` call this same static function) |
| **`0x10C30CE`** | `TryGenerateWildMon`, double-battle branch | same shape, `purgeParty=FALSE` | **HOOKED** |
| **`0x10C3A94`** | `FishingWildEncounter` (confirmed via its `LoadProperMonsData(FISHING_MONS_HEADER=2)` call and `gFishingByte=TRUE` store — `GenerateFishingWildMon` is inlined into it at `-O2`, a single-call-site static function) | same struct-based shape, `purgeParty=TRUE` | **HOOKED** — covers every fishing rod tier, since the rod only selects which row `ChooseWildMonIndex_Fishing` reads *before* this call |
| **`0x10C3AD0`** | `FishingWildEncounter`, double-battle branch | same shape, `purgeParty=FALSE` | **HOOKED** |
| `0x10C3348` | `sp118_StartRaidBattle`-adjacent scripted/raid encounter | species read via computed offset off a fixed global, `monHeaderIndex` constant `0`, `purgeParty=TRUE`, reached via a shared-tail jump from a `VarGet`-gated branch | **EXCLUDE** — scripted, not a table roll |

**Conclusion: exactly 4 BL sites hooked** (`0x10C2FDA`/`0x10C30CE` for
land/cave+surfing+rock smash+headbutt+sweet scent, `0x10C3A94`/`0x10C3AD0`
for every fishing rod tier), all verified byte-exact
(`thumb_bl(site, 0x090C292C)` matches the ROM's current bytes at all four
before patching). Swarms, the Ghost Marowak encounter, the raid-adjacent
scripted encounter, and both DexNav re-encounters keep their original BL
straight to `CreateWildMon` — confirmed by argument-shape, not guessed.

**Implementation** (`src/wild_encounter_mode.c`, a separate compile+link
unit from `src/character_mode.c` — deliberately NOT added to that file,
since its shim is already packed tightly against `BITMAPS_ADDR` with no
slack for a second function): `CM_CreateWildMonGated(species, level,
monHeaderIndex, purgeParty)` — if Character Mode is on, a valid character
is selected, and a `Random() % 100 < 10` roll hits, calls
`CM_PickWildOverrideSpecies(charIdx, level)`, which reads a per-character
table (`tools/character_mode/emit_wild_override.py`'s output,
`wild_override.bin`/`wild_override_offsets.bin`) built by walking each
non-legendary roster family's real evolution graph (`rr_pokedex_donor/data.js`
`evolutions` field, excluding `EVO_MEGA=254`/`EVO_GIGANTAMAX=253`) into
`(species, levelMin, levelMax)` stage records, picks a random family, then
the stage whose range best fits the rolled level (nearest-distance
fallback; ties prefer the more-evolved stage — a documented heuristic
where the ROM has no level-gated boundary between two stages, not canon
data). Legendary exclusion is done by name (`map_species.py`'s
`LEGENDARY_NAMES`) directly, NOT via `characters_manifest.json`'s
`starter_count` split — that split deliberately exempts a character's own
signature mon from the legendary ban for catch-gate/starter-grant purposes
(e.g. Gladion's Type: Null), and this feature has no such exemption per the
task spec. Then falls through to the real `CreateWildMon` with the
(possibly overridden) species, unchanged level/monHeaderIndex/purgeParty.

Compiled with `arm-none-eabi-gcc` directly (not raw `arm-none-eabi-ld`,
unlike the give-mon shim) because it uses `%` (division), pulling in
libgcc's `__aeabi_uidivmod`/`__aeabi_idivmod` automatically via
`-nostartfiles` rather than needing a hand-written software-divide
routine. Placed at `0x08CE0000` (shim) / `0x08CE0800` (per-character
offsets, 736 B) / `0x08CE0C00` (stage-table data, ~37 KB) — a different
region of the same confirmed 1.63 MiB free block than the existing
shim/bitmaps/script/trade payloads, chosen specifically to stay within
Thumb BL ±4 MB of the new patch sites (~`0x090C2FDA`-`0x090C3AD0`), which
the *existing* shim region (~`0x08C8xxxx`) is just outside of (~4.26 MB
away) — the two payload clusters don't overlap and don't need to.

**Testing**: `tools/tests/verify_artifacts.py` section 8 (BL decode both
directions for all 4 sites, artifact-vs-ROM byte equality, Red's re-derived
table sanity, and an exhaustive scan proving no character's table contains
any legendary id) and the new `tools/tests/wild_encounter_shim_test.py`
(GDB-driven, runs the real shim in the real emulator across 300+ trials
across two characters: empirical override rate lands near 10%, every
override observed is a real member of that character's own table, never a
legendary, and Red's/Leaf's override sets differ). Both green; see
CLAUDE.md's status entry for exact numbers.

## CONFIRMED — naming-screen length precedent for the selection codes

RR's own original cheat-code chain (walked backwards from the fallthrough goto at `0x10500EE`) registers exactly five codes: `Woyaopp` (7), `DexAll` (6), `SO2Toxic` (8), `TeamPreview` (11), `EZCatch` (7). **`TeamPreview` at 11 characters proves the `special 0x12C` naming screen accepts 11-char input** — the injected character aliases (asserted ≤11 chars at build time, longest are 11) are within RR's own demonstrated precedent, not an assumption.

---

## CONFIRMED — script `callnative` + the sprite API (mugshot renderer, 2026-07-25)

Everything the Phase 3 render surface (`src/character_sprite.c`) depends on, each
verified against **this ROM** (rom.sha1) by disassembly rather than taken on trust
from `tools/cfru_donor/BPRE.ld`. BPRE.ld supplied the candidate addresses; the
disassembly is what makes them findings.

### gScriptCmdTable = `0x0815F9B4`, 213 commands (0xD5)

Found with `../Lazarus-Character-Mode/tools/find_script_cmd_table.py` (adjacent
literal-pool pair `cmdTable`/`cmdTableEnd`). Literal-pool references at file
`0x00069A9C`, `0x00069B1C`, `0x00069B78` — i.e. the script interpreter really uses it.

⚠️ The same tool also reports a 444-entry table at `0x0815FD60`. That is **`gSpecials`**
(already recorded elsewhere in this file), not a second command table. Do not index
script commands into it.

**Entry `0x23` = `ScrCmd_callnative` = `0x08069F95`:**

```
8069f94: b500        push {lr}
8069f96: f7ff fcbb   bl 0x8069910     @ ScriptReadWord -> the 4-byte operand
8069f9a: f179 fe05   bl 0x81e3ba8     @ indirect-call thunk (bx r0)
8069f9e: 2000        movs r0, #0      @ FALSE -> interpreter continues
8069fa0: bc02        pop {r1}
8069fa2: 4708        bx r1
```

So injected C is reachable from event script as `.byte 0x23; .4byte func|1`, with an
**absolute** operand — this is why the whole mugshot feature has no Thumb-BL ±4 MB
reach constraint and could be placed at `0x08980000`, far outside the window the
enforcement shim is confined to.

### struct Sprite layout, read out of CreateSprite / CreateSpriteAt

`CreateSprite = 0x08006F8C`:
```
8006f98: ldr r0, [pc, #44]   @ pool @0x8006fc8 = 0x0202063C   -> gSprites
8006fa0: lsls r0, r3, #4     @ i*16
8006fa2: adds r0, r0, r3     @ +i      = i*17
8006fa4: lsls r0, r0, #2     @ *4      = i*68 = 0x44 stride
8006fa8: adds r0, #62        @ +0x3E
8006faa: ldrb r0, [r0, #0]
8006fac: lsls r0, r0, #31    @ test bit 0        -> inUse
8006fd2: cmp r3, #63                              -> 64 sprites
```
`CreateSpriteAt = 0x08007094`:
```
8007108: str r1, [r7, #20]   @ r1 = template     -> sprite->template at +0x14
800710c: str r0, [r7, #28]   @                   -> callback at +0x1C
800710e: strh r5, [r7, #32]  @                   -> pos x at +0x20 (centre)
8007110: strh r6, [r7, #34]  @                   -> pos y at +0x22
800712c: cmp r1, r0 / bne    @ tileTag vs TAG_NONE: images are only consulted
                            @ when tileTag == 0xFFFF, so a tag-based template
                            @ must leave images NULL
```

**Confirmed: `gSprites` = `0x0202063C`, stride `0x44`, 64 entries, `inUse` = `+0x3E`
bit 0, `template` = `+0x14`, `callback` = `+0x1C`, `pos` = `+0x20`/`+0x22`.**

### Compressed-asset entry points and their struct shapes

`LoadCompressedSpriteSheet = 0x0800EBCC`:
```
800ebd2: ldr r0, [r4, #0]    @ +0x00 u32 data
800ebde: ldrh r1, [r4, #6]   @ +0x06 u16 tag
800ebe2: ldrh r0, [r4, #4]   @ +0x04 u16 size  (DECOMPRESSED size, 2048 for 64x64)
800ebea: bl 0x80086dc        @ LoadSpriteSheet
```
`LoadCompressedSpritePalette = 0x0800EC28`:
```
800ec2e: ldr r0, [r5, #0]    @ +0x00 u32 data
800ec3a: ldrh r2, [r5, #4]   @ +0x04 u16 tag
800ec48: bl 0x8008928        @ LoadSpritePalette -> returns 0xFF if no free slot
```
Also verified present and correct: `SpriteCallbackDummy = 0x0800760C` (`bx lr`),
`gDummySpriteAnimTable = 0x08231CF0` (→ `0x08231CEC`),
`gDummySpriteAffineAnimTable = 0x08231CFC` (→ `0x08231CF4`),
`DestroySprite = 0x08007280`, `FreeSpriteTilesByTag = 0x0800874C`,
`FreeSpritePaletteByTag = 0x08008A30`.

### Bedroom console script operand (test fixture)

Console script `0x0905006F` decodes as `lock(1) signmsg(1) loadword(6) callstd 5(2)
compare 0x800D,1(5) goto_if(6)`, so the `goto_if eq` operand is at file **`0x1050080`**
and originally reads `0x09050086` (the code-entry chain).
`tools/tests/build_mugshot_testrom.py` repoints exactly that one word at a character
handler so headless tests can reach a handler without driving the naming-screen grid.

## Roster display (2026-09-27): ✅ SHIPPED, LIVE

FireRed has no dynamic multichoice and no callback table, so RR's screen is
**ROWE's design**: `src/roster_display.c` is a native task that owns a header
window, a `ListMenu` window and ONE mon-icon sprite in its own framed box.
Every engine call is vanilla FireRed at its `BPRE.ld` address. The two tables
CFRU relocates are read through its redirect slots:

| what | addr | source |
|---|---|---|
| `gSpeciesNames` | `*0x08000144` → `0x094042CC`, 11 B/species | CFRU `rom_locs.h` |
| mon icon table | `*0x08000138` → `0x097FE6CC`, u32 per species | ✅ live: the icon sprite's `images` == this entry, VRAM == its frame |
| icon palette indices / palette table | `*0x0800013C` → `0x097FE164` / `*0x08000140` → `0x083D4038` | ✅ live: OBJ palette == the entry |
| `CreateMonIcon(species, cb, x, y, subpri, pid, extra)` | `0x08096E18` | BPRE.ld (7 args in FireRed) |
| `DestroyMonIcon` / `UpdateMonIconFrame` (the callback) | `0x08097070` / `0x08097228` | BPRE.ld (FireRed's `SpriteCB_MonIcon` just calls the latter) |
| `LoadMonIconPalette` / `FreeMonIconPalette` | `0x080970E0` / `0x08097168` | BPRE.ld |
| `ListMenuInit` / `ListMenu_ProcessInput` / `DestroyListMenuTask` | `0x08106FF8` / `0x08107078` / `0x0810713C` | BPRE.ld |
| `AddWindow` / `RemoveWindow` / `DrawStdWindowFrame` / `ClearStdWindowAndFrame` | `0x08003CE4` / `0x08003E3C` / `0x080F6F1C` / `0x080F6F9C` | BPRE.ld |
| `LoadStdWindowFrameGfx` / `AddTextPrinterParameterized` | `0x080F6E9C` / `0x08002C48` | BPRE.ld |
| `CreateTask` / `DestroyTask` / `FindTaskIdByFunc` / `gTasks` | `0x0807741C` / `0x08077508` / `0x08077688` / `0x03005090` | BPRE.ld |
| `Malloc` / `Free` / `PlaySE` / `EnableBothScriptContexts` | `0x08002B9C` / `0x08002BC4` / `0x080722CC` / `0x08069B34` | BPRE.ld |
| console code screen `special 0x12C` | `0x090BBC6D` | `gSpecials 0x0815FD60` |

- **Entry:** the bedroom console's BG pointer (file `0x721C88`, the ONLY
  reference to `0x0905006F`) lands on a pre-entry at `0x08CFA000`:
  `checkflag 0x18FE; goto_if unset → stock`, then yes/no "View your Character
  Mode roster?". Yes → `closemessage; callnative CM_RosterOpen; waitstate;
  release`, and the task calls `EnableBothScriptContexts` when it closes. No →
  the stock console script.
- **Layout:** roots `0x08CF4000`, header names `0x08CF6000` (16 B each), code
  `0x08CF8000`, pre-entry `0x08CFA000`. ⚠️ `0x08CF0000`–`0x08CF3FFF` belongs to
  the test-ROM builders (egg/PC/egg-battle scripts). The first layout sat on
  it; the injector now asserts against `TEST_SCRIPT_SQUAT`.
- Only `.text` survives the injector's objcopy, so every constant is
  `section(".text")`, there are no string literals, and verify §16 checks that
  the ELF has nothing else.
- Test-ROM builders call `tools/tests/roster_console.py` to put the console
  back on its stock script in their test-only ROMs. With CM on, "Yes" would
  otherwise open the roster (measured: every CM-on egg run failed).
- **Evidence:**
  - verify §16: 16 checks, 125 total
  - `roster_display_negative_test.py`: 13/13
  - `run_roster_e2e.sh`: roster 11/11 as Misty (char 10), no 2/2, off 2/2,
    plus a negative control that fails when the console isn't repointed
  - egg/PC e2e, boot smoke and the mugshot render test are green on `75ea333a`


## Overworld avatars (2026-10-02): ✅ SHIPPED, LIVE

Measured on the base ROM; `tools/character_mode/rr_costumes.py` and
`rr_ow_player.py` assert each of these before building.

| what | address | notes |
|---|---|---|
| CFRU `GetCustomGraphicsIdByState` literal pool | `0x0907E4E4` | per-state avatar vars `0x501F` walk/run, `0x5020` bike, `0x5021` surf, `0x5022` field move, `0x5023` fishing, `0x5024` Vs Seeker on bike, `0x5025` underwater, `0x503D` Vs Seeker; a non-zero var replaces the gender default |
| other costume vars | — | `0x5006` battle back sprite, `0x5026`/`0x5027` trainer card |
| overworld graphics lookup | `0x0907E500` | 16-bit ids; the HIGH byte picks a table from the switcher |
| table switcher | `0x091468CC` | slots 0–2 are RR's; **slot 3 was NULL** and now points at our table (ids `0x300+k`) |
| Lucas's walk info (template for 16×32) | table 1 entry `0xE1` | anims = FireRed player walk/run `0x083A3470`, 20 frames |
| Lucas's bike info (oam/subsprites for 32×32) | table 1 entry `0xE4` | |
| `sObjectEventSpritePalettes` | `0x0835CCC8` | 451 `{data, tag}` entries ending at tag `0x11FF`; copied and extended with tags `0x1400+k` |
| palette-table readers | `0x0805F4D8`, `0x0805F570`, `0x0805F5C8` | the only three literals; all repointed |
| wardrobe script | `0x01051E8D`–`0x01052A00` (file) | decoded for the 12 costumes; each block ends `warpmuted 4,1` |
| blob | `0x08B72000`–`0x08C80000` | 155 sheets + infos + palette table, inside the 0xB71D04 free run, ending at the shim |

⚠️ **Run frames differ.** FireRed's run anims group stand+step+step per
direction (south 9–11, north 12–14, west 15–17); pokeemerald's put the three
stands at 9–11 and the steps after. `FRAME_MAP` remaps; a straight copy showed
the player's back while running sideways. Frames 18–19 (RR's extra
down-facing pose) point at frame 0.

Activation tail: the costume `setvar` run, then `getplayerxy 0x8004 0x8005`,
`warpmuted 4,1,0xFF,0x8004,0x8005` (x/y go through `VarGet`), `release`, `end`.
Live: `tools/tests/run_costume_e2e.sh` (5 cases, 2 negative controls).


## Field moves (2026-10-07): any party mon uses an HM in the bag

User ruling 2026-10-04 (`../game_plans/field_moves.md`): with CM on, the HM in
the bag + its badge lets any party mon use the field move. Measured on the base
ROM; `verify_artifacts` §20 pins every address below.

**What RR already does without a Pokémon** (its own design, no hook needed):

| move | where | gate |
|---|---|---|
| Surf | CFRU `GetInteractedWaterScript`, RR-edited (`0x090B26B4`) | Surf badge (`0x090B5070`) + `CheckBagHasItem(HM03)`; no party check |
| Surf from the party menu | `0x090B3618` | `CheckBagHasItem(HM03)` + facing water |
| Waterfall | same function, `0x090B270A` | `CheckBagHasItem(HM07)` |
| Flash | `0x090B1CA8` | `CheckBagHasItem(HM05)` |
| Fly | bag use of HM02 (`0x090CD3C6` compares item 340) | no party check (the party menu only lists Dig and Teleport) |
| RR's own Cut / Rock Smash / Strength objects | scripts `0x0904DDC8` / `0x0904DE08` / `0x0904DE58` (34 / 77 / 38 objects) | `checkflag` badge + `checkitem` HM01 / HM06 / HM04 |

Item ids: HM01–HM08 = 339–346 (table `0x093C0000`, 44-byte entries). RR's HM05
is Flash; Dive and Rock Climb both pass 346. TM28 Dig = 316, TM34 Teleport = 322.

**The two gates that still asked for a Pokémon, both hooked** (`src/field_moves.c`,
its own unit at `FIELD_MOVES_ADDR 0x08CFD000`):

1. **CFRU `PartyHasMonWithFieldMovePotential` `0x090B2540`** (built with
   `ONLY_CHECK_ITEM_FOR_HM_USAGE`: knows the move, or HM in the bag + can learn
   it). The earlier note that it "never calls `CanMonLearnTMTutor`" was wrong:
   RR's calls go through `bx r3`/`bx r7` veneers at `0x090B310E`, and the
   compatibility call is a plain `bl 0x090A5908` at **`0x090B25BC`**, reached only
   after `CheckBagHasItem(item)` (literal `0x08099F41` at `0x090B25D0`).
   Callers (7): `0x090B2622` fast-current message (Surf, item 0), `0x090B2760`
   Rock Climb (346), `0x090B2834`/`0x090B28A2` Dive (346), specials
   `0x10A`/`0x10B`/`0x10C` at `0x090B5226` Cut (339) / `0x090B524E` Rock Smash
   (344) / `0x090B5276` Strength (342).
   → `0x090B25BC` now calls `CM_FieldMoveCanLearn`.
2. **FireRed's `checkpartymove`** (`ScrCmd_checkpartymove` `0x0806C0A8`,
   `gScriptCmdTable[0x7C]`): 67 objects on live maps still use FireRed's own
   scripts, which check the badge and then require a mon that **knows** the move:
   Cut tree `0x081BDF13` (9 objects, e.g. Viridian City), Rock Smash rock
   `0x081BE00C` (34, Sevii dungeons), Strength boulder `0x081BE11D` (24).
   Its `bl MonKnowsMove 0x08125AC0` at **`0x0806C0D0`** is too far for a direct
   bl, so it goes through a third trampoline at **CheckHeap+16 (`0x08002BFC`)**
   to `CM_FieldMoveKnows` (the original answer first; then yes for a non-egg mon
   when the move is an HM move and its HM is in the bag).

**Census (base ROM):**

| function | bl callers | hooked |
|---|---|---|
| `CanMonLearnTMTutor` `0x090A5908` | `0x0907A4B4` (tutor/relearner), `0x090B25BC` (field potential), `0x090B4FF0` party menu Dig (TM28), `0x090B5028` party menu Teleport (TM34), `0x090C1012` TM-case display | `0x090B25BC` only |
| `MonKnowsMove` `0x08125AC0` | `0x0805C852`, `0x0806C0D0` (checkpartymove), `0x08120B8C`; plus 2 literal refs (CFRU) | `0x0806C0D0` only |

Also a veneer at `0x08120B20` (`ldr r3,=0x090A5909; bx r3`, 3 callers in the
vanilla TM code): TM teaching, left alone.

With Character Mode off, both hooks return the original function's answer.
No type-gated field move (Unbound's lava) exists in RR.

**Tests:** `verify_artifacts` §20 (10 checks, 153 → 163),
`field_moves_negative_test.py` 8/8, live `tools/tests/run_field_move_e2e.sh`
(`build_field_testrom.py` + `cm_field_move_test.lua`): a hatched Magikarp
(Splash only) and every badge; the real `checkpartymove` for all 9 HM moves and
specials `0x10A`–`0x10C`, without and with HM01–HM08. Red and Misty: slot 0 for
all 12 with the HMs, none without; CM off: none; the `--no-hook` ROM fails on
exactly those 12. The script then runs FireRed's Cut-tree script: with the hook
the screenshot shows "Would you like to Cut it?", without it the script ends.
Not tested live: an actual Dive spot or Rock Climb wall (same shared function).

## EXP rate (2026-10-29): START RIGHT page row, all saves ✅ LIVE

`src/exp_rate.c` (own unit) at `0x08CFF800`, data block at `0x08CFFE00` (both in the free run before
`FREE_BLOCK_END`, direct BL reach). Rate in expanded var **`0x51FC`** (zero script/literal hits in 4.1, like
`0x51FD`): 0 = x1, 1 = x1.5, 2 = x2, 3 = x3, 4 = x0.5.

| what | addr | notes |
|---|---|---|
| award | BL MathMin `0x09094A82` (-> `0x090C1858`) in `atk23_getexp` `0x090946EC` | `min(0x190640, exp)` then `MathMax(1, x)`; the result is both the printed calculatedExp and gBattleMoveDamage. The hard-level-cap path (award 1) branches to `0x09094A88` (`b` at `0x0909495E`), past the MathMin, so it is never scaled. -> `CM_ExpRateMin` |
| second page gate | `CanSetUpSecondaryStartMenu` `0x090BDCEC` | `FlagGet(0x91E) && FlagGet(0x829)`; callers `0x090BE06E` (RIGHT) and `0x090BE1F2` (exit row choice). Now `movs r0,#1; bx lr` |
| row | shared BL `0x090BE1FC` (call_via_r4 = AppendToStartMenuItems) | appends 6 / 11 (Exit ->) / 12 (Exit <-); -> `CM_StartMenuAppendExit` adds row 13 before 12 |
| table block | `0x09148FB4` = window template (8) + 13 descriptions + 13 actions (+0x3C) | CFRU's StartCB reads it base-relative from the literal `0x090BE158`: descriptions `[base+4i+8]`, callbacks `[base+8i+0x40]` (`ldr r3,[r3,#64]` at `0x090BE0D6`). Relocated with 14 descriptions and the actions at +0x40 (the load becomes #68); vanilla literals `0x0806EF9C/F374/F3F8` (actions) and `0x0806F138/F368` (descriptions) repointed. `0x090BDF14` (AddWindow of the template) keeps the old copy. |
| list | `CM_ExpRateOpen` via `lockall; callnative; waitstate; releaseall; end` | fade cancelled (ResetPaletteFadeControl + unfaded -> faded), closed like Exit |

⚠️ **RR party mons are unencrypted**: EXP is the raw u32 at +0x24 (the decrypting read gave garbage).
Evidence: verify 186 (4 checks), `exprate_negative_test.py` 7/7, live `tools/tests/run_exprate_e2e.sh` 10/10
(x1 4/4, x2 8/8, x0.5 2/2, x3 12/12, x1.5 6/6, no-hook control 4/4 + its negative, 3 START list layers).
Unbound has the same getexp code (MathMin BL `0x089E2006`, cap path to `0x089E200C`).

## Extras: heal + PC anywhere (QoL round 2 item 3, 2026-11-11): ✅ LIVE

User ruling: a START row, not a key item; every save, CM on or off; no heal limit. Row 13 ("Exp Rate" until now) is
"Extras" (`src/exp_rate.c` `CM_ExtrasOpen`): a field list Exp. Rate / Heal party / PC; with no Pokemon (or
`CM_NO_EXTRAS`) the rate list opens at once. Heal and PC set gSpecialVar_Result and the row's 55-byte script (data
block) does the rest: `special 0` + message, or `special 0x3C; waitstate; callnative CM_SweepPartyToPC` (the vanilla PC
tail's own sweep operand; the verifier compares the two). The unit grew past 0x400 B: its allowed region is now
`0x08CFF800-0x08CFFE00` (still before the data block; the injector asserts it).
Evidence: verify 190, `exprate_negative_test.py` 7/7, live `tools/tests/run_extras_e2e.sh` 6/6 (heal, PC, cancel, Exp.
Rate through the list, no Pokemon, control asked for the heal fails), `run_exprate_e2e.sh` 10/10.

## Wild-intro roster hint + the REAL intro path (2026-11-08, QoL B9): ✅ LIVE

- **Finding:** RR's real wild intro never reaches the two vanilla strings the 2026-08-21 marker hooked
  (`0x083FD284`/`0x083FD297`, via the BL at `0x080D77DE`). CFRU has its own `BufferStringBattle`
  (`0x090715xx`) with "A wild {FD06} appeared!" strings: `0x090FF0D6`, `0x090FF125` (plain, two arms),
  `0x090FF10E` (ends `{PAUSE 127}`), and the two-wild `0x090FF0EB`. Its common exit `0x0907159C`
  (`movs r0,r3; ldr r3,=0x080D77F5; bl call_via_r3`) reads ONE pool word, `0x09071798`. So the
  "destined for" marker had never appeared in a real battle; the GDB unit test entered the shim directly.
- **Fix:** that pool word now points at `CM_BattleStringGated` (same wrapper, same `r0 = src`), and the
  shim matches the three CFRU single-wild strings too (the two-wild ones are left alone). Marker text
  now uses RR's voice: "A wild X appeared, / destined for NAME!".
- **B9:** an off-roster wild mon (CM on, valid species, not in the character's bitmap) gets the shared
  record `MARKER_ADDR + NUM_CHARACTERS*64` = `0x0837CB80`: "A wild X appeared! / It is not on your roster."
  Same bitmap test as the catch gate. `CM_NO_OFFROSTER=1` builds the control.
- Evidence: verify **190**, `shim_unit_test.py` **19/19**, live `tools/tests/run_intro_hint_e2e.sh` **5/5**
  (Red marker, Ash off-roster line, CM off, control, negative control; decodes `gDisplayedStringBattle`
  `0x0202298C`), screenshot: both lines fit the text box.


## The character on every screen (2026-12-26): last build step, `player_art()` in the injector

Code `tools/player_art/player_art.c`, art `sprites/player_art/`, checks `tools/tests/check_playerart.sh static|live|oldsave`.
`CM_NO_PLAYERART=1` builds the control (= the release before, byte for byte). All addresses below were read from the base ROM.

| what | address | notes |
|---|---|---|
| CFRU `GetCustomGraphicsIdByState` | `0x0907E4A4` | start hooked: with `0x501F` empty the chosen character's walking id (an old save, "default" at the wardrobe) |
| CFRU `GetEventObjectGraphicsInfo` | `0x0907E500` | start hooked: hero ids 1-6 / 8-13 give the character's bike, surf, field move, fishing, Vs. Seeker, Vs. Seeker on the bike. Ids 0 / 7 are left alone: 56 placeholder objects on maps use them |
| variable `0x5024` | read at `0x0907E54x` | Radical Red reads the costume's "Vs. Seeker on the bike" and drops it; the hook uses it |
| CFRU `LoadTrainerBackPal` | `0x0907E878` | loads **no colours** when `0x501F` is set and the back picture is 0 / 1. That made the back sprite of 199 characters a black shape from 2026-10-02 to 2026-12-23. `0x0907E89A` `bls` -> `nop` |
| CFRU `PlayerHandleDrawTrainerPic` / `GetBackspriteId` | `0x0907E958` / `0x0907E7CC` | not changed |
| trainer back templates / colours | `0x09149678` (24 bytes) / `0x09149B80` (8 bytes) | one entry per back picture |
| CFRU `CreateMugshotTrainerSprite`'s loaders | pool words `0x09072EF8`, `0x09072EFC` | the picture before an Elite Four battle, whole 64x64 pictures here |
| `ProcessSpriteCopyRequests`, `SetMultiuseSpriteTemplateToTrainerBack`, `LoadCompressedPalette`, `DecompressPicFromTable` | `0x08007610`, `0x0803F864`, `0x080703A8`, `0x0800EC8C` | FireRed's own, starts hooked |
| town map icon, trainer card, end credits | `0x080C42AC`, `0x080C42B2`, `0x0808B934`, `0x080F4A3C` | four calls through stubs in `UpdatePulseBlend` (`0x080D93BC`, code nothing calls or points at) |
| new data and code | `PLAYERART_WINDOWS` in the injector | six blank runs; no pointer into them in the base or the build |

The end credits are FireRed's and start in the script at `0x08167244` (map 3.9, variable `0x4085` = 1). Started from another map
they crash after about 480 frames, in the release before too.

#!/usr/bin/env python3
"""TEST-ONLY ROMs for Solo Mode's live layers (2026-11-30; src/solo_mode.c, tools/mgba_scripts/cm_solo_test.lua).

usage: python3 tools/tests/build_solo_testrom.py <mode> [--off] [--src build/radicalred_cm.gba]
The bedroom console's yes-branch (the goto_if into RR's code entry) is repointed at a test script per mode:
  pick     goto the Solo handler itself (callnative CM_SoloPickerOpen ... givemon VAR_SOLO Lv5), as the "Solo" code does
  battle   givemon Pidgey Lv10, Ivysaur Lv10; [setvar VAR_SOLO Bulbasaur]; Tackle first; wild Zigzagoon Lv2
  white    [Bulbasaur Lv5, Pidgey Lv10]; [setvar VAR_SOLO Bulbasaur]; wild Mewtwo Lv50 (whiteout layer, 2026-12-20)
  evo      Kakuna Lv10, Metapod Lv9; [setvar VAR_SOLO Caterpie]; the Lua puts Metapod 5 EXP short of Lv10 (Butterfree)
  catch    givemon Bulbasaur Lv100; [setvar VAR_SOLO Bulbasaur]; 10 Poke Balls; wild Mewtwo Lv50 (catch rate 3)
  gift     [setvar VAR_SOLO Bulbasaur]; givemon Bulbasaur Lv5 (into the empty party), givemon Pidgey Lv5
  egg      [setvar VAR_SOLO Bulbasaur]; givemon Bulbasaur Lv5, then a scripted egg (giveegg Pidgey): boxed with Solo on
  eggcopy  the Daycare path: a callnative stub calls CM_SoloEggCopy(&party[5], &party[1], 100) with a Pidgey in slot 1
  double   givemon Ivysaur Lv50; [setvar VAR_SOLO Bulbasaur]; trainerbattle DOUBLE trainer 484 (2 mons, doubleBattle)
  two      [Pidgey Lv10 unless --alone], Ivysaur Lv100; [setvar VAR_SOLO Bulbasaur]; trainerbattle 0xB (two opponents 484 + 485)
--off leaves VAR_SOLO at 0 (the same scene with Solo off: the control). VAR_SOLO is set AFTER the party is built, or
Solo's own gift rule would box the second Pokemon. Never distributed.
"""
import json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
CONSOLE_SCRIPT_OFF = 0x105006F
GOTO_IF_OPERAND_OFF = CONSOLE_SCRIPT_OFF + 17
CODE_ENTRY_CHAIN = 0x09050086
TEST_SCRIPT_ADDR = 0x08CF3C00          # the test builders' squat 0x08CF0000..0x08CF3FFF; the others use ..3800
VAR_SOLO = 0x51F8
NEWGAME_BL_SITE, RESET_TRAINER_TOWER = 0x054B3E, 0x0815EE0C


def give(sp, lv):
    return bytes([0x79]) + struct.pack("<HBH", sp, lv, 0) + bytes(9)


def setvar(v, x):
    return bytes([0x16]) + struct.pack("<HH", v, x)


def setmove0(slot, move=33):          # setmonmove slot, 0, Tackle
    return bytes([0x7B, slot, 0]) + struct.pack("<H", move)


def wild(sp, lv):
    return bytes([0xB6]) + struct.pack("<HBH", sp, lv, 0) + bytes([0xB7])


def main():
    a = sys.argv[1:]
    mode = a[0]
    off = "--off" in a
    src = Path(a[a.index("--src") + 1]) if "--src" in a else BUILD / "radicalred_cm.gba"
    d = bytearray(src.read_bytes())
    s = d[CONSOLE_SCRIPT_OFF:CONSOLE_SCRIPT_OFF + 21]
    assert s[0] == 0x6A and s[1] == 0xCA and s[15] == 0x06 and s[16] == 0x01, "console script moved"
    assert struct.unpack_from("<I", d, GOTO_IF_OPERAND_OFF)[0] == CODE_ENTRY_CHAIN
    on = b"" if off else setvar(VAR_SOLO, 1)
    rep = json.loads((BUILD / "solo_report.json").read_text())
    if mode == "pick":
        chk = int(rep["data"]["check"], 16) - 0x08000000
        handler = struct.unpack_from("<I", d, chk + 16)[0]
        script = bytes([0x05]) + struct.pack("<I", handler)
    elif mode == "battle":            # Lv10: with no badges RR's mons above Lv10 disobey (seen: Pidgey Lv50 loafs)
        script = give(16, 10) + give(2, 10) + on + setmove0(0) + setmove0(1) + wild(288, 2) + b"\x02"
    elif mode == "evo":               # Solo Caterpie: [Kakuna Lv10 (evolves at 10, not family), Metapod Lv9 (family)]
        on = b"" if off else setvar(VAR_SOLO, 10)
        script = give(14, 10) + give(11, 9) + on + setmove0(0) + setmove0(1) + wild(288, 2) + b"\x02"
    elif mode == "white":             # [Bulbasaur Lv5 (family), Pidgey Lv10]; Solo = Bulbasaur; wild Mewtwo Lv50 KOs Bulbasaur
        script = give(1, 5) + give(16, 10) + on + setmove0(0) + setmove0(1) + wild(150, 50) + b"\x02"
    elif mode == "wilddouble":        # [Pidgey Lv10, Ivysaur Lv10] -> CFRU starts a wild DOUBLE (2 viable in the party)
        w2 = (bytes([0xB6]) + struct.pack("<HBHB", 0xFFFF, 0, 0, 0) + struct.pack("<HBH", 288, 2, 0) + b"\x00"
              + struct.pack("<HBH", 288, 2, 0) + bytes([0xB7]))
        script = give(16, 10) + give(2, 10) + on + setmove0(0) + setmove0(1) + w2 + b"\x02"
    elif mode == "catch":
        script = give(1, 100) + on + bytes([0x44]) + struct.pack("<HH", 4, 10) + wild(150, 50) + b"\x02"
    elif mode == "gift":
        script = on + give(1, 5) + give(16, 5) + b"\x02"
    elif mode == "egg":
        script = on + give(1, 5) + bytes([0x7A]) + struct.pack("<H", 16) + b"\x02"
    elif mode == "eggcopy":
        # GiveEggFromDaycare's Memcpy literal -> CM_SoloEggCopy: a thumb stub (no BLX on the ARM7TDMI: bl to a `bx r3` thunk)
        # makes that exact call with the Pidgey in slot 1 as the "egg". Solo on: boxed, slot 5 stays empty; off: slot 5 gets it.
        stub_at = TEST_SCRIPT_ADDR + 0x80
        fn = int(rep["syms"]["CM_SoloEggCopy"], 16) | 1
        P = 0x02024284
        stub = struct.pack("<10H", 0xB510, 0x4804, 0x4904, 0x2264, 0x4B04, 0xF000, 0xF801, 0xBD10, 0x4718, 0) + \
            struct.pack("<3I", P + 5 * 100, P + 1 * 100, fn)
        d[stub_at - 0x08000000:stub_at - 0x08000000 + len(stub)] = stub
        script = on + give(1, 5) + give(16, 5) + bytes([0x23]) + struct.pack("<I", stub_at | 1) + b"\x02"
    elif mode == "double":
        t = TEST_SCRIPT_ADDR + 96                # any text: the string below
        script = (give(2, 50) + setmove0(0) + on + bytes([0x5C, 0x04]) + struct.pack("<HHIII", 484, 0, t, t, t) + b"\x02")
    elif mode == "two":               # a forced two-opponent double (CFRU sTwoOpponentBattleParams, 2026-12-08):
        # mode, A, B (u16), npc A, npc B (u8), local id (u16), intro A/B, defeat A/B, cannot A/B (u32); then the end script.
        # [Pidgey Lv10 unless --alone, Ivysaur Lv100]; Solo = Bulbasaur, so the family is ONE Pokemon (1 vs 2)
        t = TEST_SCRIPT_ADDR + 96
        cmd = bytes([0x5C, 0x0B]) + struct.pack("<HHBBH", 484, 485, 0, 0, 0) + struct.pack("<6I", *([t] * 6))
        script = ((b"" if "--alone" in a else give(16, 10)) + give(2, 100) + setmove0(0) + on + cmd + b"\x02")
    else:
        raise SystemExit("mode: pick|battle|white|evo|wilddouble|catch|gift|egg|eggcopy|double|two")
    assert len(script) < 96
    blob = script + b"\xFF" * (96 - len(script)) + bytes([0xBB, 0xFF])       # "A"
    o = TEST_SCRIPT_ADDR - 0x08000000
    assert all(x == 0xFF for x in d[o:o + len(blob)]), "test page not blank"
    d[o:o + len(blob)] = blob
    struct.pack_into("<I", d, GOTO_IF_OPERAND_OFF, TEST_SCRIPT_ADDR)
    tag = src.stem.replace("radicalred_cm", "") or ""
    out = BUILD / f"radicalred_cm_solotest{tag}_{mode}{'_alone' if '--alone' in a else ''}{'_off' if off else ''}.gba"
    out.write_bytes(d)
    print(out)


if __name__ == "__main__":
    main()

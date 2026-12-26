#!/usr/bin/env python3
"""Solo Mode static checks for the built Radical Red ROM (2026-11-30; src/solo_mode.c, injector solo_mode()).

usage: python3 tools/tests/check_solo.py [--rom PATH] [--tamper] [--control PATH]
Reads the BUILT ROM (never the source) and build/solo_report.json (kit symbol / table addresses only). Exit 0 iff
every check passes and their number equals EXPECT_CHECKS. --tamper corrupts a copy per negative control and needs
at least one check to fail for each. --control PATH: the CM_NO_SOLO build must have none of the Solo patches.

solo_off_view(patched, orig) is what verify_artifacts.py checks the rest of the build against: the Solo bytes put
back the way the build was before Solo (the chain tail to RR's "Invalid code.", the two gate BLs to the CM shim).
"""
import ast, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "cfru-kit" / "tools"))
import cfru_solo  # noqa: E402
ROM_IN = ROOT / "rom" / "radicalred 4.1.gba"
EXPECT_CHECKS = 15
SHIM_ADDR, INVALID = 0x08C80000, 0x09050811
SOLO_ADDR, SOLO_END = 0x08CA0000, 0x08CC0000
TRAMP, TRAMP_DEAD = 0x08002C0C, bytes.fromhex("03e00000380a0003")
RESET_BL, RESET_HEAP = 0x0800FD9E, 0x0804C0A4
FINISH_POOL, FREE_RESET = 0x09002748, 0x08015A31
FIRST_TURN_POOL, FIRST_TURN = 0x08013860, 0x0906FF21   # TryDoEventsBeforeFirstTurn's pool word = CFRU BattleBeginFirstTurn
GIFT_BL, CATCH_BL, GIVEMON = 0x090777CE, 0x0907DD84, 0x0907D790
SPECIAL, HAS_ENOUGH = 0x0815FD60 + 4 * 0x3D, 0x080A01F5
DOUBLE_SCRIPTS = (0x081A4F00, 0x081A4F83, 0x09059D9D, 0x09059DE6)
SURE_CATCH = 0x08CFE000
EGG_POOL, EGG_MEMCPY = 0x09088124, 0x081E5E79    # GiveEggFromDaycare's Memcpy literal (2026-12-08, eggs to the PC)
GIVEEGG_CMD, GIVEEGG = 0x0815F9B4 + 4 * 0x7A, 0x0806C051   # gScriptCmdTable[0x7A] giveegg -> ScriptGiveEgg's handler
VARS = (0x51F8, 0x51F9, 0x51EC)


def o(a):
    return a - 0x08000000


def u32(b, a):
    return struct.unpack_from("<I", b, o(a))[0]


def bl_target(b, site):
    h, l = struct.unpack_from("<HH", b, o(site))
    if h >> 11 != 0x1E or l >> 11 != 0x1F:
        return None
    off = ((h & 0x7FF) << 12) | ((l & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return site + 4 + off


def bl(site, target):
    off = (target - (site + 4)) >> 1
    return struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def report():
    return json.loads((ROOT / "build" / "solo_report.json").read_text())


def chain_tail(rom):
    """The alias chain's last goto: the first `goto` after SCRIPT_ADDR's run of 20-byte check blocks."""
    p = o(0x08C90000)
    while rom[p] == 0x0F and rom[p + 6] == 0x25 and struct.unpack_from("<H", rom, p + 7)[0] == 0x12D:
        p += 20
    return p


def playerart_off(rom, report="radicalred_cm.json"):
    """`rom` without the character on every screen (2026-12-26, newer than everything else: every older control leaves it
    out). Its own checks: tools/tests/check_playerart.sh. Another build, or a tampered one, comes back as it is."""
    path = ROOT / "build" / report
    if not path.exists():
        return bytearray(rom)
    r = json.loads(path.read_text())["player_art"]
    if any(bytes(rom[o(int(q["at"], 16)):][:len(q["new"]) // 2]).hex() != q["new"] for q in r["patches"]):
        return bytearray(rom)
    sys.path.insert(0, str(ROOT / "tools" / "player_art"))
    import player_art as pa
    return bytearray(pa.off_view(bytes(rom), r))


def solo_off_view(patched, orig):
    """The Solo patches undone (bytes the CM checkers pin)."""
    b = bytearray(patched)
    if bl_target(b, RESET_BL) != TRAMP:
        return b                                 # not a Solo build
    for a, n in ((TRAMP, 8), (RESET_BL, 4), (FINISH_POOL, 4), (FIRST_TURN_POOL, 4), (SPECIAL, 4), (EGG_POOL, 4), (GIVEEGG_CMD, 4), (SURE_CATCH, 0)):
        b[o(a):o(a) + n] = orig[o(a):o(a) + n]
    b[o(SOLO_ADDR):o(SOLO_END)] = orig[o(SOLO_ADDR):o(SOLO_END)]
    b[o(GIFT_BL):o(GIFT_BL) + 4] = bl(GIFT_BL, SHIM_ADDR)
    b[o(CATCH_BL):o(CATCH_BL) + 4] = bl(CATCH_BL, SHIM_ADDR)
    t = chain_tail(b)
    b[t:t + 5] = b"\x05" + struct.pack("<I", INVALID)
    return b


def checks(rom, orig, rep):
    out = []
    ok = lambda n, c: out.append((n, bool(c)))
    s = {k: int(v, 16) for k, v in rep["syms"].items()}
    d = {k: int(v, 16) for k, v in rep["data"].items()}
    df = {k: int(v, 16) for k, v in rep["defs"].items()}
    code = lambda f, n=0x200: bytes(rom[o(s[f] & ~1):o(s[f] & ~1) + n])
    lit = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
    ok("battle start: CB2_InitBattle's ResetHeap BL -> CheckHeap+32 (base: the dead tail) = ldr r3,[pc]; bx r3 -> "
       "CM_SoloResetHeap, which calls MoveSaveBlocks_ResetHeap",
       bl_target(orig, RESET_BL) == RESET_HEAP and bytes(orig[o(TRAMP):o(TRAMP) + 8]) == TRAMP_DEAD
       and bl_target(rom, RESET_BL) == TRAMP and bytes(rom[o(TRAMP):o(TRAMP) + 4]) == bytes.fromhex("004b1847")
       and u32(rom, TRAMP + 4) == s["CM_SoloResetHeap"] and lit(RESET_HEAP | 1) in code("CM_SoloResetHeap"))
    ok("battle end: CFRU's pool word (base FreeResetData_ReturnToOvOrDoEvolutions) -> CM_SoloFinishBattle, which "
       "stores and calls the original", u32(orig, FINISH_POOL) == FREE_RESET and u32(rom, FINISH_POOL) == s["CM_SoloFinishBattle"]
       and lit(FREE_RESET) in code("CM_SoloFinishBattle", 0x220) and lit(0x03004FD4) in code("CM_SoloFinishBattle", 0x220))
    ok("first turn (1 vs 2 fix-up): TryDoEventsBeforeFirstTurn's pool word 0x08013860 (base: CFRU BattleBeginFirstTurn "
       "0x0906FF21, behind `ldr r0,=..; bx r0`) -> CM_SoloBeginFirstTurn, which calls it, hides the second battler "
       "(SetHealthboxSpriteInvisible) and tests the controller-idle flag",
       bytes(orig[o(0x0801385C):o(0x0801385C) + 4]) == bytes.fromhex("00480047") and u32(orig, FIRST_TURN_POOL) == FIRST_TURN
       and u32(rom, FIRST_TURN_POOL) == s["CM_SoloBeginFirstTurn"] and lit(FIRST_TURN) in code("CM_SoloBeginFirstTurn", 0x100)
       and lit(0x08048189 | 1) in code("CM_SoloBeginFirstTurn", 0x100) and lit(0x02023BC8) in code("CM_SoloBeginFirstTurn", 0x100)
       and lit(0x02023D70) in code("CM_SoloBeginFirstTurn", 0x100))
    ok("gift BL (ScriptGiveMon) -> CM_SoloGiftGate -> SendMonToPC / the CM shim; base -> GiveMonToPlayer",
       bl_target(orig, GIFT_BL) == GIVEMON and bl_target(rom, GIFT_BL) == s["CM_SoloGiftGate"] & ~1
       and lit(0x090B6E39) in code("CM_SoloGiftGate", 0xA0) and lit(SHIM_ADDR | 1) in code("CM_SoloGiftGate", 0xA0))
    ok("eggs (2026-12-08): GiveEggFromDaycare's Memcpy literal -> CM_SoloEggCopy (which calls the Memcpy and SendMonToPC); "
       "gScriptCmdTable[0x7A] giveegg (base ScriptGiveEgg's handler) -> CM_SoloGiveEgg (calls it, then boxes the new slot)",
       u32(orig, EGG_POOL) == EGG_MEMCPY and u32(rom, EGG_POOL) == s["CM_SoloEggCopy"]
       and lit(EGG_MEMCPY) in code("CM_SoloEggCopy", 0x100) and lit(0x090B6E39) in code("CM_SoloEggCopy", 0x100)
       and u32(orig, GIVEEGG_CMD) == GIVEEGG and u32(rom, GIVEEGG_CMD) == s["CM_SoloGiveEgg"]
       and lit(df["SOLO_GIVEEGG_ORIG"]) in code("CM_SoloGiveEgg", 0x100) and lit(0x090B6E39) in code("CM_SoloGiveEgg", 0x100))
    ok("catch BL (givecaughtmon) -> CM_SoloCatchGate -> GiveMonToPlayer / the CM shim; base -> GiveMonToPlayer",
       bl_target(orig, CATCH_BL) == GIVEMON and bl_target(rom, CATCH_BL) == s["CM_SoloCatchGate"] & ~1
       and lit(GIVEMON | 1) in code("CM_SoloCatchGate", 0xA0) and lit(SHIM_ADDR | 1) in code("CM_SoloCatchGate", 0xA0))
    hc = code("CM_SoloHasEnoughMons", 0x100)
    ok("gSpecials[0x3D] -> CM_SoloHasEnoughMons (calls the original; knows all four `special 0x3D` script sites, "
       "which are intact)", u32(orig, SPECIAL) == HAS_ENOUGH and u32(rom, SPECIAL) == s["CM_SoloHasEnoughMons"]
       and lit(HAS_ENOUGH) in hc and all(lit(a + 3) in hc or lit(-(a + 3)) in hc for a in DOUBLE_SCRIPTS)
       and all(bytes(rom[o(a):o(a) + 3]) == b"\x25\x3D\x00" for a in DOUBLE_SCRIPTS))
    t = chain_tail(rom)
    ck = d["check"]
    blk = bytes(rom[o(ck):o(ck) + 65])
    codes = [blk[20 * i:20 * i + 20] for i in range(3)]
    ok("console: the alias chain's last goto -> the Solo check (Solo / SOLO / solo, then RR's 'Invalid code.')",
       rom[t] == 5 and struct.unpack_from("<I", rom, t + 1)[0] == ck
       and all(c[0] == 0x0F and c[6:9] == b"\x25\x2d\x01" for c in codes)
       and blk[60] == 5 and struct.unpack_from("<I", blk, 61)[0] == INVALID)
    h = struct.unpack_from("<I", codes[0], 16)[0]
    hb = bytes(rom[o(h):o(h) + 64])
    ok("Solo handler: closemessage; callnative CM_SoloPickerOpen; waitstate; result 1 -> givemon VAR_SOLO Lv5",
       hb[0] == 0x68 and hb[1] == 0x23 and struct.unpack_from("<I", hb, 2)[0] == s["CM_SoloPickerOpen"] and hb[6] == 0x27
       and (b"\x79" + struct.pack("<HBH", VARS[0], 5, 0)) in bytes(rom[o(h):o(h) + 120]))
    # the two result branches (compare 0x800D,1 / 2; goto_if ==) must land on the give and on the refusal message
    j1, j2 = hb.find(b"\x21\x0d\x80\x01\x00\x06\x01"), hb.find(b"\x21\x0d\x80\x02\x00\x06\x01")
    t1 = struct.unpack_from("<I", hb, j1 + 7)[0] if j1 >= 0 else 0
    t2 = struct.unpack_from("<I", hb, j2 + 7)[0] if j2 >= 0 else 0
    ok("Solo handler branches: result 1 -> givemon VAR_SOLO, Lv5; result 2 -> the refusal message",
       j1 >= 0 and j2 >= 0 and 0x08000000 <= t1 < 0x0A000000 and 0x08000000 <= t2 < 0x0A000000
       and bytes(rom[o(t1):o(t1) + 6]) == b"\x79" + struct.pack("<HBH", VARS[0], 5, 0)
       and rom[o(t2)] == 0x0F and struct.unpack_from("<I", rom, o(t2) + 2)[0] == d["t_refused"])
    fam = lambda sp: struct.unpack_from("<H", rom, o(df["SOLO_FAMILY_ADDR"]) + 2 * sp)[0]
    n = df["SOLO_COUNT"]
    nums = struct.unpack_from("<%dH" % n, rom, o(df["SOLO_NUMS_ADDR"]))
    first = struct.unpack_from("<%dH" % (n + 1), rom, o(df["SOLO_FIRST_ADDR"]))
    ents = struct.unpack_from("<%dH" % first[-1], rom, o(df["SOLO_SPECIES_ADDR"]))
    donor = ast.literal_eval((ROOT / "tools/character_mode/rr_pokedex_donor/data.js").read_text())["species"]
    ok("tables: families (Bulbasaur line; Eevee + Leafeon 523; Pikachu + its 15 forms; Pidgey apart), numbers ascending "
       "1..1025 then X001 (Chillet 1375), every donor species listed once except the battle-only forms (Megas: not pickable, "
       "still family)",
       fam(1) == fam(2) == fam(3) != fam(16) and fam(133) == fam(523) and all(fam(x) == fam(25) for x in range(1085, 1100))
       and list(nums) == sorted(set(nums)) and nums[0] == 1 and nums[1024] == 1025 and nums[-1] == 2001
       and ents[first[-2]:] == (1375,) and sorted(ents) == sorted(k for k, v in donor.items() if v.get("dexID", 0) > 0 and k < 1376
                                   and (k == v["dexID"] or not cfru_solo.battle_only(v.get("key") or v["name"])))
       and 870 not in ents and 869 in [x for x in range(1376) if fam(x) == fam(1)]
       and ents[first[nums.index(25)]] == 25 and first[nums.index(25) + 1] - first[nums.index(25)] == 16)
    sc = bytes(rom[o(SURE_CATCH):o(SURE_CATCH) + 0x200])
    ok("catch odds: sure_catch's CM_CatchOdds reads VAR_SOLO 0x51F8 (every wild catch sure in Solo)", lit(VARS[0]) in sc
       or (struct.pack("<H", VARS[0]) in sc))
    ok("state vars: VAR_SOLO 0x51F8 + copy pointer 0x51F9 / 0x51EC in the defines and in the code",
       (df["VAR_SOLO"], df["VAR_SOLO_HI"], df["VAR_SOLO_LO"]) == VARS
       and all(lit(v) in bytes(rom[o(SOLO_ADDR):o(SOLO_ADDR) + rep["code_bytes"]]) for v in VARS))
    ok("the Solo window holds only the code + data (the rest of 0x08CA0000..0x08CC0000 still blank)",
       all(x == 0xFF for x in rom[o(SOLO_ADDR) + rep["code_bytes"]:o(0x08CA4000)])
       and all(x == 0xFF for x in rom[o(0x08CA4000) + rep["data_bytes"]:o(SOLO_END)]))
    ns = ROOT / "build" / "radicalred_cm_nosolo.gba"
    if ns.exists():
        c = ns.read_bytes()
        allowed = [(o(SOLO_ADDR), o(SOLO_END)), (o(TRAMP), o(TRAMP) + 8), (o(RESET_BL), o(RESET_BL) + 4),
                   (o(FINISH_POOL), o(FINISH_POOL) + 4), (o(FIRST_TURN_POOL), o(FIRST_TURN_POOL) + 4), (o(SPECIAL), o(SPECIAL) + 4), (o(GIFT_BL), o(GIFT_BL) + 4), (o(EGG_POOL), o(EGG_POOL) + 4), (o(GIVEEGG_CMD), o(GIVEEGG_CMD) + 4),
                   (o(CATCH_BL), o(CATCH_BL) + 4), (o(SURE_CATCH), o(SURE_CATCH) + 0x800), (chain_tail(rom), chain_tail(rom) + 5),
                   (o(0x0907D552), o(0x0907D556)), (o(0x0907D0F2), o(0x0907D0F6))]   # the catch unit's two BLs (it grew)
        # the Legacy move-effects tier (2026-11-30) is newer than Solo: CM_NO_SOLO drops it too, so its bytes differ as well
        # (tools/tests/check_effects.py pins them against the CM_NO_LEGACY_EFFECTS build)
        import json as _j
        _ef = ROOT / "tools" / "character_mode" / "legacy_effects.json"
        if _ef.exists():
            _mv = 0x091521D0 - 0x08000000
            for _c in _j.loads(_ef.read_text())["rows"]:
                _b = _mv + 12 * _c["hack_move_id"] + {"effect": 0, "type": 2, "chance": 5}[_c["field"]]
                allowed.append((_b, _b + 1))
        # behaviour cards round 3 (2026-12-10) is newer than Solo too: CM_NO_SOLO drops it (check_behaviour pins its edits
        # as shipping vs CM_NO_BEH3)
        for _e in _j.loads((ROOT / "tools" / "character_mode" / "behaviour_cards.json").read_text())["edits"]:
            if _e.get("round") in (3, 4, 5):   # rounds 4 (2026-12-11) and 5 (2026-12-21) too
                allowed.append((o(int(_e["addr"], 16)), o(int(_e["addr"], 16)) + len(_e["to"]) // 2))
        stray = [i for i in range(len(c)) if c[i] != rom[i] and not any(x <= i < y for x, y in allowed)][:5]
        ok("the shipping ROM differs from the CM_NO_SOLO build only in Solo's bytes (window, trampoline, 2 BLs, pool word, "
           "special, chain tail, the catch unit and its two BLs)", not stray and len(c) == len(rom))
    else:
        ok("the CM_NO_SOLO build exists (build it: CM_NO_SOLO=1 python3 tools/inject_character_mode.py)", False)
    return out


def main():
    a = sys.argv[1:]
    rom_path = Path(a[a.index("--rom") + 1]) if "--rom" in a else ROOT / "build" / "radicalred_cm.gba"
    orig = ROM_IN.read_bytes()
    if "--control" in a:
        c = Path(a[a.index("--control") + 1]).read_bytes()
        same = all(c[o(x):o(x) + 4] == orig[o(x):o(x) + 4] for x in (RESET_BL, FINISH_POOL, FIRST_TURN_POOL, SPECIAL, EGG_POOL, GIVEEGG_CMD)) \
            and all(v == 0xFF for v in c[o(SOLO_ADDR):o(SOLO_END)])
        print(("PASS" if same else "FAIL") + " control build carries no Solo patch")
        return 0 if same else 1
    rom = playerart_off(rom_path.read_bytes())
    rep = report()
    if "--tamper" not in a:
        res = checks(rom, orig, rep)
        for n, k in res:
            print(("PASS " if k else "FAIL ") + n)
        bad = [n for n, k in res if not k]
        print(f"{len(res) - len(bad)}/{len(res)} checks (want {EXPECT_CHECKS})")
        return 0 if not bad and len(res) == EXPECT_CHECKS else 1
    s = {k: int(v, 16) for k, v in rep["syms"].items()}
    df = {k: int(v, 16) for k, v in rep["defs"].items()}
    rev = lambda adr, n=4: (lambda r: r.__setitem__(slice(o(adr), o(adr) + n), orig[o(adr):o(adr) + n]))
    tampers = {
        "ResetHeap BL restored": rev(RESET_BL),
        "trampoline target off by 4": lambda r: struct.pack_into("<I", r, o(TRAMP) + 4, s["CM_SoloResetHeap"] + 4),
        "battle-end pool word restored": rev(FINISH_POOL),
        "first-turn pool word restored": rev(FIRST_TURN_POOL),
        "first-turn pool word off by 4": lambda r: struct.pack_into("<I", r, o(FIRST_TURN_POOL), s["CM_SoloBeginFirstTurn"] + 4),
        "gift BL back to GiveMonToPlayer": rev(GIFT_BL),
        "catch BL onto the gift gate": lambda r: r.__setitem__(slice(o(CATCH_BL), o(CATCH_BL) + 4), bl(CATCH_BL, s["CM_SoloGiftGate"] & ~1)),
        "gSpecials[0x3D] restored": rev(SPECIAL),
        "Daycare egg Memcpy literal restored (the egg joins the party)": rev(EGG_POOL),
        "giveegg's command word restored (a scripted egg joins the party)": rev(GIVEEGG_CMD),
        "chain tail back to Invalid code": lambda r: r.__setitem__(slice(chain_tail(r), chain_tail(r) + 5), b"\x05" + struct.pack("<I", INVALID)),
        "Leafeon cut off Eevee's family": lambda r: struct.pack_into("<H", r, o(df["SOLO_FAMILY_ADDR"]) + 2 * 523, 523),
        "two numbers swapped": lambda r: r.__setitem__(slice(o(df["SOLO_NUMS_ADDR"]), o(df["SOLO_NUMS_ADDR"]) + 4),
                                                       bytes(r[o(df["SOLO_NUMS_ADDR"]) + 2:o(df["SOLO_NUMS_ADDR"]) + 4]) + bytes(r[o(df["SOLO_NUMS_ADDR"]):o(df["SOLO_NUMS_ADDR"]) + 2])),
        "givemon level 50": lambda r: r.__setitem__(o(struct.unpack_from("<I", r, o(int(rep["data"]["check"], 16)) + 16)[0]) + bytes(
            r[o(struct.unpack_from("<I", r, o(int(rep["data"]["check"], 16)) + 16)[0]):][:120]).find(b"\x79" + struct.pack("<H", VARS[0])) + 3, 50),
        "handler result-1 jump off by one": lambda r: struct.pack_into("<I", r, o(struct.unpack_from("<I", r, o(int(rep["data"]["check"], 16)) + 16)[0]) + 15,
                                                                         struct.unpack_from("<I", r, o(struct.unpack_from("<I", r, o(int(rep["data"]["check"], 16)) + 16)[0]) + 15)[0] + 1),
        "a stray byte in the window": lambda r: r.__setitem__(o(SOLO_END) - 16, 0),
    }
    missed = 0
    for n, f in tampers.items():
        r = bytearray(rom)
        f(r)
        try:
            caught = any(not k for _, k in checks(r, orig, rep))
        except Exception:
            caught = True
        print(("caught " if caught else "MISSED ") + n)
        missed += not caught
    print(f"negative controls: {len(tampers) - missed}/{len(tampers)}")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())

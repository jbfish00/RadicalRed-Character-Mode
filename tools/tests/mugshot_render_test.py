#!/usr/bin/env python3
"""Live render test for the character mugshot (Phase 3 render surface).

The other layers prove the data is correct and the bytecode is well-formed.
This one proves something is actually on screen: it boots the real ROM in
mgba-headless, runs a real selection handler through the real script
interpreter, and then walks gSprites looking for a sprite whose template
pointer is our own. Pass/fail is that memory assertion -- the screenshots it
leaves in /tmp are evidence for a human, not the test.

Characters are chosen to cover the cases that fail differently:
  - three different donor sets, so a hardcoded "always draws the same art" bug
    cannot pass
  - one character with no staged front pic, which must render nothing and still
    complete the selection normally

Prerequisites (both built automatically if missing):
  build/radicalred_cm.gba        python3 tools/inject_character_mode.py
  /tmp/rr_ss_bedroom.ss          mk_checkpoint_bedroom.lua on the test ROM

Run: python3 tools/tests/mugshot_render_test.py
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cm_tally import assert_cases

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
MGBA = Path(os.environ.get("MGBA_HEADLESS") or
            ROOT / "tools" / "mgba_src" / "build" / "mgba-headless")
TEST_ROM = BUILD / "radicalred_cm_mugshot_test.gba"
STATE = Path("/tmp/rr_ss_bedroom.ss")

# (character name, has staged front pic). Names, not indices: indices shift
# every time the roster changes, and a stale index would silently test the
# wrong character rather than erroring.
# (name, has_front_pic, expected_assertions)
#
# ⭐ The assertion count is declared, not observed. It reaches the script as
# CM_EXPECT_CHECKS and H.finish() fails the run on a mismatch or on zero
# (../game_plans/rowe_parity.md §1): until 2026-08-20 the harness emitted
# RESULT: PASS whenever nothing had FAILED, and this runner reads only that
# line -- so a case that mis-navigated and checked nothing was indistinguishable
# from one that rendered correctly.
#
# 8 vs 11 is not arbitrary: the three extra checks (mugshot x, mugshot y, and
# the re-selection palette slot) are all inside `if EXPECT_SPRITE` blocks, so a
# character with no art staged genuinely runs three fewer. Pinning them
# separately is what makes "Ash draws nothing, cleanly" a real claim rather
# than a run that quietly skipped most of the test.
CASES = [
    ("Red", True, 11),      # rogue/     -- the reference case
    ("Jessie", True, 11),   # pokesho/   -- a different donor set entirely
    ("Cynthia", True, 11),  # rogue/     -- far down the table, not index 0
    ("Ash", True, 11),      # cm2026/    -- the pictures added 2026-12-23
    ("Ash", False, 8),      # the same row blanked in the test ROM -> must draw nothing, cleanly (every offered
                            # character has a picture since 2026-12-23, so the case is made, not found)
]

# How many CASES this runner must execute. A deliberate LITERAL (see
# cm_tally.assert_cases): each case's assertion count is pinned inside the Lua,
# but nothing pinned the case LIST, so deleting a row turned "4/4 rendered" into
# "3/3 rendered", exit 0 (2026-09-28).
EXPECT_CASES = 5


def sh(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def template_addr():
    """sMugshotTemplate's ROM address, read from the linked ELF."""
    out = sh(["arm-none-eabi-nm", str(BUILD / "character_sprite.elf")]).stdout
    m = re.search(r"^([0-9a-f]+) [tT] sMugshotTemplate$", out, re.M)
    assert m, f"sMugshotTemplate not in the ELF:\n{out}"
    return int(m.group(1), 16)


def main():
    # ⚠️ Exit 2, not 0. A layer that could not run has not passed; this used to
    # print SKIP and exit 0, which reads as green to anything that checks $?.
    if not MGBA.is_file():
        print(f"COULD NOT RUN: mgba-headless not found at {MGBA} -- build it with "
              "'sh tools/build_mgba.sh', or set MGBA_HEADLESS")
        return 2
    if not (BUILD / "radicalred_cm.gba").is_file():
        print("building ROM first...")
        sh([sys.executable, "tools/inject_character_mode.py"], check=True)

    manifest = json.loads((ROOT / "tools" / "character_mode" /
                           "characters_manifest.json").read_text())["characters"]
    chars = [c["character"] for c in manifest]
    tmpl = template_addr()
    print(f"sMugshotTemplate @ {tmpl:#x}")

    failures = []
    ran = 0
    for name, expect_sprite, expect_checks in CASES:
        ran += 1
        assert name in chars, f"{name} is no longer in the roster -- update CASES"
        idx = chars.index(name)
        assert not manifest[idx].get("hidden"), \
            f"{name} is now hidden below the threshold and has no handler -- update CASES"
        # The fixture builder takes the NAME and resolves the chain slot itself;
        # the chain skips hidden characters, so slot != table index.
        sh([sys.executable, "tools/tests/build_mugshot_testrom.py", name]).check_returncode()
        if not expect_sprite:
            from verify_artifacts import CM_SPRITE_PTRS_ADDR
            d = bytearray(TEST_ROM.read_bytes())
            at = CM_SPRITE_PTRS_ADDR - 0x08000000 + 8 * idx
            assert d[at:at + 8] != bytes(8), "the row was already empty"
            d[at:at + 8] = bytes(8)
            TEST_ROM.write_bytes(d)

        if not STATE.is_file():
            print("making the bedroom checkpoint (this drives the whole intro)...")
            sh([str(MGBA), "--script", "tools/mgba_scripts/mk_checkpoint_bedroom.lua",
                str(TEST_ROM)], timeout=900)
            assert STATE.is_file(), "checkpoint script did not produce the savestate"

        env = dict(os.environ,
                   CM_TEMPLATE_ADDR=hex(tmpl),
                   CM_CHAR_ID=str(idx + 1),
                   CM_EXPECT_SPRITE="1" if expect_sprite else "0",
                   CM_EXPECT_CHECKS=str(expect_checks),
                   CM_SHOT_PREFIX=f"/tmp/rr_mugshot_{name.lower()}{'' if expect_sprite else '_noart'}")
        r = subprocess.run([str(MGBA), "--script", "tools/mgba_scripts/mugshot_shot.lua",
                            str(TEST_ROM)], cwd=ROOT, capture_output=True, text=True,
                           env=env, timeout=600)
        log = [l.split("HARNESS ", 1)[1] for l in r.stdout.splitlines() if "HARNESS " in l]
        ok = any(l.startswith("RESULT: PASS") for l in log)
        # Report the tally here too. H.finish() already fails the run on a
        # mismatch, but reading it back gives the failure a name instead of a
        # bare "did not render as expected".
        tally = next((l for l in log if l.startswith("PASSED ")), "PASSED ?")
        art = "with art" if expect_sprite else "no art staged"
        print(f"\n=== {name} (index {idx}, {art}, expect {expect_checks} checks) ===")
        print(f"  {tally}")
        for l in log:
            if l.startswith(("PASS", "FAIL", "mugshot OBJ")):
                print("  " + l)
        if not ok:
            failures.append(name)
            print("  " + "\n  ".join(l for l in log if l.startswith("FAIL")) or "  no RESULT line")

    print(f"\n{ran - len(failures)}/{ran} characters rendered as expected")
    if failures:
        print("FAILURES: " + ", ".join(failures))
    if assert_cases(ran, EXPECT_CASES, "mugshot_render_test"):
        return 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

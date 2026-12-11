#!/bin/sh
# LIVE layer (behaviour cards round 3, 2026-12-11): the EXP-rate test battle (Pikachu L10 vs a wild Magikarp L2, from the
# bedroom console, tools/tests/build_exprate_testrom.py) with the lead's move 1 forced to Disable / Taunt / Encore and the
# RNG seeded at battle start; tools/mgba_scripts/cm_behaviour_cards_test.lua reads the wild Magikarp's timer nibble in
# gDisableStructs[1] once the move lands. Shipping (Gen IV): Disable 4-7, Taunt 4-6 (3-5 turns), Encore 4-8, from Random;
# the CM_NO_BEH3 build (build/radicalred_cm_nobeh3.gba, the round-3 control) keeps CFRU's fixed 4 / 4 / 3. The pinned seeds
# below give a value the control can't (7 / 6 / 8), so each control case asked for the shipping value must FAIL.
set -e
cd "$(dirname "$0")/../.."
MGBA="${MGBA_HEADLESS:-tools/mgba_src/build/mgba-headless}"
[ -x "$MGBA" ] || { echo "no headless mGBA at $MGBA"; exit 2; }
[ -f build/radicalred_cm.gba ] || { echo "build first: python3 tools/inject_character_mode.py"; exit 1; }
[ -f build/radicalred_cm_nobeh3.gba ] || { echo "build the control first: CM_NO_BEH3=1 python3 tools/inject_character_mode.py"; exit 1; }
python3 tools/tests/build_exprate_testrom.py on >/dev/null
python3 - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, "tools/tests")
sys.argv = ["build_exprate_testrom.py", "on"]
import build_exprate_testrom as b
b.SRC = b.BUILD / "radicalred_cm_nobeh3.gba"          # same test script on the round-3 control
out = b.BUILD / "radicalred_cm_exprate_on.gba"
keep = out.read_bytes()
b.main()
(b.BUILD / "radicalred_cm_exprate_nobeh3.gba").write_bytes(out.read_bytes())
out.write_bytes(keep)
PY
# one bedroom checkpoint (the card bytes are battle-only, so the control ROM loads the same state)
ss=/tmp/rr_bc_on.ss; sav=/tmp/rr_bc_on.sav
if [ ! -f "$ss" ]; then
    cp "rom/radicalred 4.1.sav" "$sav"
    CHECKPOINT_OUT=$ss CHECKPOINT_SAV=$sav timeout 1200 "$MGBA" \
        --script tools/mgba_scripts/mk_checkpoint_bedroom.lua build/radicalred_cm_exprate_on.gba > /tmp/rr_bc_ckpt.log 2>&1 || true
fi
[ -f "$ss" ] || { echo "  FAIL no bedroom checkpoint (/tmp/rr_bc_ckpt.log)"; exit 1; }
EXPECT_CASES=9
pass=0; fail=0
run_case() {  # rom-tag case seed want label
    log=/tmp/rr_bc_$5.log
    env CASE=$2 SEED=$3 WANT_TIMER=$4 CM_EXPECT_CHECKS=3 timeout 300 "$MGBA" \
        --script tools/mgba_scripts/cm_behaviour_cards_test.lua -t "$ss" build/radicalred_cm_exprate_$1.gba > "$log" 2>&1 || true
    grep -ao "TIMER [a-z]* [0-9]*" "$log" | head -1 | sed "s/^/  $5: /"
    grep -aq "HARNESS RESULT: PASS" "$log"
}
ok() { echo "[PASS] $1"; pass=$((pass+1)); }
bad() { echo "[FAIL] $1"; fail=$((fail+1)); }
for c in "disable 2 7 4" "taunt 4 6 4" "encore 2 8 3"; do
    set -- $c
    if run_case on $1 $2 $3 $1; then ok "$1: timer $3 (seed $2, Gen IV range)"; else bad "$1 (/tmp/rr_bc_$1.log)"; fi
    if run_case nobeh3 $1 $2 $4 $1_ctl; then ok "control: $1 keeps CFRU's $4"; else bad "control $1 (/tmp/rr_bc_$1_ctl.log)"; fi
    if run_case nobeh3 $1 $2 $3 $1_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH3 ROM gave $1 $3"; else ok "negative control: CM_NO_BEH3 asked for $1 $3 fails (want FAIL)"; fi
done
echo "behaviour cards live: $pass passed, $fail failed (want $EXPECT_CASES)"
[ "$fail" -eq 0 ] && [ $((pass+fail)) -eq "$EXPECT_CASES" ]

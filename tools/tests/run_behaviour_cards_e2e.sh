#!/bin/sh
# LIVE layer (behaviour cards rounds 3-5, 2026-12-11 / 2026-12-21): the EXP-rate test battle (Pikachu L10 vs a wild Magikarp L2, from the
# bedroom console, tools/tests/build_exprate_testrom.py) with the lead's move 1 forced to Disable / Taunt / Encore and the
# RNG seeded at battle start; tools/mgba_scripts/cm_behaviour_cards_test.lua reads the wild Magikarp's timer nibble in
# gDisableStructs[1] once the move lands. Shipping (Gen IV): Disable 4-7, Taunt 4-6 (3-5 turns), Encore 4-8, from Random;
# the CM_NO_BEH3 build (build/radicalred_cm_nobeh3.gba, the round-3 control) keeps CFRU's fixed 4 / 4 / 3. The pinned seeds
# below give a value the control can't (7 / 6 / 8), so each control case asked for the shipping value must FAIL.
# Round 4 (2026-12-11) against build/radicalred_cm_nobeh4.gba (the round-4 control): Anger Point (Gen IV) maxes Attack
# when a crit hits its Substitute (shipping 12, control 6; a plain crit maxes it on the control too, the probe's own
# sanity check); Sticky Hold (Gen III-IV) keeps the item when Thief KOs the holder (shipping 13 = Potion kept, control 0).
set -e
cd "$(dirname "$0")/../.."
MGBA="${MGBA_HEADLESS:-tools/mgba_src/build/mgba-headless}"
[ -x "$MGBA" ] || { echo "no headless mGBA at $MGBA"; exit 2; }
[ -f build/radicalred_cm.gba ] || { echo "build first: python3 tools/inject_character_mode.py"; exit 1; }
[ -f build/radicalred_cm_nobeh3.gba ] || { echo "build the control first: CM_NO_BEH3=1 python3 tools/inject_character_mode.py"; exit 1; }
[ -f build/radicalred_cm_nobeh4.gba ] || { echo "build the control first: CM_NO_BEH4=1 python3 tools/inject_character_mode.py"; exit 1; }
[ -f build/radicalred_cm_nobeh5.gba ] || { echo "build the control first: CM_NO_BEH5=1 python3 tools/inject_character_mode.py"; exit 1; }
python3 tools/tests/build_exprate_testrom.py on >/dev/null
python3 - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, "tools/tests")
sys.argv = ["build_exprate_testrom.py", "on"]
import build_exprate_testrom as b
out = b.BUILD / "radicalred_cm_exprate_on.gba"
keep = out.read_bytes()
for tag in ("nobeh3", "nobeh4", "nobeh5"):              # same test script on the round-3 / -4 / -5 controls
    b.SRC = b.BUILD / ("radicalred_cm_%s.gba" % tag)
    b.main()
    (b.BUILD / ("radicalred_cm_exprate_%s.gba" % tag)).write_bytes(out.read_bytes())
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
EXPECT_CASES=24
pass=0; fail=0
run_case() {  # rom-tag case seed want label [extra env]
    log=/tmp/rr_bc_$5.log
    env CASE=$2 SEED=$3 WANT_VALUE=$4 CM_EXPECT_CHECKS=3 $6 timeout 300 "$MGBA" \
        --script tools/mgba_scripts/cm_behaviour_cards_test.lua -t "$ss" build/radicalred_cm_exprate_$1.gba > "$log" 2>&1 || true
    grep -aoE "(TIMER [a-z]* [0-9]*|ANGER atk stage [0-9]*|STICKY wild item [0-9]*|MAGICPARA moves [0-9]*|MAGICTSPK poisoned [0-9]*|THRASH confused [0-9]*|EXPLOSION fainted [0-9]*|BRICK reflect [0-9]*|ILLUM acc stage [0-9]*|ILLUM misses [0-9]*|FLEE escaped [0-9]*)" "$log" | head -1 | sed "s/^/  $5: /"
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
if run_case on anger 1 12 anger; then ok "Anger Point: a crit on its Substitute maxes Attack (12)"; else bad "anger (/tmp/rr_bc_anger.log)"; fi
if run_case nobeh4 anger 1 6 anger_ctl; then ok "control: Anger Point stays at 6 behind a Substitute"; else bad "control anger (/tmp/rr_bc_anger_ctl.log)"; fi
if run_case nobeh4 anger 1 12 anger_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH4 ROM maxed Attack behind a Substitute"; else ok "negative control: CM_NO_BEH4 asked for 12 fails (want FAIL)"; fi
if run_case nobeh4 anger 1 12 anger_plain NOSUB=1; then ok "probe sanity: a plain crit maxes Anger Point on the control too"; else bad "probe sanity (/tmp/rr_bc_anger_plain.log)"; fi
if run_case on sticky 1 13 sticky; then ok "Sticky Hold: the fainted holder keeps its Potion (13)"; else bad "sticky (/tmp/rr_bc_sticky.log)"; fi
if run_case nobeh4 sticky 1 0 sticky_ctl; then ok "control: Thief takes it from the fainted holder (0)"; else bad "control sticky (/tmp/rr_bc_sticky_ctl.log)"; fi
if run_case nobeh4 sticky 1 13 sticky_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH4 ROM kept the item"; else ok "negative control: CM_NO_BEH4 asked for 13 fails (want FAIL)"; fi
# round 5 (2026-12-21) against build/radicalred_cm_nobeh5.gba (the round-4 release). Magic Guard (Gen IV): a paralysed
# Magic Guard lead acts on every turn; Toxic Spikes don't poison a Magic Guard switch-in.
if run_case on magicpara 1 17 magicpara; then ok "Magic Guard: a paralysed lead is never fully paralysed (17 of 17 turns act)"; else bad "magicpara (/tmp/rr_bc_magicpara.log)"; fi
if run_case nobeh5 magicpara 1 14 magicpara_ctl; then ok "control: CM_NO_BEH5 loses turns to full paralysis (14)"; else bad "control magicpara (/tmp/rr_bc_magicpara_ctl.log)"; fi
if run_case on magicpara 1 14 magicpara_plain ABIL=1; then ok "probe sanity: a paralysed Stench lead loses turns on the shipping ROM (14)"; else bad "magicpara sanity (/tmp/rr_bc_magicpara_plain.log)"; fi
if run_case nobeh5 magicpara 1 17 magicpara_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM never lost a turn"; else ok "negative control: CM_NO_BEH5 asked for 17 fails (want FAIL)"; fi
if run_case on magictspk 1 0 magictspk; then ok "Magic Guard: Toxic Spikes do not poison it (0)"; else bad "magictspk (/tmp/rr_bc_magictspk.log)"; fi
if run_case nobeh5 magictspk 1 1 magictspk_ctl; then ok "control: CM_NO_BEH5 poisons a Magic Guard switch-in (1)"; else bad "control magictspk (/tmp/rr_bc_magictspk_ctl.log)"; fi
if run_case on magictspk 1 1 magictspk_plain ABIL=1; then ok "probe sanity: Toxic Spikes still poison a Stench switch-in on the shipping ROM (1)"; else bad "magictspk sanity (/tmp/rr_bc_magictspk_plain.log)"; fi
if run_case nobeh5 magictspk 1 0 magictspk_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM spared a Magic Guard switch-in"; else ok "negative control: CM_NO_BEH5 asked for 0 fails (want FAIL)"; fi
echo "behaviour cards live: $pass passed, $fail failed (want $EXPECT_CASES)"
[ "$fail" -eq 0 ] && [ $((pass+fail)) -eq "$EXPECT_CASES" ]

#!/bin/bash
# LIVE layer: Solo Mode (2026-11-30; src/solo_mode.c, tools/tests/check_solo.py for the static side).
# Test ROMs from tools/tests/build_solo_testrom.py, run from the bedroom checkpoint (/tmp/rr_ss_bedroom.ss).
# Every scene runs with Solo on and again with Solo off (--off, the control); the evolution remap also against the
# CM_SOLO_OLD_EVO build, where the WRONG party slot evolves. The picker scene drives the real picker (No. 026 ->
# form list -> its second entry) and the refusal (a Pokemon already in the party).
set -u
cd "$(dirname "$0")/../.."
MGBA="${MGBA_HEADLESS:-tools/mgba_src/build/mgba-headless}"
SCRIPT=tools/mgba_scripts/cm_solo_test.lua
STATE=/tmp/rr_ss_bedroom.ss
[ -x "$MGBA" ] || { echo "no headless mGBA at $MGBA -- build it with 'sh tools/build_mgba.sh'"; exit 2; }
[ -f "$STATE" ] || { echo "no bedroom checkpoint $STATE: run tools/tests/run_sure_catch_e2e.sh once (it makes it)"; exit 2; }
[ -f build/radicalred_cm.gba ] && [ -f build/solo_report.json ] || { echo "build first: python3 tools/inject_character_mode.py"; exit 2; }
CM_SOLO_OLD_EVO=1 python3 tools/inject_character_mode.py > /tmp/rr_solo_oldevo_build.log 2>&1 || { echo "old-evo control build failed"; exit 2; }
CM_SOLO_OLD_TWO=1 python3 tools/inject_character_mode.py > /tmp/rr_solo_oldtwo_build.log 2>&1 || { echo "old-two control build failed"; exit 2; }
cp build/radicalred_cm.gba build/radicalred_cm_solo_oldtwo.gba
CM_NO_SOLO=1 python3 tools/inject_character_mode.py > /tmp/rr_solo_nosolo_build.log 2>&1 || { echo "no-Solo control build failed"; exit 2; }
python3 tools/inject_character_mode.py > /tmp/rr_solo_build.log 2>&1 || { echo "build failed"; exit 2; }   # the release LAST (build/*.bin)
ALOLA=$(python3 -I -c "
import json,struct;r=json.load(open('build/solo_report.json'));d={k:int(v,16) for k,v in r['defs'].items()}
b=open('build/radicalred_cm.gba','rb').read();o=lambda a:a-0x08000000;n=d['SOLO_COUNT']
nums=struct.unpack_from('<%dH'%n,b,o(d['SOLO_NUMS_ADDR']));first=struct.unpack_from('<%dH'%(n+1),b,o(d['SOLO_FIRST_ADDR']))
i=nums.index(26);print(struct.unpack_from('<H',b,o(d['SOLO_SPECIES_ADDR'])+2*(first[i]+1))[0])")
fail=0; runs=0
one() {  # name rom checks env...
    local name=$1 rom=$2 n=$3; shift 3
    runs=$((runs+1)); local log=/tmp/rr_solo_$name.log
    env "$@" MGBA_HEADLESS_DEBUGGER=1 CM_EXPECT_CHECKS=$n timeout 600 "$MGBA" --script "$SCRIPT" -t "$STATE" "$rom" > "$log" 2>&1
    if grep -aq "HARNESS RESULT: PASS" "$log"; then echo "[PASS] $name"; else echo "[FAIL] $name (see $log)"; fail=1; fi
}
export PICKER_OPEN=$(python3 -I -c "import json;print(json.load(open('build/solo_report.json'))['syms']['CM_SoloPickerOpen'])")
B() { python3 tools/tests/build_solo_testrom.py "$@" | tail -1; }
one pick_on     "$(B pick)"   3 MODE=pick SOLO_ON=1 KEYS=RIGHT,RIGHT,UP,UP,UP,UP,UP,A,DOWN,A EXPECT_SPECIES=$ALOLA
one pick_refuse "$(B pick)"   2 MODE=pick SOLO_ON=1 KEYS=A PREFILL=1
for m in battle catch gift double; do
    case $m in battle) n1=6; n0=5;; catch) n1=2; n0=1;; gift) n1=1; n0=1;; double) n1=3; n0=1;; esac
    one ${m}_on  "$(B $m)"        $n1 MODE=$m SOLO_ON=1
    one ${m}_off "$(B $m --off)"  $n0 MODE=$m SOLO_ON=0
done
# gifts to the PC (2026-12-08): a scripted egg, and the Daycare egg's Memcpy literal -> CM_SoloEggCopy through a test stub
one egg_on      "$(B egg)"           1 MODE=egg SOLO_ON=1
one egg_off     "$(B egg --off)"     1 MODE=egg SOLO_ON=0
one eggcopy_on  "$(B eggcopy)"       1 MODE=eggcopy SOLO_ON=1
one eggcopy_off "$(B eggcopy --off)" 1 MODE=eggcopy SOLO_ON=0
# (No wild-double layer: CFRU's two-mon setwildbattle + dowildbattle starts a SINGLE in RR even with Solo off and two
# Pokemon able to fight, measured 2026-11-30, so it could not tell Solo's effect apart. build_solo_testrom.py keeps the
# scene as `wilddouble` for a future double-wild source.)
# whiteout (2026-12-20): [Bulbasaur Lv5, Pidgey Lv10], Solo = Bulbasaur, wild Mewtwo: the family-only battle party is lost
# although Pidgey lives, and the whiteout heals everyone; Solo off: Pidgey switches in, no whiteout
one white_on    "$(B white)"         5 MODE=white SOLO_ON=1
one white_off   "$(B white --off)"   5 MODE=white SOLO_ON=0
one evo_on      "$(B evo)"     3 MODE=evo SOLO_ON=1
one evo_oldevo  "$(B evo --src build/radicalred_cm_solo_oldevo.gba)" 3 MODE=evo SOLO_ON=1 OLD_EVO=1
# A forced two-opponent double (trainerbattle 0xB, CFRU) with ONE family mon (Solo = Bulbasaur): a 1-vs-2 double (user
# 2026-12-07). Slot 1 of the battle party is a fainted clone (HP 0) that CM_SoloBeginFirstTurn hides; the real party
# comes back whole (the clone must NOT be merged: CM_SoloFinishBattle's wild-catch loop starts past it). two_alone: CFRU
# itself makes it a single when only one mon is viable (flags 0x0c), measured 2026-12-08. The old-two control (the
# shipped early return, whole party fights) must FAIL.
one two_on     "$(B two)"            12 MODE=two SOLO_ON=1
one two_alone  "$(B two --alone)"    11 MODE=two SOLO_ON=1 ALONE=1
one two_off    "$(B two --off)"      11 MODE=two SOLO_ON=0
runs=$((runs+1)); OLDTWO="$(B two --src build/radicalred_cm_solo_oldtwo.gba)"
env MODE=two SOLO_ON=1 MGBA_HEADLESS_DEBUGGER=1 CM_EXPECT_CHECKS=12 timeout 600 "$MGBA" --script "$SCRIPT" -t "$STATE" "$OLDTWO" > /tmp/rr_solo_two_oldtwo.log 2>&1
if grep -aq "HARNESS RESULT: FAIL" /tmp/rr_solo_two_oldtwo.log && grep -aq "FAIL battle lead" /tmp/rr_solo_two_oldtwo.log; then echo "[PASS] two_oldtwo NEGATIVE CONTROL (the early return fails the lead + clone checks)"; else echo "[FAIL] two_oldtwo control did not fail as it should"; fail=1; fi
echo "solo e2e: $runs runs, $([ $fail = 0 ] && echo 'all pass' || echo 'FAILURES')"
[ $runs = 22 ] && [ $fail = 0 ]

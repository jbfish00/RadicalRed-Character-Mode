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
# Intrepid Sword / Dauntless Shield pin: the party Magikarp's three ability slots (gBaseStats 0x097B98EC + 129*28, +22/23/26)
r = bytearray(keep)
a = 0x097B9908 - 28 + 129 * 28 - 0x08000000
for tag, ab in (("intrepid", 0xEE), ("dauntless", 0xEF)):
    for o in (22, 23, 26):
        r[a + o] = ab
    (b.BUILD / ("radicalred_cm_exprate_%s.gba" % tag)).write_bytes(r)
PY
# one bedroom checkpoint (the card bytes are battle-only, so the control ROM loads the same state)
ss=/tmp/rr_bc_on.ss; sav=/tmp/rr_bc_on.sav
if [ ! -f "$ss" ]; then
    cp "rom/radicalred 4.1.sav" "$sav"
    CHECKPOINT_OUT=$ss CHECKPOINT_SAV=$sav timeout 1200 "$MGBA" \
        --script tools/mgba_scripts/mk_checkpoint_bedroom.lua build/radicalred_cm_exprate_on.gba > /tmp/rr_bc_ckpt.log 2>&1 || true
fi
[ -f "$ss" ] || { echo "  FAIL no bedroom checkpoint (/tmp/rr_bc_ckpt.log)"; exit 1; }
EXPECT_CASES=56
pass=0; fail=0
run_case() {  # rom-tag case seed want label [extra env]
    log=/tmp/rr_bc_$5.log
    env CASE=$2 SEED=$3 WANT_VALUE=$4 CM_EXPECT_CHECKS=3 $6 timeout 300 "$MGBA" \
        --script tools/mgba_scripts/cm_behaviour_cards_test.lua -t "$ss" build/radicalred_cm_exprate_$1.gba > "$log" 2>&1 || true
    grep -aoE "(TIMER [a-z]* [0-9]*|ANGER atk stage [0-9]*|STICKY wild item [0-9]*|MAGICPARA moves [0-9]*|MAGICTSPK poisoned [0-9]*|THRASH confused [0-9]*|EXPLOSION fainted [0-9]*|BRICK reflect [0-9]*|ILLUM acc stage [0-9]*|ILLUM misses [0-9]*|SWITCH trapped [0-9]*|INTREPID second entry stage [0-9]*)" "$log" | head -1 | sed "s/^/  $5: /"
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
# Thrash (Gen III): the lock ends in confusion only for Thrash itself (Petal Dance / Outrage keep it), and a failed last
# turn cancels it. Lead locked into Thrash, last turn misses (the wild is Ghost): shipping 0, control 1.
if run_case on thrash 1 0 thrash; then ok "Thrash: a failed last turn does not confuse (0)"; else bad "thrash (/tmp/rr_bc_thrash.log)"; fi
if run_case nobeh5 thrash 1 1 thrash_ctl; then ok "control: CM_NO_BEH5 confuses after the failed turn (1)"; else bad "control thrash (/tmp/rr_bc_thrash_ctl.log)"; fi
if run_case on thrash 1 1 thrash_plain MOVE=80; then ok "probe sanity: Petal Dance keeps the old rule on the shipping ROM (1)"; else bad "thrash sanity (/tmp/rr_bc_thrash_plain.log)"; fi
if run_case nobeh5 thrash 1 0 thrash_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM spared the Thrash user"; else ok "negative control: CM_NO_BEH5 asked for 0 fails (want FAIL)"; fi
# Explosion / Self-Destruct (Gen I): a user whose blast hits a Substitute does not faint.
if run_case on explosion 1 0 explosion; then ok "Explosion: breaking a Substitute leaves the user standing (0)"; else bad "explosion (/tmp/rr_bc_explosion.log)"; fi
if run_case nobeh5 explosion 1 1 explosion_ctl; then ok "control: CM_NO_BEH5 faints the user (1)"; else bad "control explosion (/tmp/rr_bc_explosion_ctl.log)"; fi
if run_case on explosion 1 1 explosion_plain NOSUB=1; then ok "probe sanity: without a Substitute the user faints on the shipping ROM (1)"; else bad "explosion sanity (/tmp/rr_bc_explosion_plain.log)"; fi
if run_case nobeh5 explosion 1 0 explosion_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 user survived"; else ok "negative control: CM_NO_BEH5 asked for 0 fails (want FAIL)"; fi
# Brick Break (Gen III): it breaks screens even when the target is immune (a Ghost).
if run_case on brick 1 0 brick; then ok "Brick Break: Reflect broken on a Ghost target (0)"; else bad "brick (/tmp/rr_bc_brick.log)"; fi
if run_case nobeh5 brick 1 1 brick_ctl; then ok "control: CM_NO_BEH5 leaves Reflect up (1)"; else bad "control brick (/tmp/rr_bc_brick_ctl.log)"; fi
if run_case nobeh5 brick 1 0 brick_plain NOGHOST=1; then ok "probe sanity: on a non-Ghost the control breaks Reflect too (0)"; else bad "brick sanity (/tmp/rr_bc_brick_plain.log)"; fi
if run_case nobeh5 brick 1 0 brick_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM broke Reflect on a Ghost"; else ok "negative control: CM_NO_BEH5 asked for 0 fails (want FAIL)"; fi
# Illuminate (Gen IX): blocks accuracy drops (Kinesis) and ignores the target's evasion boosts.
if run_case on illumdrop 1 6 illumdrop; then ok "Illuminate: Kinesis cannot lower accuracy (6)"; else bad "illumdrop (/tmp/rr_bc_illumdrop.log)"; fi
if run_case nobeh5 illumdrop 1 2 illumdrop_ctl; then ok "control: CM_NO_BEH5 drops it to 2"; else bad "control illumdrop (/tmp/rr_bc_illumdrop_ctl.log)"; fi
if run_case on illumdrop 1 2 illumdrop_plain ABIL=1; then ok "probe sanity: a Stench lead drops to 2 on the shipping ROM"; else bad "illumdrop sanity (/tmp/rr_bc_illumdrop_plain.log)"; fi
if run_case nobeh5 illumdrop 1 6 illumdrop_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM blocked the drop"; else ok "negative control: CM_NO_BEH5 asked for 6 fails (want FAIL)"; fi
if run_case on illumacc 1 0 illumacc; then ok "Illuminate: +6 evasion ignored, no misses (0)"; else bad "illumacc (/tmp/rr_bc_illumacc.log)"; fi
if run_case nobeh5 illumacc 1 11 illumacc_ctl; then ok "control: CM_NO_BEH5 misses 11 times"; else bad "control illumacc (/tmp/rr_bc_illumacc_ctl.log)"; fi
if run_case on illumacc 1 12 illumacc_plain ABIL=1; then ok "probe sanity: a Stench lead misses 12 times on the shipping ROM"; else bad "illumacc sanity (/tmp/rr_bc_illumacc_plain.log)"; fi
if run_case nobeh5 illumacc 1 0 illumacc_neg; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM never missed"; else ok "negative control: CM_NO_BEH5 asked for 0 fails (want FAIL)"; fi
# Arena Trap / Magnet Pull / Shadow Tag (Gen III): a Ghost-typed (or Shadow Tag) mon is trapped like any other. Seen on
# SWITCHING: Radical Red's RUN check never applies trapping abilities (measured: every TRAP escapes on both ROMs).
if run_case on switch 1 1 switch_shadow TRAP=shadow; then ok "Shadow Tag traps a Shadow Tag lead (1)"; else bad "switch shadow (/tmp/rr_bc_switch_shadow.log)"; fi
if run_case nobeh5 switch 1 0 switch_shadow_ctl TRAP=shadow; then ok "control: CM_NO_BEH5 lets it switch (0)"; else bad "control switch shadow (/tmp/rr_bc_switch_shadow_ctl.log)"; fi
if run_case on switch 1 1 switch_arena TRAP=arena; then ok "Arena Trap traps a Ghost-typed lead (1)"; else bad "switch arena (/tmp/rr_bc_switch_arena.log)"; fi
if run_case nobeh5 switch 1 0 switch_arena_ctl TRAP=arena; then ok "control: CM_NO_BEH5 lets the Ghost switch (0)"; else bad "control switch arena (/tmp/rr_bc_switch_arena_ctl.log)"; fi
if run_case on switch 1 1 switch_plain TRAP=plain; then ok "probe sanity: Shadow Tag traps a plain lead on the shipping ROM (1)"; else bad "switch sanity (/tmp/rr_bc_switch_plain.log)"; fi
if run_case on switch 1 0 switch_meanlook TRAP=meanlook; then ok "sanity (not this card): a Ghost lead still switches out of Mean Look (0)"; else bad "switch meanlook (/tmp/rr_bc_switch_meanlook.log)"; fi
if run_case nobeh5 switch 1 0 switch_meanlook_ctl TRAP=meanlook; then ok "sanity (not this card): same on CM_NO_BEH5 (0)"; else bad "control switch meanlook (/tmp/rr_bc_switch_meanlook_ctl.log)"; fi
if run_case nobeh5 switch 1 1 switch_neg TRAP=shadow; then bad "NEGATIVE CONTROL: the CM_NO_BEH5 ROM trapped a Shadow Tag lead"; else ok "negative control: CM_NO_BEH5 asked for 1 fails (want FAIL)"; fi
# Intrepid Sword / Dauntless Shield: native, every entry (no once-per-battle flag). Second entry of the party Magikarp.
if run_case intrepid intrepid 1 7 intrepid; then ok "Intrepid Sword: +1 Attack on the second entry too (7)"; else bad "intrepid (/tmp/rr_bc_intrepid.log)"; fi
if run_case dauntless intrepid 1 7 dauntless STAT=def; then ok "Dauntless Shield: +1 Defense on the second entry too (7)"; else bad "dauntless (/tmp/rr_bc_dauntless.log)"; fi
if run_case on intrepid 1 6 intrepid_plain; then ok "probe sanity: an unpatched Magikarp stays at 6"; else bad "intrepid sanity (/tmp/rr_bc_intrepid_plain.log)"; fi
if run_case on intrepid 1 7 intrepid_neg; then bad "NEGATIVE CONTROL: the unpatched Magikarp got +1"; else ok "negative control: unpatched asked for 7 fails (want FAIL)"; fi
echo "behaviour cards live: $pass passed, $fail failed (want $EXPECT_CASES)"
[ "$fail" -eq 0 ] && [ $((pass+fail)) -eq "$EXPECT_CASES" ]

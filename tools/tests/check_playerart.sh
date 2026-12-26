#!/bin/bash
# The chosen character on the bike, on the water, fishing, in battle, on the trainer card .. (2026-12-26).
# usage: check_playerart.sh static|live|oldsave [run_live.py options, e.g. --all]
# oldsave: a character chosen, but none of the wardrobe's variables set (a save from before the walking pictures)
# The checks are shared by every GBA hack: tools/player_art/tests/. Control = CM_NO_PLAYERART=1 (the release before).
cd "$(dirname "$0")/../.." || exit 2
M=$1; shift
B=build/radicalred_cm; C=tools/character_mode/characters_manifest.json; P=tools/player_art/tests
[ -f $B.gba ] && [ -f $B.json ] || { echo "build first: python3 tools/inject_character_mode.py"; exit 2; }
if [ ! -e ${B}_noplayerart.gba ] || [ ${B}_noplayerart.gba -ot $B.gba ]; then
  CM_NO_PLAYERART=1 python3 tools/inject_character_mode.py >/dev/null 2>&1 || { echo "control build failed"; exit 1; }
fi
case $M in
  static) python3 $P/static_check.py $B.gba $B.json ${B}_noplayerart.gba $C --tamper;;
  live|oldsave) W=$(python3 -c "
import sys; sys.path.insert(0, 'tools/character_mode')
import rr_ow_player as o; print(o.FRAME_MAP)") || exit 1
    U=; [ $M = oldsave ] && { U=PA_UNWORN=1; set -- --chars 3,16,41,88,154 --work build/playerart_oldsave "$@"; }
    python3 $P/run_live.py $B.gba ${B}_noplayerart.gba $B.json $C --engine cfru --walk "$W" --work "${PA_WORK:-build/playerart_live}" "$@" \
      --env PA_FLAG=0x18FE PA_VAR=0x51FD PA_CREDITS=90 PA_FAMEWAIT=1700 PA_MUGTILES=64 PA_VSBIKE=1 PA_DRAWPIC=0x0907E958 PA_WORN="$PWD/${B}_playerart/worn.lua" PA_BOOT="$PWD/tools/mgba_scripts/playerart_boot.lua" $U;;
  *) echo "usage: check_playerart.sh static|live|oldsave"; exit 2;;
esac

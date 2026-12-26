#!/usr/bin/env python3
"""Pokemon Legacy MOVE EFFECTS tier (user ruling 2026-11-30) in the shipping ROM: ../cfru-kit/tools/cfru_check_effects.py
(control = the CM_NO_LEGACY_EFFECTS build = the previous release, read-back of every row, 4 negative controls).
usage: python3 tools/tests/check_effects.py [rom]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "cfru-kit" / "tools"))
import cfru_check_effects
import tempfile
import check_solo
a = [x for x in sys.argv[1:] if not x.startswith("--")]
with tempfile.NamedTemporaryFile(suffix=".gba") as f:      # without the newer "character on every screen" (check_playerart.sh)
    f.write(check_solo.playerart_off(Path(a[0] if a else ROOT / "build" / "radicalred_cm.gba").read_bytes()))
    f.flush()
    rc = cfru_check_effects.run("radicalred", ROOT, f.name)
sys.exit(rc)

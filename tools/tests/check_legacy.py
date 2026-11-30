#!/usr/bin/env python3
"""Pokemon Legacy pass (2026-11-28) in build/radicalred_cm.gba: ../cfru-kit/tools/cfru_check_legacy.py (control = the
CM_NO_LEGACY build, read-back of every slice row, 9 negative controls). usage: python3 tools/tests/check_legacy.py [rom]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "cfru-kit" / "tools"))
import cfru_check_legacy
a = [x for x in sys.argv[1:] if not x.startswith("--")]
# Solo Mode (2026-11-30) is the newest tier: this tier is checked on the CM_NO_SOLO build (= the shipping ROM minus
# Solo); tools/tests/check_solo.py pins that the shipping ROM differs from it only in Solo's own bytes.
_ns = ROOT / "build" / "radicalred_cm_nosolo.gba"
if not a and (ROOT / "build" / "solo_report.json").exists() and _ns.exists():
    a = [str(_ns)]
sys.exit(cfru_check_legacy.run("radicalred", ROOT, a[0] if a else None))

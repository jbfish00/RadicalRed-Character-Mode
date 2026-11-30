#!/usr/bin/env python3
"""Pokemon Legacy FORM / Mega stat tier (2026-11-29) in the shipping ROM: ../cfru-kit/tools/cfru_check_forms.py (control =
the CM_NO_LEGACY_FORMS build, read-back of every form row, 4 negative controls). usage: python3 tools/tests/check_legacy_forms.py [rom]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "cfru-kit" / "tools"))
import cfru_check_forms
a = [x for x in sys.argv[1:] if not x.startswith("--")]
# Solo Mode (2026-11-30) is the newest tier: this tier is checked on the CM_NO_SOLO build (= the shipping ROM minus
# Solo); tools/tests/check_solo.py pins that the shipping ROM differs from it only in Solo's own bytes.
_ns = ROOT / "build" / "radicalred_cm_nosolo.gba"
if not a and (ROOT / "build" / "solo_report.json").exists() and _ns.exists():
    a = [str(_ns)]
sys.exit(cfru_check_forms.run("radicalred", ROOT, a[0] if a else None))

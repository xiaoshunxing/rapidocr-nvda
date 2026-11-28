#!/usr/bin/env python3
"""Static checks for source translation setup and gettext catalogs."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

from i18n import check  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(check())

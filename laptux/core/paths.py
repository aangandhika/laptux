"""Where things live, both when running from a git checkout and when installed.

`make install` writes `_installed.py` next to this file with absolute paths.
When that file is missing we are running from the source tree.
"""

import os

_PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # laptux/
_SOURCE_ROOT = os.path.dirname(_PKG_DIR)

try:  # pragma: no cover - depends on installation
    from .._installed import DATADIR, LIBEXECDIR, LOCALEDIR  # type: ignore

    INSTALLED = True
except ImportError:
    INSTALLED = False
    LIBEXECDIR = os.path.join(_SOURCE_ROOT, "bin")
    DATADIR = os.path.join(_SOURCE_ROOT, "data")
    LOCALEDIR = os.path.join(_SOURCE_ROOT, "build", "locale")

HELPER = os.path.join(LIBEXECDIR, "laptux-helper")
PO_DIR = os.path.join(DATADIR, "po") if INSTALLED else os.path.join(_SOURCE_ROOT, "po")
ICON_DIR = os.path.join(DATADIR, "icons")
FIXTURE_DIR = (os.path.join(DATADIR, "fixtures") if INSTALLED
               else os.path.join(_SOURCE_ROOT, "tests", "fixtures", "sysfs"))

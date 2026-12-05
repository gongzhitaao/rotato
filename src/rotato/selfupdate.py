"""`rotato self update` — upgrade rotato in place from PyPI.

Supports the documented install method, `uv tool install rotato`.  For any
other install, say how to upgrade instead of guessing.
"""

import pathlib
import shutil
import subprocess
import sys


def _is_uv_tool() -> bool:
    # uv tool environments live at <uv data dir>/tools/<name>/.
    parts = pathlib.Path(sys.prefix).parts
    return len(parts) >= 3 and parts[-2] == "tools" and parts[-3] == "uv"


def run() -> int:
    uv = shutil.which("uv")
    if not (_is_uv_tool() and uv):
        print(
            "rotato: not installed with 'uv tool'; upgrade it with the tool "
            "that installed it (e.g. 'pipx upgrade rotato')",
            file=sys.stderr,
        )
        return 1
    return subprocess.run(
        [uv, "tool", "upgrade", "rotato"], check=False
    ).returncode

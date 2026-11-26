"""Salt okunur git yardımcıları (commit / push yok)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _git(kok: Path, *argv: str) -> str | None:
    if shutil.which("git") is None:
        return None
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.stdout if r.returncode == 0 else None


def son_commit(kok: Path) -> dict[str, str] | None:
    c = _git(kok, "log", "-1", "--format=%h%x09%s%x09%cI")
    if not c or not c.strip():
        return None
    sha, konu, zaman = (c.strip().split("\t") + ["", ""])[:3]
    return {"sha": sha, "konu": konu, "zaman": zaman}


def commitlenmemis(kok: Path) -> list[str]:
    c = _git(kok, "status", "--porcelain", "-uall")
    if not c:
        return []
    yollar = []
    for s in c.splitlines():
        if len(s) > 3:
            y = s[3:].split(" -> ")[-1].strip().strip('"')
            yollar.append(y.replace("\\", "/"))
    return yollar

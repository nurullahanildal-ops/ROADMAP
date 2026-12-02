"""MOT-KOS-70a: iş ağacı yaşam döngüsü (F-0052). Her paralel iş kendi git worktree'sinde koşar: `.yh-is/<kod>`.

- aç: açık dal HEAD'inden yeni dal `yh/is/<KOD>` ve `.yh-is/<kod>` klasörü; içine `.yh-yuva` işareti yazılır.
- kapat: işaret silinir, ağaç kaldırılır; commit'siz iş varsa kaldırılmaz (ezmez). Dal, tabandan ileri commit taşıyorsa kalır.
- bayat: işareti eski ya da işareti olmayan ağaçlar temizlenir; commit'siz işi olan ağaç yerinde bırakılır, rapora yazılır.
Ana ağaca, indekse ve stash'e dokunulmaz: yalnız `worktree add/remove/prune` ve `branch -d`. Zorla silme yok."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any

DIZIN = ".yh-is"
ISARET = ".yh-yuva"
DAL_ONEK = "yh/is/"
BAYAT_SN = 6 * 3600


class IsAgaciHata(Exception):
    pass


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr + r.stdout).strip()


def _ad(kod: str) -> str:
    ad = kod.strip().lower()
    if not ad or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in ad):
        raise IsAgaciHata(f"geçersiz kod: {kod!r}")
    return ad


def yol(kok: Path, kod: str) -> Path:
    return kok / DIZIN / _ad(kod)


def dal(kod: str) -> str:
    return DAL_ONEK + kod.strip().upper()


def _isaret_yaz(wt: Path, kod: str, simdi: float) -> None:
    (wt / ISARET).write_text(
        json.dumps({"kod": kod.strip().upper(), "baslangic": simdi, "son": simdi}, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def isaret_oku(wt: Path) -> dict[str, Any] | None:
    try:
        v = json.loads((wt / ISARET).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return v if isinstance(v, dict) else None


def isaretle(kok: Path, kod: str, simdi: float | None = None) -> bool:
    """Canlı iş ağacının işaretini tazeler (bayat sayılmasın). Ağaç yoksa False."""
    wt = yol(kok, kod)
    v = isaret_oku(wt)
    if v is None:
        return False
    v["son"] = time.time() if simdi is None else simdi
    (wt / ISARET).write_text(json.dumps(v, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def ac(kok: Path, kod: str, simdi: float | None = None) -> Path:
    """Açık dalın HEAD'inden iş ağacı açar; zaten varsa IsAgaciHata."""
    wt = yol(kok, kod)
    if wt.exists():
        raise IsAgaciHata(f"iş ağacı zaten var: {wt}")
    rc, cikti = _g(kok, "symbolic-ref", "-q", "HEAD")
    if rc != 0:
        raise IsAgaciHata("açık dal yok (ayrık HEAD): iş ağacı açılmaz")
    rc, cikti = _g(kok, "worktree", "add", "-q", "-b", dal(kod), str(wt), "HEAD")
    if rc != 0:
        raise IsAgaciHata(f"worktree açılamadı: {cikti[:200]}")
    _isaret_yaz(wt, kod, time.time() if simdi is None else simdi)
    return wt


def _kirli(wt: Path) -> list[str]:
    rc, cikti = _g(wt, "status", "--porcelain")
    if rc != 0:
        return ["(durum okunamadı)"]
    return [s for s in cikti.splitlines() if s[3:].strip('"') != ISARET]


def _dal_sil(kok: Path, kod: str, taban: str) -> str:
    """Dalda tabandan ileri commit yoksa siler; varsa bırakır (iş kaybolmaz)."""
    d = dal(kod)
    rc, n = _g(kok, "rev-list", "--count", f"{taban}..{d}")
    if rc != 0:
        return "dal yok"
    if n.strip() != "0":
        return f"dal kaldı ({n.strip()} commit)"
    _g(kok, "branch", "-q", "-D", d)
    return "dal silindi"


def _kaldir(kok: Path, kod: str, taban: str, dal_koru: bool = False) -> dict[str, str]:
    wt = yol(kok, kod)
    kirli = _kirli(wt) if wt.exists() else []
    if kirli:
        return {"kod": kod.upper(), "durum": "kaldi", "neden": f"commit'siz iş var ({len(kirli)} dosya)"}
    (wt / ISARET).unlink(missing_ok=True)
    rc, cikti = _g(kok, "worktree", "remove", str(wt))
    if rc != 0:
        return {"kod": kod.upper(), "durum": "kaldi", "neden": f"kaldırılamadı: {cikti[:120]}"}
    _g(kok, "worktree", "prune")
    return {"kod": kod.upper(), "durum": "kapandi", "neden": "dal korundu" if dal_koru else _dal_sil(kok, kod, taban)}


def _taban(kok: Path) -> str:
    return "HEAD"


def kapat(kok: Path, kod: str, dal_koru: bool = False) -> dict[str, str]:
    if not yol(kok, kod).exists():
        return {"kod": kod.upper(), "durum": "yok", "neden": "iş ağacı yok"}
    return _kaldir(kok, kod, _taban(kok), dal_koru)


def listele(kok: Path) -> list[Path]:
    d = kok / DIZIN
    return sorted(p for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def bayat_temizle(
    kok: Path, simdi: float | None = None, sure: float = BAYAT_SN, canli: set[str] | None = None
) -> list[dict[str, str]]:
    """Bayat ağaçları kaldırır: işareti yok / `son` süreyi aşmış ve `canli` kodlar arasında değil. Rapor satırları döner."""
    t = time.time() if simdi is None else simdi
    canli = {c.upper() for c in (canli or set())}
    rapor: list[dict[str, str]] = []
    for p in listele(kok):
        v = isaret_oku(p)
        kod = str(v["kod"]) if v and v.get("kod") else p.name.upper()
        if kod.upper() in canli:
            continue
        son = v.get("son") if v else None
        if isinstance(son, (int, float)) and t - float(son) < sure:
            continue
        rapor.append(_kaldir(kok, p.name, _taban(kok)))
    _g(kok, "worktree", "prune")
    return rapor

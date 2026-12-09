"""Salt okunur git yardımcıları (commit / push yok)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

KAPSAMLI = frozenset({"log", "rev-list", "status", "shortlog"})


def _calistir(kok: Path, argv: list[str]) -> str | None:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.stdout if r.returncode == 0 else None


def onek(kok: Path) -> str:
    """Proje kökü daha büyük bir deponun alt klasörüyse depo kökünden göreli önek ("projects/x/"); değilse ""."""
    if shutil.which("git") is None:
        return ""
    return (_calistir(kok, ["rev-parse", "--show-prefix"]) or "").strip()


def _kirp(cikti: str, on: str) -> str:
    """`status --porcelain` yollarını (depo kökünden göreli) proje köküne göreli yap."""

    def yol(y: str) -> str:
        t = y.startswith('"')
        y = y.strip('"')
        y = y[len(on) :] if y.startswith(on) else y
        return f'"{y}"' if t else y

    st = []
    for s in cikti.splitlines():
        st.append(s[:3] + " -> ".join(yol(y) for y in s[3:].split(" -> ")) if len(s) > 3 else s)
    return "\n".join(st) + ("\n" if cikti.endswith("\n") else "")


def kapsa(kok: Path, argv: tuple[str, ...]) -> tuple[list[str], str]:
    """Alt klasördeki proje için geçmiş / durum komutları yalnız o klasörü görür (`-- .`): büyük çalışma alanının
    başka projelerinin commit'i ya da değişikliği bu projenin sayılmaz. Dönüş: (argv, status için kırpılacak önek)."""
    i = 0
    while i < len(argv) and argv[i] == "-c":
        i += 2
    alt = argv[i] if i < len(argv) else ""
    if alt not in KAPSAMLI:
        return list(argv), ""
    on = onek(kok)
    if not on:
        return list(argv), ""
    yeni = list(argv) if "--" in argv else [*argv, "--", "."]
    return yeni, on if alt == "status" else ""


def silinmis(kok: Path, yollar: set[str]) -> set[str]:
    """Verilen proje yollarından diskte olmayan ve geçmişte bir commit'in sildiği / taşıdığı olanlar.
    Hiç var olmamış yol (maddenin yazacağı yeni dosya) sayılmaz."""
    yok = {y for y in yollar if not (kok / y).exists()}
    if not yok or shutil.which("git") is None:
        return set()
    argv = ["-c", "core.quotepath=off", "log", "--no-renames", "--diff-filter=D", "--name-only", "--relative"]
    cikti = _calistir(kok, [*argv, "--pretty=format:", "--", *sorted(yok)])
    return yok & set((cikti or "").splitlines())


def _git(kok: Path, *argv: str) -> str | None:
    if shutil.which("git") is None:
        return None
    yeni, on = kapsa(kok, argv)
    c = _calistir(kok, yeni)
    return _kirp(c, on) if c is not None and on else c


def depo_koku(kok: Path) -> Path | None:
    """Klasörün bağlı olduğu git deposunun kökü (çözülmüş); depo değil / git yok: None."""
    if shutil.which("git") is None:
        return None
    c = (_calistir(kok, ["rev-parse", "--show-toplevel"]) or "").strip()
    return Path(c).resolve() if c else None


def ayri_depo(a: Path, b: Path) -> bool:
    """İki klasör iki ayrı git deposundaysa True (EKO-CKR-6c: harita ROADMAP deposunda, kod başka depoda).
    Biri depo değilse ya da aynı depoysa False."""
    da, db = depo_koku(a), depo_koku(b)
    return da is not None and db is not None and da != db


def dal(kok: Path) -> str:
    """Çalışılan dalın adı; git yok / depo değil / ayrık HEAD: boş."""
    c = _git(kok, "rev-parse", "--abbrev-ref", "HEAD")
    ad = c.strip() if c else ""
    return "" if ad == "HEAD" else ad


def son_commit(kok: Path) -> dict[str, str] | None:
    c = _git(kok, "log", "-1", "--format=%h%x09%s%x09%cI")
    if not c or not c.strip():
        return None
    sha, konu, zaman = (c.strip().split("\t") + ["", ""])[:3]
    return {"sha": sha, "konu": konu, "zaman": zaman}


def commitlenmemis(kok: Path) -> list[str]:
    """Commit'lenmemiş yollar, proje köküne göreli. `-z` çıktısı hiç kaçışlamaz (Türkçe harf, boşluk, tırnak olduğu
    gibi gelir; core.quotePath sekizli kaçışı yok); ad değişiminde `XY yeni\\0eski\\0`: yalnız yeni yol alınır."""
    if shutil.which("git") is None:
        return []
    argv, on = kapsa(kok, ("status", "--porcelain", "-z", "-uall"))
    c = _calistir(kok, argv)
    if not c:
        return []
    parca = c.split("\0")
    yollar = []
    i = 0
    while i < len(parca):
        s = parca[i]
        i += 1
        if len(s) <= 3:
            continue
        if s[0] in "RC" or s[1] in "RC":
            i += 1  # eski yol
        y = s[3:]
        y = y[len(on) :] if on and y.startswith(on) else y
        yollar.append(y.replace("\\", "/"))
    return yollar

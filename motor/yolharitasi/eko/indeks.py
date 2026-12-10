"""EKO-IDX-2a / 2b: artımlı indeks — bir proje ağacının metadata / hash dökümü sqlite3'e yazılır.

İndeks makineye özeldir ve git'e girmez; kökü `.yolharitasi.toml` `[eko] indeks_koku` verir.
Sembolik bağ ve junction izlenmez, böylece tarama kökün dışına çıkamaz. İçerik saklanmaz, yalnız özeti.
Sonraki taramada boyutu ve mtime'ı aynı olup git'in değişmiş saymadığı dosya açılmaz, eski kaydı taşınır.
"""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import stat
import subprocess
import tomllib
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

from ..ayar import AYAR_ADI
from ..hata import YhHata

ONTANIM_KOK = r"C:\VAREZ-SIRKET\04-INDEKS"
SEMA_SURUMU = 1

# Üretilen ya da dışarıdan gelen ağaçlar: indekslemek yalnız gürültü ekler.
_ATLANAN = frozenset(
    {".git", ".yh-is", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
)


class Sonuc(NamedTuple):
    db: Path
    dosya: int
    bayt: int
    atlanan: tuple[str, ...]  # okunamayan yollar ve izlenmeyen bağlar, köke göreli
    okunan: int  # içeriği bu taramada okunan dosya


def indeks_koku(kok: Path) -> Path:
    """`[eko] indeks_koku`; yazılmamışsa ortak öntanım. Göreli yol reddedilir."""
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f).get("eko", {})
    except FileNotFoundError:
        ham = {}
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"{AYAR_ADI} okunamadı: {e}") from e
    deger = ham.get("indeks_koku", ONTANIM_KOK)
    if not (isinstance(deger, str) and Path(deger).is_absolute()):
        raise YhHata("[eko] indeks_koku tam (mutlak) bir klasör yolu olmalı")
    return Path(deger)


def db_yolu(kok: Path) -> Path:
    """Proje başına ayrı dosya: klasör adı + tam yolun kısa özeti (aynı adlı projeler karışmaz)."""
    kok = kok.resolve()
    ad = re.sub(r"[^A-Za-z0-9_-]+", "-", kok.name).strip("-") or "kok"
    ozet = hashlib.sha256(os.path.normcase(str(kok)).encode("utf-8")).hexdigest()[:12]
    return indeks_koku(kok) / f"{ad}-{ozet}.sqlite3"


def _bag_mi(yol: Path) -> bool:
    """Sembolik bağ ya da junction. `lstat`: `stat` bağı izler ve junction'ın etiketini göstermez."""
    try:
        st = yol.lstat()
    except OSError:
        return False
    junction = getattr(st, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)
    return stat.S_ISLNK(st.st_mode) or junction


def _gez(kok: Path, disla: Path, atlanan: list[str]) -> Iterator[Path]:
    def hata(e: OSError) -> None:
        atlanan.append(Path(e.filename).relative_to(kok).as_posix())

    for ust, klasorler, dosyalar in os.walk(kok, onerror=hata):
        dizin = Path(ust)
        kalan = []
        for ad in sorted(klasorler):
            alt = dizin / ad
            if ad.casefold() in _ATLANAN or alt == disla:
                continue
            if _bag_mi(alt):
                atlanan.append(alt.relative_to(kok).as_posix())
                continue
            kalan.append(ad)
        klasorler[:] = kalan  # os.walk yalnız kalanlara iner
        for ad in sorted(dosyalar):
            yol = dizin / ad
            if _bag_mi(yol):
                atlanan.append(yol.relative_to(kok).as_posix())
                continue
            yield yol


def _kayit(yol: Path) -> tuple[int, int, str]:
    """(boyut, mtime_ns, sha256). Boyut okunan bayttan gelir: özetle her zaman tutarlıdır."""
    ozet = hashlib.sha256()
    boyut = 0
    with yol.open("rb") as f:
        mtime = os.fstat(f.fileno()).st_mtime_ns
        while parca := f.read(1 << 20):
            ozet.update(parca)
            boyut += len(parca)
    return boyut, mtime, ozet.hexdigest()


def _git_degisen(kok: Path) -> set[str]:
    """`git diff --name-only HEAD`, köke göreli. Depo ya da git yoksa boş: karar mtime / boyuta kalır."""
    try:
        r = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(kok),
             "diff", "--name-only", "--no-renames", "--relative", "-z", "HEAD", "--"],
            capture_output=True,
            check=False,
        )  # fmt: skip
    except OSError:
        return set()
    if r.returncode != 0:
        return set()
    return set(r.stdout.decode("utf-8", "replace").split("\0")) - {""}


def _eski(db: Path) -> dict[str, tuple[int, int, str]]:
    """Önceki taramanın kayıtları; indeks yoksa, bozuksa ya da şeması farklıysa boş (tam tarama)."""
    if not db.is_file():
        return {}
    try:
        with closing(sqlite3.connect(db)) as bag:
            if bag.execute("PRAGMA user_version").fetchone()[0] != SEMA_SURUMU:
                return {}
            return {s[0]: (s[1], s[2], s[3]) for s in bag.execute("SELECT yol, boyut, mtime_ns, sha256 FROM dosya")}
    except sqlite3.Error:
        return {}


def indeksle(kok: Path) -> Sonuc:
    """`kok` ağacını tarar, yalnız değişeni okur ve indeksi tek işlemde yeniler; yarıda kalırsa eskisi durur."""
    kok = kok.resolve()
    if not kok.is_dir():
        raise YhHata(f"klasör yok: {kok}")
    db = db_yolu(kok)
    atlanan: list[str] = []
    satirlar: list[tuple[str, int, int, str]] = []
    eski = _eski(db)
    degisen = _git_degisen(kok) if eski else set()
    okunan = 0
    for yol in _gez(kok, db.parent.resolve(), atlanan):
        goreli = yol.relative_to(kok).as_posix()
        try:
            goreli.encode("utf-8")
            kayit = eski.get(goreli)
            if kayit is not None and goreli not in degisen:
                st = yol.stat()
                if (st.st_size, st.st_mtime_ns) != kayit[:2]:
                    kayit = None
            else:
                kayit = None
            if kayit is None:
                kayit = _kayit(yol)
                okunan += 1
            satirlar.append((goreli, *kayit))
        except (OSError, UnicodeEncodeError):
            atlanan.append(goreli)
    try:
        db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db)) as bag, bag:
            bag.execute("BEGIN")
            bag.execute("DROP TABLE IF EXISTS dosya")
            bag.execute(
                "CREATE TABLE dosya (yol TEXT PRIMARY KEY, boyut INTEGER NOT NULL,"
                " mtime_ns INTEGER NOT NULL, sha256 TEXT NOT NULL)"
            )
            bag.executemany("INSERT INTO dosya VALUES (?, ?, ?, ?)", satirlar)
            bag.execute(f"PRAGMA user_version = {SEMA_SURUMU}")
    except (OSError, sqlite3.Error) as e:
        raise YhHata(f"indeks yazılamadı: {db}: {e}") from e
    return Sonuc(db, len(satirlar), sum(s[1] for s in satirlar), tuple(atlanan), okunan)

"""EKO-KSF-1: Metadata tarayıcı — C diski ve projeler yalnız metadata ile envanterlenir.

Dizin ağacını salt okur; içerik açılmaz. Proje belirteci: .git, .yolharitasi.toml, CLAUDE.md.
Junction / sembolik bağ görüldüğünde o dal atlanır (path traversal koruması).
"""

from __future__ import annotations

import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ISARETLER = (".git", ".yolharitasi.toml", "CLAUDE.md")

_ATLANAN = frozenset(
    {
        "$recycle.bin",
        "system volume information",
        "windows",
        "program files",
        "program files (x86)",
        "programdata",
        "recovery",
        "boot",
    }
)


@dataclass(frozen=True)
class Proje:
    """Tek bir projenin metadata özeti; içerik okunmaz."""

    ad: str
    kok: Path
    isaretler: tuple[str, ...]
    oge_sayisi: int
    son_degisim: float

    def sozluk(self) -> dict[str, Any]:
        return {
            "ad": self.ad,
            "kok": str(self.kok),
            "isaretler": list(self.isaretler),
            "oge_sayisi": self.oge_sayisi,
            "son_degisim": self.son_degisim,
        }


@dataclass
class TaramaSonucu:
    """Tek bir `tara` çağrısının çıktısı."""

    projeler: list[Proje] = field(default_factory=list)
    atlanan: list[str] = field(default_factory=list)


def _isaretleri_bul(kok: Path) -> tuple[str, ...]:
    return tuple(i for i in ISARETLER if (kok / i).exists())


def _oge_sayisi(kok: Path) -> int:
    try:
        return sum(1 for _ in kok.iterdir())
    except PermissionError:
        return -1


def _son_degisim(kok: Path) -> float:
    try:
        return kok.stat().st_mtime
    except OSError:
        return 0.0


def _junction_mi(yol: Path) -> bool:
    """Windows junction veya sembolik bağ. `lstat`: `stat` bağı izler ve junction'ın etiketini göstermez."""
    try:
        st = yol.lstat()
    except OSError:
        return False
    junction = getattr(st, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)
    return stat.S_ISLNK(st.st_mode) or junction


def tara(kok: Path, derinlik: int = 2) -> TaramaSonucu:
    """Kök dizini altındaki projeleri metadata ile tarar; içerik açılmaz.

    derinlik: kaç seviye derine inilir (1 = yalnız doğrudan alt klasörler).
    """
    kok = kok.expanduser().resolve()
    if not kok.is_dir():
        raise ValueError(f"klasör yok: {kok}")
    sonuc = TaramaSonucu()
    _tara_ic(kok, derinlik, sonuc)
    return sonuc


def _tara_ic(dizin: Path, kalan: int, sonuc: TaramaSonucu) -> None:
    if kalan <= 0:
        return
    try:
        altlar = sorted(dizin.iterdir(), key=lambda p: p.name.casefold())
    except PermissionError:
        sonuc.atlanan.append(str(dizin))
        return
    for alt in altlar:
        if not alt.is_dir():
            continue
        if alt.name.startswith("."):
            continue
        if alt.name.casefold() in _ATLANAN:
            continue
        if _junction_mi(alt):
            sonuc.atlanan.append(str(alt))
            continue
        isaretler = _isaretleri_bul(alt)
        if isaretler:
            sonuc.projeler.append(
                Proje(
                    ad=alt.name,
                    kok=alt,
                    isaretler=isaretler,
                    oge_sayisi=_oge_sayisi(alt),
                    son_degisim=_son_degisim(alt),
                )
            )
        else:
            _tara_ic(alt, kalan - 1, sonuc)


def ozet(sonuc: TaramaSonucu) -> dict[str, Any]:
    """Tarama istatistikleri: toplam proje, işaretçi dağılımı, atlanan klasör sayısı."""
    isaretler: dict[str, int] = {}
    for p in sonuc.projeler:
        for i in p.isaretler:
            isaretler[i] = isaretler.get(i, 0) + 1
    return {
        "toplam": len(sonuc.projeler),
        "isaretler": isaretler,
        "atlanan": len(sonuc.atlanan),
    }


def ozet_metin(sonuc: TaramaSonucu) -> str:
    """Tarama istatistiklerinin insan okunur özeti."""
    o = ozet(sonuc)
    parcalar = [f"toplam: {o['toplam']} proje"]
    if o["isaretler"]:
        dag = ", ".join(f"{i}={n}" for i, n in sorted(o["isaretler"].items()))
        parcalar.append(f"işaretçi: {dag}")
    if o["atlanan"]:
        parcalar.append(f"atlanan: {o['atlanan']} klasör")
    return " · ".join(parcalar)


def metin(sonuc: TaramaSonucu) -> str:
    """İnsan okunur liste."""
    if not sonuc.projeler:
        satirlar = ["proje bulunamadı"]
    else:
        satirlar = []
        for p in sonuc.projeler:
            isaret_str = " · ".join(p.isaretler) if p.isaretler else "—"
            satirlar.append(f"{p.ad} [{isaret_str}] ({p.oge_sayisi} öge)")
    if sonuc.atlanan:
        satirlar.append(f"atlanan: {len(sonuc.atlanan)} klasör (junction/sembolik bağ ya da erişim engeli)")
    return "\n".join(satirlar)

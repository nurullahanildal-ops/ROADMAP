"""EKO-CKR-1c: makine kaydı.

`yol-haritasi/eko/*.toml` içindeki `[[makine]]` kayıtlarını okur, şemayla (`sema`) doğrular ve ada göre sorgulatır.
Kayıtta yalnız makinenin rolü, işletim sistemi ve yetenekleri durur; SSH hedefi, kök yol ve port gibi makineye özel
değerler kişinin `~/.yolharitasi/makineler.toml` dosyasında kalır (`makine.py`); `birlestir` ikisini ada göre eşler.
Bozuk dosya ya da kayıt yalnız kendini düşürür, kalan kayıtlar yüklenir (istisna atılmaz, `hatalar`a yazılır).
Makine adı, adres, port ya da kişisel yol sabiti yok.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..makine import Makine
from . import sema

TUR = "makine"


@dataclass(frozen=True)
class MakineKaydi:
    ad: str
    rol: str = ""
    isletim: str = ""
    yetenekler: tuple[str, ...] = ()
    aciklama: str = ""


@dataclass(frozen=True)
class MakineKatalogu:
    makineler: tuple[MakineKaydi, ...] = ()
    hatalar: tuple[str, ...] = field(default=())

    def bul(self, ad: str) -> MakineKaydi | None:
        return next((m for m in self.makineler if m.ad == ad), None)

    def yetenekliler(self, yetenek: str) -> tuple[MakineKaydi, ...]:
        return tuple(m for m in self.makineler if yetenek in m.yetenekler)


def _kayit(ham: dict[str, Any]) -> MakineKaydi:
    return MakineKaydi(
        ad=ham["ad"].strip(),
        rol=ham.get("rol", ""),
        isletim=ham.get("isletim", ""),
        yetenekler=tuple(ham.get("yetenekler", ())),
        aciklama=ham.get("aciklama", ""),
    )


def belgelerden(belgeler: Iterable[tuple[str, Any]]) -> MakineKatalogu:
    """(kaynak adı, ayrıştırılmış belge) çiftlerinden katalog; kaynak adı hata iletisinde görünür."""
    kayitlar: dict[str, MakineKaydi] = {}
    hatalar: list[str] = []
    for kaynak, belge in belgeler:
        ust = [h for h in sema.dogrula(belge) if not h.startswith(("makine #", "makine:"))]
        hatalar.extend(f"{kaynak}: {h}" for h in ust)
        liste = belge.get(TUR) if isinstance(belge, dict) else None
        if not isinstance(liste, list):
            continue
        for i, ham in enumerate(liste, 1):
            kayit_hata = sema.kayit_dogrula(TUR, ham)
            if kayit_hata:
                hatalar.extend(f"{kaynak}: makine #{i}: {h}" for h in kayit_hata)
                continue
            kayit = _kayit(ham)
            if kayit.ad in kayitlar:
                hatalar.append(f"{kaynak}: makine #{i}: yinelenen ad: {kayit.ad}")
                continue
            kayitlar[kayit.ad] = kayit
    return MakineKatalogu(tuple(kayitlar.values()), tuple(hatalar))


def yukle(dizin: Path) -> MakineKatalogu:
    """`dizin/*.toml` dosyalarını ad sırasıyla okur; dizin yoksa boş katalog."""
    if not dizin.is_dir():
        return MakineKatalogu()
    belgeler: list[tuple[str, Any]] = []
    hatalar: list[str] = []
    for yol in sorted(dizin.glob("*.toml")):
        try:
            with yol.open("rb") as f:
                belgeler.append((yol.name, tomllib.load(f)))
        except (OSError, tomllib.TOMLDecodeError) as e:
            hatalar.append(f"{yol.name}: okunamadı: {e}")
    kat = belgelerden(belgeler)
    return MakineKatalogu(kat.makineler, tuple(hatalar) + kat.hatalar)


def birlestir(kat: MakineKatalogu, yerel: Iterable[Makine]) -> tuple[tuple[MakineKaydi, Makine | None], ...]:
    """Her katalog kaydını, aynı adlı yerel makine ayarıyla eşler (yoksa None: bu makinede tanımsız)."""
    ada = {m.ad: m for m in yerel}
    return tuple((k, ada.get(k.ad)) for k in kat.makineler)

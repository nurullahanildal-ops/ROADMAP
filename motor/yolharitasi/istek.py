"""İstek kaydı (MOT-KOS-37a, F-0018): panel düğmesi `yh iste sorun|soru|hata <hedef>` çağırır; istek
`_durum/istekler/I-NNNN.json` olur. Ağaca yazılmaz, bu yüzden sürücü canlıyken de doğrudan yazılır (kuyruğa girmez).
Durum: kuyrukta → yapılıyor → çözüldü."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .ayar import Ayar

DIZIN = "istekler"
TURLER = ("sorun", "soru", "hata")
DURUMLAR = ("kuyrukta", "yapılıyor", "çözüldü")
_KIMLIK = re.compile(r"^I-(\d{4,})$")


class IstekHatasi(ValueError):
    pass


@dataclass
class Istek:
    id: str
    tur: str
    hedef: str
    durum: str
    metin: str
    zaman: str
    madde: str = ""  # istekten üretilen madde (37b)
    kanit: str = ""


def dizin(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DIZIN


def _yaz(ayar: Ayar, i: Istek) -> None:
    d = dizin(ayar)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{i.id}.json").write_text(json.dumps(asdict(i), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def liste(ayar: Ayar) -> list[Istek]:
    d = dizin(ayar)
    sonuc: list[Istek] = []
    for p in sorted(d.glob("I-*.json")) if d.is_dir() else []:
        try:
            ham = json.loads(p.read_text(encoding="utf-8"))
            sonuc.append(Istek(**ham))
        except (OSError, ValueError, TypeError):
            continue  # bozuk kayıt listeyi düşürmez
    return sonuc


def _sonraki_kimlik(ayar: Ayar) -> str:
    en = 0
    d = dizin(ayar)
    for p in d.glob("I-*.json") if d.is_dir() else []:
        m = _KIMLIK.match(p.stem)
        if m:
            en = max(en, int(m.group(1)))
    return f"I-{en + 1:04d}"


def ekle(ayar: Ayar, tur: str, hedef: str, metin: str = "") -> tuple[Istek, bool]:
    """İstek kaydeder. Aynı tür + hedef için bitmemiş istek varsa onu döndürür (ikinci tıklama çoğaltmaz)."""
    from . import olay

    if tur not in TURLER:
        raise IstekHatasi(f"tür sorun, soru ya da hata olmalı: {tur!r}")
    hedef = hedef.strip()
    if not hedef:
        raise IstekHatasi("hedef boş")
    for i in liste(ayar):
        if i.tur == tur and i.hedef == hedef and i.durum != "çözüldü":
            return i, False
    i = Istek(_sonraki_kimlik(ayar), tur, hedef, "kuyrukta", metin.strip(), olay.simdi())
    _yaz(ayar, i)
    olay.yaz(ayar.durum_dizini, "istek_ekle", id=i.id, tur=tur, hedef=hedef)
    return i, True


def durum_ata(ayar: Ayar, kimlik: str, durum: str, kanit: str = "", madde: str = "") -> Istek:
    from . import olay

    if durum not in DURUMLAR:
        raise IstekHatasi(f"durum {', '.join(DURUMLAR)} olmalı: {durum!r}")
    for i in liste(ayar):
        if i.id != kimlik:
            continue
        if durum == "çözüldü" and not (kanit or i.kanit).strip():
            raise IstekHatasi("çözüldü için kanıt gerekir (--kanit)")
        i.durum = durum
        i.kanit = kanit or i.kanit
        i.madde = madde or i.madde
        _yaz(ayar, i)
        olay.yaz(ayar.durum_dizini, "istek_durum", id=i.id, durum=durum)
        return i
    raise IstekHatasi(f"istek yok: {kimlik}")


def satir(i: Istek) -> str:
    ek = f" · madde {i.madde}" if i.madde else ""
    ek += f" · kanıt: {i.kanit}" if i.kanit else ""
    return f"{i.id} [{i.durum}] {i.tur} {i.hedef}{ek}"


def uygula(ayar: Ayar) -> list[str]:
    """Madde arası (MOT-KOS-37b): kuyruktaki her istek ilgili alanda P0 madde olur, kaynağı istek, sıranın önüne girer;
    istek `yapılıyor` olur. Hedef madde ya da alan olmalı; çözülemeyen istek kuyrukta kalır. Dönüş: açılan madde kodları."""
    from . import islem, olay
    from .harita import Harita
    from .hata import YhHata

    acilan: list[str] = []
    for i in liste(ayar):
        if i.durum != "kuyrukta":
            continue
        h = Harita.yukle(ayar)
        hedef_madde = h.maddeler.get(i.hedef.strip().lower())
        try:
            alan = hedef_madde.alan.kod if hedef_madde is not None else h.alan_bul(i.hedef).kod
        except YhHata:
            olay.yaz(ayar.durum_dizini, "istek_atla", id=i.id, neden="hedef madde ya da alan değil")
            continue
        baslik = f"İstek {i.id}: {i.tur} {i.hedef} için çözüm üret"
        alanlar = {
            "oncelik": "P0",
            "kaynak": f"istek {i.id}",
            "sade": f"Panelden gelen {i.tur} isteği çözülür.",
        }
        kimlik = islem.ekle(ayar, alan, baslik, bulundu=hedef_madde.id if hedef_madde is not None else None, alanlar=alanlar)
        durum_ata(ayar, i.id, "yapılıyor", madde=kimlik)
        olay.yaz(ayar.durum_dizini, "istek_madde", id=i.id, madde=kimlik)
        acilan.append(kimlik)
    return acilan

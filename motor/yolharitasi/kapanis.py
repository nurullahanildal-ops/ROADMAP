"""Kapanış zinciri (MOT-AG-1d): bir madde bitince ona bağlı notların ilerlemesi kendiliğinden yazılır.

Her adım durumdan türetilir (aynı girdi aynı çıktı); değişmeyen nota dokunulmaz.
- fikir kartı: `ilerleme: b/t` (kartın `maddeler:` listesi), hepsi bitince `uygulandi: <tarih>`
- kilometre notu: `ilerleme: b/t`, hepsi bitince `durum: bitti` (`dogrulama:` komutu varsa `durum: dogrulama`, kmkapi)
- karar notu: maddelerin `karar::` değeri bu karara işaret ediyorsa `uygulandi: <tarih>` (hepsi bitince)
- bulundu kaynağı: `bulundu::` ile bağlanan maddeler bitince kaynak maddeye `bulunan:: b/t`
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import bilgi, fikir, kmkapi
from .ayar import Ayar
from .bicim import BITMIS, alan_yaz, link_adi, not_ayristir, not_yaz
from .devir import kilometre_yuzde
from .harita import Harita
from .hata import YhHata
from .islem import _on_ayarla


def _oran(h: Harita, kimlikler: list[str]) -> tuple[int, int]:
    """(biten, sayılan); iptal edilen ve haritada olmayan sayılmaz."""
    ms = [h.maddeler[i] for i in kimlikler if i in h.maddeler and h.maddeler[i].kutu != "-"]
    return sum(1 for m in ms if m.kutu in BITMIS), len(ms)


def _on_degeri(yol: Path, anahtar: str) -> str:
    return not_ayristir(yol).on_str(anahtar)


def _yaz(yol: Path, anahtar: str, deger: str) -> bool:
    if _on_degeri(yol, anahtar) == deger:
        return False
    _on_ayarla(yol, anahtar, deger)
    return True


def _tamam(yol: Path, b: int, t: int, anahtar: str, tamam_deger: str) -> int:
    """İlerleme + tamamlanma alanını yazar; değişen not sayısını döner."""
    if t == 0:
        return 0
    say = int(_yaz(yol, "ilerleme", f"{b}/{t}"))
    if b == t:
        say += int(_yaz(yol, anahtar, tamam_deger) if anahtar == "durum" else _yaz_ilk(yol, anahtar, tamam_deger))
    return say


def _yaz_ilk(yol: Path, anahtar: str, deger: str) -> bool:
    """Tarih gibi bir kez yazılan alan: var olan korunur."""
    if _on_degeri(yol, anahtar):
        return False
    _on_ayarla(yol, anahtar, deger)
    return True


def fikirler(ayar: Ayar, h: Harita) -> int:
    say = 0
    for k in fikir.kartlar(ayar):
        ham = k.on.get("maddeler", "")
        kimlikler = [x.strip().lower() for x in (ham if isinstance(ham, str) else ",".join(ham)).split(",") if x.strip()]
        if k.durum != "yerlesti" or not kimlikler:
            continue
        b, t = _oran(h, kimlikler)
        say += _tamam(k.yol, b, t, "uygulandi", date.today().isoformat())
    return say


def kilometreler(ayar: Ayar, h: Harita) -> int:
    say = 0
    kd = ayar.harita / "kilometre"
    for ad in h.kilometre_bilgi():
        yol = kd / f"{ad}.md"
        if not yol.exists():
            continue
        b, t = kilometre_yuzde(h, ad)
        komut = _on_degeri(yol, kmkapi.DOGRULAMA)
        if not komut:
            say += _tamam(yol, b, t, "durum", "bitti")
            continue
        if t == 0:  # F-0043 / MOT-AG-2a: sınama komutlu kilometre son maddede `dogrulama`ya geçer, `bitti` değil
            continue
        degisti = _yaz(yol, "ilerleme", f"{b}/{t}")
        say += int(degisti)
        yeni = kmkapi.zincir_durumu(_on_degeri(yol, "durum"), degisti, True) if b == t else None
        if yeni is not None:
            say += int(_yaz(yol, "durum", yeni))
    return say


def kararlar(ayar: Ayar, h: Harita) -> int:
    kimlikler: dict[str, list[str]] = {}
    for m in h.maddeler.values():
        for d in m.alanlar.get("karar", []):
            kimlikler.setdefault(link_adi(d).split(" ", 1)[0].upper(), []).append(m.id)
    say = 0
    for k in bilgi.kararlar(ayar):
        ids = kimlikler.get(k.id.upper())
        if not ids:
            continue
        b, t = _oran(h, ids)
        if t and b == t:
            say += int(_yaz_ilk(k.yol, "uygulandi", date.today().isoformat()))
    return say


def bulunanlar(ayar: Ayar, h: Harita) -> int:
    from . import olay

    with olay.harita_kilidi(ayar.durum_dizini):  # P02: verilen harita kilitten önce okundu; kilit altında yeniden
        return _bulunanlar(ayar, Harita.yukle(ayar))


def _bulunanlar(ayar: Ayar, h: Harita) -> int:
    kaynaklar: dict[str, list[str]] = {}
    for m in h.maddeler.values():
        v = m.deger("bulundu")
        if v:
            try:
                kaynaklar.setdefault(h.madde(str(v)).id, []).append(m.id)
            except YhHata:
                continue
    say = 0
    for kid, ids in kaynaklar.items():
        b, t = _oran(h, ids)
        src = h.maddeler[kid]
        if t and src.deger("bulunan") != f"{b}/{t}":
            alan_yaz(src.alan.satirlar, src, "bulunan", f"{b}/{t}")
            not_yaz(src.alan.yol, src.alan.satirlar)
            say += 1
            h = Harita.yukle(ayar)  # satır numaraları kayar
    return say


def guncelle(ayar: Ayar) -> int:
    """Zincirin hepsini yürütür; değişen not sayısını döner."""
    sayi = 0
    for adim in (fikirler, kilometreler, kararlar, bulunanlar):
        sayi += adim(ayar, Harita.yukle(ayar))
    return sayi

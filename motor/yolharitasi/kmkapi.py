"""Kilometre kapısı (MOT-AG-2a, F-0043): bitti tanımı sınanmadan kilometre bitmez.

Kilometre notunda `dogrulama: <komut>` varsa son madde kapanınca kapanış zinciri `durum: dogrulama` yazar, `bitti` değil.
`yh kilometre dogrula <ad>` kapıyı değerlendirir: sınama komutu + kilometre maddelerinin açık sorunları + cevapsız KRİTİK
sorgu bulgusu → üç sonuç:
- `gec`: eksik yok; `durum: bitti`.
- `kosullu`: yalnız kritik olmayan eksik; `durum: kosullu`, `kosul:` koşul listesi (kişiye soru: MOT-AG-2c).
- `kal`: kritik eksik var; `durum: kal`, eksik için `bulundu::` madde açılır (aynı kilometrede açığı varsa yenisi açılmaz).
Kal sonrası açılan iş bitince zincir kilometreyi yeniden `dogrulama`ya alır. Komutu olmayan kilometre eskisi gibi kapanır.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .ayar import Ayar
from .bicim import BITMIS, Madde, not_ayristir
from .harita import Harita
from .hata import YhHata

DOGRULAMA = "dogrulama"
SONUC_DURUMU = {"gec": "bitti", "kosullu": "kosullu", "kal": "kal"}
KAL_ONEK = "Kilometre sınaması kaldı"
ZAMAN_ASIMI = 900


@dataclass(frozen=True)
class Eksik:
    metin: str
    kritik: bool


def degerlendir(eksikler: list[Eksik]) -> tuple[str, list[str]]:
    """Saf kapı: kritik eksik → `kal`; yalnız kritik olmayan → `kosullu` (koşul listesi); eksik yok → `gec`."""
    kritik = [e.metin for e in eksikler if e.kritik]
    if kritik:
        return "kal", kritik
    if eksikler:
        return "kosullu", [e.metin for e in eksikler]
    return "gec", []


def zincir_durumu(mevcut: str, ilerleme_degisti: bool, komut_var: bool) -> str | None:
    """Son madde kapanınca yazılacak `durum` (None: dokunma). Komutsuz kilometre eskisi gibi `bitti`.

    Komutlu kilometre `dogrulama`ya geçer; kapı sonucu (bitti / kosullu / kal) yeni iş bitmedikçe korunur, yeni iş bitince
    (ilerleme değişti) yeniden sınanır.
    """
    if not komut_var:
        return "bitti"
    if mevcut in SONUC_DURUMU.values() and not ilerleme_degisti:
        return None
    return DOGRULAMA


def bekleyenler(ayar: Ayar) -> list[str]:
    """`durum: dogrulama` bekleyen kilometre adları."""
    kd = ayar.harita / "kilometre"
    if not kd.is_dir():
        return []
    return [p.stem for p in sorted(kd.glob("*.md")) if not_ayristir(p).on_str("durum") == DOGRULAMA]


def sinanmadi(ayar: Ayar, ad: str) -> bool:
    """MOT-AG-2b: kilometre notunda sınama komutu yok; bitince devir kartı "sınanmadı" uyarısı verir."""
    yol = ayar.harita / "kilometre" / f"{ad}.md"
    return yol.exists() and not not_ayristir(yol).on_str(DOGRULAMA)


def _kuyruk(cikti: str) -> str:
    satir = [s.strip() for s in cikti.splitlines() if s.strip()]
    return satir[-1][:120] if satir else ""


def eksikleri_topla(ayar: Ayar, h: Harita, ad: str, komut: str, zaman_asimi: int = ZAMAN_ASIMI) -> list[Eksik]:
    from . import sorgu
    from .kanit import komut_calistir

    eksik: list[Eksik] = []
    tamam, cikti = komut_calistir(komut, ayar.kod_kok, zaman_asimi)
    if not tamam:
        eksik.append(Eksik(f"sınama komutu geçmedi: {_kuyruk(cikti) or komut}", True))
    for s in sorted(h.sorunlar.values(), key=lambda x: x.id):
        m = h.maddeler.get(s.madde)
        if s.durum == "acik" and m is not None and h.kilometre(m) == ad:
            eksik.append(Eksik(f"açık sorun {s.id}: {s.baslik}", s.ciddiyet == "kritik"))
    if k := sorgu.kritik_metni(ayar):
        eksik.append(Eksik(k, True))
    return eksik


def _kaynak_madde(h: Harita, ad: str) -> Madde | None:
    """Kal maddesinin bağlanacağı yer: kilometrenin son biten yaprağı (yoksa son yaprağı)."""
    yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and h.kilometre(m) == ad]
    biten = [m for m in yap if m.kutu in BITMIS]
    secim = biten or yap
    return secim[-1] if secim else None


def _kal_maddesi(ayar: Ayar, h: Harita, ad: str, eksikler: list[str]) -> str:
    from . import islem

    onek = f"{KAL_ONEK}: {ad}"
    for m in h.maddeler.values():
        if m.baslik.startswith(onek) and m.kutu not in BITMIS and m.kutu != "-":
            return ""  # aynı kilometrede açık kal işi var; ikincisi açılmaz
    kaynak = _kaynak_madde(h, ad)
    if kaynak is None:
        return ""
    baslik = f"{onek} — {'; '.join(eksikler)}"[:200]
    alanlar = {"kilometre": f"[[{ad}]]", "sade": "Ara hedefin sınaması kaldı; eksik giderilince hedef yeniden sınanır."}
    return islem.ekle(ayar, kaynak.alan.kod, baslik, bulundu=kaynak.id, alanlar=alanlar)


def dogrula(ayar: Ayar, ad: str, zaman_asimi: int = ZAMAN_ASIMI) -> dict[str, Any]:
    """Kilometre kapısını değerlendirir ve notuna yazar; sonuç sözlüğü döner."""
    from . import islem
    from .devir import kilometre_yuzde

    ad = islem.kilometre_adi(ayar, ad)
    yol = ayar.harita / "kilometre" / f"{ad}.md"
    komut = not_ayristir(yol).on_str(DOGRULAMA)
    if not komut:
        raise YhHata(f"kilometre {ad}: sınama komutu yok (notun ön bilgisine `dogrulama: <komut>` yaz)")
    h = Harita.yukle(ayar)
    b, t = kilometre_yuzde(h, ad)
    if t == 0 or b < t:
        raise YhHata(f"kilometre {ad} bitmedi ({b}/{t}); son madde kapanınca sınanır")
    sonuc, liste = degerlendir(eksikleri_topla(ayar, h, ad, komut, zaman_asimi))
    islem._on_ayarla(yol, "durum", SONUC_DURUMU[sonuc])
    if sonuc == "kosullu" or not_ayristir(yol).on_str("kosul"):
        islem._on_ayarla(yol, "kosul", "; ".join(liste) if sonuc == "kosullu" else "")
    yeni = _kal_maddesi(ayar, h, ad, liste) if sonuc == "kal" else ""
    islem._olay(ayar, "kilometre_dogrula", kilometre=ad, sonuc=sonuc, eksik=len(liste), madde=yeni or None)
    return {"kilometre": ad, "sonuc": sonuc, "eksik": liste, "madde": yeni}

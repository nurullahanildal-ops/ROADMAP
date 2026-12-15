"""Onay kuralları (P09): hangi eylem kişiye sorulmadan yapılamaz. Kaynak `kurallar/onay.md`.

Biçim insan okur, makine ayrıştırır: dosyadaki tablo satırları `| \\`eylem\\` | kural | açıklama |`; kural `her zaman sor` ya
da `sorma`. Tablo dışındaki metin serbesttir. `TEMEL` eylemler her zaman sorulur: dosyada `sorma` yazsa da
`gerekli_mi` True döner, `yh onay degistir` onları gevşetmez. Bilinmeyen eylem de sorulur.

Dosya yalnız `yh onay degistir <eylem> <sor|sorma>` ile değişir: gerçek terminalde (etkileşimli) kişi "evet" yazınca. Sürücü
işçisi (`YH_KOS_SURUCU`) değiştiremez; Claude aracıyla (Edit / Write) ya da kabuk komutuyla yazma kancada reddedilir
(`kanca.yazma`, `koruma.onay_yazma_nedeni`).
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Callable
from pathlib import Path

from .ayar import Ayar
from .hata import YhHata

DOSYA = Path("kurallar") / "onay.md"
SOR, SORMA = "her zaman sor", "sorma"
TEMEL: dict[str, str] = {
    "yayin": "Paket, sürüm, site ya da içerik yayımlamak",
    "mesaj_gonder": "E-posta, sohbet ya da bildirim göndermek",
    "para": "Ödeme, fatura, abonelik; para hareketi",
    "satin_al": "Ürün, hizmet ya da lisans satın almak",
    "sil": "Geri alınamayan silme (dosya, veri, dal, kayıt)",
    "baski_baslat": "3B yazıcı ya da kâğıt baskısı başlatmak",
    "ana_dala_birlestir": "Ana dala birleştirmek ya da itmek",
    "disari_dosya_paylas": "Dosyayı depo ya da makine dışına paylaşmak",
}
_SATIR = re.compile(r"^\|\s*`(?P<eylem>[a-z0-9_]+)`\s*\|\s*(?P<kural>[^|]+?)\s*\|")
_EYLEM = re.compile(r"[a-z][a-z0-9_]{1,40}")


def yol(ayar: Ayar) -> Path:
    return ayar.kok / DOSYA


def metin(kurallar: dict[str, str], aciklamalar: dict[str, str] | None = None) -> str:
    """Dosyanın tam metni (LF). Temel eylemler önde, ötekiler ad sırasıyla."""
    acik = {**TEMEL, **(aciklamalar or {})}
    sira = [*TEMEL, *sorted(e for e in kurallar if e not in TEMEL)]
    st = [
        "# Onay kuralları",
        "",
        "Hangi eylemin kişiye sorulmadan yapılamayacağını söyler. Bu dosya yalnız `yh onay degistir <eylem> <sor|sorma>`",
        "ile değişir (gerçek terminalde, \"evet\" yazarak); yh işçisi ve Claude araçları yazamaz. Tablodaki ilk sekiz eylem",
        "her zaman sorulur, gevşetilemez. Burada olmayan eylem de sorulur.",
        "",
        "| eylem | kural | açıklama |",
        "|---|---|---|",
        *(f"| `{e}` | {SOR if e in TEMEL else kurallar.get(e, SOR)} | {acik.get(e, '')} |" for e in sira),
        "",
    ]
    return "\n".join(st)


def oku(ayar: Ayar) -> dict[str, str]:
    """Eylem → kural. Dosya yoksa temel kurallar. Tanınmayan kural metni `her zaman sor` sayılır (kapı kapalı kalır)."""
    kurallar = dict.fromkeys(TEMEL, SOR)
    try:
        satirlar = yol(ayar).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return kurallar
    for s in satirlar:
        if m := _SATIR.match(s.strip()):
            kural = m.group("kural").strip().lower()
            kurallar[m.group("eylem")] = SORMA if kural == SORMA else SOR
    for e in TEMEL:
        kurallar[e] = SOR
    return kurallar


def gerekli_mi(eylem: str, ayar: Ayar | None = None) -> bool:
    """`eylem` kişiye sorulmalı mı. Temel ve bilinmeyen eylem hep True; yalnız dosyada `sorma` yazan temel dışı eylem False."""
    ad = eylem.strip().lower()
    if ad in TEMEL or ayar is None:
        return True
    return oku(ayar).get(ad, SOR) != SORMA


def _etkilesimli() -> bool:
    return sys.stdin is not None and sys.stdin.isatty()


def degistir(
    ayar: Ayar,
    eylem: str,
    kural: str,
    sor: Callable[[str], str] = input,
    etkilesimli: Callable[[], bool] = _etkilesimli,
) -> str:
    """`yh onay degistir`: kişi terminalde "evet" yazarsa kuralı değiştirir. İşçi oturumu, etkileşimsiz çağrı, temel eylemi
    gevşetme ve geçersiz ad `YhHata`. Döner: tek satır sonuç."""
    from . import olay
    from .bicim import not_yaz

    if os.environ.get("YH_KOS_SURUCU"):
        raise YhHata("onay kuralları işçi oturumunda değiştirilemez; kişi kendi terminalinde `yh onay degistir` çalıştırır")
    ad = eylem.strip().lower()
    if not _EYLEM.fullmatch(ad):
        raise YhHata(f"eylem adı küçük harf, rakam ve alt çizgi olmalı: {eylem!r}")
    yeni = {"sor": SOR, SOR: SOR, "sorma": SORMA}.get(kural.strip().lower())
    if yeni is None:
        raise YhHata("kural: sor | sorma")
    if ad in TEMEL and yeni == SORMA:
        raise YhHata(f"`{ad}` her zaman sorulur; gevşetilemez")
    if not etkilesimli():
        raise YhHata("onay kuralı yalnız etkileşimli terminalde değişir (kişi \"evet\" yazar)")
    kurallar = oku(ayar)
    eski = kurallar.get(ad, SOR)
    if eski == yeni and yol(ayar).is_file():
        return f"değişiklik yok: {ad} zaten {yeni}"
    cevap = sor(f"`{ad}` kuralı \"{eski}\" → \"{yeni}\" olacak. Onaylamak için evet yaz: ")
    if cevap.strip().lower() != "evet":
        return "değiştirilmedi (onay verilmedi)"
    kurallar[ad] = yeni
    hedef = yol(ayar)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    not_yaz(hedef, metin(kurallar).splitlines())
    olay.yaz(ayar.durum_dizini, "onay_degisti", eylem=ad, eski=eski, yeni=yeni)
    return f"{ad}: {eski} → {yeni} ({DOSYA.as_posix()})"


def liste_metni(ayar: Ayar) -> str:
    k = oku(ayar)
    kaynak = DOSYA.as_posix() if yol(ayar).is_file() else f"{DOSYA.as_posix()} yok; temel kurallar"
    return "\n".join([f"onay kuralları ({kaynak})", *(f"  {e}: {k[e]}" for e in [*TEMEL, *sorted(set(k) - set(TEMEL))])])

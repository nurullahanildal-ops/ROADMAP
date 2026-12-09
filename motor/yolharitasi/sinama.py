"""Sınama politikası (F-0091): makine başına sınama seçimi ve yük eşiği.

Karar koordinatörde; bu modül yalnız saf karar verir (ağ, süreç, dosya yok).
`once`: yük ne olursa olsun hemen sına. `bosta`: yük eşiğin altındaysa sına,
değilse beklet. `hayir`: bu makine sınamaz.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

POLITIKALAR = ("once", "bosta", "hayir")
VARSAYILAN_POLITIKA = "bosta"
VARSAYILAN_ESIK = 0.7  # 0..1 arası: CPU doluluk oranı


@dataclass(frozen=True)
class SinamaAyar:
    politika: str = VARSAYILAN_POLITIKA
    yuk_esik: float = VARSAYILAN_ESIK


@dataclass(frozen=True)
class Karar:
    sina: bool
    neden: str


def ayar_oku(ham: dict[str, Any] | None, makine: str | None = None) -> SinamaAyar:
    """`[sinama]` tablosu; `[sinama.makine.<ad>]` makineye özel değeri ezer.

    Bilinmeyen politika ya da aralık dışı eşik sessizce varsayılana düşmez: hata verir.
    """
    ust = (ham or {}).get("sinama", {})
    if not isinstance(ust, dict):
        raise ValueError("[sinama] tablo olmalı")
    ozel = ust.get("makine", {}).get(makine, {}) if makine else {}
    if not isinstance(ozel, dict):
        raise ValueError(f"[sinama.makine.{makine}] tablo olmalı")
    politika = ozel.get("politika", ust.get("politika", VARSAYILAN_POLITIKA))
    esik = ozel.get("yuk_esik", ust.get("yuk_esik", VARSAYILAN_ESIK))
    if politika not in POLITIKALAR:
        raise ValueError(f"sınama politikası {'|'.join(POLITIKALAR)} olmalı: {politika!r}")
    if isinstance(esik, bool) or not isinstance(esik, int | float) or not 0 < esik <= 1:
        raise ValueError(f"yük eşiği 0 ile 1 arasında olmalı: {esik!r}")
    return SinamaAyar(politika, float(esik))


def karar_ver(ayar: SinamaAyar, yuk: float | None) -> Karar:
    """Makine şimdi sınasın mı? `yuk` 0..1; ölçülemediyse None (bosta'da güvenli yan: bekle)."""
    if ayar.politika == "hayir":
        return Karar(False, "politika hayır: bu makine sınamaz")
    if ayar.politika == "once":
        return Karar(True, "politika önce: yüke bakılmaz")
    if yuk is None:
        return Karar(False, "yük ölçülemedi: boşta beklenir")
    if yuk < ayar.yuk_esik:
        return Karar(True, f"yük {yuk:.2f} eşiğin ({ayar.yuk_esik:.2f}) altında")
    return Karar(False, f"yük {yuk:.2f} eşikte ya da üstünde ({ayar.yuk_esik:.2f})")


def sinayici_sec(
    makineler: dict[str, tuple[SinamaAyar, float | None]],
) -> list[str]:
    """Koordinatör girdisi: {makine: (ayar, yük)} -> şimdi sınayabilecekler, yüke göre azalan boşluk sırasıyla.

    Önce politikası `once` olanlar, sonra `bosta` olup boş olanlar (en düşük yük başta).
    """
    adaylar: list[tuple[int, float, str]] = []
    for ad, (ayar, yuk) in makineler.items():
        if karar_ver(ayar, yuk).sina:
            adaylar.append((0 if ayar.politika == "once" else 1, yuk if yuk is not None else 0.0, ad))
    return [ad for _, _, ad in sorted(adaylar)]


# --- Sınama durum modeli (MOT-KOS-137a) ---
# Sonuç beş durumdan biridir; "hiç test seçilmedi" geçti sayılmaz.
DURUMLAR = ("gecti", "kaldi", "hata", "atlandi", "secilmedi")
# Yalnız `gecti` işi kapatmaya yeter.
GECER = frozenset({"gecti"})


def durum_belirle(
    secilen: int, gecen: int = 0, kalan: int = 0, hata: bool = False,
    atlandi: bool = False,
) -> str:
    """Sayımlardan tek durum üretir. Önce hata, sonra atlama; sıfır test
    seçilmişse `secilmedi` (geçti DEĞİL); kalan varsa `kaldi`."""
    if hata:
        return "hata"
    if atlandi:
        return "atlandi"
    if secilen <= 0:
        return "secilmedi"
    if kalan > 0 or gecen < secilen:
        return "kaldi"
    return "gecti"


def gecti_mi(durum: str) -> bool:
    if durum not in DURUMLAR:
        raise ValueError(f"bilinmeyen sınama durumu: {durum}")
    return durum in GECER

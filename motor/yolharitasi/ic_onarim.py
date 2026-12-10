"""İç onarım işleri (K-0232, MOT-KOS-90): koşucunun kendi bulduğu kırıklar sırayı beslemesin.

İç onarım: `bulundu::` bağıyla açılmış, denetim anahtarı (`ice::`) ve dış kaynağı (`kaynak::`) olmayan madde; yani
işçinin ya da koşucunun yolda bulup `yh ekle --bulundu` ile açtığı iş. Kuralları:

- önem sırası bunlara P0 değil P3 yazar (kişinin ya da başka adımın yazdığı öncelik korunur);
- açık iç onarım için tavan var (`[kos] ic_onarim_tavan`, öntanım 5); tavan doluyken yeni iç onarım `kuyruk:: sonra`
  alır ve tavanın altına inilene kadar sıraya girmez. Kuyruktakiler harita sırasıyla serbest kalır.
"""

from __future__ import annotations

from typing import Any

from .bicim import BITMIS, Madde
from .harita import Harita

TAVAN = 5
KUYRUK = "sonra"
NEDEN = "sonra kuyruğu: iç onarım tavanı dolu (K-0232)"


def tavan(ayar: Any) -> int:
    try:
        return max(0, int((ayar.ham.get("kos", {}) or {}).get("ic_onarim_tavan", TAVAN)))
    except (TypeError, ValueError):
        return TAVAN


def mi(m: Madde) -> bool:
    """Madde koşucunun kendi bulduğu iç onarım mı (`bulundu::` var; `ice::` / `kaynak::` yok)."""
    return bool(m.deger("bulundu")) and not m.deger("ice") and not m.deger("kaynak")


def kuyrukta(m: Madde) -> bool:
    return str(m.deger("kuyruk") or "").strip().lower() == KUYRUK


def _acik(h: Harita, m: Madde) -> bool:
    return m.yaprak and h.etkin(m) not in BITMIS


def durum(h: Harita) -> tuple[int, list[str]]:
    """(kuyruk dışı açık iç onarım sayısı, kuyrukta bekleyenlerin harita sırasıyla kimlikleri). Haritada önbellekli."""
    onbellek: tuple[int, list[str]] | None = getattr(h, "_ic_onarim", None)
    if onbellek is not None:
        return onbellek
    aktif = 0
    sira: list[str] = []
    for m in h.maddeler.values():
        if not (mi(m) and _acik(h, m)):
            continue
        if kuyrukta(m) and m.kutu != "/":
            sira.append(m.id)
        else:
            aktif += 1
    sonuc = (aktif, sira)
    h._ic_onarim = sonuc  # type: ignore[attr-defined]
    return sonuc


def dolu(h: Harita) -> bool:
    """Yeni iç onarım kuyruğa mı gitmeli: açık (kuyruk dışı + kuyruktaki) iç onarım tavana ulaştı."""
    aktif, bekleyen = durum(h)
    return aktif + len(bekleyen) >= tavan(h.ayar)


def takili(h: Harita, m: Madde) -> bool:
    """Madde kendi nedeniyle ilerleyemiyor: kutu `[!]` / `[?]` / `[-]`, üstü takılı, bitmemiş bağımlılık ya da kişi
    kapısı. Böyle madde koşucunun emeğini tutmaz; tavanda yer de tutmaz."""
    from .sira import kapi

    if m.kutu not in " /" or any(a.kutu in "?!-" for a in h.atalar(m)):
        return True
    for x in [m, *h.atalar(m)]:
        for d in x.bagimli:
            dm = h.maddeler.get(d)
            if dm is None or h.etkin(dm) not in BITMIS:
                return True
    return kapi(h, m, otomatik=True) is not None


def _serbest(h: Harita) -> list[str]:
    """Kuyruktan sıraya girebilecekler: takılı olmayan kuyruk maddeleri, harita sırasıyla, ilerleyebilen aktif iç
    onarımdan arta kalan boş yer kadar. 2026-12-10: boş 3 yeri `[!]`, bağımlılık ve kişi onayı bekleyen üç kuyruk başı
    tuttu; arkadaki 4 hazır madde sıraya giremedi, iki makinenin koşusu "hazır madde yok" diye durdu."""
    onbellek: list[str] | None = getattr(h, "_ic_onarim_serbest", None)
    if onbellek is not None:
        return onbellek
    calisan = sum(
        1 for m in h.maddeler.values() if mi(m) and _acik(h, m) and not (kuyrukta(m) and m.kutu != "/") and not takili(h, m)
    )
    _, bekleyen = durum(h)
    ilerler = [i for i in bekleyen if not takili(h, h.maddeler[i])]
    sonuc = ilerler[: max(0, tavan(h.ayar) - calisan)]
    h._ic_onarim_serbest = sonuc  # type: ignore[attr-defined]
    return sonuc


def bekler(h: Harita, m: Madde) -> bool:
    """Kuyruktaki madde henüz sıraya giremez: ilerleyebilen aktif iç onarımdan arta kalan boş yer kadar, takılı olmayan
    kuyruk başı serbest kalır. Takılı madde burada beklemez: kendi nedeni (kapı, bağımlılık, durum) görünür."""
    if not kuyrukta(m) or m.kutu == "/" or not mi(m):
        return False
    if takili(h, m):
        return False
    return m.id not in _serbest(h)

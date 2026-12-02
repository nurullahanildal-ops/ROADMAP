"""MOT-BAS-90: kişinin görseli depoda varken kabulde 'ajan varsayımı' düzeni belirlemez.

Kişi maket görseli verdiyse (`yol-haritasi/maket/`) ve madde kabulü düzeni 'ajan varsayımı' diye kabul ediyorsa,
görsele bakılır; çelişiyorsa kişiye sorulur. Bu denetim yalnız durumu yakalar ve uyarı metni üretir.
"""

from __future__ import annotations

from pathlib import Path

GORSEL_UZANTI = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"})
IZ = "ajan varsayımı"
KLASOR = ("yol-haritasi", "maket")


def maket_gorselleri(kok: Path) -> list[str]:
    klasor = kok.joinpath(*KLASOR)
    if not klasor.is_dir():
        return []
    return sorted(p.name for p in klasor.iterdir() if p.is_file() and p.suffix.lower() in GORSEL_UZANTI)


def varsayim_uyarisi(kabul: str, kok: Path) -> str | None:
    """Kabul 'ajan varsayımı' diyor ve maket görseli varsa uyarı metni; yoksa None."""
    if IZ not in kabul.casefold().replace("İ", "i"):
        return None
    gorseller = maket_gorselleri(kok)
    if not gorseller:
        return None
    return (
        f"kabulde '{IZ}' var ama kişinin maket görseli depoda ({', '.join(gorseller)}): "
        "düzen kararını görselden oku; çelişiyorsa kişiye sor"
    )

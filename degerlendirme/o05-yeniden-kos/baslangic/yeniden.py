"""Düşen test modülünü yeniden koşma."""

from collections.abc import Callable


def kos(moduller: list[str], calistir: Callable[[str], bool], yeniden: int = 0) -> dict[str, list[str]]:
    sonuc: dict[str, list[str]] = {"gecti": [], "kararsiz": [], "dustu": []}
    for m in moduller:
        if calistir(m):
            sonuc["gecti"].append(m)
        else:
            sonuc["dustu"].append(m)
    return sonuc

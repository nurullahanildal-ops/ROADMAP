"""Düşen test modülünü yeniden koşma."""

from collections.abc import Callable


def _dene(calistir: Callable[[str], bool], m: str) -> bool:
    try:
        return bool(calistir(m))
    except Exception:
        return False


def kos(moduller: list[str], calistir: Callable[[str], bool], yeniden: int = 0) -> dict[str, list[str]]:
    if yeniden < 0:
        raise ValueError("yeniden negatif olamaz")
    sonuc: dict[str, list[str]] = {"gecti": [], "kararsiz": [], "dustu": []}
    dusen = [m for m in moduller if not _dene(calistir, m)]
    gecen = [m for m in moduller if m not in dusen]
    kararsiz: list[str] = []
    for _ in range(yeniden):
        if not dusen:
            break
        kalan = []
        for m in dusen:
            (kararsiz if _dene(calistir, m) else kalan).append(m)
        dusen = kalan
    sonuc["gecti"] = gecen
    sonuc["kararsiz"] = [m for m in moduller if m in kararsiz]
    sonuc["dustu"] = [m for m in moduller if m in dusen]
    return sonuc

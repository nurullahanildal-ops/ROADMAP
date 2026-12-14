"""Harita notu: madde işaretleri ve alanları. Satır biçimi: `- [ ] KOD başlık`, alan: `  ad:: değer`."""

import threading
from collections.abc import Callable
from pathlib import Path

_KILIT = threading.RLock()  # gerçek sistemde dosya kilidi; aynı iş parçacığı iç içe alabilir
ARA_KANCA: Callable[[], None] | None = None  # testler okuma ile yazma arasına iş sokar


def _oku(yol: Path) -> list[str]:
    return yol.read_text(encoding="utf-8").splitlines()


def _yaz(yol: Path, satirlar: list[str]) -> None:
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def _madde(satirlar: list[str], kod: str) -> int:
    for i, s in enumerate(satirlar):
        if s.startswith(("- [ ] ", "- [x] ")) and s[6:].split(" ", 1)[0] == kod:
            return i
    raise KeyError(kod)


def _alan_bitisi(satirlar: list[str], i: int) -> int:
    j = i + 1
    while j < len(satirlar) and satirlar[j].startswith("  ") and ":: " in satirlar[j]:
        j += 1
    return j


def bitti(yol: Path, kod: str) -> None:
    with _KILIT:
        satirlar = _oku(yol)
        i = _madde(satirlar, kod)
        satirlar[i] = "- [x] " + satirlar[i][6:]
        _yaz(yol, satirlar)


def alan_yaz(yol: Path, kod: str, alan: str, deger: str) -> None:
    with _KILIT:
        satirlar = _oku(yol)
        if ARA_KANCA is not None:
            ARA_KANCA()
        i = _madde(satirlar, kod)
        son = _alan_bitisi(satirlar, i)
        for j in range(i + 1, son):
            if satirlar[j].strip().startswith(alan + ":: "):
                satirlar[j] = f"  {alan}:: {deger}"
                break
        else:
            satirlar.insert(son, f"  {alan}:: {deger}")
        _yaz(yol, satirlar)


def alan_sil(yol: Path, kod: str, alan: str) -> None:
    with _KILIT:
        satirlar = _oku(yol)
        if ARA_KANCA is not None:
            ARA_KANCA()
        i = _madde(satirlar, kod)
        son = _alan_bitisi(satirlar, i)
        satirlar = [s for j, s in enumerate(satirlar) if not (i < j < son and s.strip().startswith(alan + ":: "))]
        _yaz(yol, satirlar)


def etiketle(yol: Path, kod: str, etiket: str) -> None:
    with _KILIT:
        alan_yaz(yol, kod, "etiket", etiket)

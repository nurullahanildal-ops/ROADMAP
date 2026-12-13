"""CHANGELOG denetimi."""

import re

BASLIK = re.compile(r"^##\s*\[(yayımlanmamış|unreleased)\]", re.IGNORECASE)


def _bolum(metin: str) -> list[str] | None:
    satirlar = metin.splitlines()
    for i, s in enumerate(satirlar):
        if BASLIK.match(s.strip()):
            govde = []
            for t in satirlar[i + 1:]:
                if t.startswith("## "):
                    break
                if t.strip():
                    govde.append(t.rstrip())
            return govde
    return None


def yayimlanmamis_degisti(eski: str, yeni: str) -> bool:
    y = _bolum(yeni)
    if y is None:
        return False
    e = _bolum(eski)
    return bool(y) if e is None else e != y

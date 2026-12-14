"""Bitmiş iş kapısı."""

import re

TEST_IZI = re.compile(r"Ran \d+ tests?\b[\s\S]*?\bOK\b|\b\d+ OK\b")


def _yol(y: str) -> str:
    y = y.replace("\\", "/")
    while y.startswith("./"):
        y = y[2:]
    return y


def eksikler(degisen: list[str], kanit: str, boy: str, alanlar: dict[str, str]) -> list[str]:
    yollar = [_yol(y) for y in degisen]
    kod = any(y.startswith("motor/") and y.endswith(".py") for y in yollar)
    sonuc = []
    if kod and not any(y.startswith("tests/") for y in yollar):
        sonuc.append("test değişmedi")
    if kod and not TEST_IZI.search(kanit):
        sonuc.append("kanıtta test izi yok")
    if kod and "CHANGELOG.md" not in yollar:
        sonuc.append("CHANGELOG değişmedi")
    if boy.upper() in ("L", "XL") and not str(alanlar.get("arastirma", "")).strip():
        sonuc.append("araştırma yok")
    return sonuc

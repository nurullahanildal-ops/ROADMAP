"""Günlük metninde gizli değer maskeleme."""


def maskele(metin: str, gizliler: list[str]) -> str:
    for g in gizliler:
        metin = metin.replace(g, "***")
    return metin

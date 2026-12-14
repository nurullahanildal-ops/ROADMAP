"""Günlük metninde gizli değer maskeleme."""

import re

ORTU = "***"
KULLANICI = re.compile(r"(\b[a-zA-Z][\w+.-]*://)[^/\s@]+@")
YETKI = re.compile(r"(Authorization:\s*(?:Bearer|Basic)\s+)\S+", re.IGNORECASE)
PARAMETRE = re.compile(r"([?&](?:key|api_key|apikey|token|access_token|secret|password)=)[^&#\s]*", re.IGNORECASE)


def maskele(metin: str, gizliler: list[str]) -> str:
    for g in sorted({g for g in gizliler if g.strip()}, key=len, reverse=True):
        metin = metin.replace(g, ORTU)
    metin = KULLANICI.sub(lambda m: m.group(1) + ORTU + "@", metin)
    metin = YETKI.sub(lambda m: m.group(1) + ORTU, metin)
    return PARAMETRE.sub(lambda m: m.group(1) + ORTU, metin)

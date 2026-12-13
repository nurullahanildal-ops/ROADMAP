"""Ayardaki komut metnini ayırma."""

import shlex


def ayir(metin: str) -> list[str]:
    sonuc = []
    for p in shlex.split(metin, posix=False):
        if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'":
            p = p[1:-1]
        sonuc.append(p)
    return sonuc

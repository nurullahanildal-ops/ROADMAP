"""Toplama araç denetimi (MOT-BAS-30b, F-0027): dal aracı, uvx, npx var mı; yoksa Türkçe kurulum adımı.

Yalnız arar ve söyler. Hiçbir şey kurmaz, indirmez; kurulum kişiye sorulur (CLAUDE.md sınırı).
`git` zorunlu temel, öteki üçü hazır araçların kapısı (TASARIM §28).
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from typing import Any

# (ad, aranan komutlar, ne işe yarar, Türkçe kurulum adımı)
ARACLAR: tuple[tuple[str, tuple[str, ...], str, str], ...] = (
    ("git", ("git",), "dallar, stash, geçmiş", "Git'i git-scm.com adresinden kur; kurulumdan sonra terminali yeniden aç."),
    (
        "git-town",
        ("git-town",),
        "dal işi: eşitle, gönder, temizle",
        "Bu makinede winget'te paket yok, indirilen exe Uygulama Denetimi'ne takılıyor; "
        "izinli kurulum yoksa düz git yolu kullanılır. "
        "Kurulduysa `git town --version` çıkış kodu 0 olmalı (yalnız PATH'te görünmesi yetmez).",
    ),
    (
        "uvx",
        ("uvx",),
        "ölü kod (vulture) araçlarını indirip çalıştırır",
        "`uv` kurulunca gelir: `winget install astral-sh.uv`; sonra `uvx --version` ile dene.",
    ),
    (
        "npx",
        ("npx",),
        "ölü kod (knip) ve kopya kod (jscpd) araçlarını çalıştırır",
        "Node.js kurulunca gelir: `winget install OpenJS.NodeJS.LTS`; sonra `npx --version` ile dene.",
    ),
)


def denetle(bul: Callable[[str], str | None] = shutil.which) -> list[dict[str, Any]]:
    """Her araç için {ad, var, yol, ne, kurulum}. `bul` sınama için değiştirilebilir."""
    sonuc: list[dict[str, Any]] = []
    for ad, komutlar, ne, kurulum in ARACLAR:
        yol = ""
        for k in komutlar:
            yol = bul(k) or ""
            if yol:
                break
        sonuc.append({"ad": ad, "var": bool(yol), "yol": yol, "ne": ne, "kurulum": kurulum})
    return sonuc


def metin(sonuc: list[dict[str, Any]]) -> str:
    """Kişiye düz Türkçe özet; eksik varsa kurulum adımı ve 'kurmadım, ister misin' sorusu."""
    satirlar = [("var   " if s["var"] else "YOK   ") + f"{s['ad']} — {s['ne']}" for s in sonuc]
    eksik = [s for s in sonuc if not s["var"]]
    if not eksik:
        return "\n".join(satirlar + ["Hepsi kurulu; toplama adımları sürebilir."])
    satirlar.append("")
    satirlar.append("Eksikler ve kurulum adımı (hiçbiri kurulmadı):")
    satirlar += [f"- {s['ad']}: {s['kurulum']}" for s in eksik]
    satirlar.append("Kurmamı ister misin? Sen onaylamadan kurmam.")
    return "\n".join(satirlar)

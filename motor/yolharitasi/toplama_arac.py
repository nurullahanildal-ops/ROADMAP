"""Toplama araç denetimi (MOT-BAS-30b, F-0027): git, uvx, npx var mı; yoksa Türkçe kurulum adımı.

Yalnız arar ve söyler. Hiçbir şey kurmaz, indirmez; kurulum kişiye sorulur (CLAUDE.md sınırı).
`git` zorunlu temel ve dal işinin tamamı (K-0211: git-town bırakıldı, imzasız exe Akıllı Uygulama Denetimi'ne takılıyor);
`uvx` / `npx` hazır ölü / kopya kod araçlarının kapısı (TASARIM §28).
"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from typing import Any

# (ad, aranan komutlar, ne işe yarar, Türkçe kurulum adımı)
ARACLAR: tuple[tuple[str, tuple[str, ...], str, str], ...] = (
    (
        "git",
        ("git",),
        "dallar, stash, geçmiş; dal işi (birleştir, temizle, geri al)",
        "Git'i git-scm.com adresinden kur; kurulumdan sonra terminali yeniden aç.",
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


def akilli_denetim() -> bool | None:
    """Akıllı Uygulama Denetimi açık mı (yalnız okur). Windows dışında ya da okunamazsa None (MOT-BAS-107)."""
    if sys.platform != "win32":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\CI\Policy") as k:
            deger, _ = winreg.QueryValueEx(k, "VerifiedAndReputablePolicyState")
    except OSError:
        return None
    return int(deger) == 1


def metin(sonuc: list[dict[str, Any]], denetim: bool | None = None) -> str:
    """Kişiye düz Türkçe özet; eksik varsa kurulum adımı ve 'kurmadım, ister misin' sorusu.

    `denetim` True ise (Akıllı Uygulama Denetimi açık) kurulum önerisinden önce imza uyarısı gelir:
    imzasız exe / msi engellenir; indirilen dosyada `Get-AuthenticodeSignature` bakılır (MOT-BAS-107).
    """
    satirlar = [("var   " if s["var"] else "YOK   ") + f"{s['ad']} — {s['ne']}" for s in sonuc]
    eksik = [s for s in sonuc if not s["var"]]
    if not eksik:
        return "\n".join(satirlar + ["Hepsi kurulu; toplama adımları sürebilir."])
    satirlar.append("")
    if denetim:
        satirlar.append(
            "Akıllı Uygulama Denetimi açık: imzasız exe / msi engellenir. İndirdiğin dosyada önce "
            "`Get-AuthenticodeSignature <dosya>` bak; NotSigned ise kurma, mevcut araçla yol bul."
        )
    satirlar.append("Eksikler ve kurulum adımı (hiçbiri kurulmadı):")
    satirlar += [f"- {s['ad']}: {s['kurulum']}" for s in eksik]
    satirlar.append("Kurmamı ister misin? Sen onaylamadan kurmam.")
    return "\n".join(satirlar)

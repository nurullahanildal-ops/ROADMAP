"""EKO-CKR-1a: sürümlü ekosistem şeması ve doğrulayıcı.

Kayıt belgesi (`yol-haritasi/eko/*.toml`, ayrıştırılmış sözlük) `bicim = 1` taşır ve dokuz tür tablosu içerebilir
(`[[proje]]`, `[[makine]]`, …). Doğrulayıcı hata listesi verir, istisna atmaz: bozuk kayıt tek kayıtta kalır
(EKO-CKR-1d bunun üstüne kurulur). Kayıtta kişisel yol, makine adı ya da adres yok; makineye özel değerler
makine kaydında (`~/.yolharitasi/makineler.toml`) kalır.
"""

from __future__ import annotations

import re
from typing import Any

BICIM = 1

# tür -> (zorunlu alanlar, isteğe bağlı alanlar); değer: kabul edilen Python türü ya da türler
SEMA: dict[str, tuple[dict[str, type | tuple[type, ...]], dict[str, type | tuple[type, ...]]]] = {
    "proje": ({"ad": str}, {"tur": str, "aciklama": str, "etiketler": list, "durum": str}),
    "makine": ({"ad": str}, {"rol": str, "isletim": str, "yetenekler": list, "aciklama": str}),
    "ajan": ({"ad": str}, {"rol": str, "model": str, "skiller": list, "aciklama": str}),
    "skill": ({"ad": str}, {"surum": str, "kapsam": str, "aciklama": str}),
    "mcp": ({"ad": str}, {"tur": str, "araclar": list, "aciklama": str}),
    "hook": ({"ad": str, "olay": str}, {"aciklama": str, "acik": bool}),
    "model": ({"ad": str}, {"saglayici": str, "efor": str, "aciklama": str}),
    "sorun": ({"id": str, "baslik": str}, {"ciddiyet": str, "durum": str, "proje": str, "aciklama": str}),
    "varlik": ({"ad": str}, {"tur": str, "proje": str, "aciklama": str, "etiketler": list}),
}

TURLER = tuple(SEMA)

_AD = re.compile(r"^[^\s\\/:*?\"<>|][^\\/:*?\"<>|]*$")
# kişisel / mutlak yol izi: sürücü harfi, UNC, ev dizini, kullanıcı klasörü
_KISISEL_YOL = re.compile(
    r"(?:^|[\s\"'=(])(?:[A-Za-z]:[\\/]|\\\\[^\\\s]|~[\\/]|/(?:home|Users|root)/)|[\\/]Users[\\/]",
    re.IGNORECASE,
)


def _kisisel_yol_var(deger: Any) -> bool:
    if isinstance(deger, str):
        return bool(_KISISEL_YOL.search(deger))
    if isinstance(deger, list):
        return any(_kisisel_yol_var(d) for d in deger)
    if isinstance(deger, dict):
        return any(_kisisel_yol_var(d) for d in deger.values())
    return False


def _tur_adi(t: type | tuple[type, ...]) -> str:
    return "/".join(x.__name__ for x in (t if isinstance(t, tuple) else (t,)))


def kayit_dogrula(tur: str, kayit: Any) -> list[str]:
    """Tek kaydı doğrular; hata iletilerini döndürür (boş liste = geçerli)."""
    if tur not in SEMA:
        return [f"bilinmeyen tür: {tur}"]
    if not isinstance(kayit, dict):
        return [f"{tur}: kayıt tablo olmalı"]
    zorunlu, istege_bagli = SEMA[tur]
    hatalar: list[str] = []
    for alan in zorunlu:
        if alan not in kayit:
            hatalar.append(f"{tur}: zorunlu alan eksik: {alan}")
    for alan, deger in kayit.items():
        beklenen = zorunlu.get(alan) or istege_bagli.get(alan)
        if beklenen is None:
            hatalar.append(f"{tur}: bilinmeyen alan: {alan}")
            continue
        tip = beklenen
        # bool, int'in alt sınıfıdır; str/list beklerken sorun değil, ama bool beklenmeyen yerde kabul edilmez
        if not isinstance(deger, tip) or (isinstance(deger, bool) and bool not in (tip if isinstance(tip, tuple) else (tip,))):
            hatalar.append(f"{tur}.{alan}: {_tur_adi(tip)} olmalı")
            continue
        if isinstance(deger, str) and alan in ("ad", "id", "baslik") and not deger.strip():
            hatalar.append(f"{tur}.{alan}: boş olamaz")
        if alan == "ad" and isinstance(deger, str) and deger.strip() and not _AD.match(deger):
            hatalar.append(f"{tur}.ad: yol ayracı ya da yasak karakter içeremez")
        if isinstance(deger, list) and not all(isinstance(x, str) for x in deger):
            hatalar.append(f"{tur}.{alan}: yalnız metin öğeleri")
        if _kisisel_yol_var(deger):
            hatalar.append(f"{tur}.{alan}: kişisel yol olamaz")
    return hatalar


def dogrula(belge: Any) -> list[str]:
    """Bütün belgeyi doğrular: `bicim`, bilinmeyen tablo, her kayıt. Boş liste = geçerli."""
    if not isinstance(belge, dict):
        return ["belge tablo olmalı"]
    hatalar: list[str] = []
    bicim = belge.get("bicim")
    if bicim is None:
        hatalar.append("bicim eksik")
    elif isinstance(bicim, bool) or not isinstance(bicim, int):
        hatalar.append("bicim tam sayı olmalı")
    elif bicim != BICIM:
        hatalar.append(f"bicim desteklenmiyor: {bicim} (bu sürüm {BICIM})")
    for anahtar, deger in belge.items():
        if anahtar == "bicim":
            continue
        if anahtar not in SEMA:
            hatalar.append(f"bilinmeyen tablo: {anahtar}")
            continue
        if not isinstance(deger, list):
            hatalar.append(f"{anahtar}: kayıt listesi olmalı ([[{anahtar}]])")
            continue
        for i, kayit in enumerate(deger, 1):
            hatalar.extend(f"{anahtar} #{i}: {h}" for h in kayit_dogrula(anahtar, kayit))
    return hatalar

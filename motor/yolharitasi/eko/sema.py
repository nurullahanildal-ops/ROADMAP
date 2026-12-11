"""EKO-CKR-1a: sürümlü ekosistem şeması ve doğrulayıcı.

Kayıt belgesi (`yol-haritasi/eko/*.toml`, ayrıştırılmış sözlük) `bicim = 1` ya da `2` taşır ve dokuz tür tablosu
içerebilir (`[[proje]]`, `[[makine]]`, …). `bicim = 2` (EKO-CKR-10a) proje kaydına `ust`, `gorunen`, `modul` ekler ve
`tur` değerini `PROJE_TURLERI` ile sınırlar; eski belge `goc` ile yeni biçime çevrilir.
Doğrulayıcı hata listesi verir, istisna atmaz: bozuk kayıt tek kayıtta kalır
(EKO-CKR-1d bunun üstüne kurulur). Kayıtta kişisel yol, makine adı ya da adres yok; makineye özel değerler
makine kaydında (`~/.yolharitasi/makineler.toml`) kalır.
"""

from __future__ import annotations

import re
from typing import Any

BICIM = 1  # taban biçim: yeni alan kullanmayan belge bununla yazılır
BICIM_PROJE = 2  # proje hiyerarşisi
DESTEKLENEN = (BICIM, BICIM_PROJE)

PROJE_TURLERI = ("sirket", "motor", "urun", "musteri", "arac", "deney")
_YENI_PROJE_ALANLARI = ("ust", "gorunen", "modul")

# tür -> (zorunlu alanlar, isteğe bağlı alanlar); değer: kabul edilen Python türü ya da türler
SEMA: dict[str, tuple[dict[str, type | tuple[type, ...]], dict[str, type | tuple[type, ...]]]] = {
    "proje": (
        {"ad": str},
        {"tur": str, "aciklama": str, "etiketler": list, "durum": str, "ust": str, "gorunen": str, "modul": dict},
    ),
    "makine": ({"ad": str}, {"rol": str, "isletim": str, "yetenekler": list, "aciklama": str}),
    "ajan": ({"ad": str}, {"rol": str, "model": str, "skiller": list, "aciklama": str}),
    "skill": ({"ad": str}, {"surum": str, "kapsam": str, "aciklama": str}),
    "mcp": ({"ad": str}, {"tur": str, "araclar": list, "aciklama": str}),
    "hook": ({"ad": str, "olay": str}, {"aciklama": str, "acik": bool}),
    "model": (
        {"ad": str},
        {
            "saglayici": str, "efor": str, "aciklama": str,
            # model kataloğu (EKO-VRZ-3b, K-0887); `dosya` yalnız dosya adıdır, yol değil
            "surum": str, "sha256": str, "boyut": int, "makine": str, "calistirici": str, "dosya": str,
        },
    ),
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


def _modul_hatalari(modul: dict[Any, Any]) -> list[str]:
    """`modul` tablosu: modül adı -> proje köküne göreli yol."""
    hatalar: list[str] = []
    for ad, yol in modul.items():
        if not isinstance(ad, str) or not _AD.match(ad.strip()):
            hatalar.append(f"proje.modul: geçersiz modül adı: {ad!r}")
        if not isinstance(yol, str) or not yol.strip():
            hatalar.append(f"proje.modul.{ad}: göreli yol olmalı")
            continue
        parcalar = yol.strip().replace("\\", "/").split("/")
        if parcalar[0] in ("", "~") or ":" in parcalar[0] or ".." in parcalar:
            hatalar.append(f"proje.modul.{ad}: göreli yol olmalı (kök dışına çıkamaz)")
    return hatalar


def kayit_dogrula(tur: str, kayit: Any, bicim: int | None = None) -> list[str]:
    """Tek kaydı doğrular; hata iletilerini döndürür (boş liste = geçerli).

    `bicim` verilmezse bütün bilinen alanlar kabul edilir; 1 yeni proje alanlarını tanımaz, 2 proje türünü sınırlar.
    """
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
        if beklenen is None or (bicim == BICIM and tur == "proje" and alan in _YENI_PROJE_ALANLARI):
            hatalar.append(f"{tur}: bilinmeyen alan: {alan}")
            continue
        tip = beklenen
        # bool, int'in alt sınıfıdır; str/list beklerken sorun değil, ama bool beklenmeyen yerde kabul edilmez
        if not isinstance(deger, tip) or (isinstance(deger, bool) and bool not in (tip if isinstance(tip, tuple) else (tip,))):
            hatalar.append(f"{tur}.{alan}: {_tur_adi(tip)} olmalı")
            continue
        if isinstance(deger, str) and alan in ("ad", "id", "baslik") and not deger.strip():
            hatalar.append(f"{tur}.{alan}: boş olamaz")
        if alan in ("ad", "ust") and isinstance(deger, str) and deger.strip() and not _AD.match(deger):
            hatalar.append(f"{tur}.{alan}: yol ayracı ya da yasak karakter içeremez")
        if alan in ("ust", "gorunen") and isinstance(deger, str) and not deger.strip():
            hatalar.append(f"{tur}.{alan}: boş olamaz")
        if bicim == BICIM_PROJE and tur == "proje" and alan == "tur" and deger not in PROJE_TURLERI:
            hatalar.append(f"proje.tur: şunlardan biri olmalı: {', '.join(PROJE_TURLERI)}")
        if isinstance(deger, dict):
            hatalar.extend(_modul_hatalari(deger))
        if isinstance(deger, list) and not all(isinstance(x, str) for x in deger):
            hatalar.append(f"{tur}.{alan}: yalnız metin öğeleri")
        if _kisisel_yol_var(deger):
            hatalar.append(f"{tur}.{alan}: kişisel yol olamaz")
    return hatalar


def ust_donguleri(kayitlar: list[Any]) -> list[str]:
    """Proje kayıtlarında döngülü `ust` zinciri; her döngü bir kez raporlanır. Kayıtta olmayan üst zinciri bitirir."""
    ust: dict[str, str] = {}
    for k in kayitlar:
        if isinstance(k, dict) and isinstance(k.get("ad"), str):
            u = k.get("ust")
            ust.setdefault(k["ad"].strip(), u.strip() if isinstance(u, str) else "")
    hatalar: list[str] = []
    bakilan: set[str] = set()
    for bas in ust:
        zincir: dict[str, None] = {}  # sıralı küme
        ad = bas
        while ad in ust and ad not in bakilan and ad not in zincir:
            zincir[ad] = None
            ad = ust[ad]
        if ad in zincir:
            adlar = list(zincir)
            dongu = adlar[adlar.index(ad):] + [ad]
            hatalar.append(f"proje: döngülü ust zinciri: {' > '.join(dongu)}")
        bakilan.update(zincir)
    return hatalar


def goc(belge: dict[str, Any]) -> dict[str, Any]:
    """`bicim = 1` belgesini 2'ye çevirir (girdi değişmez); başka biçim olduğu gibi döner.

    Proje kaydında `gorunen` yoksa ad olur; listede olmayan eski `tur` değeri kaybolmasın diye etiketlere taşınır.
    """
    if type(belge.get("bicim")) is not int or belge["bicim"] != BICIM:
        return belge
    yeni = {**belge, "bicim": BICIM_PROJE}
    if isinstance(belge.get("proje"), list):
        yeni["proje"] = [_proje_goc(k) for k in belge["proje"]]
    return yeni


def _proje_goc(kayit: Any) -> Any:
    if not isinstance(kayit, dict):
        return kayit
    yeni = dict(kayit)
    if isinstance(yeni.get("ad"), str):
        yeni.setdefault("gorunen", yeni["ad"].strip())
    eski = yeni.get("tur")
    if isinstance(eski, str) and eski not in PROJE_TURLERI:
        del yeni["tur"]
        etiketler = yeni.get("etiketler", [])
        if eski.strip() and isinstance(etiketler, list) and eski not in etiketler:
            yeni["etiketler"] = [*etiketler, eski]
    return yeni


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
    elif bicim not in DESTEKLENEN:
        hatalar.append(f"bicim desteklenmiyor: {bicim} (bu sürüm {', '.join(map(str, DESTEKLENEN))})")
    surum = bicim if type(bicim) is int and bicim in DESTEKLENEN else None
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
            hatalar.extend(f"{anahtar} #{i}: {h}" for h in kayit_dogrula(anahtar, kayit, surum))
        if anahtar == "proje":
            hatalar.extend(ust_donguleri(deger))
    return hatalar

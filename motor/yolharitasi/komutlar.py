"""Komut haritası (F-0021, MOT-HRT-27): `commands/*.md` ön bilgisinden komut listesi ve adım adım akış tarifleri.
Panelin Komutlar sekmesi `haritaveri.veri()["komutlar"]` alanını çizer. Yan etkisiz; dosya yazmaz."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

KAYNAK = Path(__file__).resolve().parent.parent.parent / "commands"

# Komutun ne zaman kullanılacağı (ön bilgide yok); anahtar komut adı, `/` olmadan.
ZAMAN: dict[str, str] = {
    "yh": "Oturuma her başlayışta ve ne yapacağını bilmediğinde.",
    "yh-kos": "Gündüz, sen başındayken işler sırayla yürüsün istediğinde.",
    "yh-gece": "Uyurken ya da uzaktayken; limitte bekler, sen yazsan da durmaz.",
    "yh-fikir": "Aklına yeni bir fikir geldiğinde.",
    "yh-sorgula": "Kod yazılmadan önce kararları ve belgeleri sınamak istediğinde.",
    "yh-yapilanlar": "Son koşuda neler olduğunu sade dille öğrenmek istediğinde.",
    "yh-tumyapilanlar": "Projenin başından beri yapılanları görmek istediğinde.",
}

# Akış tarifleri: (anahtar, ad, [(komut, açıklama), …]).
TARIFLER: list[tuple[str, str, list[tuple[str, str]]]] = [
    ("yeni", "Yeni proje", [
        ("/yh-kur", "projeye yol haritasını kurar"),
        ("/yh sorular", "kurulum sorularını cevaplarsın"),
        ("/yh-kos", "işleri sırayla yürütür"),
    ]),
    ("yarim", "Yarım proje", [
        ("/yh-kur", "yarım projeyi tarar, haritayı çıkarır"),
        ("/yh sorular", "zincir kendiliğinden sorular getirir; cevaplarsın"),
        ("/yh-kos", "kalan işleri yürütür (/yh-sorgula gerekmez)"),
    ]),
    ("gunduz", "Gündüz koşusu", [
        ("/yh-kos", "koşuyu başlatır"),
        ("/yh-kos durum", "nerede olduğuna bakarsın"),
        ("/yh-yapilanlar", "biten işleri sade dille okursun"),
    ]),
    ("gece", "Gece koşusu", [
        ("/yh-kos gece", "gece dalında başlatır, limitte bekler"),
        ("/yh-kos durum", "sabah ne olduğuna bakarsın"),
        ("/yh-yapilanlar tum", "başından beri yapılanları okursun"),
    ]),
    ("fikir", "Fikir", [
        ("/yh-fikir <not>", "fikri alır, soruları sorar"),
        ("/yh sorular", "soruları cevaplarsın"),
        ("/yh", "fikir haritaya yerleşir, sürersin"),
    ]),
    ("sorgu", "Sorgu", [
        ("/yh-sorgula", "kararları ve belgeleri tarar, inceler"),
        ("/yh-sorgula durum", "bulunanları gösterir"),
    ]),
    ("yayin", "Yayın", [
        ("yh yayinla <dosya>", "çıktıyı sürümleyerek yayınlar"),
        ("yh push", "değişiklikleri gönderir (kişiye sorulur)"),
    ]),
]


def _on_bilgi(yol: Path) -> dict[str, str]:
    metin = yol.read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---", metin, re.S)
    sonuc: dict[str, str] = {}
    for satir in (m.group(1) if m else "").splitlines():
        a, ayirac, d = satir.partition(":")
        if ayirac:
            sonuc[a.strip()] = d.strip().strip('"')
    return sonuc


def komut_listesi(kaynak: Path = KAYNAK) -> list[dict[str, str]]:
    """`commands/*.md` başına bir kayıt: ad (`/yh-kos`), ne (açıklama), arguman, zaman."""
    sonuc = []
    for yol in sorted(kaynak.glob("*.md")):
        on = _on_bilgi(yol)
        ne = on.get("description", "").removeprefix("Yol haritası — ")
        sonuc.append({"ad": "/" + yol.stem, "ne": ne, "arguman": on.get("argument-hint", ""), "zaman": ZAMAN.get(yol.stem, "")})
    return sonuc


def siradaki(anahtar: str, kurulu: bool, soru: int, canli: bool) -> int:
    """Tarifte sıradaki adımın sırası (0'dan). Kurulmamışsa ilk adım; bekleyen soru varsa `sorular`; koşu canlıysa `durum`."""
    if anahtar in ("yeni", "yarim"):
        return 0 if not kurulu else 1 if soru else 2
    if anahtar in ("gunduz", "gece"):
        return 1 if canli else 0
    if anahtar == "fikir":
        return 1 if soru else 0
    return 0


def komutlar(kurulu: bool = True, soru: int = 0, canli: bool = False, kaynak: Path = KAYNAK) -> dict[str, Any]:
    return {
        "liste": komut_listesi(kaynak),
        "tarifler": [
            {"anahtar": k, "ad": ad, "siradaki": siradaki(k, kurulu, soru, canli),
             "adimlar": [{"komut": c, "ne": n} for c, n in adimlar]}
            for k, ad, adimlar in TARIFLER
        ],
    }

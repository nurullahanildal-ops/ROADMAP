"""`yh init`: ayar + harita iskeleti + kategori notları (şablondan). Var olan dosyanın üstüne yazmaz."""

from __future__ import annotations

from pathlib import Path

from . import BICIM, olay
from .ayar import AYAR_ADI, SABLON_KOKU, Ayar, sablon_oku, yukle
from .bicim import not_yaz
from .hata import YhHata
from .islem import kategori_not_adi

KLASORLER = ("kategoriler", "alanlar", "kilometre", "sorunlar", "planlar", "_durum")


def ayar_metni(ad: str, kod: str, sablon: str, kasa: str, harita: str) -> list[str]:
    return [
        f"bicim = {BICIM}",
        "",
        "[proje]",
        f'ad = "{ad}"',
        f'kod = "{kod}"',
        f'sablon = "{sablon}"',
        f'kasa = "{kasa}"',
        f'harita = "{harita}"',
        "",
        "[kurallar]",
        "korunan_yollar = []",
        'otonom_kapsam = ["test", "kod", "dosya_adi", "sira", "kucuk_yeniden_plan", "kisi_fikri_yerlestir"]',
        'her_zaman_sor = ["push", "gizli", "CLAUDE.md", "silme", "kurulum"]',
        "",
        "[surucu]",
        "kademe = 1",
    ]


def init(
    kok: Path, ad: str = "", kod: str = "", sablon: str = "yazilim", kasa: str = ".", harita: str = "yol-haritasi"
) -> list[Path]:
    kok = kok.resolve()
    if not (SABLON_KOKU / sablon).is_dir():
        raise YhHata(f"şablon yok: {sablon}")
    olusan: list[Path] = []
    ayar_yolu = kok / AYAR_ADI
    if not ayar_yolu.exists():
        not_yaz(ayar_yolu, ayar_metni(ad or kok.name, kod or kok.name[:2].upper(), sablon, kasa, harita))
        olusan.append(ayar_yolu)
    ayar: Ayar = yukle(kok)
    for k in KLASORLER:
        d = ayar.harita / k
        if not d.is_dir():
            d.mkdir(parents=True)
            olusan.append(d)
    sab = sablon_oku(ayar.sablon)
    for kat in ayar.kategoriler:
        yol = ayar.harita / "kategoriler" / f"{kategori_not_adi(kat.ad)}.md"
        if yol.exists():
            continue
        not_yaz(yol, ["---", "tur: kategori", f"kod: {kat.kod}", "---", f"# {kat.ad}", ""])
        olusan.append(yol)
    tanim = ayar.harita / "Bitti tanımı.md"
    if not tanim.exists():
        not_yaz(tanim, ["# Bitti tanımı", "", str(sab.get("bitti_tanimi", "")).strip()])
        olusan.append(tanim)
    gunluk = ayar.durum_dizini / olay.GUNLUK
    if not gunluk.exists():
        olay.yaz(ayar.durum_dizini, "init", sablon=ayar.sablon, bicim=BICIM)
        olusan.append(gunluk)
    return olusan

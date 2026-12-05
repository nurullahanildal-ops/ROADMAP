"""`yh init`: ayar + harita iskeleti + kategori notları (şablondan) + `hafiza/`. Var olan dosyanın üstüne yazmaz; var olan ayara
yalnız eksik `[baglayicilar] hafiza` satırı eklenir."""

from __future__ import annotations

from pathlib import Path

from . import BICIM, olay
from .ayar import AYAR_ADI, SABLON_KOKU, Ayar, sablon_oku, yukle
from .bicim import not_yaz
from .hata import YhHata
from .islem import kategori_not_adi
from .katman import sablon_oner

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
        "",
        "[kos]",
        'paralel = "oto"  # çakışmasız iş varsa 2-3 ajan, yoksa 1; sabit için 1, 2, 3',
        "tavan = 3",
        "",
        "[baglayicilar]",
        f'hafiza = "{harita}/hafiza"',
    ]


def _hafiza_satiri(ayar_yolu: Path, deger: str) -> None:
    """Var olan ayara `[baglayicilar] hafiza` satırını ekler; başka satıra dokunmaz."""
    satirlar = ayar_yolu.read_text(encoding="utf-8").splitlines()
    yeni = f'hafiza = "{deger}"'
    for i, s in enumerate(satirlar):
        if s.strip() == "[baglayicilar]":
            satirlar.insert(i + 1, yeni)
            break
    else:
        while satirlar and not satirlar[-1].strip():
            satirlar.pop()
        satirlar += ["", "[baglayicilar]", yeni]
    not_yaz(ayar_yolu, satirlar)


MAKINE_OZEL = (".yolharitasi/", ".yh-is/")  # kökteki önbellek ve iş ağaçları (MOT-EKP-3: üye klonu temiz kalsın)


def _durum_yok_say(ayar: Ayar) -> Path | None:
    """Makineye özel yollar kökteki `.gitignore`a yazılır: `_durum/` (K-0310; kök dışı kasada yazılmaz) ve
    `MAKINE_OZEL`. Var olan satır kalır; eksik yoksa dosyaya dokunulmaz."""
    gerek = list(MAKINE_OZEL)
    if ayar.durum_dizini.is_relative_to(ayar.kok):
        gerek.insert(0, ayar.durum_dizini.relative_to(ayar.kok).as_posix() + "/")
    yol = ayar.kok / ".gitignore"
    satirlar = yol.read_text(encoding="utf-8").splitlines() if yol.is_file() else []
    var = {s.strip().lstrip("/") for s in satirlar}
    eksik = [s for s in gerek if s not in var]
    if not eksik:
        return None
    not_yaz(yol, [*satirlar, *eksik])
    return yol


def init(kok: Path, ad: str = "", kod: str = "", sablon: str = "", kasa: str = ".", harita: str = "yol-haritasi") -> list[Path]:
    """Şablon verilmezse klasör içeriğinden seçilir (`katman.sablon_oner`: 3B / donanım projesi `donanim-3b`, MOT-BAS-15)."""
    kok = kok.resolve()
    if not sablon:
        sablon = sablon_oner(kok)[0] if not (kok / AYAR_ADI).exists() else "yazilim"
    if not (SABLON_KOKU / sablon).is_dir():
        raise YhHata(f"şablon yok: {sablon}")
    olusan: list[Path] = []
    ayar_yolu = kok / AYAR_ADI
    if not ayar_yolu.exists():
        not_yaz(ayar_yolu, ayar_metni(ad or kok.name, kod or kok.name[:2].upper(), sablon, kasa, harita))
        olusan.append(ayar_yolu)
    ayar: Ayar = yukle(kok)
    if ayar.baglayici("hafiza") is None:
        h = ayar.harita / "hafiza"
        _hafiza_satiri(ayar_yolu, (h.relative_to(kok) if h.is_relative_to(kok) else h).as_posix())
        olusan.append(ayar_yolu)
        ayar = yukle(kok)
    for k in KLASORLER:
        d = ayar.harita / k
        if not d.is_dir():
            d.mkdir(parents=True)
            olusan.append(d)
    yok_say = _durum_yok_say(ayar)
    if yok_say is not None:
        olusan.append(yok_say)
    from . import uretilen  # MOT-EKP-2b: üretilen notlar birleşmede çakışmaz

    if any(s.startswith(".gitattributes") for s in uretilen.kur(ayar)):
        olusan.append(ayar.kok / ".gitattributes")
    sab = sablon_oku(ayar.sablon)
    for kat in ayar.kategoriler:
        yol = ayar.harita / "kategoriler" / f"{kategori_not_adi(kat.ad)}.md"
        if yol.exists():
            continue
        not_yaz(yol, ["---", "tur: kategori", f"kod: {kat.kod}", "---", f"# {kat.ad}", ""])
        olusan.append(yol)
    hafiza = ayar.baglayici("hafiza")
    if hafiza is not None and not hafiza.exists():  # var olan klasöre dokunulmaz
        not_yaz(hafiza / "00_INDEX.md", ["# Hafıza dersleri", ""])
        olusan.append(hafiza)
    tanim = ayar.harita / "Bitti tanımı.md"
    if not tanim.exists():
        not_yaz(tanim, ["# Bitti tanımı", "", str(sab.get("bitti_tanimi", "")).strip()])
        olusan.append(tanim)
    gunluk = ayar.durum_dizini / olay.GUNLUK
    if not gunluk.exists():
        olay.yaz(ayar.durum_dizini, "init", sablon=ayar.sablon, bicim=BICIM)
        olusan.append(gunluk)
    return olusan

"""Proje ayarı: `.yolharitasi.toml` + şablon (TASARIM §3)."""

from __future__ import annotations

import ast
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .hata import YhHata

AYAR_ADI = ".yolharitasi.toml"
SABLON_KOKU = Path(__file__).resolve().parent.parent.parent / "sablonlar"


@dataclass(frozen=True)
class Kategori:
    kod: str
    ad: str
    evre: str = ""
    surekli: bool = False  # yeni iş almaya devam eden dal (arayüz gibi); son kapısını yalnız açık P0 / P1 ile tutar (F-0029)


@dataclass(frozen=True)
class AnaDal:
    """Projeye göre işlevsel kategori (arayüz / işleyiş / veri / kurulum…) ve ona bağlı alan kodları (MOT-GOR-5b)."""

    kod: str
    ad: str
    alanlar: tuple[str, ...]
    evre: str = ""
    surekli: bool = False


@dataclass
class Ayar:
    kok: Path
    bicim: int
    ad: str
    kod: str
    sablon: str
    kasa: Path
    harita: Path
    kategoriler: list[Kategori]
    kisi_gereken: list[str]
    korunan: list[str]
    korunan_hata: str | None
    otonom_kapsam: list[str]
    her_zaman_sor: list[str]
    bitti_tanimi: str
    bitti_komut: dict[str, str]
    zaman_asimi: int
    efor: dict[str, Any] = field(default_factory=dict)
    ana_dallar: list[AnaDal] = field(default_factory=list)
    ham: dict[str, Any] = field(default_factory=dict)
    salt_okuma: bool = False  # okuma komutları durum / önbellek / imleç yazmaz (başka proje, YH_SALT_OKUMA)

    @property
    def durum_dizini(self) -> Path:
        return self.harita / "_durum"

    def baglayici(self, ad: str) -> Path | None:
        """`[baglayicilar] <ad>` yolu: göreli ise proje köküne göre çözülür, mutlak ise olduğu gibi. Yoksa None."""
        ham = self.ham.get("baglayicilar", {}).get(ad)
        if not ham:
            return None
        p = Path(str(ham)).expanduser()
        return p if p.is_absolute() else self.kok / p

    def ana_dal(self, alan_kod: str) -> AnaDal | None:
        """Alan kodunun (örn. MOT-GOR) ana dalı; eşleme yoksa None."""
        for d in self.ana_dallar:
            if alan_kod.upper() in d.alanlar:
                return d
        return None

    def kategori_sirasi(self, kod: str) -> int:
        for i, k in enumerate(self.kategoriler):
            if k.kod == kod:
                return i
        return len(self.kategoriler)


def kok_bul(baslangic: Path) -> Path:
    yol = baslangic.resolve()
    for aday in (yol, *yol.parents):
        if (aday / AYAR_ADI).is_file():
            return aday
    raise YhHata(f"{AYAR_ADI} bulunamadı ({baslangic} ve üstleri). Önce `yh init`.")


def sablon_oku(ad: str) -> dict[str, Any]:
    yol = SABLON_KOKU / ad / "sablon.toml"
    if not yol.is_file():
        raise YhHata(f"şablon yok: {ad} ({yol})")
    with yol.open("rb") as f:
        return tomllib.load(f)


def korunan_coz(kok: Path, kaynak: str) -> list[str]:
    """`paket.modul:AD` biçimindeki kaynaktan korunan yol listesini kodu çalıştırmadan (ast) okur."""
    if ":" not in kaynak:
        raise YhHata(f"korunan_yollar_kaynagi biçimi `paket.modul:AD` olmalı: {kaynak}")
    modul, ad = kaynak.split(":", 1)
    taban = kok.joinpath(*modul.split("."))
    adaylar = [taban.with_suffix(".py"), taban / "__init__.py"]
    dosya = next((a for a in adaylar if a.is_file()), None)
    if dosya is None:
        raise YhHata(f"korunan yol kaynağı yok: {kaynak}")
    agac = ast.parse(dosya.read_text(encoding="utf-8"))
    for dugum in agac.body:
        hedef: ast.expr | None = None
        deger: ast.expr | None = None
        if isinstance(dugum, ast.Assign) and len(dugum.targets) == 1:
            hedef, deger = dugum.targets[0], dugum.value
        elif isinstance(dugum, ast.AnnAssign):
            hedef, deger = dugum.target, dugum.value
        if isinstance(hedef, ast.Name) and hedef.id == ad and deger is not None:
            if isinstance(deger, ast.Call) and len(deger.args) == 1:
                deger = deger.args[0]
            try:
                sonuc = ast.literal_eval(deger)
            except ValueError as e:
                raise YhHata(f"korunan yol kaynağı düz değer değil: {kaynak}") from e
            return [str(x) for x in sonuc]
    raise YhHata(f"korunan yol kaynağında {ad} yok: {dosya}")


def _liste(d: dict[str, Any], ad: str, varsayilan: list[str] | None = None) -> list[str]:
    v = d.get(ad, varsayilan or [])
    if not isinstance(v, list):
        raise YhHata(f"ayar: {ad} liste olmalı")
    return [str(x) for x in v]


def _salt_okuma(kok: Path) -> bool:
    """`YH_SALT_OKUMA=1`, ya da `YH_KOK` çalışma dizininin projesinden başka bir projeyi gösteriyorsa: salt okuma."""
    if os.environ.get("YH_SALT_OKUMA", "").strip().lower() in ("1", "true", "evet"):
        return True
    if not os.environ.get("YH_KOK"):
        return False
    try:
        return kok_bul(Path.cwd()) != kok
    except YhHata:
        return True


def yukle(kok: Path | None = None) -> Ayar:
    if kok is None:
        ortam = os.environ.get("YH_KOK")
        kok = kok_bul(Path(ortam) if ortam else Path.cwd())
    kok = kok.resolve()
    yol = kok / AYAR_ADI
    if not yol.is_file():
        raise YhHata(f"{AYAR_ADI} yok: {kok}")
    with yol.open("rb") as f:
        ham = tomllib.load(f)
    proje = ham.get("proje", {})
    sablon_adi = str(proje.get("sablon", "yazilim"))
    sablon = sablon_oku(sablon_adi)
    kurallar = ham.get("kurallar", {})
    bitti = ham.get("bitti", {})

    kat_ham = ham.get("kategori") or sablon.get("kategori", [])
    kategoriler = [
        Kategori(str(k["kod"]), str(k["ad"]), str(k.get("evre", "")).strip(), bool(k.get("surekli", False))) for k in kat_ham
    ]

    ana_dallar = [
        AnaDal(
            str(d["kod"]).upper(),
            str(d.get("ad", d["kod"])),
            tuple(str(a).upper() for a in d.get("alanlar", [])),
            str(d.get("evre", "")).strip(),
            bool(d.get("surekli", False)),
        )
        for d in ham.get("ana_dal", [])
        if d.get("kod")
    ]

    korunan = _liste(kurallar, "korunan_yollar")
    korunan_hata: str | None = None
    kaynak = kurallar.get("korunan_yollar_kaynagi")
    if kaynak:
        try:
            korunan += korunan_coz(kok, str(kaynak))
        except YhHata as e:
            korunan_hata = str(e)

    kasa = kok / str(proje.get("kasa", "."))
    return Ayar(
        kok=kok,
        bicim=int(ham.get("bicim", 0)),
        ad=str(proje.get("ad", kok.name)),
        kod=str(proje.get("kod", "")),
        sablon=sablon_adi,
        kasa=kasa,
        harita=kok / str(proje.get("harita", "yol-haritasi")),
        kategoriler=kategoriler,
        kisi_gereken=_liste(kurallar, "kisi_gereken_kategoriler", list(sablon.get("kisi_gereken_kategoriler", []))),
        korunan=[k.replace("\\", "/") for k in korunan],
        korunan_hata=korunan_hata,
        otonom_kapsam=_liste(kurallar, "otonom_kapsam"),
        her_zaman_sor=_liste(kurallar, "her_zaman_sor"),
        bitti_tanimi=str(bitti.get("tanim", sablon.get("bitti_tanimi", ""))),
        bitti_komut={str(k): str(v) for k, v in dict(bitti.get("komut", {})).items()},
        zaman_asimi=int(bitti.get("zaman_asimi", 900)),
        efor=dict(ham.get("efor", sablon.get("efor", {}))),
        ana_dallar=ana_dallar,
        ham=ham,
        salt_okuma=_salt_okuma(kok),
    )

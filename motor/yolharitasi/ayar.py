"""Proje ayarı: `.yolharitasi.toml` + şablon (TASARIM §3)."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .hata import YhHata

AYAR_ADI = ".yolharitasi.toml"
KISI_AYAR_ADI = "kisi.toml"  # kişi düzeyi: `~/.yolharitasi/kisi.toml` (F-0084)
DEPO_KOKU = Path(__file__).resolve().parent.parent.parent
SABLON_KOKU = DEPO_KOKU / "sablonlar"

# Model ve efor kademeleri (K-0175): ayar yoksa bunlar geçer. Sıra ucuzdan pahalıya; tekrar denemede bir sonrakine çıkılır.
VARSAYILAN_KADEMELER: tuple[str, ...] = ("sonnet-low", "sonnet-medium", "opus-high", "opus-xhigh")
VARSAYILAN_MODEL_ADI: dict[str, str] = {"sonnet": "Sonnet 5.5", "opus": "Opus 5.5"}
KADEME_BICIMI = re.compile(r"[a-z0-9_.]+-[a-z0-9_]+")
EFOR_DUZ_ANAHTAR = ("varsayilan", "boyut_l", "kademeler", "modeller", "kategori")

# `[kurallar] profil` (MOT-KOS-101b, F-0057). Tam otonomda kişiye yalnız dış eylem, gizli bilgi ve silme sorulur.
# Sözcükler soru metninde aranır; fazla sormak güvenli yön.
TAM_OTONOM = "tam_otonom"
DIS_EYLEM_TURLERI = ("dis_eylem", "yayin", "paylasim", "para", "hesap", "gonderim")
TAM_OTONOM_SOR: tuple[str, ...] = (
    "gizli", "parola", "şifre", "token", "api anahtar",
    "silme", "silin", "sileyim", "silelim",
    "dış eylem", "push", "yayınla", "yayımla", "paylaş", "gönder", "ödeme", "satın al", "abone",
)


@dataclass(frozen=True)
class KademeAyar:
    """`[efor]` ayarının kademe kısmı: sıra (ucuzdan pahalıya), model görünen adları, varsayılan, `boyut:: L` tabanı."""

    sira: tuple[str, ...] = VARSAYILAN_KADEMELER
    adlar: dict[str, str] = field(default_factory=lambda: dict(VARSAYILAN_MODEL_ADI))
    varsayilan: str = "sonnet-medium"
    buyuk: str = "opus-high"

    def ust(self, kademe: str) -> str:
        """Bir üst kademe; en üstteyse kendisi. Sırada olmayan kademe için varsayılandan bir üstü."""
        i = self.sira.index(kademe if kademe in self.sira else self.varsayilan)
        return self.sira[min(i + 1, len(self.sira) - 1)]

    def ad(self, model: str) -> str:
        return self.adlar.get(model, model)


def _efor_hata(ne: str) -> YhHata:
    return YhHata(f"ayar [efor] {ne} (.yolharitasi.toml ya da şablon; ayarı silersen bugünkü kademeler geçer)")


def kademe_oku(efor: dict[str, Any]) -> KademeAyar:
    """`[efor]` tablosundan kademe ayarı; eksik alan bugünkü değeri alır, geçersiz alan anlaşılır hata verir."""
    ham_sira = efor.get("kademeler", list(VARSAYILAN_KADEMELER))
    if not isinstance(ham_sira, list) or not ham_sira or not all(isinstance(k, str) for k in ham_sira):
        raise _efor_hata('kademeler boş olmayan yazı listesi olmalı, örn. ["sonnet-low", "opus-high"]')
    sira = tuple(k.strip() for k in ham_sira)
    for k in sira:
        if not KADEME_BICIMI.fullmatch(k):
            raise _efor_hata(f"kademeler: `{k}` geçersiz; biçim `model-efor`, küçük harf, örn. sonnet-medium")
    if len(set(sira)) != len(sira):
        raise _efor_hata(f"kademeler: aynı kademe iki kez yazılmış ({', '.join(sorted({k for k in sira if sira.count(k) > 1}))})")

    def kademe(ad: str, bugunku: str, yoksa: int) -> str:
        v = efor.get(ad)
        if v is None:
            return bugunku if bugunku in sira else sira[min(yoksa, len(sira) - 1)]
        if not isinstance(v, str) or v.strip() not in sira:
            raise _efor_hata(f"{ad} = {v!r} kademeler içinde yok; seçenekler: {', '.join(sira)}")
        return v.strip()

    adlar = dict(VARSAYILAN_MODEL_ADI)
    modeller = efor.get("modeller", {})
    if not isinstance(modeller, dict) or not all(isinstance(v, str) and v.strip() for v in modeller.values()):
        raise _efor_hata('modeller tablo olmalı, her değer görünen ad: [efor.modeller] opus = "Opus 5.5"')
    adlar.update({str(k): v.strip() for k, v in modeller.items()})

    kategori = efor.get("kategori", {})
    if not isinstance(kategori, dict):
        raise _efor_hata('kategori tablo olmalı: [efor.kategori] GUV = "opus-high"')
    for kod, v in kategori.items():
        if not isinstance(v, str) or v not in sira:
            raise _efor_hata(f"kategori {kod} = {v!r} kademeler içinde yok; seçenekler: {', '.join(sira)}")
    for ad, v in efor.items():
        if ad in EFOR_DUZ_ANAHTAR:
            continue
        if ad not in sira:
            raise _efor_hata(f"`{ad}` tanınmıyor: anahtar sözcük listesi bir kademe adı olmalı ({', '.join(sira)})")
        if not isinstance(v, list):
            raise _efor_hata(f'{ad} anahtar sözcük listesi olmalı, örn. {ad} = ["belge"]')
    return KademeAyar(sira, adlar, kademe("varsayilan", "sonnet-medium", 0), kademe("boyut_l", "opus-high", 2))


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
    kademe: KademeAyar = field(default_factory=KademeAyar)
    ana_dallar: list[AnaDal] = field(default_factory=list)
    ham: dict[str, Any] = field(default_factory=dict)
    profil: str = ""  # `[kurallar] profil`: boş ya da `tam_otonom`
    salt_okuma: bool = False  # okuma komutları durum / önbellek / imleç yazmaz (başka proje, YH_SALT_OKUMA)
    is_agaci: Path | None = None  # MOT-KOS-70b: `.yh-yuva` işaretli iş ağacı kökü; doğruysa `kok` ana kök (kasa) olur
    vekil: bool = False  # kişi düzeyi vekil açık ve proje kapatmamış (MOT-BEY-12a)
    kod_dizini: Path | None = None  # EKO-CKR-6a: `[proje] kod_dizini`; kod ayrı yerdeyse (harita ROADMAP deposunda) kod kökü

    @property
    def kod_kok(self) -> Path:
        """Kod, doğrulama, git ve yazma sınırı kökü: yuvada iş ağacı, yoksa `kod_dizini`, o da yoksa `kok`."""
        return self.is_agaci or self.kod_dizini or self.kok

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


_KOK_ATLA = frozenset({
    ".git", "node_modules", ".venv", "venv", "arsiv", "backups", "_RECOVERY",
    "90-YEDEKLER", "vendor", "vendor-src", "projeler", "dist", "build", "__pycache__",
})


def tek_cocuk_ayar_koku(bas: Path) -> Path | None:
    """`bas` tek bir yh projesini saran klasörse (ör. `00-YOL-HARITASI` -> `ROADMAP/`) o çocuk kökü döner.

    Çok projeli üst klasörlerde (`C:\\VAREZ-SIRKET`, `02-PROJELER`) yanlış eşleşmemek için 1. ve 2. seviyede
    yalnız tek `.yolharitasi.toml` bulunması (ve 1. seviyede birden çok `.git` deposu olmaması) şart koşulur.
    """
    if not bas.is_dir():
        return None
    try:
        girdiler = sorted(bas.iterdir(), key=lambda x: x.name.casefold())
    except OSError:
        return None
    bulunan: list[tuple[Path, int]] = []
    git_sayisi = 0
    for cocuk in girdiler:
        if cocuk.name.startswith(".") or cocuk.name in _KOK_ATLA:
            continue
        try:
            if not cocuk.is_dir():
                continue
        except OSError:
            continue
        if (cocuk / ".git").exists():
            git_sayisi += 1
        if (cocuk / AYAR_ADI).is_file():
            bulunan.append((cocuk, 1))
            if len(bulunan) > 1:
                return None
            continue
        try:
            altlar = sorted(cocuk.iterdir(), key=lambda x: x.name.casefold())
        except OSError:
            continue
        for torun in altlar:
            if torun.name.startswith(".") or torun.name in _KOK_ATLA:
                continue
            try:
                if torun.is_dir() and (torun / AYAR_ADI).is_file():
                    bulunan.append((torun, 2))
                    if len(bulunan) > 1:
                        return None
            except OSError:
                continue
    if len(bulunan) == 1 and bulunan[0][1] == 1 and git_sayisi <= 1:
        return bulunan[0][0]
    return None


def kok_bul(baslangic: Path) -> Path:
    yol = baslangic.resolve()
    for aday in (yol, *yol.parents):
        if (aday / AYAR_ADI).is_file():
            return aday
    tek = tek_cocuk_ayar_koku(yol)
    if tek is not None:
        return tek
    # Kayıtsız projede `yh init` projeye eski düzen harita açar (F-0082); doğru yol kayıt: /yh-kur
    raise YhHata(
        f"{AYAR_ADI} bulunamadı ({baslangic} ve üstleri). Bu proje yh'ye kayıtlı değil: "
        "önce /yh-kur (\"projeme kur\"), sonra /yh-kos."
    )


def kimlik_coz(kok: Path) -> Path:
    """EKO-CKR-15: `kok` ayarı hafif kimlikse (`[baglanti] harita`) yh deposundaki harita kökü, değilse `kok`.

    Kimlik başka depodan gelir: yol yalnız yh deposunun içini gösterebilir, hedef tam ayar olmalı (zincir yok).
    """
    yol = kok / AYAR_ADI
    if not yol.is_file():
        return kok
    with yol.open("rb") as f:
        baglanti = tomllib.load(f).get("baglanti")
    if not isinstance(baglanti, dict) or "harita" not in baglanti:
        return kok
    goreli = str(baglanti["harita"]).strip()
    depo = DEPO_KOKU.resolve()
    hedef = (depo / goreli).resolve()
    if not goreli or hedef == depo or not hedef.is_relative_to(depo):
        raise YhHata(f"{yol}: [baglanti] harita yh deposunun içinde göreli bir klasör olmalı: {goreli!r}")
    if not (hedef / AYAR_ADI).is_file():
        raise YhHata(f"{yol}: bağlı harita yok: {hedef} ({AYAR_ADI} bulunamadı). Haritayı `--kok <klasör>` ile ver.")
    with (hedef / AYAR_ADI).open("rb") as f:
        if "baglanti" in tomllib.load(f):
            raise YhHata(f"{yol}: bağlı harita da hafif kimlik: {hedef}")
    return hedef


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


def _salt_okuma(kok: Path, agac: Path | None = None) -> bool:
    """`YH_SALT_OKUMA=1`, ya da `YH_KOK` çalışma dizininin projesinden başka bir projeyi gösteriyorsa: salt okuma."""
    if os.environ.get("YH_SALT_OKUMA", "").strip().lower() in ("1", "true", "evet"):
        return True
    if not os.environ.get("YH_KOK"):
        return False
    try:
        burasi = kok_bul(Path.cwd())
        return burasi not in (kok, agac) and kimlik_coz(burasi) != kok
    except YhHata:
        return True


def ana_kok_bul(kok: Path) -> Path | None:
    """`.yh-yuva` işaretli iş ağacında git ortak dizininin üst klasörü (ana kök); yuva değilse ya da bulunamazsa None."""
    from .is_agaci import isaret_oku

    if isaret_oku(kok) is None:
        return None
    try:
        r = subprocess.run(
            ["git", "-C", str(kok), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    ana = Path(r.stdout.strip()).resolve().parent
    return ana if ana != kok and (ana / AYAR_ADI).is_file() else None


@dataclass(frozen=True)
class EkoAyar:
    """`[eko]`: isteğe bağlı ekosistem paketi (K-0403). Öntanım yok; yazılmayan değer None."""

    gitea_adres: str | None = None
    ssh_port: int | None = None
    katilim_makine: str | None = None
    gitea_servis: str | None = None


_YEREL_ADRES = re.compile(r"(http://(127\.0\.0\.1|localhost|\[::1\])|https://[A-Za-z0-9][A-Za-z0-9.-]*)(:\d{1,5})?/?")
_MODEL_KIMLIGI = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,199}")


@dataclass(frozen=True)
class YerelServisAyar:
    """Makineye özel servisler: kişi düzeyi `~/.yolharitasi/kisi.toml` `[yerel_servis]` (ortak projeye girmez).

    Masaüstü ve laptop kendi localhost adreslerini ayrı tutar; gizli değer yazılmaz (anahtar Windows kasasında).
    """

    omniroute_adres: str | None = None  # model geçidi (OmniRoute); http yalnız bu makineye (anahtar düz gitmesin)
    lm_studio_adres: str | None = None  # bu makinedeki LM Studio REST API'si (`/api/v0/models`)
    degerlendirme_modelleri: tuple[str, ...] = ()  # `yh eko omniroute gorevler` aday modelleri


def yerel_servis_oku() -> YerelServisAyar:
    """`kisi.toml` `[yerel_servis]`; dosya ya da bölüm yoksa boş. `YH_EV` (testler) kullanıcı dizininin yerine geçer."""
    ev = os.environ.get("YH_EV")
    yol = (Path(ev) if ev else Path.home() / ".yolharitasi") / KISI_AYAR_ADI
    try:
        ham = tomllib.loads(yol.read_text(encoding="utf-8-sig")).get("yerel_servis", {})
    except (FileNotFoundError, PermissionError):
        return YerelServisAyar()
    except (OSError, ValueError) as e:
        raise YhHata(f"{yol} okunamadı: {e}") from e
    if not isinstance(ham, dict):
        raise YhHata(f"{yol}: [yerel_servis] tablo olmalı")
    adresler: dict[str, str | None] = {}
    for ad in ("omniroute_adres", "lm_studio_adres"):
        deger = ham.get(ad)
        if deger is not None and (not isinstance(deger, str) or not _YEREL_ADRES.fullmatch(deger)):
            raise YhHata(f"{yol}: [yerel_servis] {ad} http://127.0.0.1[:port] ya da https://ad[:port] olmalı")
        adresler[ad] = None if deger is None else deger.rstrip("/")
    modeller = ham.get("degerlendirme_modelleri", [])
    if not isinstance(modeller, list) or any(not isinstance(m, str) or not _MODEL_KIMLIGI.fullmatch(m) for m in modeller):
        raise YhHata(f"{yol}: [yerel_servis] degerlendirme_modelleri model kimliği listesi olmalı")
    return YerelServisAyar(adresler["omniroute_adres"], adresler["lm_studio_adres"], tuple(modeller))


def eko_oku(kok: Path) -> EkoAyar:
    """`kok` içindeki `[eko]`; dosya ya da bölüm yoksa boş. Değerler ssh / http çağrısına gittiği için denetlenir."""
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f).get("eko", {})
    except FileNotFoundError:
        return EkoAyar()
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"{AYAR_ADI} okunamadı: {e}") from e
    adres, port, makine = ham.get("gitea_adres"), ham.get("ssh_port"), ham.get("katilim_makine")
    if adres is not None and not re.fullmatch(r"https?://[A-Za-z0-9][A-Za-z0-9.-]*(:\d{1,5})?/?", str(adres)):
        raise YhHata("[eko] gitea_adres http(s)://ad[:port] biçiminde olmalı")
    if port is not None and not (type(port) is int and 0 < port < 65536):
        raise YhHata("[eko] ssh_port 1-65535 arası tam sayı olmalı")
    if makine is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", str(makine)):
        raise YhHata("[eko] katilim_makine yalnız harf, rakam, - ve _ içerebilir")
    servis = ham.get("gitea_servis")
    if servis is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", str(servis)):
        raise YhHata("[eko] gitea_servis yalnız harf, rakam, - ve _ içerebilir")
    if "omniroute_adres" in ham:  # makineye özel: laptop masaüstünün localhost'unu kullanmasın
        raise YhHata("[eko] omniroute_adres ortak ayarda olamaz; ~/.yolharitasi/kisi.toml [yerel_servis] omniroute_adres'e taşı")
    return EkoAyar(
        None if adres is None else str(adres).rstrip("/"),
        port,
        None if makine is None else str(makine),
        None if servis is None else str(servis),
    )


def _vekil_acik(ham: dict[str, Any], dosya: str) -> bool | None:
    """`[vekil] acik`: yazılmamışsa None; true / false dışında değer hata."""
    bolum = ham.get("vekil", {})
    if not isinstance(bolum, dict):
        raise YhHata(f"{dosya}: [vekil] tablo olmalı")
    deger = bolum.get("acik")
    if deger is None or isinstance(deger, bool):
        return deger
    raise YhHata(f"{dosya}: [vekil] acik true ya da false olmalı")


def kisi_vekil() -> bool:
    """Kişi düzeyi `kisi.toml` `[vekil] acik`; dosya yoksa kapalı. `YH_EV` (testler) kullanıcı dizininin yerine geçer."""
    ev = os.environ.get("YH_EV")
    yol = (Path(ev) if ev else Path.home() / ".yolharitasi") / KISI_AYAR_ADI
    try:
        ham = tomllib.loads(yol.read_text(encoding="utf-8-sig"))  # utf-8-sig: Not Defteri BOM yazabilir
    except (FileNotFoundError, PermissionError):
        return False
    except (OSError, ValueError) as e:
        raise YhHata(f"{yol} okunamadı: {e}") from e
    return _vekil_acik(ham, str(yol)) is True


def yukle(kok: Path | None = None) -> Ayar:
    if kok is None:
        ortam = os.environ.get("YH_KOK")
        kok = kok_bul(Path(ortam) if ortam else Path.cwd())
    kok = kok.resolve()
    ana = ana_kok_bul(kok)  # MOT-KOS-70b: yuvada kasa ana kökten, kod iş ağacından
    agac, kok = (kok, ana) if ana else (None, kok)
    kok = kimlik_coz(kok)  # EKO-CKR-15: proje klasöründen çalışan komut bağlı haritayı bulur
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
            korunan += korunan_coz(agac or kok, str(kaynak))
        except YhHata as e:
            korunan_hata = str(e)

    profil = str(kurallar.get("profil", "")).strip()
    if profil not in ("", TAM_OTONOM):
        raise YhHata(f'ayar [kurallar] profil = {profil!r} tanınmıyor; tek profil: "{TAM_OTONOM}"')
    kisi_gereken = _liste(kurallar, "kisi_gereken_kategoriler", list(sablon.get("kisi_gereken_kategoriler", [])))
    her_zaman_sor = _liste(kurallar, "her_zaman_sor")
    if profil == TAM_OTONOM:
        # kategori kapısı kalkar; sor listesi profilin listesi olur. Kişinin commit kuralı kalır (MOT-BAS-128).
        kisi_gereken = []
        her_zaman_sor = [*TAM_OTONOM_SOR, *(k for k in her_zaman_sor if "commit" in k.lower())]

    # proje yalnız kapatabilir: klonlanan depo, açmamış kişinin yerine cevap verdiremez
    proje_vekil = _vekil_acik(ham, AYAR_ADI)
    vekil = not profil and proje_vekil is not False and kisi_vekil()

    kasa = kok / str(proje.get("kasa", "."))
    kod_ham = str(proje.get("kod_dizini", "")).strip()
    kod_dizini = (kok / Path(kod_ham).expanduser()).resolve() if kod_ham else None  # mutlak yol kok'u ezer
    efor = ham.get("efor", sablon.get("efor", {}))
    if not isinstance(efor, dict):
        raise _efor_hata("tablo olmalı: [efor]")
    return Ayar(
        kok=kok,
        bicim=int(ham.get("bicim", 0)),
        ad=str(proje.get("ad", kok.name)),
        kod=str(proje.get("kod", "")),
        sablon=sablon_adi,
        kasa=kasa,
        harita=kok / str(proje.get("harita", "yol-haritasi")),
        kategoriler=kategoriler,
        kisi_gereken=kisi_gereken,
        korunan=[k.replace("\\", "/") for k in korunan],
        korunan_hata=korunan_hata,
        otonom_kapsam=_liste(kurallar, "otonom_kapsam"),
        her_zaman_sor=her_zaman_sor,
        profil=profil,
        bitti_tanimi=str(bitti.get("tanim", sablon.get("bitti_tanimi", ""))),
        bitti_komut={str(k): str(v) for k, v in dict(bitti.get("komut", {})).items()},
        zaman_asimi=int(bitti.get("zaman_asimi", 900)),
        efor=dict(efor),
        kademe=kademe_oku(efor),
        ana_dallar=ana_dallar,
        ham=ham,
        salt_okuma=_salt_okuma(kok, agac),
        is_agaci=agac,
        vekil=vekil,
        kod_dizini=kod_dizini,
    )


@dataclass(frozen=True)
class Motor:
    """Sürücü ayarındaki `[[motor]]` kaydı (MOT-PRJ-1a): bağlı motor projesi."""

    ad: str
    kok: Path
    takma: tuple[str, ...] = ()
    grup: str = ""


def motorlar(ayar: Ayar) -> list[Motor]:
    """`[[motor]] ad = "…" kok = "…" takma = ["…"] grup = "…"`: kök göreli ise sürücü köküne göre çözülür."""
    ham = ayar.ham.get("motor", [])
    if not isinstance(ham, list):
        raise YhHata('ayar [[motor]] tablo listesi olmalı: [[motor]] ad = "…" kok = "…"')
    sonuc: list[Motor] = []
    adlar: set[str] = set()
    for i, d in enumerate(ham, 1):
        if not isinstance(d, dict):
            raise YhHata(f"ayar [[motor]] #{i} tablo olmalı")
        ad = str(d.get("ad", "")).strip()
        kok_ham = str(d.get("kok", "")).strip()
        if not ad or not kok_ham:
            raise YhHata(f'ayar [[motor]] #{i}: ad ve kok gerekli (ad = "…", kok = "…")')
        takma = d.get("takma", [])
        if isinstance(takma, str):
            takma = [takma]
        if not isinstance(takma, list):
            raise YhHata(f"ayar [[motor]] {ad}: takma yazı listesi olmalı")
        grup = str(d.get("grup", "")).strip().lower()
        if ad.casefold() in adlar:
            raise YhHata(f"ayar [[motor]] {ad}: aynı ad iki kez")
        adlar.add(ad.casefold())
        p = Path(kok_ham).expanduser()
        sonuc.append(
            Motor(
                ad,
                p if p.is_absolute() else ayar.kok / p,
                tuple(str(t).strip() for t in takma if str(t).strip()),
                grup=grup,
            )
        )
    return sonuc


def kanal_komut(ham: dict[str, Any]) -> str | None:
    """`[kanal] motor = "komut"` (MOT-KOS-98a): yeni soruda çağrılacak komut; yoksa ya da boşsa None, yazı değilse hata."""
    kanal = ham.get("kanal", {})
    if not isinstance(kanal, dict):
        raise YhHata('ayar [kanal] tablo olmalı: [kanal] motor = "komut"')
    komut = kanal.get("motor")
    if komut is None:
        return None
    if not isinstance(komut, str):
        raise YhHata('ayar [kanal] motor yazı olmalı: motor = "komut"')
    return komut.strip() or None

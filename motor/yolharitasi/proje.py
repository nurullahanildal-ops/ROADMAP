"""Çok proje (F-0062, MOT-PRJ-1a): sürücü ayarındaki `[[motor]]` listesi ve `yh proje liste`.

MOT-PRJ-1b: `yh proje tara [klasör]` projeler klasörünü salt okur; `yh proje ekle <yol>` yalnız sürücü ayarına yazar.

Her motor için: yh kurulu mu, ilerleme yüzdesi, imleç, yarım iş, açık soru. Motorun haritası salt okunur yüklenir;
bu komut hiçbir motora yazmaz.
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
import tomllib
from pathlib import Path
from typing import Any

from .ayar import AYAR_ADI, Ayar, Motor, motorlar, yukle
from .hata import YhHata


def durum(m: Motor) -> dict[str, Any]:
    """Tek motorun özeti. Kök yoksa ya da yh kurulu değilse yalnız o bilgi döner."""
    d: dict[str, Any] = {
        "ad": m.ad,
        "kok": str(m.kok),
        "takma": list(m.takma),
        "grup": m.grup,
        "kurulu": False,
    }
    if not m.kok.is_dir():
        d["hata"] = "klasör yok"
        return d
    if not (m.kok / AYAR_ADI).is_file():
        d["hata"] = "yh kurulu değil (/yh-kur)"
        return d
    from .gorunum import sayilar
    from .harita import Harita
    from .sira import imlec

    try:
        oa = dataclasses.replace(yukle(m.kok), salt_okuma=True)
        h = Harita.yukle(oa)
    except (OSError, YhHata, ValueError) as e:
        d["hata"] = f"harita okunamadı: {e}"
        return d
    s = sayilar(h)
    yarim = [x for x in h.maddeler.values() if x.kutu == "/" and x.yaprak]
    im = imlec(h)
    d.update(
        kurulu=True,
        yuzde=100 * s["biten"] // s["toplam"] if s["toplam"] else 0,
        biten=s["biten"],
        toplam=s["toplam"],
        imlec=im.kod if im else None,
        imlec_baslik=im.baslik[:60] if im else "",
        yarim=[x.kod for x in yarim],
        soru=s["soru"],
    )
    return d


def liste(ayar: Ayar) -> list[dict[str, Any]]:
    return [durum(m) for m in motorlar(ayar)]


def satir(d: dict[str, Any]) -> str:
    ad = d["ad"] + (f" ({', '.join(d['takma'])})" if d.get("takma") else "")
    if not d["kurulu"]:
        return f"{ad} · {d.get('hata', 'yh kurulu değil')} · {d['kok']}"
    parca = [f"%{d['yuzde']} ({d['biten']} / {d['toplam']})"]
    parca.append(f"imleç {d['imlec']} {d['imlec_baslik']}".rstrip() if d["imlec"] else "imleç yok")
    parca.append(f"yarım {', '.join(d['yarim'])}" if d["yarim"] else "yarım yok")
    parca.append(f"{d['soru']} açık soru")
    return f"{ad} · {' · '.join(parca)}"


def metin(ayar: Ayar) -> str:
    ds = liste(ayar)
    if not ds:
        return 'motor yok: sürücü ayarına [[motor]] ad = "…" kok = "…" ekle'
    return "\n".join(satir(d) for d in ds)


def json_metin(ayar: Ayar) -> str:
    return json.dumps(liste(ayar), ensure_ascii=False, indent=2)


# --- MOT-PRJ-2a: metinden hedef motoru bulma -------------------------------------------------------------------

# Ad ya da takmaya eklenebilecek Türkçe ekler (kaynaştırma harfi dahil). Kök + en çok üç ek kabul edilir; böylece
# "Modelleyiciye", "Modelleyici'nin", "modeldeki" eşleşir, "modelleme" (ek değil) eşleşmez.
_EK_METNI = (
    "y n s a e ı i u ü ya ye na ne da de ta te nda nde dan den tan ten ndan nden"
    " ın in un ün nın nin nun nün la le yla yle ki ca ce lar ler"
)
_EKLER = tuple(sorted(set(_EK_METNI.split()), key=len, reverse=True))


def _kucuk(s: str) -> str:
    """Türkçe küçük harf: İ → i, I → ı, sonra casefold."""
    return s.replace("İ", "i").replace("I", "ı").casefold()


def _sozcukler(s: str) -> list[str]:
    import re

    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", _kucuk(s))


def _ek_mi(kalan: str, derinlik: int = 3) -> bool:
    if not kalan:
        return True
    if derinlik == 0:
        return False
    return any(kalan.startswith(e) and _ek_mi(kalan[len(e) :], derinlik - 1) for e in _EKLER)


_UNLULER = "aeıioöuü"
_YUMUSAMA = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}


def _yumusak_uyar(sozcuk: str, ad: str) -> bool:
    """Ünsüz yumuşaması: "Kayıp" → "kayıba". Yalnız ünlüyle başlayan ek önünde; "nk" sonu g olur ("rengi").

    Tek heceli adlar çoğunlukla yumuşamaz ("at" → "ata"); yanlış motora yazmamak için onlar ("nk" dışında) atlanır.
    """
    if ad.endswith("nk"):
        yumusak = "g"
    elif sum(c in _UNLULER for c in ad) > 1:
        yumusak = _YUMUSAMA.get(ad[-1:], "")
    else:
        return False
    govde = ad[:-1] + yumusak
    if not yumusak or not sozcuk.startswith(govde):
        return False
    kalan = sozcuk[len(govde) :]
    return kalan[:1] != "" and kalan[0] in _UNLULER and _ek_mi(kalan)


def _sozcuk_uyar(sozcuk: str, ad: str, son: bool) -> bool:
    """Sözcük adı karşılıyor mu: tam eşit ya da (son sözcükse) ad + kesme işareti / Türkçe ek."""
    if sozcuk == ad:
        return True
    if not son:
        return False
    if not sozcuk.startswith(ad):
        return _yumusak_uyar(sozcuk, ad)
    kalan = sozcuk[len(ad) :]
    if kalan[:1] in ("'", "’"):
        return True
    return _ek_mi(kalan)


def _gecer_mi(sozcukler: list[str], ad: str) -> bool:
    parca = _sozcukler(ad)
    if not parca:
        return False
    n = len(parca)
    return any(all(_sozcuk_uyar(sozcukler[i + j], parca[j], j == n - 1) for j in range(n)) for i in range(len(sozcukler) - n + 1))


def coz(ayar: Ayar, metin_: str) -> dict[str, Any]:
    """Metinde geçen motoru bul (ad ya da takma, Türkçe ekli olabilir). Hiçbir motora yazmaz.

    Dönen `durum`: `bulundu` (tek motor, yh kurulu) · `kurulu-degil` (tek motor ama yazılamaz: /yh-kur önerisi) ·
    `belirsiz` (birden çok motor geçiyor: `secenek`) · `yok` (hiçbiri geçmiyor: `secenek` bütün motorlar).
    """
    ms = motorlar(ayar)
    sozcukler = _sozcukler(metin_)
    eslesen = [m for m in ms if any(_gecer_mi(sozcukler, a) for a in (m.ad, *m.takma))]
    if not eslesen:
        return {"durum": "yok", "secenek": [m.ad for m in ms]}
    if len(eslesen) > 1:
        return {"durum": "belirsiz", "secenek": [m.ad for m in eslesen]}
    return coz_motor(eslesen[0])


def coz_motor(m: Motor) -> dict[str, Any]:
    """Bulunan tek motorun yazılabilirlik durumu: `bulundu` ya da `kurulu-degil`."""
    d: dict[str, Any] = {"durum": "bulundu", "motor": m.ad, "kok": str(m.kok)}
    if not m.kok.is_dir():
        d.update(durum="kurulu-degil", hata="klasör yok", oneri=f"[[motor]] {m.ad} kökünü düzelt: {m.kok}")
    elif not (m.kok / AYAR_ADI).is_file():
        d.update(durum="kurulu-degil", hata="yh kurulu değil", oneri=f"önce /yh-kur ile kur (kişi onayı): {m.kok}")
    return d


def coz_satir(d: dict[str, Any]) -> str:
    if d["durum"] == "bulundu":
        return f"hedef: {d['motor']} · {d['kok']}"
    if d["durum"] == "kurulu-degil":
        return f"hedef: {d['motor']} · {d['hata']}, yazılmaz · {d['oneri']}"
    if d["durum"] == "belirsiz":
        return "belirsiz: birden çok motor geçiyor, seç: " + " | ".join(d["secenek"])
    if d["secenek"]:
        return "motor bulunamadı; seçenekler: " + " | ".join(d["secenek"])
    return 'motor yok: sürücü ayarına [[motor]] ad = "…" kok = "…" ekle'


# --- MOT-DZN-2a: taşımanın hedef projesi ve yazma sınırı ------------------------------------------------------


def hedef_motor(ayar: Ayar, ad: str) -> Motor | None:
    """`--hedef <proje>:…` proje adını çöz. None: bu projenin kendisi. Yazılabilecek tek yer listedeki yh kurulu motor (K-0283).

    Tam ad / takma / kod eşleşmesi önce gelir ("Ses", "Ses Motoru" gibi iç içe adlar belirsiz sayılmasın); yoksa `coz`.
    Çözülemeyen, belirsiz ya da yh kurulu olmayan hedefte YhHata: hiçbir yere yazılmaz.
    """
    aranan = _kucuk(ad.strip())
    if aranan in {_kucuk(x) for x in (ayar.ad, ayar.kod) if x}:
        return None
    ms = motorlar(ayar)
    tam = [m for m in ms if aranan in {_kucuk(a) for a in (m.ad, *m.takma)}]
    if len(tam) > 1:
        d: dict[str, Any] = {"durum": "belirsiz", "secenek": [m.ad for m in tam]}
    else:
        d = coz_motor(tam[0]) if tam else coz(ayar, ad)
    if d["durum"] == "belirsiz":
        raise YhHata(f"hedef proje belirsiz: {ad.strip()}; seç: {' | '.join(d['secenek'])}")
    if d["durum"] == "yok":
        liste_ = f"; listedekiler: {' | '.join(d['secenek'])}" if d["secenek"] else "; motor listesi boş"
        raise YhHata(
            f"hedef proje motor listesinde yok (MOT-DZN-2a): {ad.strip()}{liste_}. "
            "Hiçbir şey yazılmadı; önce `yh proje ekle <yol>` (kurulu değilse /yh-kur)"
        )
    m = next(x for x in ms if x.ad == d["motor"])
    if m.kok.resolve() == ayar.kok.resolve():
        return None
    if d["durum"] == "kurulu-degil":
        raise YhHata(f"hedef proje {m.ad}: {d['hata']}. Hiçbir şey yazılmadı; {d['oneri']}")
    return m


# --- MOT-PRJ-1b: projeler klasörünü tarama ve motor ekleme -------------------------------------------------------


def tara(ayar: Ayar, klasor: Path | None = None) -> list[dict[str, Any]]:
    """Klasörün her alt klasörü için git / CLAUDE.md / yh durumu ve motor listesinde olup olmadığı. Hiçbir yere yazmaz.

    Klasör verilmezse sürücü kökünün üst klasörü (projelerin yan yana durduğu yer) taranır. Gizli klasörler atlanır.
    """
    yer = (klasor if klasor is not None else ayar.kok.parent).expanduser().resolve()
    if not yer.is_dir():
        raise YhHata(f"klasör yok: {yer}")
    try:
        kayitli = {m.kok.resolve(): m.ad for m in motorlar(ayar)}
    except YhHata:
        kayitli = {}  # bozuk [[motor]] taramayı durdurmaz; `yh proje liste` hatayı gösterir
    surucu = ayar.kok.resolve()
    sonuc: list[dict[str, Any]] = []
    for p in sorted((x for x in yer.iterdir() if x.is_dir() and not x.name.startswith(".")), key=lambda x: x.name.casefold()):
        r = p.resolve()
        sonuc.append(
            {
                "ad": p.name,
                "kok": str(r),
                "git": (p / ".git").exists(),
                "claude": (p / "CLAUDE.md").is_file(),
                "yh": (p / AYAR_ADI).is_file(),
                "surucu": r == surucu,
                "motor": kayitli.get(r),
            }
        )
    return sonuc


def tara_satir(d: dict[str, Any]) -> str:
    parca = [
        "git" if d["git"] else "git yok",
        "CLAUDE.md" if d["claude"] else "CLAUDE.md yok",
        "yh kurulu" if d["yh"] else "yh yok",
    ]
    if d["surucu"]:
        parca.append("sürücü (bu proje)")
    elif d["motor"]:
        parca.append(f"motor: {d['motor']}")
    return f"{d['ad']} · {' · '.join(parca)}"


def tara_metin(ayar: Ayar, klasor: Path | None = None) -> str:
    ds = tara(ayar, klasor)
    if not ds:
        return "alt klasör yok"
    satirlar = [tara_satir(d) for d in ds]
    if any(not d["surucu"] and not d["motor"] for d in ds):
        satirlar.append("motor eklemek için (seçim senin): yh proje ekle <yol> [--ad …] [--takma …]")
    return "\n".join(satirlar)


def _toml_yazi(s: str) -> str:
    """TOML temel dizesi: JSON kaçışları (tırnak, ters bölü, satır sonu, unicode) TOML temel dizesinde de geçerli."""
    return json.dumps(s, ensure_ascii=False)


def ekle(
    ayar: Ayar,
    yol: Path,
    ad: str = "",
    takma: list[str] | None = None,
    grup: str = "",
) -> dict[str, Any]:
    """Sürücü ayarına `[[motor]]` kaydı ekler. Yalnız sürücünün ayar dosyasına yazar; motorun klasörüne dokunmaz.

    Kök sürücü köküyle aynı üst klasördeyse göreli (`../ad`), değilse mutlak yazılır. Yazılan ayar yeniden okunamazsa
    eski metin geri yazılır.
    """
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: motor eklenmez")
    hedef = yol.expanduser().resolve()
    if not hedef.is_dir():
        raise YhHata(f"klasör yok: {hedef}")
    surucu = ayar.kok.resolve()
    if hedef == surucu:
        raise YhHata("sürücünün kendisi motor olamaz")
    ad = (ad or hedef.name).strip()
    takma = [t.strip() for t in (takma or []) if t.strip()]
    grup_temiz = grup.strip().lower()
    for m in motorlar(ayar):
        if m.kok.resolve() == hedef:
            raise YhHata(f"zaten motor: {m.ad} · {hedef}")
        if m.ad.casefold() == ad.casefold():
            raise YhHata(f"aynı adlı motor var: {m.ad} (başka ad için --ad)")
    kok = f"../{hedef.name}" if hedef.parent == surucu.parent else hedef.as_posix()
    blok = f"[[motor]]\nad = {_toml_yazi(ad)}\nkok = {_toml_yazi(kok)}\n"
    if takma:
        blok += f"takma = [{', '.join(_toml_yazi(t) for t in takma)}]\n"
    if grup_temiz:
        blok += f"grup = {_toml_yazi(grup_temiz)}\n"
    dosya = surucu / AYAR_ADI
    eski = dosya.read_text(encoding="utf-8")
    ayrac = "" if not eski or eski.endswith("\n\n") else ("\n" if eski.endswith("\n") else "\n\n")
    dosya.write_text(eski + ayrac + blok, encoding="utf-8", newline="\n")
    try:
        yeni = [m for m in motorlar(yukle(surucu)) if m.ad == ad]
    except (YhHata, ValueError) as e:
        dosya.write_text(eski, encoding="utf-8", newline="\n")
        raise YhHata(f"ayar yazılamadı, geri alındı: {e}") from e
    if not yeni:
        dosya.write_text(eski, encoding="utf-8", newline="\n")
        raise YhHata("ayar yazılamadı, geri alındı: kayıt okunamadı")
    return {"ad": ad, "kok": kok, "takma": takma, "grup": grup_temiz, "yh": (hedef / AYAR_ADI).is_file()}


def ekle_satir(d: dict[str, Any]) -> str:
    s = f"motor eklendi: {d['ad']} · {d['kok']}"
    if d["takma"]:
        s += f" · takma: {', '.join(d['takma'])}"
    if d.get("grup"):
        s += f" · grup: {d['grup']}"
    return s + ("" if d["yh"] else " · hedefte yh kurulu değil: yazmak için önce /yh-kur (kişi onayı)")


def _dizin_anahtari(yol: str) -> str:
    """Karşılaştırma için POSIX biçimine ve Windows'ta küçük harfe normalize et."""
    s = yol.replace("\\", "/").rstrip("/")
    return s.casefold() if os.name == "nt" else s


def izin_esitle(
    ayar: Ayar,
    hedef_dosya: Path | None = None,
    uygula: bool = False,
) -> dict[str, Any]:
    """Kayıtlı `[[motor]]` dizinlerini Claude `permissions.additionalDirectories` listesiyle eşitler.

    Varsayılan hedef proje-içi `<sürücü>/.claude/settings.local.json` dosyasıdır; global ayarlara dokunulmaz.
    Mevcut JSON anahtarları ve kullanıcı girdileri korunur; `uygula=True` iken var olan dosya önce `.bak` yedeklenir.
    """
    import shutil

    hedef = (
        hedef_dosya.expanduser().resolve()
        if hedef_dosya is not None
        else (ayar.kok.resolve() / ".claude" / "settings.local.json")
    )
    aday_yollar: list[str] = []
    gorulen_aday: set[str] = set()
    for p in [ayar.kok.resolve(), *(m.kok.resolve() for m in motorlar(ayar) if m.kok.is_dir())]:
        posix = p.as_posix()
        anahtar = _dizin_anahtari(posix)
        if anahtar not in gorulen_aday:
            gorulen_aday.add(anahtar)
            aday_yollar.append(posix)

    veri: dict[str, Any] = {}
    if hedef.is_file():
        try:
            ham = json.loads(hedef.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise YhHata(f"{hedef} okunamadı: {e}") from e
        if not isinstance(ham, dict):
            raise YhHata(f"{hedef} JSON nesnesi olmalı")
        veri = ham

    izinler = veri.get("permissions")
    if izinler is None:
        izinler = {}
    elif not isinstance(izinler, dict):
        raise YhHata(f"{hedef}: permissions nesne olmalı")

    eski_ham = izinler.get("additionalDirectories")
    if eski_ham is None:
        mevcut: list[str] = []
    elif isinstance(eski_ham, list):
        mevcut = [str(x) for x in eski_ham if str(x).strip()]
    else:
        raise YhHata(f"{hedef}: permissions.additionalDirectories liste olmalı")

    gorulen = {_dizin_anahtari(x) for x in mevcut}
    eklenecek = [p for p in aday_yollar if _dizin_anahtari(p) not in gorulen]
    toplam = [*mevcut, *eklenecek]

    yedek = ""
    uygulandi = False
    if uygula:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        if hedef.is_file():
            yedek_yol = hedef.with_name(hedef.name + ".bak")
            shutil.copy2(hedef, yedek_yol)
            yedek = str(yedek_yol)
        yeni_izinler = dict(izinler)
        yeni_izinler["additionalDirectories"] = toplam
        yeni_veri = dict(veri)
        yeni_veri["permissions"] = yeni_izinler
        hedef.write_text(json.dumps(yeni_veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        uygulandi = True

    return {
        "dosya": str(hedef),
        "eklenecek": eklenecek,
        "mevcut": mevcut,
        "toplam": toplam,
        "uygulandi": uygulandi,
        "yedek": yedek,
    }


def izin_esitle_metni(r: dict[str, Any]) -> str:
    kip = "uygulandı" if r["uygulandi"] else "kuru koşu, yazılmadı"
    satirlar = [
        f"izin-esitle ({kip}): {r['dosya']}",
        f"mevcut: {len(r['mevcut'])} · eklenecek: {len(r['eklenecek'])} · toplam: {len(r['toplam'])}",
    ]
    satirlar.extend(f"  + {p}" for p in r["eklenecek"])
    if r.get("yedek"):
        satirlar.append(f"yedek: {r['yedek']}")
    if not r["uygulandi"] and r["eklenecek"]:
        satirlar.append("uygulamak için: --uygula")
    return "\n".join(satirlar)


def _eski_duzen(kok: Path) -> bool:
    """EKO-CKR-7c: projede tam ayar ve harita klasörü var mı (eski düzen). Hafif kimlik (`[baglanti] harita`) sayılmaz."""
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f)
    except FileNotFoundError:
        return False
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"{kok / AYAR_ADI} okunamadı: {e}") from e
    baglanti = ham.get("baglanti")
    if isinstance(baglanti, dict) and "harita" in baglanti:
        return False
    proje_ = ham.get("proje")
    harita = proje_.get("harita", "yol-haritasi") if isinstance(proje_, dict) else "yol-haritasi"
    return (kok / str(harita)).is_dir()


def kaydol(ayar: Ayar, yol: Path, ad: str = "", tur: str = "", aciklama: str = "") -> dict[str, Any]:
    """EKO-CKR-7a: projeyi ekosistem proje kaydına (`<harita>/eko/projeler.toml`) yazar.

    Yalnız bu haritanın kayıt dosyasına yazar; hedef projeye hiçbir şey yazılmaz (kişi onayı gerekir). Kayıtta yol
    yok, yalnız ad: yol makineye özeldir. Hedef klasör var olmalı. Eski düzenli projede (`_eski_duzen`) YhHata.
    """
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: proje kaydolmaz")
    hedef = yol.expanduser().resolve()
    if not hedef.is_dir():
        raise YhHata(f"klasör yok: {hedef}")
    if hedef != ayar.kok.resolve() and _eski_duzen(hedef):
        raise YhHata(
            f"projede tam harita var (eski düzen), kaydedilmedi, hiçbir şey değişmedi: {hedef}. "
            "Proje olduğu gibi çalışır; haritanın bu depoya geçişi ayrı iştir: FAZ 6 «Harita geçişi» kartı (EKO-DSK-5)"
        )
    ad = (ad or hedef.name).strip()
    kayit: dict[str, Any] = {"ad": ad}
    if tur.strip():
        kayit["tur"] = tur.strip()
    if aciklama.strip():
        kayit["aciklama"] = aciklama.strip()
    from .eko import katalog

    dosya = katalog.proje_ekle(ayar.harita / "eko", kayit)
    return {"ad": ad, "dosya": dosya.name, "yh": (hedef / AYAR_ADI).is_file()}


def kaydol_satir(d: dict[str, Any]) -> str:
    s = f"proje kaydedildi: {d['ad']}"
    return s + ("" if d["yh"] else " · projede yh kurulu değil: kayıt yeter, haritası için önce /yh-kur (kişi onayı)")


# --- EKO-DSK-9a: yeni proje için kök önerisi ---------------------------------------------------------------------


def projeler_koku(ayar: Ayar) -> tuple[Path, bool]:
    """`[eko] projeler_koku` (yoksa sürücü kökünün üst klasörü) ve ayardan gelip gelmediği. Hiçbir yere yazmaz."""
    try:
        with (ayar.kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f).get("eko", {}).get("projeler_koku")
    except FileNotFoundError:
        ham = None
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"{AYAR_ADI} okunamadı: {e}") from e
    if ham is None:
        return ayar.kok.resolve().parent, False
    if not isinstance(ham, str) or not ham.strip():
        raise YhHata("[eko] projeler_koku boş olmayan bir yol olmalı")
    return Path(ham).expanduser().resolve(), True


def kok_oner(ayar: Ayar, ad: str) -> dict[str, Any]:
    """Yeni projenin kökünü önerir: `<projeler_koku>/<ad>`. Klasör açmaz, kayıt yazmaz (kayıt: `kaydol`, kişi onayıyla).

    Ad tek bir klasör adı olmalı (yol ayracı, `..`, Windows'ta yasak karakter yok). `var`: klasör zaten duruyor mu.
    """
    ad = ad.strip()
    if not ad or ad in (".", "..") or re.search(r'[\\/:*?"<>|]', ad) or ad.endswith((".", " ")):
        raise YhHata(f"geçersiz proje adı: {ad!r} (tek klasör adı olmalı)")
    koku, ayardan = projeler_koku(ayar)
    yol = koku / ad
    return {"ad": ad, "koku": str(koku), "ayardan": ayardan, "kok": str(yol), "var": yol.exists()}


def kok_oner_satir(d: dict[str, Any]) -> str:
    s = f"önerilen kök: {d['kok']}" + (" · ayardan" if d["ayardan"] else " · ayar yok, projelerin yan yana durduğu yer")
    if d["var"]:
        s += " · klasör zaten var: başka ad seç ya da var olanı kaydet"
    return s


# --- EKO-DSK-5a: eski düzenli projenin harita geçiş planı (F-0083, K-0362) ---------------------------------------

_KOD_DIZINI_RE = re.compile(r"(?m)^[ \t]*kod_dizini[ \t]*=.*\n?")
_PROJE_BASLIK_RE = re.compile(r"(?m)^[ \t]*\[proje\][ \t]*(?:#.*)?$")


def _yeni_ayar(metin: str, kod_dizini: str) -> str:
    """Tam ayarın harita deposuna gidecek hâli: yalnız `[proje] kod_dizini` değişir. Okunamayan sonuç YhHata."""
    metin = _KOD_DIZINI_RE.sub("", metin.replace("\r\n", "\n"))
    satir = f"kod_dizini = {_toml_yazi(kod_dizini)}"
    yeni, n = _PROJE_BASLIK_RE.subn(lambda m: f"{m.group(0)}\n{satir}", metin, count=1)
    if not n:
        yeni = f"{metin.rstrip()}\n\n[proje]\n{satir}\n"
    try:
        tomllib.loads(yeni)
    except tomllib.TOMLDecodeError as e:
        raise YhHata(f"ayara kod_dizini eklenemedi, [proje] tablosu elle düzenlenmeli: {e}") from e
    return yeni


def gecis_plani(ayar: Ayar, ad: str) -> dict[str, Any]:
    """Kayıtlı eski düzenli projenin haritası `<sürücü>/projeler/<ad>/` altına taşınsa ne olur. Hiçbir şey yazılmaz.

    `engeller` boş değilse geçiş yapılamaz; `uyarilar` geçişten önce bakılacaklardır. `yeni_ayar` hedefe, `hafif_ayar`
    projeye yazılacak ayar metnidir. Kod ve git geçmişi plana girmez.
    """
    from . import ayar as ayar_modulu
    from .eko import tasima

    m = hedef_motor(ayar, ad)
    if m is None:
        raise YhHata("sürücünün kendi haritası taşınmaz")
    kok = m.kok.resolve()
    if not _eski_duzen(kok):
        raise YhHata(f"{m.ad} eski düzende değil, taşınacak harita yok")
    if re.search(r'[\\/:*?"<>|]', m.ad) or m.ad.strip(". ") != m.ad:
        raise YhHata(f"proje adı klasör adı olamaz: {m.ad!r}")
    metin = (kok / AYAR_ADI).read_text(encoding="utf-8")
    ham = tomllib.loads(metin)
    proje_ = ham.get("proje", {})
    harita_adi = Path(str(proje_.get("harita", "yol-haritasi"))).as_posix()
    harita = (kok / harita_adi).resolve()
    if harita == kok or not harita.is_relative_to(kok):
        raise YhHata(f"{m.ad}: harita klasörü projenin içinde ayrı bir klasör olmalı: {harita_adi}")
    depo = ayar.kok.resolve()
    hedef = depo / "projeler" / m.ad
    kod = (kok / Path(str(proje_.get("kod_dizini", "")).strip() or ".").expanduser()).resolve()
    try:
        kod_yolu = Path(os.path.relpath(kod, hedef)).as_posix()
    except ValueError:  # Windows'ta ayrı disk: göreli yol yok
        kod_yolu = kod.as_posix()

    engeller: list[str] = []
    uyarilar: list[str] = []
    if depo != ayar_modulu.DEPO_KOKU.resolve():
        engeller.append("sürücü yh deposu değil: hafif kimlik yalnız yh deposunun içini gösterebilir")
    if hedef.is_file() or (hedef.is_dir() and any(hedef.iterdir())):
        engeller.append(f"hedef boş değil: {hedef}")

    klasorler = [harita]
    hafiza = str(ham.get("baglayicilar", {}).get("hafiza", "")).strip()
    for alan, deger in ham.get("baglayicilar", {}).items():
        yol = Path(str(deger)).expanduser()
        if yol.is_absolute():
            continue
        tam = (kok / yol).resolve()
        if tam.is_relative_to(harita):
            continue
        if str(deger).strip() == hafiza and alan == "hafiza" and tam != kok and tam.is_relative_to(kok) and tam.is_dir():
            klasorler.append(tam)
        else:
            uyarilar.append(f"[baglayicilar] {alan} göreli yol, geçişten sonra çözülmez: {deger}")
    if str(proje_.get("kasa", ".")) != ".":
        uyarilar.append(f"[proje] kasa ayrı klasör, elle bakılmalı: {proje_['kasa']}")
    if ham.get("motor"):
        uyarilar.append("ayarda [[motor]] listesi var: göreli kökler yeni yerden yanlış çözülür")
    if ham.get("kurallar", {}).get("korunan_yollar_kaynagi"):
        uyarilar.append("korunan_yollar_kaynagi harita kökünden okunur, geçişten sonra bulunamaz")

    dosyalar: list[dict[str, Any]] = []
    for klasor in klasorler:
        a = tasima.agac(klasor)
        onek = klasor.relative_to(kok).as_posix()
        dosyalar += [{"yol": f"{onek}/{d.yol}", "boyut": d.boyut, "sha256": d.sha256} for d in a.dosyalar]
        if a.baglantilar:
            engeller.append(f"{onek}: {len(a.baglantilar)} bağlantı (symlink / junction), taşımadan önce kişiye sorulur")
        if a.okunamayan:
            engeller.append(f"{onek}: {len(a.okunamayan)} yol okunamadı")
    if any(d["yol"].startswith(f"{harita_adi}/_durum/") for d in dosyalar):
        uyarilar.append("_durum makineye özel: harita deposunda git dışında tutulmalı (.gitignore)")

    ozet = durum(m)
    if "hata" in ozet:
        engeller.append(ozet["hata"])
    return {
        "ad": m.ad,
        "kaynak": str(kok),
        "hedef": str(hedef),
        "klasorler": [k.relative_to(kok).as_posix() for k in klasorler],
        "dosyalar": dosyalar,
        "boyut": sum(d["boyut"] for d in dosyalar),
        "madde": ozet.get("toplam"),
        "yeni_ayar": _yeni_ayar(metin, kod_yolu),
        "hafif_ayar": f"[baglanti]\nharita = {_toml_yazi(f'projeler/{m.ad}')}\n",
        "engeller": engeller,
        "uyarilar": uyarilar,
    }


def gecis_plani_metni(p: dict[str, Any]) -> str:
    s = [
        f"harita geçiş planı: {p['ad']} (kuru, hiçbir şey yazılmadı)",
        f"kaynak: {p['kaynak']}",
        f"hedef: {p['hedef']}",
        f"taşınacak: {', '.join(p['klasorler'])} · {len(p['dosyalar'])} dosya · {p['boyut']} bayt · {p['madde']} madde",
        f"hedefteki {AYAR_ADI}: bugünkü ayar, [proje] kod_dizini projeyi gösterir",
        f"projede kalan {AYAR_ADI}:",
        *("  " + x for x in p["hafif_ayar"].splitlines()),
    ]
    s += [f"ENGEL: {x}" for x in p["engeller"]]
    s += [f"uyarı: {x}" for x in p["uyarilar"]]
    return "\n".join(s)


GECIS_YEDEK = ".yolharitasi.toml.gecis-yedek"


def gecis_uygula(ayar: Ayar, ad: str) -> dict[str, Any]:
    """EKO-DSK-5b: kişi onaylı geçiş. Plan → yedek → kopya → hash → ayar → madde sayısı eşit; hata olursa geri alır.

    Projedeki eski harita klasörü yerinde kalır (silme ayrı kişi onayı, EKO-DSK-4a). Projenin ayarı önce
    `GECIS_YEDEK` adıyla yedeklenir, sonra hafif kimliğe (`[baglanti] harita`) döner. Kod ve git geçmişi değişmez.
    """
    import hashlib
    import shutil

    from .eko.tasima import _uzun

    p = gecis_plani(ayar, ad)
    if p["engeller"]:
        raise YhHata("geçiş yapılamaz: " + "; ".join(p["engeller"]))
    kok, hedef = Path(p["kaynak"]), Path(p["hedef"])
    once = p["madde"]
    ayar_yolu, yedek = kok / AYAR_ADI, kok / GECIS_YEDEK
    if yedek.exists():
        raise YhHata(f"önceki geçiş yedeği duruyor, önce elle bakılmalı: {yedek}")
    eski_metin = ayar_yolu.read_bytes()
    hedef_vardi = hedef.exists()
    try:
        for d in p["dosyalar"]:
            kaynak, varis = kok / d["yol"], hedef / d["yol"]
            varis.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(_uzun(kaynak), _uzun(varis))
            h = hashlib.sha256()
            with open(_uzun(varis), "rb") as f:
                for parca in iter(lambda: f.read(1 << 20), b""):
                    h.update(parca)
            if h.hexdigest() != d["sha256"]:
                raise YhHata(f"hash eşit değil: {d['yol']}")
        (hedef / AYAR_ADI).write_text(p["yeni_ayar"], encoding="utf-8", newline="\n")
        harita_adi = p["klasorler"][0]
        (hedef / ".gitignore").write_text(f"{harita_adi}/_durum/\n", encoding="utf-8", newline="\n")
        yedek.write_bytes(eski_metin)
        ayar_yolu.write_text(p["hafif_ayar"], encoding="utf-8", newline="\n")
        m = hedef_motor(ayar, ad)
        sonra = durum(m).get("toplam") if m else None
        if sonra != once:
            raise YhHata(f"madde sayısı eşit değil: önce {once}, sonra {sonra}")
    except BaseException:
        ayar_yolu.write_bytes(eski_metin)
        yedek.unlink(missing_ok=True)
        if not hedef_vardi:
            shutil.rmtree(_uzun(hedef), ignore_errors=True)
        raise
    return {
        "ad": p["ad"],
        "kaynak": str(kok),
        "hedef": str(hedef),
        "dosya": len(p["dosyalar"]),
        "boyut": p["boyut"],
        "madde": once,
        "yedek": str(yedek),
        "eski_harita": [str(kok / k) for k in p["klasorler"]],
        "uyarilar": p["uyarilar"],
    }


def gecis_sonuc_metni(r: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"harita geçti: {r['ad']} → {r['hedef']}",
            f"{r['dosya']} dosya · {r['boyut']} bayt · hash eşit · {r['madde']} madde eşit",
            f"eski ayar yedeği: {r['yedek']}",
            "eski harita yerinde kaldı (silme ayrı kişi onayı): " + ", ".join(r["eski_harita"]),
            *(f"uyarı: {x}" for x in r["uyarilar"]),
        ]
    )

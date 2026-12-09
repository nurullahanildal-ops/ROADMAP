"""Yarım proje hattı (MOT-BAS-2, TASARIM §25, §22.4): var olanı ağaca dökme (MOT-BAS-2d).

`yh yarim agac` koddan ağaç taslağı çıkarır, yazmaz: klasör / manifestten ana dallar, git geçmişinden dal başına biten tek
satır, açık yapraklar (commit'lenmemiş değişiklik, açık git dalı, kod içi TODO / FIXME / HACK) ve koddan okunan kararlar.
`--uygula` taslağı haritaya yazar: dal başına alan notu (`yol:` ön bilgisi), biten satır `[x]` (kanıt: son commit), açık iş
yaprak (`[/]` ya da `[ ]`), kararlar `kaynak: kod` karar notu. Verilmiş karar süzgeçte aynı konuya CEVAP döner: kişiye
sorulmaz. Her birim `ice:: yarim:…` anahtarı taşır; yeniden çalışınca yalnız eksik eklenir, kişinin aynı konudaki kararına
dokunulmaz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from . import olay
from .ayar import AYAR_ADI, Ayar, sablon_oku
from .bicim import madde_satiri, not_yaz
from .bilgi import karar_yaz, kararlar
from .git import _git, commitlenmemis
from .harita import Harita
from .hata import YhHata
from .ice import _karma, _temiz, kategori_bul
from .islem import GECERSIZ_AD, kategori_not_adi, kullanilmis_kimlikler
from .katman import DIL_UZANTI, MANIFESTLER, _dosyalar, onbellek_dizini, profil
from .metin import sade

KOK = "."
TODO_RE = re.compile(r"(?:#|//|/\*|<!--|--|;)\s*(TODO|FIXME|XXX|HACK\b|shortcut:)[\s:(-]*(.*)")
TODO_SINIR = 20  # dal başına; üstünde TODO'lar dosya başına tek yaprak olur (kayıpsız, dosya düzeyinde)
DIL_ESIGI = 0.1  # dosyaların %10'undan azı olan dil karar sayılmaz
BOL_ESIGI = 40  # bundan çok kod dosyalı dal alt klasörlerine bölünür (MOT-BAS-16)
BOL_EN_AZ = 3  # alt klasör en az bu kadar kod dosyasıyla ayrı dal olur; azı üst dalda kalır
BOL_DERINLIK = 3  # iç içe bölme sınırı
# MOT-BAS-129: dışarıdan alınmış kod klasörleri ağaca girmez (projenin işi değil; kategoriyi de bozar)
DIS_KLASOR = frozenset({"vendor", "vendors", "third_party", "thirdparty", "third-party", "3rdparty", "bower_components"})
DIGER_KOD = "DIG"  # MOT-BAS-129: hiçbir kategoriye eşleşmeyen dal; projede yoksa `--uygula` açar
DIGER_AD = "Diğer"
_DIGER_SOZ = frozenset({"diger", "other", "others", "misc", "genel", "dig"})
_BAGLAC = frozenset({"ve", "ile", "and", "of", "the"})
# Yarım hat kanonik sırası (MOT-BAS-24): tek kaynak. yh-kur SKILL.md ve hat.md bölümleri bu sırada; test eşler (K-0105, K-0106).
# F-0006: taban ağaçtan sonra (alan düğümü ister); mimari denetim (10) ve boşluk (2e) ağaçtan, ayıklama boşluktan sonra.
# MOT-BAS-26c: kişili adımlar `--tur` ile sorusunu erteler; onay turu kod kapısından önce hepsini tek soruda sorar.
SIRA: tuple[tuple[str, str, str], ...] = (
    ("MOT-BAS-2a", "yh kur --kesif --yarim <yol>", "keşif"),
    ("MOT-BAS-2b", "yh yarim amac --sor --tur --dugum <ID>", "amaç"),
    ("MOT-BAS-2d", "yh yarim agac --uygula", "ağaç"),
    ("MOT-BAS-2c", "yh yarim taban --tur --uygula --dugum <ID>", "taban"),
    ("MOT-BAS-10a", "yh yarim mimari", "mimari"),
    ("MOT-BAS-10b", "yh yarim backend", "backend"),
    ("MOT-BAS-10c", "yh yarim yapi", "yapı"),
    ("MOT-BAS-10d", "yh yarim bulgular --uygula --tur --dugum <ID>", "bulgular"),
    # MOT-BAS-26d: sorgu kendiliğinden; tara (motor + yarım modu), paket (ajan istemi), bulgu (ajan çıktısı), uygula
    # (mekanik yama; anlam soruları onay turuna). Kişi /yh-sorgula yazmaz.
    ("MOT-SRG-1b", "yh sorgula tara --tur", "sorgu tarama"),
    ("MOT-SRG-1c", "yh sorgula paket --ajan --tur", "sorgu paketi"),
    ("MOT-BAS-26d", "yh sorgula bulgu --tur", "sorgu bulguları"),
    ("MOT-SRG-1e", "yh sorgula uygula --tur --dugum <ID>", "sorgu düzeltmesi"),
    ("MOT-BAS-26e", "yh arac denetle --tur --dugum <ID>", "araç denetimi"),
    # MOT-BAS-38c: güvenlik taraması kişisiz; açıklar adım maddesine, kritik açık varken kayıt yok (--hepsi burada durur)
    ("MOT-BAS-38c", "yh guvenlik tara --tur --dugum <ID>", "güvenlik taraması"),
    ("MOT-BAS-2e", "yh yarim bosluk --sor --tur --dugum <ID>", "boşluk"),
    # MOT-BAS-36a: dağınık işi toplama ayıklamadan önce; ayıklama toplamanın gördüğü dalı sormaz (aynı dal iki kez sorulmaz)
    ("MOT-BAS-36a", "yh yarim topla --uygula --tur --dugum <ID>", "toplama"),
    ("MOT-BAS-2f", "yh yarim ayikla --uygula --tur --dugum <ID>", "ayıklama"),
    ("MOT-BAS-2g", "yh yarim sira --uygula --dugum <ID>", "yeni sıra"),
    ("MOT-BAS-26c", "yh yarim tur --dugum <ID>", "onay turu"),
    ("MOT-BAS-2h", "yh hat durum", "kod kapısı"),
)


_HIZLI = ("MOT-BAS-2a", "MOT-BAS-2b", "MOT-BAS-2c", "MOT-BAS-38c", "MOT-BAS-26c", "MOT-BAS-2h")
_STANDART_DISI = ("MOT-SRG-1b", "MOT-SRG-1c", "MOT-BAS-26d", "MOT-SRG-1e", "MOT-BAS-26e")  # sorgu zinciri, araç denetimi
# MOT-DVR-13a: derinlik profili -> koşulan adımlar. Alt kümeler SIRA'dan süzülür: sıra ve komut tek yerde.
PROFILLER: dict[str, tuple[str, ...]] = {
    "hizli": tuple(k for k, _, _ in SIRA if k in _HIZLI),
    "standart": tuple(k for k, _, _ in SIRA if k not in _STANDART_DISI),
    "tam": tuple(k for k, _, _ in SIRA),
}
HIZLI_SINIR = 30  # kod dosyası sayısı: bu kadara kadar hızlı
STANDART_SINIR = 200  # bu kadara kadar standart, üstü tam


def derinlik_onerisi(ayar: Ayar) -> tuple[str, int]:
    """Keşif boyutundan (kod dosyası sayısı) profil önerisi. Kod dosyası bulunamazsa boyut ölçülemez: tam."""
    n = sum(1 for p in _dosyalar(ayar.kod_kok) if p.suffix.lower() in DIL_UZANTI)
    if not n or n > STANDART_SINIR:
        return "tam", n
    return ("hizli" if n <= HIZLI_SINIR else "standart"), n


def sonraki_adim(kod: str) -> str:
    """`kod` adımından sonraki adım: "<ad> (<kod>): <komut>"; son adımdan sonrası boş."""
    kodlar = [k for k, _, _ in SIRA]
    i = kodlar.index(kod)
    if i + 1 >= len(SIRA):
        return ""
    k, komut, ad = SIRA[i + 1]
    return f"{ad} ({k}): {komut}"


SONRAKI = sonraki_adim("MOT-BAS-2d")
ALTYAPI = {
    "react": "React",
    "next": "Next.js",
    "vue": "Vue",
    "svelte": "Svelte",
    "vite": "Vite",
    "express": "Express",
    "fastify": "Fastify",
    "electron": "Electron",
    "three": "three.js",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "pygame": "pygame",
    "torch": "PyTorch",
    "bpy": "Blender (bpy)",
    "trimesh": "trimesh",
    "sqlalchemy": "SQLAlchemy",
    "prisma": "Prisma",
}
ALTYAPI_DOSYA = {
    "project.godot": "Godot",
    "ProjectSettings/ProjectVersion.txt": "Unity",
    "Cargo.toml": "Cargo",
    "go.mod": "Go modülü",
}
KONU_SORU = {
    "dil": "Hangi programlama dili / dilleri?",
    "altyapi": "Altyapı: çatı, veri saklama, barındırma / dağıtım?",
    "test": "Test / lint / tip komutları?",
    "lisans": "Lisans?",
}


@dataclass
class Yaprak:
    anahtar: str
    baslik: str
    kutu: str = " "  # " " açık · "/" yarım · "x" biten
    alanlar: dict[str, str] = field(default_factory=dict)
    agirlik: int = 0  # yarım işin dosya sayısı: tek [/] seçimi


@dataclass
class Dal:
    yol: str  # proje köküne göreli; "." kök dosyaları
    ad: str
    kategori: str
    kod: str = ""
    manifest: str = ""
    dosya: int = 0
    yapraklar: list[Yaprak] = field(default_factory=list)


@dataclass
class VerilmisKarar:
    konu: str
    soru: str
    cevap: str
    kanit: str


@dataclass
class Taslak:
    dallar: list[Dal]
    kararlar: list[VerilmisKarar]


# --- dallar ---


def _kod_ayari(ayar: Ayar) -> Ayar:
    """Profil kod kökünden okunur; önbelleği harita kökünde kalır, kod deposuna yh dosyası girmez (EKO-CKR-16)."""
    if ayar.kod_kok == ayar.kok:
        return ayar
    onbellek = {**ayar.ham.get("onbellek", {}), "yer": str(onbellek_dizini(ayar))}
    return replace(ayar, kok=ayar.kod_kok, ham={**ayar.ham, "onbellek": onbellek})


def _harita_goreli(ayar: Ayar) -> str:
    try:
        return ayar.harita.resolve().relative_to(ayar.kod_kok.resolve()).as_posix()
    except ValueError:
        return ""


def _proje_dosyasi(ayar: Ayar, g: str) -> bool:
    """Ağaca girer mi: gizli klasör, dışarıdan alınmış kod (`DIS_KLASOR`), harita kasası ve yh durumu dışarıda."""
    hr = _harita_goreli(ayar)
    if hr and (g == hr or g.startswith(hr + "/")) or g == AYAR_ADI:
        return False
    return not any(p.startswith(".") or p.casefold() in DIS_KLASOR for p in g.split("/")[:-1])


def kaldigimiz_yer(ayar: Ayar) -> Yaprak | None:
    """Kişinin defterindeki "Sıradaki adım" bölümü (STATE / HANDOFF önce): ilk devir buradan sürer (§22.4 "kaldığımız
    yer"), commit'lenmemiş dosya yığınından değil. Başlık ilk madde, kaynak `dosya:satır`; defter bütün yazılmaz."""
    from .bak import KALDIK_RE, defter_bolumu

    b = defter_bolumu(ayar.kod_kok, KALDIK_RE)
    if b is None:
        return None
    dosya = b.kaynak.rsplit(":", 1)[0]
    return Yaprak(
        f"yarim:kaldik:{dosya}",
        f"Kaldığımız yer: {_temiz(b.maddeler[0], 110)}",
        "/",
        {"kaynak": f"{b.kaynak} ({b.baslik}, {len(b.maddeler)} madde)", "dosyalar": dosya},
        10**6,
    )


def kod_dosyalari(ayar: Ayar) -> list[str]:
    kok = ayar.kod_kok
    sonuc = []
    for p in _dosyalar(kok):
        g = p.relative_to(kok).as_posix()
        if p.suffix.lower() in DIL_UZANTI and _proje_dosyasi(ayar, g):
            sonuc.append(g)
    return sorted(sonuc)


def _manifest_dizinleri(ayar: Ayar) -> dict[str, str]:
    """Kök dışındaki manifest klasörü → manifest adı (ilk bulunan)."""
    kok = ayar.kod_kok
    sonuc: dict[str, str] = {}
    for ad in MANIFESTLER:
        for p in sorted([*kok.glob(f"*/{ad}"), *kok.glob(f"*/*/{ad}")]):
            g = p.relative_to(kok).as_posix()
            if p.is_file() and _proje_dosyasi(ayar, g) and not any(x in g.split("/") for x in ("node_modules", "venv", ".venv")):
                sonuc.setdefault(p.parent.relative_to(kok).as_posix(), ad)
    return sonuc


def dal_yolu(g: str, yollar: list[str]) -> str:
    """Dosyanın dalı: en uzun önek; yoksa kök."""
    en = KOK
    for y in yollar:
        if (g == y or g.startswith(y + "/")) and (en == KOK or len(y) > len(en)):
            en = y
    return en


def _bol(yol: str, dosyalar: list[str], korunan: set[str], derinlik: int = 1) -> list[str]:
    """Büyük dalın alt dalları (MOT-BAS-16): `BOL_ESIGI`'nden çok kod dosyalı dalda en az `BOL_EN_AZ` kod dosyası
    taşıyan her alt klasör ayrı dal olur (sürüm / bölüm klasörleri: `src/ironman`, `src/k16` …); azı ve doğrudan
    dosyalar üst dalda kalır. Alt dal da büyükse aynı kuralla bölünür (en çok `BOL_DERINLIK`). Haritaya önceden bölünmeden
    yazılmış dal (`korunan`, alt dalı yazılmamış) bölünmez: yeniden çalışınca yaprak ikilenmez."""
    if len(dosyalar) <= BOL_ESIGI or derinlik > BOL_DERINLIK:
        return []
    on = yol + "/"
    if yol in korunan and not any(k.startswith(on) for k in korunan):
        return []
    alt: dict[str, list[str]] = {}
    for g in dosyalar:
        kalan = g[len(on) :].split("/")
        if len(kalan) > 1:
            alt.setdefault(on + kalan[0], []).append(g)
    sonuc: list[str] = []
    for a, ds in sorted(alt.items()):
        if len(ds) >= BOL_EN_AZ:
            sonuc += [a, *_bol(a, ds, korunan, derinlik + 1)]
    return sonuc


def dal_yollari(
    ayar: Ayar, dosyalar: list[str], korunan: set[str] | None = None, bol: bool = True
) -> tuple[list[str], dict[str, str]]:
    """Ana dallar: manifest klasörleri + kod taşıyan üst klasörler; `bol` ise büyük dal alt klasörlerine bölünür
    (`_bol`). Dosya en uzun öneke düşer; dosyasız ata dal olmaz."""
    man = _manifest_dizinleri(ayar)
    yollar = set(man)
    for g in dosyalar:
        parca = g.split("/")
        if len(parca) > 1:
            yollar.add(parca[0])
    taban = sorted(yollar)
    if not bol:
        return taban, man
    dagilim: dict[str, list[str]] = {}
    for g in dosyalar:
        dagilim.setdefault(dal_yolu(g, taban), []).append(g)
    for y in taban:
        if y != KOK:
            yollar.update(_bol(y, dagilim.get(y, []), korunan or set()))
    return sorted(yollar), man


def _sozcukler(metin: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", sade(metin))


def _diger_kategori(ayar: Ayar) -> str:
    """Projede "diğer" anlamlı kategori varsa onun kodu; yoksa `DIGER_KOD` (açılması `uygula`da)."""
    for k in ayar.kategoriler:
        if sade(k.kod) in _DIGER_SOZ or set(_sozcukler(k.ad)) & _DIGER_SOZ:
            return k.kod
    return DIGER_KOD


def dal_kategori(ayar: Ayar, ad: str, yol: str) -> str:
    """MOT-BAS-129: dalın kategorisi. Sıra: (1) `[ice_kategori]` kök sözcükleri önce dal adında, sonra yolda; (2) kategori
    kodu ya da adının sözcüğü dal adı / yol sözcüğüyle aynı (`api` → "Backend API", `ui` → `UI-UX`; adda 4+ harfli
    sözcük önek de olur: `tests` → "Test"); (3) açık `ice_varsayilan_kategori` (projeninki; şablonunki
    yalnız proje şablonun kategori listesini kullanıyorsa);
    (4) "diğer" kategori. Eskiden eşleşmeyen her dal ilk kategoriye düşüyordu (alanlar UI-UX altına yığıldı)."""
    yok = "<yok>"
    for metin in (ad, yol):
        if (k := kategori_bul(ayar, metin, yok)) != yok:
            return k
    for metin in (ad, yol):
        parca = _sozcukler(metin.replace("/", " "))
        for kat in ayar.kategoriler:
            kod = {x for x in _sozcukler(kat.kod) if x not in _DIGER_SOZ}
            adlar = {x for x in _sozcukler(kat.ad) if len(x) >= 2 and x not in _DIGER_SOZ | _BAGLAC}
            if any(p in kod or any(p == x or len(x) >= 4 and p.startswith(x) for x in adlar) for p in parca):
                return kat.kod
    vars_ = str(ayar.ham.get("ice_varsayilan_kategori") or "")
    if not vars_ and not ayar.ham.get("ice_kategori") and not ayar.ham.get("kategori"):
        try:
            vars_ = str(sablon_oku(ayar.sablon).get("ice_varsayilan_kategori") or "")
        except YhHata:
            vars_ = ""
    if vars_ in {k.kod for k in ayar.kategoriler}:
        return vars_
    return _diger_kategori(ayar)


def _diger_ac(ayar: Ayar, t: Taslak) -> None:
    """Taslakta projede olmayan `DIGER_KOD` varsa kategoriyi açar (`.yolharitasi.toml` + kategori notu)."""
    if any(k.kod == DIGER_KOD for k in ayar.kategoriler) or all(d.kategori != DIGER_KOD for d in t.dallar):
        return
    from .ayar import Kategori
    from .hat import _kategori_ekle

    _kategori_ekle(ayar, DIGER_KOD, DIGER_AD)
    ayar.kategoriler.append(Kategori(DIGER_KOD, DIGER_AD))


def _kisaltma(ad: str) -> str:
    harf = re.sub(r"[^A-Z0-9]", "", sade(ad).upper())
    return harf[:3] if len(harf) >= 2 else "KOK"


def _kodlari_ver(h: Harita, dallar: list[Dal]) -> None:
    """Alan kodu: önceki çalıştırmanın notu (`yol:`) varsa onun kodu; yoksa KAT-KIS, çakışırsa sayı eklenir."""
    eski = {n.on_str("yol"): n.kod for n in h.notlar if n.on_str("kaynak_tur") == "yarim" and n.kod}
    alinmis = {n.kod.upper() for n in h.notlar if n.kod}
    for d in dallar:
        if d.yol in eski:
            d.kod = eski[d.yol]
            continue
        taban = f"{d.kategori}-{_kisaltma(d.ad if d.yol != KOK else 'kok')}"
        kod, i = taban, 2
        while kod.upper() in alinmis:
            kod, i = f"{taban}{i}", i + 1
        d.kod = kod
        alinmis.add(kod.upper())


# --- yapraklar ---


def _biten(ayar: Ayar, yol: str, alt: tuple[str, ...] = ()) -> Yaprak | None:
    """Dalın git geçmişi tek satır: commit sayısı, ilk → son tarih, son konu; kanıt son commit. `alt`: dalın içindeki
    başka dallar (bölünmüş büyük dal, MOT-BAS-16), geçmişleri sayılmaz."""
    spec = ":(glob)*" if yol == KOK else yol
    haric = [f":(exclude){a}" for a in alt]
    cikti = _git(ayar.kod_kok, "log", "--format=%h%x09%cs%x09%s", "--", spec, *haric) or ""
    satirlar = [s.split("\t") for s in cikti.splitlines() if s.count("\t") >= 2]
    if not satirlar:
        return None
    son, ilk = satirlar[0], satirlar[-1]
    baslik = f"Biten: {len(satirlar)} commit ({ilk[1]} → {son[1]}); son: {_temiz(son[2], 70)}"
    return Yaprak(f"yarim:biten:{yol}", baslik, "x", {"kanit": f"commit {son[0]}", "kaynak": "git log"})


def _gecerli_dal(ayar: Ayar) -> str:
    return (_git(ayar.kod_kok, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()


def acik_git_dallari(ayar: Ayar) -> list[tuple[str, int, list[str]]]:
    """Geçerli dala göre önde commit'i olan yerel dallar: (ad, önde commit, değişen dosyalar)."""
    simdi = _gecerli_dal(ayar)
    sonuc = []
    for ad in (_git(ayar.kod_kok, "branch", "--format=%(refname:short)") or "").split():
        if not ad or ad == simdi:
            continue
        sayi = (_git(ayar.kod_kok, "rev-list", "--count", f"HEAD..{ad}") or "0").strip()
        if not sayi.isdigit() or int(sayi) == 0:
            continue
        dosya = [g for g in (_git(ayar.kod_kok, "diff", "--name-only", f"HEAD...{ad}") or "").splitlines() if g.strip()]
        sonuc.append((ad, int(sayi), dosya))
    return sonuc


def _cogunluk(dosyalar: list[str], yollar: list[str]) -> str:
    sayim: dict[str, int] = {}
    for g in dosyalar:
        y = dal_yolu(g, yollar)
        sayim[y] = sayim.get(y, 0) + 1
    return max(sorted(sayim), key=lambda y: sayim[y]) if sayim else KOK


def _liste(dosyalar: list[str], sinir: int = 8) -> str:
    return ", ".join(dosyalar[:sinir]) + (f" (+{len(dosyalar) - sinir})" if len(dosyalar) > sinir else "")


def todolar(ayar: Ayar, g: str) -> list[tuple[int, str, str]]:
    """(satır, tür, metin): yalnız yorumdaki TODO / FIXME / XXX / HACK / shortcut:."""
    try:
        metin = (ayar.kod_kok / g).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    sonuc = []
    for i, s in enumerate(metin.splitlines(), 1):
        m = TODO_RE.search(s)
        if m and not (s[: m.start()].count('"') % 2 or s[: m.start()].count("'") % 2):  # tırnak içi yorum değil
            sonuc.append((i, m.group(1).rstrip(":"), _temiz(m.group(2).rstrip("*/->").strip(), 90)))
    return sonuc


def _todo_yapraklari(ayar: Ayar, dosyalar: list[str]) -> list[Yaprak]:
    hepsi = [(g, *t) for g in dosyalar for t in todolar(ayar, g)]
    if len(hepsi) > TODO_SINIR:
        gruplar: dict[str, list[tuple[int, str, str]]] = {}
        for g, i, tur, metin in hepsi:
            gruplar.setdefault(g, []).append((i, tur, metin))
        return [
            Yaprak(
                f"yarim:todo:{g}",
                f"TODO ×{len(t)}: {g} (ilk: {t[0][2] or t[0][1]})",
                " ",
                {"dosyalar": g, "kaynak": f"{g}:{','.join(str(x[0]) for x in t[:12])}"},
            )
            for g, t in gruplar.items()
        ]
    sonuc, gorulen = [], set()
    for g, i, tur, metin in hepsi:
        anahtar = f"yarim:todo:{g}:{_karma(tur + ' ' + metin)}"
        n = 2
        while anahtar in gorulen:
            anahtar, n = f"{anahtar.rsplit('#', 1)[0]}#{n}", n + 1
        gorulen.add(anahtar)
        sonuc.append(Yaprak(anahtar, f"{tur}: {metin or '(metinsiz)'}", " ", {"dosyalar": g, "kaynak": f"{g}:{i}"}))
    return sonuc


# --- verilmiş kararlar ---


def _soru(ayar: Ayar, konu: str) -> str:
    for k in sablon_oku(ayar.sablon).get("hat_karar", []) or []:
        if str(k.get("konu")) == konu and k.get("soru"):
            return str(k["soru"])
    return KONU_SORU[konu]


def koddan_kararlar(ayar: Ayar) -> list[VerilmisKarar]:
    """Koddan okunan kararlar: dil (dosya sayısı), altyapı (manifest bağımlılığı), test komutları, lisans."""
    from .hat import lisans_bul

    p = profil(_kod_ayari(ayar))
    sonuc: list[VerilmisKarar] = []
    diller: dict[str, int] = p.get("diller", {})
    toplam = sum(diller.values())
    if toplam:
        secilen = [d for d, n in diller.items() if n / toplam >= DIL_ESIGI] or list(diller)[:1]
        kanit = " · ".join(f"{d} {diller[d]}" for d in secilen) + " dosya"
        sonuc.append(VerilmisKarar("dil", _soru(ayar, "dil"), ", ".join(secilen), kanit))
    bulunan: list[str] = []
    kaynak: list[str] = []
    for b in p.get("bagimlilik", []):
        yer, _, ad = str(b).partition(":")
        isim = re.split(r"[<>=!~\[ ;@]", ad.strip())[0].lower()
        if (x := ALTYAPI.get(isim)) and x not in bulunan:
            bulunan.append(x)
            kaynak.append(yer)
    for dosya, ad in ALTYAPI_DOSYA.items():
        if (ayar.kod_kok / dosya).is_file() and ad not in bulunan:
            bulunan.append(ad)
            kaynak.append(dosya)
    if bulunan:
        kanit = "bağımlılık: " + ", ".join(sorted(set(kaynak)))
        sonuc.append(VerilmisKarar("altyapi", _soru(ayar, "altyapi"), ", ".join(bulunan), kanit))
    komutlar: dict[str, str] = p.get("komutlar", {})
    secili = {a: k for a, k in komutlar.items() if a in ("test", "lint", "tip", "typecheck")}
    if secili:
        cevap = " · ".join(f"{a}: `{k}`" for a, k in secili.items())
        sonuc.append(VerilmisKarar("test", _soru(ayar, "test"), cevap, "manifest / tests klasörü (profil)"))
    dosya, spdx = lisans_bul(ayar.kod_kok)
    lisans = str(p.get("lisans", "")) or spdx
    if lisans or dosya:
        sonuc.append(VerilmisKarar("lisans", _soru(ayar, "lisans"), lisans or "lisans dosyası var", dosya or "manifest"))
    return sonuc


# --- taslak ---


def taslak(ayar: Ayar) -> Taslak:
    """Ağaç taslağı (yazmaz)."""
    if not ayar.kategoriler:
        raise YhHata("kategori yok: .yolharitasi.toml [[kategori]] gerekli (ana dal = kategori + alan)")
    dosyalar = kod_dosyalari(ayar)
    h = Harita.yukle(ayar)
    yazili = {n.on_str("yol") for n in h.notlar if n.on_str("kaynak_tur") == "yarim"}
    yollar, man = dal_yollari(ayar, dosyalar, yazili)
    dagilim: dict[str, list[str]] = {}
    for g in dosyalar:
        dagilim.setdefault(dal_yolu(g, yollar), []).append(g)
    degisen: dict[str, list[str]] = {}
    for g in commitlenmemis(ayar.kod_kok):
        if _proje_dosyasi(ayar, g):
            degisen.setdefault(dal_yolu(g, yollar), []).append(g)
    gitdal = [(ad, sayi, dosya, _cogunluk(dosya, yollar)) for ad, sayi, dosya in acik_git_dallari(ayar)]
    kok_man = next((m for m in MANIFESTLER if (ayar.kod_kok / m).is_file()), "")
    kaldik = kaldigimiz_yer(ayar)
    sirali = [y for y in yollar if dagilim.get(y) or y in man]
    if dagilim.get(KOK) or kok_man or degisen.get(KOK) or any(x[3] == KOK for x in gitdal) or kaldik or not sirali:
        sirali.append(KOK)
    dallar = []
    for y in sirali:
        ad = ayar.ad if y == KOK else y.rsplit("/", 1)[-1]
        d = Dal(y, ad, dal_kategori(ayar, ad, "" if y == KOK else y), manifest=man.get(y, kok_man if y == KOK else ""))
        d.dosya = len(dagilim.get(y, []))
        dallar.append(d)
    yolu = {d.yol: d for d in dallar}
    if kaldik is not None:
        yolu[KOK].yapraklar.append(kaldik)
    bitti = {d.yol: _biten(ayar, d.yol, tuple(y for y in sirali if d.yol != KOK and y.startswith(d.yol + "/"))) for d in dallar}
    for d in dallar:
        if (b := bitti[d.yol]) is not None:
            d.yapraklar.append(b)
        if dg := degisen.get(d.yol):
            d.yapraklar.append(
                Yaprak(f"yarim:degisen:{d.yol}", f"Commit'lenmemiş iş: {len(dg)} dosya", "/", {"dosyalar": _liste(dg)}, len(dg))
            )
    for ad, sayi, dosya, yer in gitdal:
        hedef = yolu.get(yer) or yolu.get(KOK) or dallar[-1]
        hedef.yapraklar.append(
            Yaprak(
                f"yarim:gitdal:{ad}",
                f"Açık git dalı: {ad} ({sayi} commit önde)",
                "/",
                {"kaynak": f"git dal {ad}", "dosyalar": _liste(dosya)},
            )
        )
    for d in dallar:
        d.yapraklar += _todo_yapraklari(ayar, dagilim.get(d.yol, []))
    _kodlari_ver(h, dallar)
    _tek_yarim(h, dallar)
    _baslik_ayir(h, dallar)
    return Taslak(dallar, koddan_kararlar(ayar))


def _baslik_ayir(h: Harita, dallar: list[Dal]) -> None:
    """MOT-BAS-29: aynı başlıklı kardeş madde açılmaz (sorgu taraması F). Başlık taslakta ya da haritadaki açık maddede
    zaten varsa dal yolu / dosya, sonra kaynak satırı eklenir; tekil başlığa dokunulmaz."""
    var = {y for m in h.maddeler.values() for y in m.alanlar.get("ice", [])}
    sayac: dict[str, int] = {}
    for m in h.maddeler.values():
        if m.kutu not in "x-" and not (var & set(m.alanlar.get("ice", []))):
            sayac[sade(m.baslik)] = sayac.get(sade(m.baslik), 0) + 1
    hepsi = [(d, y) for d in dallar for y in d.yapraklar if y.anahtar not in var]
    for _, y in hepsi:
        sayac[sade(y.baslik)] = sayac.get(sade(y.baslik), 0) + 1
    def dosya_ya_da_dal(d: Dal, y: Yaprak) -> str:
        return y.alanlar.get("dosyalar", "") if y.anahtar.startswith("yarim:todo:") else d.yol

    def kaynak(d: Dal, y: Yaprak) -> str:
        return y.alanlar.get("kaynak", "")

    for ek in (dosya_ya_da_dal, kaynak):
        for d, y in hepsi:
            if sayac[sade(y.baslik)] > 1 and (son := ek(d, y)):
                sayac[sade(y.baslik)] -= 1
                y.baslik = f"{y.baslik} [{son}]"
                sayac[sade(y.baslik)] = sayac.get(sade(y.baslik), 0) + 1


def _tek_yarim(h: Harita, dallar: list[Dal]) -> None:
    """Haritada aynı anda tek [/] (dogrula): haritada [/] yoksa en çok dosyalı commit'lenmemiş iş [/] kalır ("kaldığımız
    yer", §22.4), öteki yarım işler `[ ]` + `not::` (ayıklama MOT-BAS-2f)."""
    var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    dolu = any(m.kutu == "/" and m.yaprak for m in h.maddeler.values())
    adaylar = [y for d in dallar for y in d.yapraklar if y.kutu == "/" and y.anahtar not in var]
    secilen = None
    if not dolu and adaylar:
        secilen = max(
            adaylar,
            key=lambda y: (y.anahtar.startswith("yarim:kaldik:"), y.anahtar.startswith("yarim:degisen:"), y.agirlik),
        )
    for y in adaylar:
        if y is not secilen:
            y.kutu = " "
            y.alanlar["not"] = "yarım: başlanmış, bitmemiş (tek [/] kuralı; ayıklama MOT-BAS-2f)"


def _sayim(d: Dal) -> str:
    yarim = sum(1 for y in d.yapraklar if y.kutu == "/" or y.alanlar.get("not", "").startswith("yarım"))
    acik = sum(1 for y in d.yapraklar if y.kutu != "x") - yarim
    return f"yarım {yarim} · açık {acik}"


def metin(t: Taslak, yazildi: dict[str, Any] | None = None) -> str:
    acik = sum(1 for d in t.dallar for y in d.yapraklar if y.kutu != "x")
    biten = sum(1 for d in t.dallar for y in d.yapraklar if y.kutu == "x")
    st = [
        f"# Yarım proje ağacı ({'yazıldı' if yazildi else 'taslak, yazılmadı'})",
        f"ana dal {len(t.dallar)} · biten satır {biten} · açık yaprak {acik} · verilmiş karar {len(t.kararlar)}",
        "",
    ]
    for d in t.dallar:
        yer = "kök" if d.yol == KOK else f"{d.yol}/"
        ek = f", {d.manifest}" if d.manifest else ""
        st.append(f"- {d.kod} {d.ad} ({yer}, {d.dosya} kod dosyası{ek}) · {_sayim(d)}")
        for y in d.yapraklar[:6]:
            st.append(f"  - [{y.kutu}] {y.baslik[:100]}")
        if len(d.yapraklar) > 6:
            st.append(f"  - … +{len(d.yapraklar) - 6} yaprak")
    st += ["", "Verilmiş kararlar (koddan okundu, kişiye sorulmaz):"]
    for k in t.kararlar:
        durum = (yazildi or {}).get("karar_durum", {}).get(k.konu, "")
        st.append(f"- {k.konu}: {k.cevap[:90]} (kanıt: {k.kanit[:60]})" + (f" · {durum}" if durum else ""))
    if not t.kararlar:
        st.append("- yok")
    st.append("")
    if yazildi:
        st.append(
            f"yazıldı: yeni alan {yazildi['yeni_alan']} · madde {yazildi['madde']} · karar {yazildi['karar']}"
            f" · sıradaki: {SONRAKI}"
        )
    else:
        st.append("sıradaki: yh yarim agac --uygula (yeniden çalıştırılabilir; yalnız eksik eklenir)")
    return "\n".join(st)


# --- uygula ---


def _alan_notu(ayar: Ayar, h: Harita, d: Dal) -> tuple[Path, list[str], bool]:
    n = next((x for x in h.notlar if x.kod.upper() == d.kod.upper()), None)
    if n is not None:
        return n.yol, list(n.satirlar), False
    kat = next((k for k in ayar.kategoriler if k.kod == d.kategori), None)
    if kat is None:
        raise YhHata(f"kategori yok: {d.kategori} ({d.kod})")
    kat_not = kategori_not_adi(kat.ad)
    baslik = d.ad if d.yol == KOK else d.yol
    dosya = GECERSIZ_AD.sub("", baslik.replace("/", " · ")).strip() or d.kod
    yol = ayar.harita / "alanlar" / kat_not / f"{dosya}.md"
    while yol.exists():
        dosya += " (kod)"
        yol = yol.with_name(f"{dosya}.md")
    yer = "kök dosyaları" if d.yol == KOK else f"`{d.yol}/`"
    satirlar = [
        "---",
        "tur: alan",
        f'kategori: "[[{kat_not}]]"',
        f"kod: {d.kod}",
        "kaynak_tur: yarim",
        f"yol: {d.yol}",
        "---",
        f"# {baslik}",
        "",
        f"Koddan çıkarıldı (yarım proje, MOT-BAS-2d): {yer} · {d.dosya} kod dosyası"
        + (f" · manifest {d.manifest}" if d.manifest else ""),
        "",
    ]
    return yol, satirlar, True


def uygula(ayar: Ayar, t: Taslak | None = None) -> dict[str, Any]:
    """Taslağı haritaya yazar. Var olan `ice::` anahtarına ve aynı konudaki kararlara dokunmaz."""
    with olay.Kilit(ayar.durum_dizini):
        t = t or taslak(ayar)
        _diger_ac(ayar, t)
        h = Harita.yukle(ayar)
        var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
        kullanilmis = kullanilmis_kimlikler(ayar, h)
        yeni_alan = madde = 0
        for d in t.dallar:
            eksik = [y for y in d.yapraklar if y.anahtar not in var]
            yol, satirlar, yeni = _alan_notu(ayar, h, d)
            if not eksik and not yeni:
                continue
            ustler = [m for m in h.maddeler.values() if m.alan.yol == yol and m.ust is None and m.numara.isdigit()]
            en_buyuk = max((int(m.numara) for m in ustler), default=0)
            onek = d.kod.lower() + "-"
            for kul in kullanilmis:
                if kul.startswith(onek) and kul[len(onek) :].isdigit():
                    en_buyuk = max(en_buyuk, int(kul[len(onek) :]))
            for y in eksik:
                en_buyuk += 1
                kimlik = f"{onek}{en_buyuk}"
                st = madde_satiri("", str(en_buyuk), y.baslik, kimlik, [])
                satirlar.append(st[:3] + y.kutu + st[4:])
                satirlar += [f"  - {ad}:: {v}" for ad, v in y.alanlar.items() if v]
                satirlar.append(f"  - ice:: {y.anahtar}")
                kullanilmis.add(kimlik)
                madde += 1
            not_yaz(yol, satirlar)
            yeni_alan += int(yeni)
        var_konu = {sade(k.konu): k.id for k in kararlar(ayar) if k.konu}
        karar_durum: dict[str, str] = {}
        karar = 0
        for k in t.kararlar:
            if kid := var_konu.get(sade(k.konu)):
                karar_durum[k.konu] = f"var: {kid} (dokunulmadı)"
                continue
            yk = karar_yaz(ayar, k.soru, k.cevap, "proje", "", k.konu, "kod", gerekce=f"koddan okundu: {k.kanit}")
            karar_durum[k.konu] = yk.id
            karar += 1
        olay.yaz(ayar.durum_dizini, "yarim_agac", dal=len(t.dallar), yeni_alan=yeni_alan, madde=madde, karar=karar)
        return {"yeni_alan": yeni_alan, "madde": madde, "karar": karar, "karar_durum": karar_durum}


KURULUM_ANAHTAR = "yarim:kurulum"
KURULUM_BASLIK = "Yarım proje kurulumu"
KURULUM_ALAN_EKI = "YARIM"  # MOT-BAS-125: düğümün kendi alanı `<KAT>-YARIM`
KURULUM_ALAN_ADI = "Yarım proje hattı"
_KURULUM_KATEGORI_SOZ = ("yönetim", "kurulum", "altyapı", "plan")


def kurulum_alani(ayar: Ayar, h: Harita) -> str:
    """MOT-BAS-125: kurulum düğümünün kendi alanı (`<KAT>-YARIM`); yoksa açar. Eskiden düğüm ilk alana (ör. alakasız
    bir arayüz alanına) düşüyordu; hattın adımları ve güvenlik çözümleri o alana karışıyordu. Kategori: adı yönetim /
    kurulum / altyapı / plan geçen; yoksa kişi kategorisi ve son evre dışındaki ilk kategori; o da yoksa ilki."""
    from . import islem

    var = next((n for n in h.notlar if n.kod.upper().endswith(f"-{KURULUM_ALAN_EKI}")), None)
    if var is not None:
        return var.kod
    kat = ayar.kategoriler
    if not kat:
        raise YhHata("kurulum alanı için kategori yok: .yolharitasi.toml [[kategori]] ekle")
    secilen = next((k for k in kat if any(s in k.ad.lower() for s in _KURULUM_KATEGORI_SOZ)), None)
    if secilen is None:
        kisi = {k.upper() for k in ayar.kisi_gereken}
        secilen = next((k for k in kat if k.kod.upper() not in kisi and k.evre != "son"), kat[0])
    kod = f"{secilen.kod.upper()}-{KURULUM_ALAN_EKI}"
    islem.alan_ac(ayar, kod, KURULUM_ALAN_ADI, secilen.kod, amac="Yarım projenin kurulum adımları ve onların çözümleri")
    return kod


def kurulum_dugumu(ayar: Ayar) -> str:
    """Yarım proje kurulumunun tek düğüm maddesi (`ice:: yarim:kurulum`): yoksa kendi alanında (`kurulum_alani`) açar,
    varsa kodunu verir. Taban / boşluk / ayıklama / sıra / backend / yapı / bulgular `--dugum` verilmezse buna bağlanır."""
    from . import islem

    h = Harita.yukle(ayar)
    for m in h.maddeler.values():
        if KURULUM_ANAHTAR in m.alanlar.get("ice", []):
            return m.kod
    alan = kurulum_alani(ayar, h)
    kod = islem.ekle(
        ayar,
        alan,
        KURULUM_BASLIK,
        alanlar={"ice": KURULUM_ANAHTAR, "sade": "Yarım projede kişi madde numarası uydurmaz; adımlar bu tek maddeye bağlanır."},
    )
    hat_maddeleri(ayar, kod)
    return Harita.yukle(ayar).madde(kod).kod


def hat_maddeleri(ayar: Ayar, kurulum: str) -> list[str]:
    """MOT-BAS-26b: kurulum maddesinin altına SIRA'daki her adım için `hat:: yarim` maddesi açar (kanonik sıra, ardışık
    `dependsOn`). Var olan adım (`asama::`) atlanır; yeni kodlar döner. Kişisiz adımın kabulü `Claude: <komut>`."""
    from . import islem

    h = Harita.yukle(ayar)
    ust = h.madde(kurulum)
    var = {c.deger("asama"): c for c in ust.cocuklar if c.deger("hat") == "yarim"}
    onceki: str | None = None
    yeni: list[str] = []
    for kod, komut, ad in SIRA:
        anahtar = kod.lower()
        if anahtar in var:
            m = var[anahtar]
            if onceki in yeni and m.kutu not in "x-":  # sonradan eklenen adım (ör. onay turu) var olanın önüne girer
                oid = Harita.yukle(ayar).madde(onceki).id
                if oid not in m.bagimli:
                    islem._bagimli(ayar, m.id, oid)
            onceki = m.kod
            continue
        komut = komut.replace("<ID>", ust.kod)
        onceki = islem.ekle(
            ayar,
            None,
            f"Yarım hat: {ad}",
            ust=ust.kod,
            bagimli=[onceki] if onceki else None,
            alanlar={
                "hat": "yarim",
                "asama": anahtar,
                "kabul": f"Claude: {komut}",
                "boyut": "S",
                "sade": f"Yarım proje adımı: {ad}; Claude çalıştırır, sonucu harita tutar.",
            },
        )
        yeni.append(onceki)
    return yeni


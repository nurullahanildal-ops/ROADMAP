"""Amacı geri çıkar (MOT-BAS-2b, TASARIM §22.3 madde 1, §22.4): tek cümle aday + istenen ↔ yapılmış sapma listesi.

Yarım projede kod yazmadan önce amaç bir cümleye iner ve kişiye doğrulatılır. Adaylar koddan / metinden çıkar, jeton harcanmaz.
Ayarda `[proje] amac` doluysa ilk aday odur (MOT-BAS-124); ardından:
notlardaki açık "Amaç: …" satırı, README'nin ilk paragrafı, manifest açıklaması (pyproject / package.json / Cargo.toml),
CLAUDE.md / AGENTS.md ilk paragrafı, ilk anlamlı commit konusu. Aynı şeyi söyleyen adaylar birleşir (kaynaklar toplanır);
commit konularıyla örtüşme puanı artırır. Doğrulama `yh yarim amac --sor --dugum <ID>` ile kişiye gider (konu `amac`);
kişinin cevabı `konu: amac` kararı olur, mimari özeti (MOT-BAS-10a) onu okur.

Sapma listesi: istenen = README'nin özellik / plan / yapılacak başlıkları altındaki maddeler + ROADMAP / TODO / PLAN
(kök ve 2. derinlik) / docs/plans / .planning, openspec, specs, .kiro / defterlerdeki kutucuklar;
yapılmış = commit konuları + izlenen dosya yolları. Kaba Türkçe kök eşlemesiyle
dört küme çıkar: istenmiş ama iz yok · işaretli [x] ama iz yok · açık [ ] ama iz var · yapılmış ama hiçbir istekte / amaçta
geçmeyen kod klasörü. Salt okuma: projeye yazmaz; yalnız `--sor` haritadaki maddeye soru yazar.

Özellik durumu (MOT-DVR-8a, F-0069): her istek dokuz sınıftan birine düşer (SINIFLAR). Kanıt: kurulumdaki taban testi
(önbellekten okunur, burada koşulmaz), rota ↔ UI eşleşmesi, mock işareti, iptal imi / silme commit'i. Kanıt yoksa `belirsiz`.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import kesif
from .ayar import AYAR_ADI
from .katman import ATLA, GIZLI_DESEN
from .metin import kokler

README_ADLARI = ("README.md", "README.rst", "README.txt", "README")
NOT_ADLARI = ("CLAUDE.md", "AGENTS.md")
AMAC_RE = re.compile(
    r"(?i)^\s*(?:[-*>]\s*)?(?:\*\*|__)?(amaç|amac|purpose|goal|mission)(?:\*\*|__)?\s*[:：]\s*(?:\*\*|__)?\s*(.{12,})$"
)
AMAC_BASLIK_RE = re.compile(r"(?i)^#{1,6}\s+(?:projenin\s+)?(amaç|amac|amacı|purpose|goal|mission)\s*[:：]?\s*$")
ISTEK_BASLIK_RE = re.compile(
    r"(?i)(özellik|ozellik|feature|roadmap|yol harita|plan|yapılacak|yapilacak|todo|hedef|goal|kapsam|scope|istenen|gereksinim)"
)
KUTU_RE = re.compile(r"^\s*[-*+]\s+\[([ xX/?-])\]\s+(.+)$")
MADDE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?!\[[ xX/?-]\])(.+)$")
# günlük / olay satırı: tarihle başlayan madde (2026-11-16 08:09 …, [2026-11-16], 16.11.2026): yapılanın kaydı, istek değil
OLAY_RE = re.compile(r"^\s*[\[(]?(?:\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4})(?!\d)")
BASLIK_RE = re.compile(r"^(#{1,6})\s+(.+)$")
GENEL_COMMIT = re.compile(r"(?i)^(initial commit|first commit|init|ilk commit|ilk|wip|merge\b|update\b|readme)")
COMMIT_SINIR = 500
DOSYA_SINIR = 20000
ISTEK_SINIR = 400
AMAC_SATIR = 80  # "Amaç:" satırı dosyanın başında aranır
CIKTI_SINIR = 3072
KOD_DISI = {"docs", "doc", "tests", "test", "examples", "example", "scripts", "assets", "static", "public", ".github"}
# commit / dosya yolunda sık geçen, anlam taşımayan kökler (sade, ilk 5 harf)
GENEL_SOZ = (
    "ekle",
    "add",
    "fix",
    "duzelt",
    "update",
    "guncelle",
    "test",
    "readme",
    "dosya",
    "file",
    "yeni",
    "new",
    "kaldir",
    "remove",
)
GENEL_KOK = {k[:5] for k in GENEL_SOZ}

SINIFLAR = (
    "doğrulandı",
    "kısmi",
    "yalnız UI",
    "yalnız backend",
    "sahte veri",
    "bozuk",
    "yapılmamış",
    "eskimiş",
    "belirsiz",
)
OZELLIK_DOSYA = 3000
OZELLIK_METIN = 200_000
UI_YOL = re.compile(r"(^|/)(components?|pages|views|ui|frontend|screens)/")
# mock işareti: sahte veri adı (mockData, MOCK_USERS, fake_response), mocks/ klasöründen içe aktarma, yer tutucu metin
SAHTE_RE = re.compile(
    r"(?i:\b(?:mock|fake|dummy)_?(?:data|response|results?|users?|items?|list)\b|lorem ipsum|\bsahte veri\b)"
    r"""|\b(?:MOCK|FAKE|DUMMY)_[A-Z0-9_]+|(?:from\s+|require\()['"][^'"\n]*\bmocks?\b"""
)
SILME_RE = re.compile(r"(?i)\b(kaldır|kaldir|silindi|remove[ds]?|delete[ds]?|drop(?:ped)?|deprecat\w*)")

AYAR_KAYNAK = "ayar"  # `.yolharitasi.toml` [proje] amac: puandan bağımsız ilk aday
AGIRLIK = {AYAR_KAYNAK: 5.0, "not": 3.0, "README": 2.0, "manifest": 2.0, "kural": 1.5, "commit": 0.5}


@dataclass
class Aday:
    cumle: str
    kaynaklar: list[str]
    puan: float
    destek: float = 0.0  # köklerin commit konularında geçme oranı


@dataclass
class Istek:
    metin: str
    kaynak: str  # göreli yol:satır
    durum: str  # "x" işaretli · " " açık · "-" kutusuz madde
    iz: str = ""  # bulunan commit ya da dosya
    iptal: bool = False  # `[-]` kutusu ya da üstü çizili madde
    sinif: str = "belirsiz"  # SINIFLAR (MOT-DVR-8a)
    gerekce: str = ""  # sınıfın kanıtı


@dataclass
class Sonuc:
    adaylar: list[Aday]
    istekler: list[Istek]
    istenmemis: list[tuple[str, int]]  # (kod klasörü, dosya sayısı)
    dogrulanmis: Any = None  # Karar | None
    notlar: list[str] = field(default_factory=list)


# --- yardımcılar ---------------------------------------------------------------------------------


def _oku(p: Path) -> str:
    if not p.is_file() or GIZLI_DESEN.search(p.name):
        return ""
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def sadelestir(metin: str) -> str:
    """Markdown işaretlerini at: bağlantı metni kalır, vurgu / kod işaretleri gider."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", metin)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or m.group(1), t)
    t = re.sub(r"(\*\*|__|`)", "", t)
    t = re.sub(r"\[[a-zA-Z]+::[^\]]*\]|\^[a-z0-9-]+$", "", t)  # Dataview alanı, blok kimliği
    return re.sub(r"\s+", " ", t).strip()


def tek_cumle(metin: str, sinir: int = 200) -> str:
    """İlk cümle (çok kısaysa ikincisiyle); en çok `sinir` karakter, sözcük sınırında kesilir."""
    t = sadelestir(metin)
    parca = re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9])", t)
    c = parca[0]
    if len(c) < 25 and len(parca) > 1:
        c = f"{c} {parca[1]}"
    if len(c) > sinir:
        c = c[:sinir].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return c


def ilk_paragraf(metin: str) -> str:
    """Başlıktan sonraki ilk düz paragraf (rozet, görsel, HTML, tablo, kod, ön bilgi atlanır)."""
    parca: list[str] = []
    on_bilgi = metin.startswith("---\n")
    kod = False
    for i, s in enumerate(metin.splitlines()):
        t = s.strip()
        if on_bilgi:
            if i > 0 and t == "---":
                on_bilgi = False
            continue
        if t.startswith("```"):
            kod = not kod
            if parca:
                break
            continue
        if kod:
            continue
        if not t:
            if parca:
                break
            continue
        if t.startswith(("#", "!", "[!", "<", "=", "-->", "|", "- ", "* ", "> [!")) or set(t) <= set("=-~*"):
            if parca:
                break
            continue
        parca.append(t)
    return re.sub(r"\s+", " ", " ".join(parca))[:400]


def readme_paragrafi(kok: Path) -> str:
    for ad in README_ADLARI:
        r = ilk_paragraf(_oku(kok / ad))
        if r:
            return r
    return ""


def _manifest_aciklamasi(kok: Path) -> tuple[str, str]:
    for ad, yol in (("pyproject.toml", ("project", "description")), ("Cargo.toml", ("package", "description"))):
        metin = _oku(kok / ad)
        if metin:
            try:
                d: Any = tomllib.loads(metin)
            except tomllib.TOMLDecodeError:
                continue
            for k in yol:
                d = d.get(k, {}) if isinstance(d, dict) else {}
            if isinstance(d, str) and d.strip():
                return d.strip(), ad
    metin = _oku(kok / "package.json")
    if metin:
        try:
            d = json.loads(metin)
        except json.JSONDecodeError:
            d = {}
        if isinstance(d, dict) and isinstance(d.get("description"), str) and d["description"].strip():
            return d["description"].strip(), "package.json"
    return "", ""


def _not_dosyalari(kok: Path) -> list[Path]:
    from .bak import defterler

    yollar = [kok / a for a in (*README_ADLARI, *NOT_ADLARI)]
    docs = kok / "docs"
    if docs.is_dir():
        yollar += sorted(p for p in docs.glob("*.md") if p.is_file())[:30]
    yollar += defterler(kok)
    return list(dict.fromkeys(p for p in yollar if p.is_file()))


def _amac_satirlari(kok: Path) -> list[tuple[str, str]]:
    """Notlardaki açık "Amaç: …" satırları: (cümle, göreli yol:satır). Dosya başına ilki, ilk AMAC_SATIR satırda; kod
    bloğu atlanır (belgelerdeki örnek notların "Amaç:" satırı projenin amacı değildir)."""
    sonuc = []
    for p in _not_dosyalari(kok):
        kod = False
        satirlar = _oku(p).splitlines()
        for i, s in enumerate(satirlar[:AMAC_SATIR], 1):
            if s.strip().startswith(("```", "~~~")):
                kod = not kod
                continue
            m = None if kod else AMAC_RE.match(s)
            if m:
                sonuc.append((m.group(2), f"{p.relative_to(kok).as_posix()}:{i}"))
                break
            if not kod and AMAC_BASLIK_RE.match(s):
                c = _baslik_alti(satirlar, i)
                if c:
                    sonuc.append((c[0], f"{p.relative_to(kok).as_posix()}:{c[1]}"))
                    break
    return sonuc[:6]


def _baslik_alti(satirlar: list[str], i: int) -> tuple[str, int] | None:
    """ "## Amaç" başlığının altındaki ilk dolu satır (madde imi atılır); başka başlık gelirse yok."""
    for j in range(i, min(len(satirlar), i + 8)):
        s = satirlar[j].strip()
        if not s or s.startswith("<!--"):
            continue
        if BASLIK_RE.match(s) or s.startswith(("```", "~~~")):
            return None
        s = re.sub(r"^(?:[-*+>]|\d+[.)])\s+", "", s).strip()
        return (s, j + 1) if len(s) >= 12 else None
    return None


def commitler(kok: Path) -> list[tuple[str, str]]:
    """(kısa sha, konu): en yeni önde, en çok COMMIT_SINIR."""
    sonuc = []
    for s in kesif._git(kok, "log", f"-{COMMIT_SINIR}", "--format=%h%x09%s").splitlines():
        if "\t" in s:
            sha, konu = s.split("\t", 1)
            sonuc.append((sha, konu.strip()))
    return sonuc


def _izlenen(kok: Path) -> list[str]:
    liste = kesif._git(kok, "-c", "core.quotePath=false", "ls-files")
    if liste:
        return [s.strip() for s in liste.splitlines() if s.strip()][:DOSYA_SINIR]
    from .katman import _dosyalar

    return [p.relative_to(kok).as_posix() for p in _dosyalar(kok, DOSYA_SINIR)]


def _anlamli(metin: str) -> set[str]:
    return kokler(metin) - GENEL_KOK


# --- amaç adayları -------------------------------------------------------------------------------


def adaylar(kok: Path, commit: list[tuple[str, str]] | None = None) -> list[Aday]:
    """Tek cümle adaylar, puana göre sıralı. Aynı şeyi söyleyenler (kök benzerliği ≥ 0.5) birleşir."""
    commit = commitler(kok) if commit is None else commit
    ham: list[tuple[str, str, float]] = []
    yazili = _ayar_amaci(kok)
    if yazili:
        ham.append((tek_cumle(yazili), AYAR_KAYNAK, AGIRLIK[AYAR_KAYNAK]))
    for c, y in _amac_satirlari(kok):
        ham.append((tek_cumle(c), y, AGIRLIK["not"]))
    r = readme_paragrafi(kok)
    if r:
        ham.append((tek_cumle(r), "README", AGIRLIK["README"]))
    m, ad = _manifest_aciklamasi(kok)
    if m:
        ham.append((tek_cumle(m), ad, AGIRLIK["manifest"]))
    for a in NOT_ADLARI:
        p = ilk_paragraf(_oku(kok / a))
        if p:
            ham.append((tek_cumle(p), a, AGIRLIK["kural"]))
    anlamli = [k for _, k in reversed(commit) if not GENEL_COMMIT.match(k) and len(_anlamli(k)) >= 2]
    if anlamli:
        ham.append((tek_cumle(anlamli[0]), "ilk commit", AGIRLIK["commit"]))
    commit_kok: set[str] = set()
    for _, k in commit:
        commit_kok |= _anlamli(k)
    sonuc: list[Aday] = []
    for cumle, kaynak, puan in ham:
        if len(cumle) < 12:
            continue
        kc = _anlamli(cumle)
        es = next((a for a in sonuc if kc and _ortusme(kc, _anlamli(a.cumle)) >= 0.5), None)
        if es is not None:
            es.kaynaklar.append(kaynak)
            es.puan += puan
            continue
        sonuc.append(Aday(cumle, [kaynak], puan))
    for x in sonuc:
        kc = _anlamli(x.cumle)
        x.destek = len(kc & commit_kok) / len(kc) if kc else 0.0
        x.puan = round(x.puan + x.destek, 2)
    return sorted(sonuc, key=lambda a: (AYAR_KAYNAK not in a.kaynaklar, -a.puan))


def _ayar_amaci(kok: Path) -> str:
    """`.yolharitasi.toml` [proje] amac; dosya yoksa ya da okunamıyorsa boş."""
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            proje = tomllib.load(f).get("proje")
    except (OSError, ValueError):
        return ""
    return str(proje.get("amac", "")).strip() if isinstance(proje, dict) else ""


def _ortusme(a: set[str], b: set[str]) -> float:
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


# --- istenen ↔ yapılmış --------------------------------------------------------------------------


def _istek_dosyalari(kok: Path, haric: tuple[Path, ...]) -> list[tuple[Path, bool]]:
    """(dosya, defter mi). Defter (STATE / JOURNAL / günlük …) çoğunlukla yapılanın kaydıdır: README gibi okunur."""
    yollar = [kok / a for a in README_ADLARI]
    for p in kesif.plan_dosyalari(kok) if kok.is_dir() else []:
        if p.suffix.lower() in (".md", ".txt") and not p.stem.upper().startswith("CHANGELOG"):
            yollar.append(p)
    for d in (kok / "docs" / "plans", kok / "docs" / "plan", kok / "plans"):
        if d.is_dir():
            yollar += sorted(d.rglob("*.md"))[:40]
    from .bak import defterler

    defter = defterler(kok)
    yollar += defter
    # plan aracı klasörlerinde açıklayıcı madde çoktur: defter gibi okunur (kutucuk ve istek başlığı)
    arac = [p for _, md in (kesif.plan_klasorleri(kok) if kok.is_dir() else []) for p in md[:40]]
    yollar += arac
    gorulen: set[Path] = set()
    sonuc = []
    for p in yollar:
        if not p.is_file() or p in gorulen or any(p.resolve().is_relative_to(h) for h in haric):
            continue
        gorulen.add(p)
        sonuc.append((p, p in defter or p in arac))
    return sonuc


def istekler(kok: Path, haric: tuple[Path, ...] = ()) -> list[Istek]:
    """README / plan / defterlerdeki istenenler: kutucuklar her yerde; kutusuz madde plan dosyasında her yerde, README ve
    defterde (STATE / JOURNAL …) yalnız istek başlığı altında. Tarihle başlayan kutusuz madde günlük olayıdır, sayılmaz."""
    sonuc: list[Istek] = []
    for p, defter in _istek_dosyalari(kok, haric):
        goreli = p.relative_to(kok).as_posix()
        plan_dosyasi = not defter and not p.stem.upper().startswith("README")
        baslik_ici = plan_dosyasi  # plan dosyasında kutusuz madde de istek
        seviye = 0
        kod = False
        for i, s in enumerate(_oku(p).splitlines()[:2000], 1):
            if s.strip().startswith("```"):
                kod = not kod
            if kod:
                continue
            b = BASLIK_RE.match(s)
            if b:
                n = len(b.group(1))
                if ISTEK_BASLIK_RE.search(b.group(2)):
                    baslik_ici, seviye = True, n
                elif not plan_dosyasi and baslik_ici and n <= seviye:
                    baslik_ici = False
                continue
            k = KUTU_RE.match(s)
            if k:
                durum = "x" if k.group(1) in "xX" else " "
                iptal = k.group(1) == "-" or k.group(2).startswith("~~")
                sonuc.append(Istek(sadelestir(k.group(2).replace("~~", ""))[:160], f"{goreli}:{i}", durum, iptal=iptal))
            elif baslik_ici and s[:1] in "-*+0123456789" and (m := MADDE_RE.match(s)) and not OLAY_RE.match(m.group(1)):
                metin = sadelestir(m.group(1).replace("~~", ""))
                if len(_anlamli(metin)) >= 1 and not metin.startswith(("http", "`")):
                    sonuc.append(Istek(metin[:160], f"{goreli}:{i}", "-", iptal=m.group(1).startswith("~~")))
            if len(sonuc) >= ISTEK_SINIR:
                return sonuc
    return sonuc


def iz_bul(istek: str, commit: list[tuple[str, str]], dosya_kokleri: list[tuple[str, set[str]]]) -> str:
    """İsteğin yapıldığına dair iz: en çok kök paylaşan commit, yoksa dosya yolu. Eşik: ≤ 2 kök için 1, fazlası için 2."""
    ki = _anlamli(istek)
    if not ki:
        return ""
    gerek = 1 if len(ki) <= 2 else 2
    en = (0, "")
    for sha, konu in commit:
        n = len(ki & _anlamli(konu))
        if n > en[0]:
            en = (n, f"{sha} {konu[:60]}")
    if en[0] >= gerek:
        return en[1]
    for yol, kd in dosya_kokleri:
        if len(ki & kd) >= gerek:
            return yol
    return ""


def _yol_kokleri(yol: str) -> set[str]:
    return _anlamli(re.sub(r"[_\-./]", " ", Path(yol).with_suffix("").as_posix()))


def istenmemisler(dosyalar: list[str], kapsam_kok: set[str], haric: tuple[str, ...]) -> list[tuple[str, int]]:
    """Kod içeren üst klasörler (ya da src/ altındaki), adının kökü hiçbir istekte / amaçta / README'de geçmiyorsa."""
    say: dict[str, int] = {}
    for y in dosyalar:
        if not y.endswith(kesif.KOD_UZANTI):
            continue
        parca = y.split("/")
        if len(parca) < 2 or parca[0] in KOD_DISI or parca[0] in ATLA or parca[0].startswith(".") or parca[0] in haric:
            continue
        ad = parca[0]
        if ad in ("src", "lib", "app", "pkg", "packages") and len(parca) >= 3:
            ad = f"{parca[0]}/{parca[1]}"
        say[ad] = say.get(ad, 0) + 1
    sonuc = []
    for ad, n in sorted(say.items(), key=lambda x: -x[1]):
        son = ad.split("/")[-1]
        kk = _anlamli(re.sub(r"[_\-.]", " ", son))
        if kk and not (kk & kapsam_kok):
            sonuc.append((ad, n))
    return sonuc[:8]


# --- özellik durumu: dokuz sınıf (MOT-DVR-8a, F-0069) --------------------------------------------


@dataclass
class _Dosya:
    yol: str
    kok: set[str]
    metin: str
    test: bool
    ui: bool
    rotalar: list[str]


def _ozellik_dosyalari(kok: Path, dosyalar: list[str]) -> list[_Dosya]:
    """Sınıf kanıtı olabilecek kod / UI dosyaları (belge ve gizli adlı dosya girmez)."""
    from .backend import SINAMA_YOL, TEST_YOL, _rotalar
    from .bosluk import UI_UZANTI

    sonuc: list[_Dosya] = []
    for y in dosyalar:
        uzanti = Path(y).suffix.lower()
        if uzanti not in UI_UZANTI and uzanti not in (*kesif.KOD_UZANTI, ".go", ".rs"):
            continue
        if GIZLI_DESEN.search(Path(y).name) or any(x in ATLA for x in y.split("/")[:-1]):
            continue
        test = bool(TEST_YOL.search(y))
        if not test and SINAMA_YOL.search(y):
            continue  # fixture / mock klasörünün kendisi özellik değil
        metin = _oku(kok / y)[:OZELLIK_METIN]
        ui = uzanti in UI_UZANTI or bool(UI_YOL.search(y))
        rotalar = [] if test or ui else [r[3] for r in _rotalar(y, metin) if len(r[3].strip("/")) >= 3]
        sonuc.append(_Dosya(y, _yol_kokleri(y), metin, test, ui, rotalar))
        if len(sonuc) >= OZELLIK_DOSYA:
            break
    return sonuc


def _rota_cagrisi(rota: str, metin: str) -> bool:
    """Rotanın sabit başı (`/users/<id>` → `/users`) metinde tırnak içinde çağrılıyor mu?"""
    bas = re.split(r"[<{:(^$*]", rota.lstrip("^"))[0].strip("/")
    return len(bas) >= 3 and re.search(rf"""['"`][^'"`\n]*/{re.escape(bas)}(?![\w-])""", metin) is not None


def _kirik(ki: set[str], ilgili: set[str], taban: dict[str, Any]) -> str:
    """Taban testinde isteğe ait kırmızı: ilgili dosya kırık ya da kırmızı test adı isteğin köklerini taşıyor.
    Kurulumu eksik komut ölçülmemiştir: kırık kanıtı sayılmaz."""
    gerek = 1 if len(ki) <= 2 else 2
    for ad, s in taban.get("sonuc", {}).items():
        if s.get("ok") or s.get("eksik"):
            continue
        for d in s.get("dosyalar", []):
            if d in ilgili:
                return f"taban {ad} kırmızı: {d}"
        for k in s.get("kirmizi", []):
            if len(ki & _yol_kokleri(re.sub(r"[.:]+", "/", k) + ".x")) >= gerek:
                return f"taban {ad} kırmızı: {k[:60]}"
    return ""


def siniflandir(
    kok: Path,
    liste: list[Istek],
    commit: list[tuple[str, str]],
    dosyalar: list[str],
    taban: dict[str, Any] | None = None,
    degisen: set[str] | None = None,
) -> None:
    """Her isteğe `sinif` + `gerekce`. Sıra: eskimiş · bozuk · sahte veri · yapılmamış · yalnız UI / backend · doğrulandı ·
    kısmi · belirsiz. Commit konusu tek başına çalıştığının kanıtı değildir. `degisen`: tabandan sonra değişen dosyalar."""
    taban = taban or {}
    degisen = degisen or set()
    tum = _ozellik_dosyalari(kok, dosyalar)
    kod = [d for d in tum if not d.test]
    testler = [d for d in tum if d.test]
    ui_var = any(d.ui for d in kod)
    rota_var = any(d.rotalar for d in kod)
    test_gecti = bool(taban.get("sonuc", {}).get("test", {}).get("ok"))
    for i in liste:
        ki = _anlamli(i.metin)
        gerek = 1 if len(ki) <= 2 else 2
        ilgili = [d for d in kod if ki and len(ki & d.kok) >= gerek]
        ilgili_test = [d for d in testler if ki and len(ki & d.kok) >= gerek]
        silme = next((f"{s} {k[:60]}" for s, k in commit if len(ki & _anlamli(k)) >= gerek), "") if ki else ""
        if i.iptal:
            i.sinif, i.gerekce = "eskimiş", "iptal imi ([-] / üstü çizili)"
            continue
        if not ilgili and silme and SILME_RE.search(silme):
            i.sinif, i.gerekce = "eskimiş", f"son ilgili commit silme, dosya kalmamış: {silme}"
            continue
        if k := _kirik(ki, {d.yol for d in (*ilgili, *ilgili_test)}, taban) if ki else "":
            i.sinif, i.gerekce = "bozuk", k
            continue
        if sahte := next((d for d in ilgili if SAHTE_RE.search(d.metin)), None):
            i.sinif, i.gerekce = "sahte veri", f"mock işareti: {sahte.yol}"
            continue
        if not i.iz and not ilgili:
            if ki and (commit or dosyalar) and i.durum != "x":
                i.sinif, i.gerekce = "yapılmamış", "commit ve dosya yolunda iz yok"
            else:
                i.sinif, i.gerekce = "belirsiz", "işaretli ama iz yok" if i.durum == "x" else "aranacak iz yok"
            continue
        ui = [d for d in ilgili if d.ui]
        arka = [d for d in ilgili if not d.ui]
        rotali = [d for d in arka if d.rotalar]
        if ui and not arka and rota_var and not any(_rota_cagrisi(r, u.metin) for u in ui for b in kod for r in b.rotalar):
            i.sinif, i.gerekce = "yalnız UI", f"{ui[0].yol}: hiçbir rotayı çağırmıyor"
            continue
        cagiran = any(_rota_cagrisi(r, u.metin) for b in rotali for r in b.rotalar for u in kod if u.ui)
        if rotali and not ui and ui_var and not cagiran:
            i.sinif, i.gerekce = "yalnız backend", f"{rotali[0].yol}: rotayı çağıran UI yok"
            continue
        if i.durum == " ":
            i.sinif, i.gerekce = "kısmi", f"açık [ ], iz var: {i.iz or ilgili[0].yol}"
            continue
        if test_gecti and ilgili and ilgili_test and not degisen & {d.yol for d in (*ilgili, *ilgili_test)}:
            i.sinif, i.gerekce = "doğrulandı", f"taban testi geçti: {ilgili_test[0].yol}"
            continue
        i.sinif, i.gerekce = "belirsiz", "iz var, geçen test kanıtı yok"


def sinif_sayilari(s: Sonuc) -> dict[str, int]:
    return {ad: n for ad in SINIFLAR if (n := sum(1 for i in s.istekler if i.sinif == ad))}


def _sinif_satirlari(s: Sonuc, sinir: int) -> list[str]:
    say = sinif_sayilari(s)
    if not say:
        return []
    st = ["", "## Özellik durumu (kanıtsız = belirsiz): " + " · ".join(f"{a} {n}" for a, n in say.items())]
    # kanıtı olan sorunlu sınıflar örneklenir; yapılmamış / belirsiz sapma listesinde zaten görünür
    ornek = [i for a in ("bozuk", "sahte veri", "yalnız UI", "yalnız backend", "eskimiş") for i in s.istekler if i.sinif == a]
    st += [f"- {i.sinif}: {i.metin[:60]} ({i.kaynak}) ← {i.gerekce[:90]}" for i in ornek[:sinir]]
    if len(ornek) > sinir:
        st.append(f"- (+{len(ornek) - sinir})")
    return st


# --- giriş ---------------------------------------------------------------------------------------


def cikar(kok: Path, ayar: Any = None) -> Sonuc:
    """Adaylar + sapma. `ayar` verilirse kişinin `amac` kararı okunur, harita kasası istek kaynağı sayılmaz."""
    kok = kok.resolve()
    haric: tuple[Path, ...] = ()
    haric_ad: tuple[str, ...] = ()
    dogrulanmis = None
    if ayar is not None:
        haric = tuple(p.resolve() for p in (ayar.harita, ayar.kasa) if p.resolve() != kok)
        haric_ad = tuple(p.relative_to(kok).parts[0] for p in haric if p.is_relative_to(kok))
        from .bilgi import kararlar

        ak = [k for k in kararlar(ayar) if k.konu == "amac" and k.cevap.strip()]
        dogrulanmis = ak[-1] if ak else None
    commit = commitler(kok)
    ad = adaylar(kok, commit)
    ist = istekler(kok, haric)
    dosyalar = [y for y in _izlenen(kok) if y.split("/", 1)[0] not in haric_ad]
    dk = [(y, _yol_kokleri(y)) for y in dosyalar if not GIZLI_DESEN.search(Path(y).name)]
    for i in ist:
        i.iz = iz_bul(i.metin, commit, dk)
    kapsam: set[str] = set()
    for i in ist:
        kapsam |= _anlamli(i.metin)
    for a in ad:
        kapsam |= _anlamli(a.cumle)
    if dogrulanmis is not None:
        kapsam |= _anlamli(dogrulanmis.cevap)
    for r in README_ADLARI:
        kapsam |= _anlamli(_oku(kok / r))
    taban: dict[str, Any] = {}
    degisen: set[str] = set()
    if ayar is not None:
        from . import taban as taban_

        taban = taban_.oku(ayar)
        if sha := taban.get("sha"):
            degisen = set(kesif._git(kok, "-c", "core.quotePath=false", "diff", "--name-only", "--relative", sha).splitlines())
    siniflandir(kok, ist, commit, dosyalar, taban, degisen)
    notlar = []
    if not taban.get("sonuc"):
        notlar.append("taban testi yok: hiçbir özellik doğrulandı sayılmaz (`yh yarim taban --onay`)")
    if not commit:
        notlar.append("git yok ya da commit yok: yapılmış izi yalnız dosya yollarından")
    return Sonuc(ad, ist, istenmemisler(dosyalar, kapsam, haric_ad), dogrulanmis, notlar)


def sapmalar(s: Sonuc) -> dict[str, list[Istek]]:
    return {
        "istenmiş, iz yok": [i for i in s.istekler if i.durum in " -" and not i.iz],
        "işaretli [x], iz yok": [i for i in s.istekler if i.durum == "x" and not i.iz],
        "açık [ ], iz var": [i for i in s.istekler if i.durum == " " and i.iz],
    }


def _buyuk(s: str) -> str:
    """Türkçe ilk harf büyütme (i → İ, ı → I)."""
    return {"i": "İ", "ı": "I"}.get(s[:1], s[:1].upper()) + s[1:]


def _kaynak(a: Aday) -> str:
    return " + ".join(a.kaynaklar) + (f" · commit desteği %{round(a.destek * 100)}" if a.destek else "")


def metin(s: Sonuc, dugum: str = "", sinir: int = 6) -> str:
    st = ["## Amaç (geri çıkarım, kişi doğrular)"]
    if s.dogrulanmis is not None:
        st.append(f"**Doğrulanmış:** {s.dogrulanmis.cevap} ({s.dogrulanmis.id}, {s.dogrulanmis.tarih})")
    if s.adaylar:
        a = s.adaylar[0]
        st.append(f"**{'Aday' if s.dogrulanmis is None else 'Koddan aday'}:** {a.cumle} ({_kaynak(a)})")
        for j, b in enumerate(s.adaylar[1:3], 2):
            st.append(f"- {j}) {b.cumle} ({_kaynak(b)})")
    else:
        st.append("**Aday:** — (README / manifest / notlarda amaç cümlesi yok; kişiye açık soru)")
    if s.dogrulanmis is None:
        st.append(f'**Doğrula:** `yh yarim amac --sor --dugum {dugum or "<ID>"}` · cevap: `yh cevap <ID> "…" --konu amac`')
    sp = sapmalar(s)
    iz = sum(1 for i in s.istekler if i.iz)
    st += ["", f"## Sapma (istenen ↔ yapılmış): {len(s.istekler)} istek · {iz} izli · istenmemiş klasör {len(s.istenmemis)}"]
    for ad, liste in sp.items():
        if not liste:
            continue
        st.append(f"**{_buyuk(ad)} ({len(liste)}):**")
        for i in liste[:sinir]:
            st.append(f"- {i.metin[:90]} ({i.kaynak})" + (f" ← {i.iz}" if i.iz and ad.startswith("açık") else ""))
        if len(liste) > sinir:
            st.append(f"- (+{len(liste) - sinir})")
    st += _sinif_satirlari(s, sinir)
    if s.istenmemis:
        klasor = ", ".join(f"{a} ({n} dosya)" for a, n in s.istenmemis)
        st.append(f"**Yapılmış, istenmemiş (hiçbir istekte / amaçta geçmiyor):** {klasor}")
    if not s.istekler:
        st.append("- istek kaynağı yok (README özellik başlığı, ROADMAP / TODO / plan kutucuğu bulunamadı)")
    st += [f"- bilinmeyen: {n}" for n in s.notlar]  # zincir kaydına geçer (MOT-DVR-12a)
    cikti = "\n".join(st)
    while len(cikti.encode("utf-8")) > CIKTI_SINIR:
        cikti = cikti[: len(cikti) - 100].rsplit("\n", 1)[0] + "\n- (kısaltıldı)"
    return cikti


def kesif_satiri(kok: Path) -> str:
    """`yh kur --kesif --yarim` için iki satır: amaç adayı + sapma sayıları (kurulum planı madde 1)."""
    s = cikar(kok)
    a = s.adaylar[0] if s.adaylar else None
    sp = sapmalar(s)
    return "\n".join(
        [
            f"**Amaç adayı (kişi doğrular):** {a.cumle[:140]} ({' + '.join(a.kaynaklar)})" if a else "**Amaç adayı:** —",
            f"**Sapma:** {len(s.istekler)} istek · iz yok {len(sp['istenmiş, iz yok'])} · [x] izsiz "
            f"{len(sp['işaretli [x], iz yok'])} · açık izli {len(sp['açık [ ], iz var'])}"
            f" · istenmemiş klasör {len(s.istenmemis)}",
        ]
    )


def sor(ayar: Any, s: Sonuc, dugum: str) -> str:
    """Amaç adayını kişiye doğrulat (konu `amac`; önceki kararı varsa sorulmaz)."""
    from .suzgec import suz, tamamla

    if s.dogrulanmis is not None:
        return f"CEVAP: {s.dogrulanmis.cevap} · kaynak {s.dogrulanmis.id} (amaç zaten doğrulanmış; sorulmaz)"
    secenek = [a.cumle for a in s.adaylar[:2]]
    soru = "Projenin amacı bu tek cümle mi? (düzeltmek için kendi cümlenizi yazın)"
    secenek, oneri = tamamla(secenek)
    r = suz(ayar, soru, dugum, secenek, oneri, "", "amac")
    ek = f" · kaynak {r.kaynak}" if r.kaynak else ""
    ek += f" · seçenek: {' | '.join(r.secenekler)}" if r.secenekler else ""
    return f"{r.karar}: {r.metin}{ek}"

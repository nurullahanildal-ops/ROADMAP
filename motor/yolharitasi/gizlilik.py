"""Gizlilik denetimi (YAY-HER-1d, §22.6): yayın paketinde kişiye ait bilgi kalmasın.

Paket = otomasyon dosyaları (`PAKET`); kasa (`yol-haritasi/`) ve tasarım belgesi dışarıda. Denetim dört şeye bakar:

- e-posta adresi (yalnız `noreply@…` ve `example.*` geçer);
- kişisel ev yolu (`C:\\Users\\<ad>`, `/home/<ad>`, `/Users/<ad>`; yer tutucu adlar geçer);
- bu makineden okunan terimler: git `user.name` / `user.email`, ev dizini, projenin durduğu klasör, yer imlerindeki diğer
  projelerin adları, `~/.yolharitasi/gizlilik.txt` (kişinin elle eklediği terimler, satır başına bir tane);
- terim listesi dosyada durmaz: bu modül ve testi de pakettedir, adları kendisi taşımaz.

Açık kimlik istisnası (YAY-HER-1n): kişinin eklenti bilgisine bilerek yazdığı görünen ad ve adresler
(`.claude-plugin/plugin.json` `author` / `homepage` / `repository`, `marketplace.json` `owner`) yayımlanmış sayılır.
Bir terim yalnız bu metinlerin içinde geçiyorsa bulgu değildir; aynı terim başka yerde ya da daha uzun bir adın parçası
olarak geçerse yine bulgudur. E-posta adresi istisna almaz. Yazar adı istisnası: kişinin "görünen yazar adı" sorusuna
verdiği karar cevabı da açık kimliktir (`yazar_kararlari`); bekçi testleri aynı kuralı `serbest_mi` ile uygular.

Serbest liste: açık yayınlanmayan projede kişi `.yolharitasi.toml` `[gizlilik] serbest` ile `oteki_proje` (yer imi
adları), `eposta`, `ev_yolu` denetimini kapatır (`serbest`). Git `user.name` ve elle `gizlilik.txt` listesi hep denetlenir.

Test (`tests/test_gizlilik.py`) gerçek pakette 0 bulgu ister; yayından önce test takımıyla birlikte çalışır. Elle: `yh gizlilik`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

PAKET: tuple[str, ...] = (
    ".claude-plugin/",
    ".claude/agents/",
    ".gitattributes",
    ".gitignore",
    "CLAUDE.md",
    "LICENSE",
    "README.md",
    "README.en.md",
    "baglayicilar/",
    "commands/",
    "docs/YAYIN-METNI.md",
    "eklenti/",
    "harita/",
    "hooks/",
    "kur.py",
    "kur_kullanici.py",
    "motor/",
    "pyproject.toml",
    "sablonlar/",
    "skills/",
    "tests/",
    "yerel/",
    "yh.py",
)

EPOSTA = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EV_YOLU = re.compile(
    r"(?:\b[A-Za-z]:[\\/]{1,2}(?i:Users|Documents and Settings)[\\/]{1,2}|(?<![\w.])/(?:home|Users)/)"
    r"([^\\/\s\"'`<>{}()$%*…]+)"
)
YER_TUTUCU = frozenset(
    {"public", "default", "all users", "ad", "kisi", "kişi", "kullanici", "kullanıcı", "username", "name", "you", "x"}
)
EN_KISA = 4
MASKE = "[öteki proje]"
VARSAYILAN_HARITA = "yol-haritasi"  # `yh init` varsayılanı; her projede aynı, kimseyi tanıtmaz


@dataclass(frozen=True)
class Bulgu:
    dosya: str
    satir: int
    tur: str
    parca: str

    def metin(self) -> str:
        return f"{self.dosya}:{self.satir} [{self.tur}] {self.parca[:80]}"


def _git(kok: Path, *argv: str) -> str | None:
    if shutil.which("git") is None:
        return None
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.stdout if r.returncode == 0 else None


def paket_dosyalari(kok: Path) -> list[str]:
    """Pakete girecek dosyalar: izlenen + henüz eklenmemiş (yoksayılmayan) dosyalar, `PAKET` süzgecinden."""
    cikti = _git(kok, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if cikti is None:
        adlar = [p.relative_to(kok).as_posix() for p in kok.rglob("*") if p.is_file()]
    else:
        adlar = [a for a in cikti.split("\0") if a]
    return sorted({a for a in adlar if _pakette(a) and (kok / a).is_file()})


def _pakette(ad: str) -> bool:
    if "__pycache__/" in ad or ad.endswith(".pyc"):
        return False
    return any(ad == p or (p.endswith("/") and ad.startswith(p)) for p in PAKET)


def _ev_dizinleri() -> list[Path]:
    dizinler = [Path.home() / ".yolharitasi"]
    ev = os.environ.get("YH_EV")
    if ev:
        dizinler.append(Path(ev))
    return dizinler


def _yol_bicimleri(p: Path) -> set[str]:
    s = str(p)
    return {s, s.replace("\\", "/"), s.replace("\\", "\\\\")}


def ana_kok(kok: Path) -> Path:
    """Bağlı iş ağacında (`.yh-is/<kod>`) projenin kimliği ana köktür; klasör adı madde kodudur (MOT-KOS-70c)."""
    kok = kok.resolve()
    ortak = (_git(kok, "rev-parse", "--path-format=absolute", "--git-common-dir") or "").strip()
    if ortak:
        p = Path(ortak)
        if p.name == ".git" and p.parent.resolve() != kok:
            return p.parent.resolve()
    return kok


SERBEST_TURLER = ("oteki_proje", "eposta", "ev_yolu")


def serbest(kok: Path) -> frozenset[str]:
    """Kişinin kapattığı denetimler: `.yolharitasi.toml` `[gizlilik] serbest` (depo açık yayınlanmıyorsa). Projenin
    kendi kökünde yoksa ana kökte (iş ağacı) aranır; bilinmeyen tür atılır, liste yoksa boş (her şey denetlenir)."""
    import tomllib

    kok = kok.resolve()
    for k in dict.fromkeys((kok, ana_kok(kok))):
        try:
            v = tomllib.loads((k / ".yolharitasi.toml").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        g = v.get("gizlilik")
        liste = g.get("serbest") if isinstance(g, dict) else None
        if isinstance(liste, list):
            return frozenset(str(x) for x in liste if str(x) in SERBEST_TURLER)
    return frozenset()


def terimler(kok: Path, ek: tuple[str, ...] = ()) -> set[str]:
    """Bu makineden okunan, pakette geçmemesi gereken terimler (küçük harf); `serbest` listesindekiler düşülür."""
    acik = serbest(kok)
    kok = ana_kok(kok)
    t: set[str] = set(ek)
    for anahtar in ("user.name",) if "eposta" in acik else ("user.name", "user.email"):
        d = (_git(kok, "config", "--get", anahtar) or "").strip()
        if d:
            t.add(d)
            t.add(d.split("@")[0])
            t.update(d.split())
    ev = Path.home()
    if len(ev.parts) > 1 and "ev_yolu" not in acik:
        t.update(_yol_bicimleri(ev))
    ust = kok.parent
    if len(ust.parts) > 1 and ust != ev and "ev_yolu" not in acik:
        t.update(_yol_bicimleri(ust))
    return {x.lower() for x in t if len(x) >= EN_KISA and x.lower() != kok.name.lower()} | proje_adlari(kok)


def _gecici_kok(kok: str) -> bool:
    """Yer imi kökü sistemin geçici dizininde mi (test kasası, scratchpad)."""
    import tempfile

    if not kok:
        return False
    try:
        Path(kok).resolve().relative_to(Path(tempfile.gettempdir()).resolve())
    except (ValueError, OSError):
        return False
    return True


def proje_adlari(kok: Path, gecici_dahil: bool | None = None) -> set[str]:
    """Öteki projelerin adları (küçük harf), depo dışından: yer imleri ve elle liste (`~/.yolharitasi/gizlilik.txt`).
    Ad depoya yazılmadan bekçi testi onu arar (F-0004); bu makinede liste yoksa boş.
    `gecici_dahil` boşsa geçici dizindeki yer imleri yalnız `kok` da geçiciyse sayılır: gerçek depoda bir deneme
    projesinin adı ("surucu") depo sözcüğünü kişisel bilgi yapmaz; test kasası kendi geçici komşularını yine görür."""
    kok = kok.resolve()
    ana = ana_kok(kok)
    if gecici_dahil is None:
        gecici_dahil = _gecici_kok(str(kok))
    t: set[str] = set()
    kendi = {kok.name.lower(), ana.name.lower()}
    yerimi_say = "oteki_proje" not in serbest(kok)  # serbestse yalnız elle liste (kişinin bilerek gizlediği) kalır
    # MOT-PRJ-9: harita klasörü adı (varsayılan ve bu projeninki) yer imlerinden öteki proje adı sayılmaz
    kasa_adlari = {VARSAYILAN_HARITA, _kasa(kok).name.lower()}
    for dizin in _ev_dizinleri():
        yerimi = dizin / "yerimleri.jsonl"
        if yerimi_say and yerimi.is_file():
            for s in yerimi.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    k = json.loads(s)
                except ValueError:
                    continue
                if not isinstance(k, dict) or (not gecici_dahil and _gecici_kok(str(k.get("kok") or ""))):
                    continue  # bekçi: testlerin geçici projeleri ("proje kökü") öteki proje değildir
                yol = Path(str(k.get("kok") or ""))
                klasor = "" if ".yh-is" in yol.parts else yol.name  # iş ağacının klasör adı madde kodudur
                for ad in (str(k.get("proje") or ""), klasor):
                    if ad and not ad.lower().startswith("tmp") and ad.lower() not in kasa_adlari:
                        t.add(ad)
                if k.get("kok") and Path(str(k["kok"])).resolve() in (kok, ana):
                    kendi.add(str(k.get("proje") or "").lower())
        elle = dizin / "gizlilik.txt"
        if elle.is_file():
            for s in elle.read_text(encoding="utf-8", errors="replace").splitlines():
                s = s.strip()
                if s and not s.startswith("#"):
                    t.add(s)
    kendi |= kamu_kimligi(kok) | kamu_kimligi(ana)  # MOT-BAS-131: kişinin yayımladığı ad öteki projenin gizli adı sayılmaz
    return {x.lower() for x in t if len(x) >= EN_KISA and x.lower() not in kendi}


def oteki_adlar(kok: Path, kendi: tuple[str, ...] = ()) -> set[str]:
    """MOT-BAS-156: kasaya sızmaması gereken öteki proje adları. Geçici yer imleri sayılmaz; `kendi` (projenin adı,
    kasa klasörü: her projede aynı olabilir) düşülür."""
    return proje_adlari(kok, gecici_dahil=False) - {x.lower() for x in kendi}


class ListeDurumu(TypedDict):
    dosyalar: list[str]
    ad: int
    eksik: bool


def liste_durumu(kok: Path) -> ListeDurumu:
    """Öteki proje adı listesi bu makinede var mı (bekçi boş listeyle "geçti" saymasın). `dosyalar`: bulunan elle liste
    dosyaları; `ad`: sayılan ad sayısı (adların kendisi dönmez); `eksik`: hiç ad yoksa."""
    dosyalar = [str(d / "gizlilik.txt") for d in _ev_dizinleri() if (d / "gizlilik.txt").is_file()]
    ad = len(proje_adlari(kok, gecici_dahil=False))
    return {"dosyalar": dosyalar, "ad": ad, "eksik": ad == 0}


def ad_ihlalleri(kok: Path, dosyalar: list[Path], adlar: set[str]) -> list[str]:
    """Bekçi taraması: ad dosya yolunda ya da içerikte (küçük harf, alt dize) geçiyor mu. Dönen satırda ad yazılmaz:
    yoldaki ad maskelenir, ad sıra numarasıyla (`ad #n`, sıralı listede) anılır; günlüğe ad düşmez."""
    sirali = sorted({a.lower() for a in adlar if a})
    sonuc: list[str] = []
    for p in dosyalar:
        rel = p.relative_to(kok).as_posix()
        try:
            metin = p.read_text(encoding="utf-8", errors="replace").lower()
        except (FileNotFoundError, IsADirectoryError):
            continue
        gor = rel
        for ad in sirali:
            gor = re.sub(re.escape(ad), MASKE, gor, flags=re.I)
        for i, ad in enumerate(sirali, 1):
            if ad in rel.lower():
                sonuc.append(f"yol: {gor} (ad #{i})")
            if ad in metin:
                sonuc.append(f"içerik: {gor} (ad #{i})")
    return sonuc


def _ad_deseni(adlar: set[str]) -> re.Pattern[str] | None:
    if not adlar:
        return None
    secenek = "|".join(re.escape(a) for a in sorted(adlar, key=lambda a: (-len(a), a)))
    return re.compile(rf"(?<![\w-])(?:{secenek})(?![\w-])", re.I)


def maskele(metin: str, adlar: set[str]) -> str:
    desen = _ad_deseni(adlar)
    return desen.sub(MASKE, metin) if desen else metin


def adli_notlar(dizin: Path, adlar: set[str]) -> list[str]:
    """Öteki proje adı geçen kasa notları (göreli yol; yolun içindeki ad da maskelenir)."""
    desen = _ad_deseni(adlar)
    if desen is None or not dizin.is_dir():
        return []
    sonuc = []
    for p in sorted(dizin.rglob("*.md")):
        gor = p.relative_to(dizin)
        if any(x.startswith(".") for x in gor.parts):
            continue
        try:
            metin = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if desen.search(metin) or desen.search(gor.as_posix()):
            sonuc.append(maskele(gor.as_posix(), adlar))
    return sonuc


def _ev_adi() -> str:
    return Path.home().name


def _json_oku(p: Path) -> dict[str, object]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _kimlik_metinleri(v: object) -> list[str]:
    """`author` / `owner` gibi alanlardan ad ve adres (dize ya da `{name, url}`); e-posta alınmaz."""
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return [str(v[k]) for k in ("name", "url") if isinstance(v.get(k), str)]
    return []


def _adres_bicimleri(adres: str) -> set[str]:
    """Adresin README'de geçebilecek biçimleri: tam, şemasız, `.git`siz ve `sahip/repo` kısa yolu."""
    a = adres.strip().rstrip("/")
    b = {a}
    if a.endswith(".git"):
        a = a[:-4]
        b.add(a)
    semasiz = re.sub(r"^[a-z][a-z0-9+.-]*://", "", a, flags=re.I)
    b.add(semasiz)
    parca = semasiz.split("/")
    if len(parca) >= 3 and "." in parca[0]:
        b.add("/".join(parca[1:3]))
    return b


YAZAR_SORUSU = re.compile(r"yazar\s+ad", re.I)
_KARAR_ALAN = re.compile(r"^- (Soru|Cevap): (.*)$", re.M)
_PANEL_EKI = re.compile(r"\s*\((?:panelden|sohbetten)[^)]*\)\s*$")
_RET = re.compile(r"^(?:ret|hay[ıi]r|bekle|olmaz|şimdilik değil|simdilik degil)\b", re.I)


def _kasa(kok: Path) -> Path:
    try:
        from .ayar import yukle

        return yukle(kok).harita
    except Exception:  # ayar yok / bozuk: varsayılan kasa adı
        return kok / VARSAYILAN_HARITA


def yazar_kararlari(kok: Path) -> set[str]:
    """Yazar adı istisnası: kişinin "görünen yazar adı ne olsun?" sorusuna verdiği cevap (kişi kaynaklı karar notu)
    açık kimliktir. Cevap metni olduğu gibi alınır (panel eki atılır); ret / bekle cevabı istisna değildir. Ad yalnız bu
    metnin içinde geçiyorsa bulgu sayılmaz, başka yerde geçerse yine bulgudur."""
    sonuc: set[str] = set()
    d = _kasa(kok) / "kararlar"
    if not d.is_dir():
        return sonuc
    for y in sorted(d.glob("K-*.md")):
        try:
            metin = y.read_text(encoding="utf-8")
        except OSError:
            continue
        if not re.search(r"^kaynak:\s*kisi\s*$", metin, re.M):
            continue
        alan = dict(_KARAR_ALAN.findall(metin))
        cevap = _PANEL_EKI.sub("", alan.get("Cevap", "")).strip()
        if YAZAR_SORUSU.search(alan.get("Soru", "")) and cevap and not _RET.match(cevap):
            sonuc.add(cevap)
    return sonuc


def kamu_kimligi(kok: Path) -> set[str]:
    """Kişinin bilerek yayımladığı görünen ad ve adresler (küçük harf, `EN_KISA`dan uzun): eklenti bilgisi ve yazar adı
    kararı (`yazar_kararlari`)."""
    eklenti = _json_oku(kok / ".claude-plugin" / "plugin.json")
    pazar = _json_oku(kok / ".claude-plugin" / "marketplace.json")
    eklentiler = pazar.get("plugins")
    girdiler = [eklenti, *[p for p in eklentiler if isinstance(p, dict)]] if isinstance(eklentiler, list) else [eklenti]
    metin: list[str] = _kimlik_metinleri(pazar.get("owner"))
    adres: list[str] = []
    for g in girdiler:
        metin += _kimlik_metinleri(g.get("author"))
        for ad in ("homepage", "repository"):
            d = g.get(ad)
            d = d.get("url") if isinstance(d, dict) else d
            if isinstance(d, str):
                adres.append(d)
    sonuc: set[str] = set(metin) | yazar_kararlari(kok)
    for a in adres + [m for m in metin if "://" in m]:
        sonuc |= _adres_bicimleri(a)
    return {x.strip().lower() for x in sonuc if len(x.strip()) >= EN_KISA}


def _kamuda(kucuk: str, bas: int, son: int, kamu: set[str]) -> bool:
    """`kucuk[bas:son]` bir açık kimlik metninin tamamen içinde mi."""
    for k in kamu:
        i = kucuk.find(k, max(0, son - len(k)))  # bu noktadan önce başlayan k, [bas, son)'u örtemez
        if 0 <= i <= bas:
            return True
    return False


def serbest_mi(metin: str, terim: str, kamu: set[str]) -> bool:
    """`terim` metinde ya hiç geçmiyor ya da her geçişi bir açık kimlik metninin içinde (bekçi testleri için)."""
    kucuk, t = metin.lower(), terim.lower()
    i = kucuk.find(t)
    while i >= 0:
        if not _kamuda(kucuk, i, i + len(t), kamu):
            return False
        i = kucuk.find(t, i + 1)
    return True


def satir_denetle(
    satir: str, terim: set[str], ev_adi: str, kamu: set[str] | None = None, acik: frozenset[str] = frozenset()
) -> list[tuple[str, str]]:
    """`acik`: `serbest(kok)` listesi; içindeki türler (eposta, ev_yolu) bulgu sayılmaz."""
    bulunan: list[tuple[str, str]] = []
    for m in EPOSTA.finditer(satir) if "eposta" not in acik else ():
        adres = m.group(0).lower()
        yerel, alan = adres.split("@", 1)
        if yerel == "noreply" or alan.startswith("example."):
            continue
        bulunan.append(("e-posta", m.group(0)))
    if "ev_yolu" in acik:
        ev_adi = ""
    for m in EV_YOLU.finditer(satir) if "ev_yolu" not in acik else ():
        if m.group(1).lower() not in YER_TUTUCU:
            bulunan.append(("ev yolu", m.group(0)))
    kucuk = satir.lower()
    for x in sorted(terim):
        i = kucuk.find(x)
        while i >= 0 and kamu and _kamuda(kucuk, i, i + len(x), kamu):
            i = kucuk.find(x, i + 1)
        if i >= 0:
            bulunan.append(("terim", x))
    if len(ev_adi) >= 2 and re.search(rf"[\\/]{re.escape(ev_adi)}[\\/]", satir):
        bulunan.append(("ev yolu", ev_adi))
    return bulunan


def denetle(kok: Path, ek: tuple[str, ...] = ()) -> list[Bulgu]:
    """Paketteki her metin dosyasını satır satır tarar; bulgu yoksa boş liste."""
    terim = terimler(kok, ek)
    kamu = kamu_kimligi(kok)
    ev_adi = _ev_adi()
    acik = serbest(kok)
    bulgular: list[Bulgu] = []
    for ad in paket_dosyalari(kok):
        try:
            ham = (kok / ad).read_bytes()
        except OSError:
            continue
        if b"\0" in ham[:4096]:
            continue
        if any(x in ad.lower() for x in terim):
            bulgular.append(Bulgu(ad, 0, "dosya adı", ad))
        for i, satir in enumerate(ham.decode("utf-8", errors="replace").splitlines(), 1):
            for tur, parca in satir_denetle(satir, terim, ev_adi, kamu, acik):
                bulgular.append(Bulgu(ad, i, tur, parca))
    return bulgular


# --- gizli değer maskesi (EKO-KPT-17a): ekrana çıkan ajan çıktısında anahtar / parola kalmasın ----------------------

GIZLI = "[gizli]"
_GIZLI_DESENLER: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
    re.compile(r"(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(?i)(://[^\s/:@]*:)[^\s/@]+(?=@)"),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
               r"|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})"),
    re.compile(r"(?i)\b((?:[\w-]*(?:token|secret|password|passwd|parola|sifre|şifre|api[_-]?key|apikey|access[_-]?key)"
               r"[\w-]*)\s*[=:]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,;\"']+)"),
)


def gizli_maskele(metin: str) -> str:
    """Token / anahtar / parola / Bearer / URL parolası / özel anahtar desenlerini `[gizli]` yapar; sıradan metin değişmez."""
    for i, d in enumerate(_GIZLI_DESENLER):
        if i == 0 or i == 3:
            metin = d.sub(GIZLI, metin)
        elif i == 1:
            metin = d.sub(lambda m: f"{m.group(1)} {GIZLI}", metin)
        else:
            metin = d.sub(lambda m: f"{m.group(1)}{GIZLI}", metin)
    return metin

"""Yarım iş ayıklama (MOT-BAS-2f, TASARIM §25): açık dal / TODO / yarım madde için bitir · dondur · at önerisi, tek turda.

Girdi haritadır: MOT-BAS-2d'nin yazdığı yarım yapraklar (`ice:: yarim:gitdal:` · `yarim:degisen:` · `yarim:todo:`) ve açık
`[/]` maddeler (düğüm ve ataları dışında). Her birine git'ten yaş ve durum bakılır, gerekçeli öneri çıkar:
- açık git dalı: dal yok ya da birleşmiş → at; son commit ≤ 30 gün → bitir; ≤ 180 gün → dondur; daha eski → at; toplama
  envanterindeki dal burada sorulmaz, toplamaya devredilir (MOT-BAS-36a, `yarim_topla`);
- commit'lenmemiş iş: dosyalar temizlenmiş → at; son değişiklik ≤ 30 gün → bitir; daha eski → dondur (kişinin işi atılmaz);
- TODO / FIXME: kodda yok → at; FIXME / XXX ≤ 365 gün bitir, daha eski dondur; TODO / HACK ≤ 90 bitir, ≤ 365 dondur, eski at;
- yarım madde: son olay ≤ 14 gün → bitir, daha eski → dondur.
Bütün liste tek soruda kişiye gider (karar maddesi, `kisi:: karar`, `ice:: ayikla:karar:<düğüm>:<imza>`). Cevap: `öneri` (hepsi
öneriyle) · `hiçbiri` (dokunma) · `hepsi bitir|dondur|at` · `<KOD> at, <KOD> dondur` (yazılmayan öneride kalır). `--onay`
uygular: bitir → madde kalır (`not:: ayıklama: bitir …`), dondur → `dis` sorunu (`[!]` + `bekle::`; açmak: `yh kapat <S>`),
at → iptal. Motor koda ve git'e dokunmaz: dal silme, TODO yorumunu kaldırma, stash kişinin / Claude'un işidir (ipucu yazılır).

Eski bağımlılık ve teknik borç sorulmaz, sorun olur (`--uygula`): `borc` türü bloklamaz, çözüm maddesi P2 (`islem.BORC_ONCELIK`),
`ice:: ayikla:borc:…` ile yeniden yazılmaz. Bulgular: desteği biten Python / Node sürümü, kalkmış standart modül, bakımı bitmiş
paket, uzun süre güncellenmemiş kilit dosyası; atlanan test, toplu lint / tip bastırma, HACK yorumu.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import BITMIS
from .git import _git, commitlenmemis
from .harita import Harita
from .hata import YhHata
from .metin import sade

ON = "ayikla:"
KARAR_ON = "ayikla:karar:"
BORC_ON = "ayikla:borc:"
SECIMLER = ("bitir", "dondur", "at")
SECENEKLER = ["öneri", "hiçbiri", "değişiklikle: <KOD> at, <KOD> dondur …"]
HEPSI = frozenset({"oneri", "oneriyle", "hepsi", "tamami", "tumu", "onayla", "onay", "evet", "tamam", "olur", "uygula"})
HICBIRI = frozenset({"hicbiri", "hayir", "red", "reddet", "dokunma"})
DAL_GUN = (30, 180)
DEGISEN_GUN = 30
TODO_GUN = (90, 365)
MADDE_GUN = 14
KILIT_GUN = 730
BASTIRMA_ESIK = 10
SONRAKI = "yeni sıra (MOT-BAS-2g): yh yarim sira --uygula --dugum <ID> (önce kırık, sonra en çok iş açan yarım, en son yeni dal)"
GUN = 86400

PY_EOL = {(3, 7): "2023-06", (3, 8): "2024-10", (3, 9): "2025-10", (3, 10): "2026-10", (3, 11): "2027-10", (3, 12): "2028-10"}
NODE_EOL = {12: "2022-04", 14: "2023-04", 16: "2023-09", 18: "2025-04", 20: "2026-04", 22: "2027-04", 24: "2028-04"}
KALKAN_MODUL = {
    **dict.fromkeys(("distutils", "imp", "asynchat", "asyncore", "smtpd"), "3.12"),
    **dict.fromkeys(
        (
            "cgi",
            "cgitb",
            "crypt",
            "telnetlib",
            "nntplib",
            "pipes",
            "audioop",
            "aifc",
            "chunk",
            "imghdr",
            "mailcap",
            "msilib",
            "nis",
            "ossaudiodev",
            "sndhdr",
            "spwd",
            "sunau",
            "uu",
            "xdrlib",
            "lib2to3",
        ),
        "3.13",
    ),
}
ESKI_PAKET = {
    "request": "bakımı bitti (2020); fetch / undici",
    "node-sass": "kullanımdan kalktı; sass",
    "tslint": "kullanımdan kalktı; eslint",
    "babel-eslint": "kullanımdan kalktı; @babel/eslint-parser",
    "gulp-util": "kullanımdan kalktı",
    "bower": "kullanımdan kalktı",
    "istanbul": "kullanımdan kalktı; nyc / c8",
    "moment": "bakım kipinde; date-fns / Temporal",
    "nose": "bakımı bitti; pytest / unittest",
    "pycrypto": "bakımı bitti, açığı var; pycryptodome",
    "mock": "standart kitaplıkta: unittest.mock",
    "six": "Python 2 uyumu, gereksiz",
    "future": "Python 2 uyumu, gereksiz",
}
KILITLER = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Pipfile.lock", "Cargo.lock", "go.sum")
ATLANAN_TEST = re.compile(
    r"^\s*(?:@unittest\.skip\b|@pytest\.mark\.skip\b|pytest\.skip\(|(?:it|describe|test)\.skip\(|x(?:it|describe)\(|t\.Skip\()"
)
BASTIRMA = re.compile(r"#\s*type:\s*ignore|#\s*noqa\b|eslint-disable|@ts-ignore|@ts-nocheck|#\[allow\(|//\s*nolint")
HACK = re.compile(r"(?:#|//|/\*|--)\s*(?:HACK|KLUDGE)\b")
IMPORT = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)")
GOSTER = 5


# --- yarım işler ---


@dataclass
class Is:
    id: str
    kod: str
    baslik: str
    tur: str  # dal · degisen · todo · madde
    oneri: str
    neden: str
    yas: int | None = None
    ipucu: str = ""


def _yap(m: Any, tur: str, ipucu: str) -> Callable[..., Is]:
    def yap(oneri: str, neden: str, yas: int | None = None) -> Is:
        return Is(m.id, m.kod, m.baslik, tur, oneri, neden, yas, ipucu)

    return yap


def _gun(saniye: float) -> int:
    return max(0, int((time.time() - saniye) // GUN))


def _dosyalar(m: Any) -> tuple[list[str], bool]:
    """`dosyalar::` listesi ve kırpılmış mı (`(+N)`)."""
    v = str(m.deger("dosyalar") or "")
    kirpik = bool(re.search(r"\(\+\d+\)\s*$", v))
    v = re.sub(r"\s*\(\+\d+\)\s*$", "", v)
    return [g.strip() for g in v.split(",") if g.strip()], kirpik


def _dal(ayar: Ayar, m: Any, ad: str) -> Is:
    ipucu = f"git dalı silinmez; kişi isterse `git branch -D {ad}`"
    yap = _yap(m, "dal", ipucu)
    if _git(ayar.kod_kok, "rev-parse", "--verify", "--quiet", f"refs/heads/{ad}") is None:
        return yap("at", "dal artık yok (silinmiş ya da adı değişmiş)")
    onde = (_git(ayar.kod_kok, "rev-list", "--count", f"HEAD..{ad}") or "0").strip()
    if onde == "0":
        return yap("at", "geçerli dala birleşmiş: önde commit yok")
    ts = (_git(ayar.kod_kok, "log", "-1", "--format=%ct", ad) or "").strip()
    if not ts.isdigit():
        return yap("bitir", "yaş bilinmiyor")
    g = _gun(int(ts))
    if g <= DAL_GUN[0]:
        return yap("bitir", f"son commit {g} gün önce, {onde} commit önde", g)
    if g <= DAL_GUN[1]:
        return yap("dondur", f"{g} gündür commit yok, {onde} commit önde", g)
    return yap("at", f"{g} gündür commit yok ({onde} commit birleşmemiş: silmeden önce bak)", g)


def _degisen(ayar: Ayar, m: Any, kirli: set[str]) -> Is:
    dosya, kirpik = _dosyalar(m)
    ipucu = "dosyalar geri alınmaz; kişi isterse `git stash` / `git restore`"
    yap = _yap(m, "degisen", ipucu)
    hala = [g for g in dosya if g in kirli]
    if not hala and not kirpik:
        return yap("at", "dosyalar artık temiz (commit'lendi ya da geri alındı)")
    zaman = [(ayar.kod_kok / g).stat().st_mtime for g in (hala or dosya) if (ayar.kod_kok / g).is_file()]
    if not zaman:
        return yap("bitir", "yaş bilinmiyor")
    g = _gun(max(zaman))
    if g <= DEGISEN_GUN:
        return yap("bitir", f"son değişiklik {g} gün önce: commit'le", g)
    return yap("dondur", f"{g} gündür dokunulmamış: dala al ya da stash (kişinin işi atılmaz)", g)


def _satir_yasi(ayar: Ayar, g: str, satir: int) -> int | None:
    c = _git(ayar.kod_kok, "blame", "--porcelain", "-L", f"{satir},{satir}", "--", g)
    a = re.search(r"^author-time (\d+)", c or "", re.M)
    if a:
        return _gun(int(a[1]))
    y = ayar.kod_kok / g
    return _gun(y.stat().st_mtime) if y.is_file() else None


def _todo(ayar: Ayar, m: Any) -> Is:
    from .yarim import todolar

    dosya = (_dosyalar(m)[0] or [""])[0]
    ipucu = "kod içi yorum silinmez; kodda kaldırılır"
    yap = _yap(m, "todo", ipucu)
    simdi = todolar(ayar, dosya) if dosya else []
    grup = m.baslik.startswith("TODO ×")
    bulunan = simdi if grup else [t for t in simdi if f"{t[1]}: {t[2] or '(metinsiz)'}" == m.baslik]
    if not bulunan:
        return yap("at", "kodda artık yok")
    yaslar = [y for y in (_satir_yasi(ayar, dosya, t[0]) for t in bulunan) if y is not None]
    if not yaslar:
        return yap("bitir", "yaş bilinmiyor")
    g = min(yaslar)
    if any(t[1] in ("FIXME", "XXX") for t in bulunan):
        if g <= TODO_GUN[1]:
            return yap("bitir", f"hata işareti, {g} gün önce yazılmış", g)
        return yap("dondur", f"hata işareti ama {g} gündür duruyor", g)
    if g <= TODO_GUN[0]:
        return yap("bitir", f"{g} gün önce yazılmış", g)
    if g <= TODO_GUN[1]:
        return yap("dondur", f"{g} gündür duruyor", g)
    return yap("at", f"{g} gündür duruyor: gerekseydi yapılırdı", g)


def _madde(ayar: Ayar, m: Any, olaylar: list[dict[str, Any]]) -> Is:
    zaman = [o.get("zaman", "") for o in olaylar if o.get("id") == m.id]
    g = None
    if zaman and zaman[-1]:
        try:
            g = _gun(datetime.fromisoformat(str(zaman[-1])).timestamp())
        except ValueError:
            g = None
    if g is None:
        return Is(m.id, m.kod, m.baslik, "madde", "bitir", "yaş bilinmiyor (olay yok)")
    if g <= MADDE_GUN:
        return Is(m.id, m.kod, m.baslik, "madde", "bitir", f"son olay {g} gün önce", g)
    return Is(m.id, m.kod, m.baslik, "madde", "dondur", f"{g} gündür olay yok", g)


def isler(ayar: Ayar, h: Harita, dugum: str | None = None) -> list[Is]:
    """Ayıklanacak yarım işler (kod sırasıyla): açık, yaprak, kararı verilmemiş, düğüm ve ataları dışında."""
    haric: set[str] = set()
    if dugum:
        dm = h.madde(dugum)
        haric = {dm.id, *(a.id for a in h.atalar(dm))}
    kirli = set(commitlenmemis(ayar.kod_kok))
    olaylar = olay.oku(ayar.durum_dizini)
    from .yarim_topla import devredilen_dallar

    devir = devredilen_dallar(ayar)  # MOT-BAS-36a: toplama envanterindeki dal toplamada sorulur, burada değil
    sonuc = []
    for m in sorted(h.maddeler.values(), key=lambda x: x.kod):
        ice = str(m.deger("ice") or "")
        if (
            m.id in haric
            or not m.yaprak
            or m.kutu not in " /"
            or h.etkin(m) in BITMIS
            or ice.startswith(ON)
            or str(m.deger("not") or "").startswith("ayıklama:")
        ):
            continue
        if ice.startswith("yarim:gitdal:"):
            ad = ice.removeprefix("yarim:gitdal:")
            if ad not in devir and not str(m.deger("not") or "").startswith("toplama:"):
                sonuc.append(_dal(ayar, m, ad))
        elif ice.startswith("yarim:degisen:"):
            sonuc.append(_degisen(ayar, m, kirli))
        elif ice.startswith("yarim:todo:"):
            sonuc.append(_todo(ayar, m))
        elif m.kutu == "/":
            sonuc.append(_madde(ayar, m, olaylar))
    return sonuc


# --- eski bağımlılık ve borç ---


@dataclass
class Borc:
    anahtar: str
    baslik: str
    belirti: str
    dosyalar: list[str] = field(default_factory=list)


def _eol(tablo: dict[Any, str], surum: Any, alt: Any, bugun: date) -> str:
    """Desteği bitmişse bitiş ayı, değilse ''."""
    if surum in tablo:
        return tablo[surum] if tablo[surum] <= bugun.isoformat()[:7] else ""
    return "çoktan" if surum < alt else ""


def _metin(ayar: Ayar, g: str) -> str:
    try:
        return (ayar.kod_kok / g).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _paketler(ayar: Ayar, g: str) -> list[str]:
    ad = g.rsplit("/", 1)[-1]
    metin = _metin(ayar, g)
    if ad == "package.json":
        try:
            v = json.loads(metin)
        except ValueError:
            return []
        return [p for k in ("dependencies", "devDependencies") if isinstance(v.get(k), dict) for p in v[k]]
    if ad == "pyproject.toml":
        try:
            v = tomllib.loads(metin)
        except tomllib.TOMLDecodeError:
            return []
        pr = v.get("project", {})
        satirlar = list(pr.get("dependencies", [])) + [x for d in pr.get("optional-dependencies", {}).values() for x in d]
        satirlar += list(v.get("tool", {}).get("poetry", {}).get("dependencies", {}))
        return [re.split(r"[\s<>=!~\[;(]", str(s).strip(), maxsplit=1)[0] for s in satirlar]
    if ad.startswith("requirements") and ad.endswith(".txt"):
        return [re.split(r"[\s<>=!~\[;]", s.strip(), maxsplit=1)[0] for s in metin.splitlines() if s.strip()[:1].isalnum()]
    return []


def _surumler(ayar: Ayar, g: str, bugun: date) -> list[Borc]:
    ad, metin, sonuc = g.rsplit("/", 1)[-1], _metin(ayar, g), []
    py = None
    if ad in ("pyproject.toml", "setup.cfg", "setup.py"):
        py = re.search(r"(?:requires-python|python_requires)\s*=\s*['\"]?[^'\"\n]*?>=?\s*(\d+)\.(\d+)", metin)
    elif ad == ".python-version":
        py = re.match(r"\s*(\d+)\.(\d+)", metin)
    if py and (bitis := _eol(PY_EOL, (int(py[1]), int(py[2])), (3, 7), bugun)):
        sonuc.append(
            Borc(
                f"{BORC_ON}python:{g}",
                f"Eski bağımlılık: Python {py[1]}.{py[2]} desteği bitti",
                f"{g}: en düşük Python {py[1]}.{py[2]} (destek bitişi {bitis})",
                [g],
            )
        )
    node = None
    if ad == "package.json":
        node = re.search(r"\"node\"\s*:\s*\"[^\"\d]*(\d+)", metin)
    elif ad == ".nvmrc":
        node = re.match(r"\s*v?(\d+)", metin)
    if node and (bitis := _eol(NODE_EOL, int(node[1]), 12, bugun)):
        sonuc.append(
            Borc(
                f"{BORC_ON}node:{g}",
                f"Eski bağımlılık: Node {node[1]} desteği bitti",
                f"{g}: Node {node[1]} (destek bitişi {bitis})",
                [g],
            )
        )
    for p in _paketler(ayar, g):
        if (n := ESKI_PAKET.get(p.lower())) is not None:
            sonuc.append(Borc(f"{BORC_ON}paket:{g}:{p.lower()}", f"Eski bağımlılık: {p} ({n})", f"{g}: `{p}` {n}", [g]))
    return sonuc


def borclar(ayar: Ayar, bugun: date | None = None) -> list[Borc]:
    """Eski bağımlılık ve teknik borç bulguları (salt okuma; ağ yok)."""
    from .katman import _dosyalar as tum_dosyalar
    from .yarim import _proje_dosyasi, kod_dosyalari

    bugun = bugun or date.today()
    hepsi = [p.relative_to(ayar.kod_kok).as_posix() for p in tum_dosyalar(ayar.kod_kok)]
    hepsi = sorted(g for g in hepsi if _proje_dosyasi(ayar, g))
    adlar = ("pyproject.toml", "setup.cfg", "setup.py", "package.json", ".python-version", ".nvmrc")
    sonuc = [
        b
        for g in hepsi
        if g.rsplit("/", 1)[-1] in adlar or re.search(r"(^|/)requirements[^/]*\.txt$", g)
        for b in _surumler(ayar, g, bugun)
    ]
    for g in (x for x in hepsi if x.rsplit("/", 1)[-1] in KILITLER):
        ts = (_git(ayar.kod_kok, "log", "-1", "--format=%ct", "--", g) or "").strip()
        if ts.isdigit() and (gun := _gun(int(ts))) > KILIT_GUN:
            sonuc.append(
                Borc(
                    f"{BORC_ON}kilit:{g}",
                    f"Eski bağımlılık: {g} {gun} gündür güncellenmedi",
                    f"{g}: son commit {gun} gün önce (sınır {KILIT_GUN})",
                    [g],
                )
            )
    kalkan: dict[str, list[str]] = {}
    atlanan: list[str] = []
    bastirma: dict[str, int] = {}
    hack: list[str] = []
    for g in kod_dosyalari(ayar):
        test = bool(re.search(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.\w+$|\.(test|spec)\.\w+$", g))
        for i, s in enumerate(_metin(ayar, g).splitlines(), 1):
            if g.endswith(".py") and (im := IMPORT.match(s)) and im[1] in KALKAN_MODUL:
                kalkan.setdefault(im[1], []).append(f"{g}:{i}")
            if test and ATLANAN_TEST.match(s):
                atlanan.append(f"{g}:{i}")
            if BASTIRMA.search(s):
                bastirma[g] = bastirma.get(g, 0) + 1
            if HACK.search(s):
                hack.append(f"{g}:{i}")
    for mod, yer in sorted(kalkan.items()):
        sonuc.append(
            Borc(
                f"{BORC_ON}modul:{mod}",
                f"Eski bağımlılık: `{mod}` Python {KALKAN_MODUL[mod]}'te kaldırıldı",
                f"{len(yer)} yerde: " + ", ".join(yer[:GOSTER]),
                sorted({y.rsplit(":", 1)[0] for y in yer}),
            )
        )
    if atlanan:
        sonuc.append(
            Borc(
                f"{BORC_ON}atlanan-test",
                f"Borç: {len(atlanan)} atlanan test",
                ", ".join(atlanan[:GOSTER]) + (" …" if len(atlanan) > GOSTER else ""),
                sorted({y.rsplit(":", 1)[0] for y in atlanan}),
            )
        )
    if sum(bastirma.values()) >= BASTIRMA_ESIK:
        en = sorted(bastirma, key=lambda g: -bastirma[g])
        sonuc.append(
            Borc(
                f"{BORC_ON}bastirma",
                f"Borç: {sum(bastirma.values())} lint / tip bastırma",
                ", ".join(f"{g} ×{bastirma[g]}" for g in en[:GOSTER]),
                en[:GOSTER],
            )
        )
    if hack:
        sonuc.append(
            Borc(
                f"{BORC_ON}hack",
                f"Borç: {len(hack)} HACK yorumu",
                ", ".join(hack[:GOSTER]),
                sorted({y.rsplit(":", 1)[0] for y in hack}),
            )
        )
    return sonuc


def borc_yaz(ayar: Ayar, dugum: str, alan: str | None = None, bugun: date | None = None) -> dict[str, Any]:
    """Her bulgu bir `borc` sorunu (bloklamaz) + P2 çözüm maddesi (`bulundu::`, `ice::`, `dosyalar::`). Var olana dokunmaz."""
    from . import islem
    from .bulgular import Olcut

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    olc = Olcut.kur(ayar, h, h.alan_bul(alan).kod if alan else dm.alan.kod, [])
    var = {x for m in h.maddeler.values() for x in m.alanlar.get("ice", [])}
    r: dict[str, Any] = {"sorun": 0, "var": 0, "satirlar": []}
    for b in borclar(ayar, bugun):
        if b.anahtar in var:
            r["var"] += 1
            continue
        hedef = olc.alan(b.dosyalar[0]) if b.dosyalar else olc.varsayilan
        so = islem.sorun(ayar, dm.id, b.baslik, "borc", cozum="yeni", alan=hedef, belirti=b.belirti)
        cid = Harita.yukle(ayar).madde(so["cozum"]).id
        alanlar = {"ice": b.anahtar, "bulundu": dm.id, "not": "borç: bloklamaz, sıraya normal öncelikle girer (MOT-BAS-2f)"}
        if b.dosyalar:
            alanlar["dosyalar"] = ", ".join(b.dosyalar[:GOSTER])
        for a, d in alanlar.items():
            islem._alan(ayar, cid, a, d)
        r["sorun"] += 1
        r["satirlar"].append(f"sorun {so['sorun']} · çözüm {so['cozum']} ({so['oncelik']}): {b.baslik}")
        var.add(b.anahtar)
    olay.yaz(ayar.durum_dizini, "yarim_ayikla_borc", dugum=dm.id, sorun=r["sorun"], var=r["var"])
    return r


# --- tek turda kişiye ---


def imza(liste: list[Is]) -> str:
    return hashlib.sha256("\n".join(f"{x.id}\t{x.baslik}\t{x.oneri}" for x in liste).encode("utf-8")).hexdigest()[:12]


def gosterilen_yaz(liste: list[Is]) -> str:
    """Kişiye gösterilen liste (`gosterilen::`): kimlik=öneri; liste sonradan değişirse kişinin gördüğü öneri uygulanır."""
    return " ".join(f"{x.id}={x.oneri}" for x in liste)


def gosterilen_oku(m: Any) -> dict[str, str]:
    v = str(m.deger("gosterilen") or "")
    return {a: b for a, _, b in (p.partition("=") for p in v.split()) if a and b in SECIMLER}


def karar_maddesi(h: Harita, dugum: str) -> Any:
    did = h.madde(dugum).id
    acik = [
        m for m in h.maddeler.values() if str(m.deger("ice") or "").startswith(f"{KARAR_ON}{did}:") and h.etkin(m) not in BITMIS
    ]
    return acik[-1] if acik else None


def _soru_metni(liste: list[Is]) -> str:
    gruplar = {s: [x for x in liste if x.oneri == s] for s in SECIMLER}
    parca = "; ".join(f"{s} {len(g)}: " + ", ".join(f"{x.kod} ({x.neden})" for x in g) for s, g in gruplar.items() if g)
    return (
        f"Yarım iş ayıklama: {len(liste)} yarım iş için öneri: {parca}. Öneri uygulansın mı? Cevap: öneri | hiçbiri | "
        "hepsi bitir|dondur|at | değişiklik (<KOD> at, <KOD> dondur …; yazılmayan öneride kalır). Motor koda / git'e dokunmaz."
    )[:1500]


def sor(ayar: Ayar, dugum: str) -> str:
    """Bütün yarım işler tek soruda: karar maddesi açılır (ya da var olan yeniden sorulur), soru ona bağlanır."""
    from . import islem
    from .bicim import alan_yaz, not_yaz
    from .bulgular import _alanlari_sil
    from .suzgec import suz

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    liste = isler(ayar, h, dm.id)
    if not liste:
        raise YhHata(f"{dm.kod}: ayıklanacak yarım iş yok (önce yh yarim agac --uygula)")
    km = karar_maddesi(h, dm.id)
    if km is not None and km.kutu == "?":
        raise YhHata(f"{km.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    im = imza(liste)
    if km is not None:
        _alanlari_sil(ayar, km.id, {"secenek", "oneri", "karar"})
    else:
        kid = islem.ekle(
            ayar,
            dm.alan.kod,
            f"Yarım iş ayıklama kararı: {len(liste)} iş bitir · dondur · at ({dm.kod})",
            bulundu=dm.id,
            alanlar={"kisi": "karar", "ice": f"{KARAR_ON}{dm.id}:{im}", "not": "tek turda soru (MOT-BAS-2f)"},
        )
        km = Harita.yukle(ayar).madde(kid)
    suz(
        ayar,
        _soru_metni(liste),
        str(km.kod),
        list(SECENEKLER),
        SECENEKLER[0],
        tur="plan",
        konu="yarim_ayiklama",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(km.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", im)
        alan_yaz(mm.alan.satirlar, mm, "gosterilen", gosterilen_yaz(liste))
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    say = ", ".join(f"{s} {n}" for s in SECIMLER if (n := sum(x.oneri == s for x in liste)))
    return f"{km.kod} [?] tek soru kişiye: {len(liste)} yarım iş ({say})"


def secimler(liste: list[Is], cevap: str) -> dict[str, str]:
    """Cevaptan madde → seçim. Anlaşılmazsa YhHata."""
    t = [x.strip(".,:;!()") for x in re.split(r"[\s,;]+", sade(cevap)) if x.strip(".,:;!()")]
    if not t:
        raise YhHata("cevap boş")
    oneri = {x.id: x.oneri for x in liste}
    if t[0] in HICBIRI:
        return {}
    if t[0] in ("hepsi", "tumu", "tamami") and len(t) > 1 and t[1] in SECIMLER:
        return dict.fromkeys(oneri, t[1])
    kodlar = {sade(x.kod): x.id for x in liste}
    degis: dict[str, str] = {}
    bekleyen: list[str] = []
    on_ek = t[0] in SECIMLER  # "at: KOD KOD; dondur: KOD" biçimi
    secim = ""
    for x in t:
        if x in SECIMLER:
            if on_ek:
                secim = x
            else:
                degis.update(dict.fromkeys(bekleyen, x))
                bekleyen = []
        elif x in kodlar:
            if on_ek and secim:
                degis[kodlar[x]] = secim
            else:
                bekleyen.append(kodlar[x])
    if degis:
        return {**oneri, **degis}
    if t[0] in HEPSI:
        return oneri
    raise YhHata("cevap anlaşılmadı: öneri | hiçbiri | hepsi bitir|dondur|at | <KOD> at, <KOD> dondur")


def onay(ayar: Ayar, dugum: str, tur: bool = False) -> str:
    """Kişinin cevabını uygular: bitir → not, dondur → dis sorunu ([!] + bekle::), at → iptal; karar maddesi kapanır.

    Liste sorulduktan sonra değiştiyse (MOT-BAS-60; ör. aynı turda toplama commit'siz işi dala aldı) kişinin gördüğü
    kalemlere kişinin gördüğü öneriyle karar uygulanır; sonradan çıkan kalemler yeniden sorulur (`tur`: onay turuna)."""
    from . import islem
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    km = karar_maddesi(h, dm.id)
    if km is None:
        raise YhHata(f"{dm.kod}: açık ayıklama kararı yok (yh yarim ayikla --uygula --dugum {dm.kod})")
    if km.kutu == "?":
        raise YhHata(f'{km.kod} kişi cevabı bekliyor: yh cevap {km.kod} "öneri" | "hiçbiri" | "<KOD> at, <KOD> dondur"')
    kid = km.deger("karar")
    if not kid:
        raise YhHata(f"{km.kod}: cevap yok; önce yh yarim ayikla --sor --dugum {dm.kod}")
    liste = isler(ayar, h, dm.id)
    yeni: list[Is] = []
    if imza(liste) != str(km.deger("imza") or ""):
        gor = gosterilen_oku(km)
        if not gor:  # eski kayıt: gösterilen liste bilinmiyor
            raise YhHata(f"liste sorulduktan sonra değişti: yh yarim ayikla --sor --dugum {dm.kod} (yeniden)")
        yeni = [x for x in liste if x.id not in gor]
        liste = [replace(x, oneri=gor[x.id]) for x in liste if x.id in gor]
    secim = secimler(liste, kararlar_bul(ayar, str(kid)).cevap) if liste else {}
    bugun = date.today().isoformat()
    say = dict.fromkeys(SECIMLER, 0)
    satirlar = []
    for x in liste:
        iz = f"kişi {kid} {bugun}"
        s = secim.get(x.id)
        if s is None:  # hiçbiri: olduğu gibi kalır, yeniden sorulmaz
            islem._alan(ayar, x.id, "not", f"ayıklama: olduğu gibi ({iz})")
            continue
        if s == "bitir":
            islem._alan(ayar, x.id, "not", f"ayıklama: bitir ({iz}; {x.neden})")
        elif s == "dondur":
            so = islem.sorun(
                ayar,
                x.id,
                f"Donduruldu: {x.baslik[:60]}",
                "dis",
                belirti=f"ayıklama: dondur ({x.neden})",
                bekle=f"donduruldu ({iz}); açmak: sorunu kapat (yh kapat)",
            )
            islem._alan(ayar, x.id, "not", f"ayıklama: dondur ({iz}; {so['sorun']})")
        else:
            islem.iptal(ayar, x.id, f"ayıklama: at ({iz}; {x.neden})" + (f"; {x.ipucu}" if x.ipucu else ""))
        say[s] += 1
        satirlar.append(f"{x.kod} {s}" + (f" · {x.ipucu}" if s == "at" and x.ipucu else ""))
    ozet = ", ".join(f"{n} {s}" for s, n in say.items())
    islem._alan(ayar, km.id, "onay", f"kişi {kid} {date.today().isoformat()}")
    islem.bitti(ayar, km.id, f"kişi: {kid} · {ozet}" + ("" if secim else " (hiçbiri: dokunulmadı)"))
    olay.yaz(ayar.durum_dizini, "yarim_ayikla_onay", dugum=dm.id, karar=kid, yeni=len(yeni), **say)
    st = [f"{km.kod} kapandı ({kid}): {ozet}", *(f"- {s}" for s in satirlar[:30])]
    if yeni:  # sorulduktan sonra çıkan kalemler kişiye yeniden: kişinin görmediği işe karar uydurulmaz
        if tur:
            from . import onaytur

            n = onaytur.yeniden_sor(ayar, "ayikla", dm.id, lambda: sor(ayar, dm.id))
            st.append(f"sorulduktan sonra çıkan {len(yeni)} iş onay turunda yeniden soruluyor ({n} konu)")
        else:
            st.append(sor(ayar, dm.id))
    st.append(f"Sıradaki: {SONRAKI}")
    return "\n".join(st)


# --- gösterim / CLI ---


def metin(liste: list[Is], bl: list[Borc], yazildi: dict[str, Any] | None = None, soru: str = "") -> str:
    st = ["# Yarım iş ayıklama (MOT-BAS-2f)", ""]
    say = ", ".join(f"{s} {n}" for s in SECIMLER if (n := sum(x.oneri == s for x in liste))) or "—"
    st.append(f"**Yarım iş:** {len(liste)} ({say}) · **borç / eski bağımlılık:** {len(bl)} (sorun olur, sorulmaz)")
    for x in liste[:40]:
        st.append(f"- {x.kod} [{x.tur}] {x.baslik[:80]} · öneri: **{x.oneri}** ({x.neden})")
    for b in bl[:20]:
        st.append(f"- borç: {b.baslik[:90]} · {b.belirti[:90]}")
    st.append("")
    if yazildi is not None:
        st.append(f"Yazıldı: {yazildi['sorun']} borç sorunu (bloklamaz, çözüm P2); {yazildi['var']} zaten vardı")
        st += [f"- {s}" for s in yazildi["satirlar"][:20]]
    if soru:
        st.append(soru)
        st.append(
            'Cevap: yh cevap <karar maddesi> "öneri" | "hiçbiri" | "<KOD> at, <KOD> dondur";'
            " sonra yh yarim ayikla --onay --dugum <ID>"
        )
    elif yazildi is not None:
        st.append(f"Kişiye soru yok: ayıklanacak yarım iş yok · sıradaki: {SONRAKI}")
    else:
        st.append("Sıradaki: yh yarim ayikla --uygula --dugum <ID> (borç → sorun; yarım işler tek soruda kişiye)")
    return "\n".join(st)[:4096]


def calistir(ayar: Ayar, dugum: str | None, alan: str | None, uygula_: bool, sor_: bool, onay_: bool) -> str:
    if (uygula_ or sor_ or onay_) and not dugum:
        raise YhHata("--dugum <ID> gerekli (ayıklamanın yapıldığı madde, bulundu::)")
    if onay_:
        assert dugum
        return onay(ayar, dugum)
    if sor_:
        assert dugum
        return sor(ayar, dugum)
    h = Harita.yukle(ayar)
    if not uygula_:
        return metin(isler(ayar, h, dugum), borclar(ayar))
    assert dugum
    yazildi = borc_yaz(ayar, dugum, alan)
    h = Harita.yukle(ayar)
    liste = isler(ayar, h, dugum)
    soru = ""
    if liste:
        km = karar_maddesi(h, dugum)
        if km is not None and (km.kutu == "?" or km.deger("karar")):
            soru = f"{km.kod} zaten soruldu: cevap bekliyor ya da yh yarim ayikla --onay --dugum {dugum}"
        else:
            soru = sor(ayar, dugum)
    return metin(liste, borclar(ayar), yazildi, soru)

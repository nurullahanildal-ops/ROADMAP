"""EKO-IDX-2a / 2b / 2c / 2d: artımlı indeks — bir proje ağacının metadata / hash dökümü sqlite3'e yazılır.

İndeks makineye özeldir ve git'e girmez; kökü `.yolharitasi.toml` `[eko] indeks_koku` verir.
Sembolik bağ ve junction izlenmez, böylece tarama kökün dışına çıkamaz. İçerik saklanmaz, yalnız özeti.
Sonraki taramada boyutu ve mtime'ı aynı olup git'in değişmiş saymadığı dosya açılmaz, eski kaydı taşınır.

Modül haritası: `anma` dosyada geçen ham adları tutar (artımlı taşınır), `kenar` bunların ağaçtaki bir dosyaya
çözülenleridir; dosya eklenip silinebildiği için her taramada yeniden çözülür. Ağaç dışı modüller kenar olmaz.

Sembol indeksi: `sembol` Python def / class ile JS function / class adlarını satır numarasıyla tutar; `ara` sorgular.
Python tanımının son satırı (`bitis`) da tutulur: iş paketi okunacak aralığı verir (EKO-IDX-11); JS'te 0'dır.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import posixpath
import re
import sqlite3
import stat
import subprocess
import sys
import tomllib
import warnings
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

from ..ayar import AYAR_ADI
from ..hata import YhHata

ONTANIM_KOK = r"C:\VAREZ-SIRKET\04-INDEKS"
SEMA_SURUMU = 5

_JS = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx")
_VERI = (".toml", ".json")
_COZUMLENEN = frozenset({".py", *_JS, *_VERI})
_SINIR = 1 << 20  # bundan büyük dosya (paket kilidi, küçültülmüş demet) ayrıştırılmaz
# dize ya da yorum; dize korunur ki içindeki `//` ve `/*` yorum sanılmasın
_JS_YORUM = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.S)
_JS_IMPORT = re.compile(r"""(?:\bfrom|\bimport|\brequire\s*\(|\bimport\s*\()\s*(["'])(\.{1,2}(?:/[^"'\n]*)?)\1""")
_JS_SEMBOL = re.compile(r"(?<![.\w$])(function|class)(?:\s*\*\s*|\s+)(?!extends\b)([^\W\d][\w$]*|\$[\w$]*)")
_JS_CAGRI = re.compile(r"(?<![.\w$])([^\W\d][\w$]*|\$[\w$]*)\s*\(")
_JS_ANAHTAR = frozenset({
    "if", "for", "while", "switch", "catch", "return", "function", "typeof", "new", "await",
    "import", "require", "super", "constructor", "class", "else", "try", "finally", "throw", "delete", "void",
})

# Üretilen ya da dışarıdan gelen ağaçlar: indekslemek yalnız gürültü ekler.
_ATLANAN = frozenset(
    {".git", ".yh-is", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
)


class Sonuc(NamedTuple):
    db: Path
    dosya: int
    bayt: int
    atlanan: tuple[str, ...]  # okunamayan yollar ve izlenmeyen bağlar, köke göreli
    okunan: int  # içeriği bu taramada okunan dosya


def indeks_koku(kok: Path) -> Path:
    """`[eko] indeks_koku`; yazılmamışsa ortak öntanım. Göreli yol reddedilir."""
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f).get("eko", {})
    except FileNotFoundError:
        ham = {}
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"{AYAR_ADI} okunamadı: {e}") from e
    deger = ham.get("indeks_koku", ONTANIM_KOK)
    if not (isinstance(deger, str) and Path(deger).is_absolute()):
        raise YhHata("[eko] indeks_koku tam (mutlak) bir klasör yolu olmalı")
    return Path(deger)


def db_yolu(kok: Path) -> Path:
    """Proje başına ayrı dosya: klasör adı + tam yolun kısa özeti (aynı adlı projeler karışmaz)."""
    kok = kok.resolve()
    ad = re.sub(r"[^A-Za-z0-9_-]+", "-", kok.name).strip("-") or "kok"
    ozet = hashlib.sha256(os.path.normcase(str(kok)).encode("utf-8")).hexdigest()[:12]
    return indeks_koku(kok) / f"{ad}-{ozet}.sqlite3"


def _bag_mi(yol: Path) -> bool:
    """Sembolik bağ ya da junction. `lstat`: `stat` bağı izler ve junction'ın etiketini göstermez."""
    try:
        st = yol.lstat()
    except OSError:
        return False
    junction = getattr(st, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)
    return stat.S_ISLNK(st.st_mode) or junction


def _kirpilan(ad: str) -> bool:
    """Windows sondaki nokta / boşluğu kırpar: `a.` açılınca komşu `a` okunur. Böyle ad indekslenmez."""
    return os.name == "nt" and ad.endswith((".", " "))


def _gez(kok: Path, disla: Path, atlanan: list[str]) -> Iterator[Path]:
    def hata(e: OSError) -> None:
        atlanan.append(Path(e.filename).relative_to(kok).as_posix())

    for ust, klasorler, dosyalar in os.walk(kok, onerror=hata):
        dizin = Path(ust)
        kalan = []
        for ad in sorted(klasorler):
            alt = dizin / ad
            if ad.casefold() in _ATLANAN or alt == disla:
                continue
            if _kirpilan(ad) or _bag_mi(alt):
                atlanan.append(alt.relative_to(kok).as_posix())
                continue
            kalan.append(ad)
        klasorler[:] = kalan  # os.walk yalnız kalanlara iner
        for ad in sorted(dosyalar):
            yol = dizin / ad
            if _kirpilan(ad) or _bag_mi(yol):
                atlanan.append(yol.relative_to(kok).as_posix())
                continue
            yield yol


def _kayit(yol: Path) -> tuple[int, int, str, bytes | None]:
    """(boyut, mtime_ns, sha256, içerik). Boyut okunan bayttan gelir: özetle her zaman tutarlıdır.

    İçerik yalnız ayrıştırılacak türde ve sınır altındaki dosyada döner.
    """
    ozet = hashlib.sha256()
    boyut = 0
    parcalar: list[bytes] | None = [] if yol.suffix.lower() in _COZUMLENEN else None
    with yol.open("rb") as f:
        mtime = os.fstat(f.fileno()).st_mtime_ns
        while parca := f.read(1 << 20):
            ozet.update(parca)
            boyut += len(parca)
            if parcalar is not None:
                parcalar.append(parca)
                if boyut > _SINIR:
                    parcalar = None
    return boyut, mtime, ozet.hexdigest(), None if parcalar is None else b"".join(parcalar)


def _py_anilan(icerik: bytes) -> Iterator[str]:
    """`import a.b` için "a.b", `from ..a import b` için "..a:b"."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        agac = ast.parse(icerik)
    for d in ast.walk(agac):
        if isinstance(d, ast.Import):
            yield from (a.name for a in d.names)
        elif isinstance(d, ast.ImportFrom):
            modul = "." * d.level + (d.module or "")
            yield from (f"{modul}:{a.name}" for a in d.names)


def _veri_anilan(deger: object) -> Iterator[str]:
    """toml / json içindeki yola benzeyen her dize (anahtar ve değer)."""
    if isinstance(deger, dict):
        for k, v in deger.items():
            yield from _veri_anilan(k)
            yield from _veri_anilan(v)
    elif isinstance(deger, list):
        for v in deger:
            yield from _veri_anilan(v)
    elif isinstance(deger, str) and len(deger) <= 260 and ("/" in deger or "." in deger):
        yield from () if "\n" in deger or "://" in deger else (deger,)


def _anilanlar(goreli: str, icerik: bytes) -> list[str]:
    """Dosyada geçen ham adlar. Ayrıştırılamayan dosya boş döner: indeks onun yüzünden durmaz."""
    uzanti = posixpath.splitext(goreli)[1].lower()
    try:
        if uzanti == ".py":
            adlar = set(_py_anilan(icerik))
        elif uzanti in _JS:
            # ponytail: regex; düzenli ifade sabiti ya da şablon içindeki sahte import nadir, gerekirse ayrıştırıcı
            metin = _JS_YORUM.sub(lambda m: m[1] or " ", icerik.decode("utf-8", "replace"))
            adlar = {m[2] for m in _JS_IMPORT.finditer(metin)}
        else:
            metin = icerik.decode("utf-8-sig")
            adlar = set(_veri_anilan(tomllib.loads(metin) if uzanti == ".toml" else json.loads(metin)))
        for ad in adlar:
            ad.encode("utf-8")  # json yalnız vekil karakter üretebilir; sqlite onu yazamaz
    except (SyntaxError, ValueError, RecursionError):
        return []
    return sorted(adlar)


def _py_semboller(dugum: ast.AST, onek: str = "") -> Iterator[tuple[str, str, int, int]]:
    for d in ast.iter_child_nodes(dugum):
        if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ad = onek + d.name
            yield ad, "class" if isinstance(d, ast.ClassDef) else "def", d.lineno, d.end_lineno or 0
            yield from _py_semboller(d, ad + ".")
        else:  # `if` / `try` içindeki tanımlar
            yield from _py_semboller(d, onek)


def _semboller(goreli: str, icerik: bytes) -> list[tuple[str, str, int, int]]:
    """(ad, tür, satır, son satır). Python'da ad niteliklidir (`Sinif.yontem`). Ayrıştırılamayan dosya boş döner."""
    uzanti = posixpath.splitext(goreli)[1].lower()
    try:
        if uzanti == ".py":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                return list(_py_semboller(ast.parse(icerik)))
    except (SyntaxError, ValueError, RecursionError):
        return []
    if uzanti not in _JS:
        return []

    # yorum ve dize boşaltılır, satır sayısı korunur
    # ponytail: regex; yalnız `function` / `class` adları (ok fonksiyonu ve yöntem yok), gerekirse ayrıştırıcı
    metin = _JS_YORUM.sub(lambda m: " " + "\n" * m[0].count("\n"), icerik.decode("utf-8", "replace"))
    return [(m[2], m[1], metin.count("\n", 0, m.start()) + 1, 0) for m in _JS_SEMBOL.finditer(metin)]


def _py_cagri_hedef(func: ast.AST) -> str:
    """`foo()` -> 'foo', `self.bar()` / `mod.bar()` -> 'bar' (nitelikli çağrıda son ad)."""
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _py_cagrilar(dugum: ast.AST, kapsam: str = "<modul>") -> Iterator[tuple[str, str, int]]:
    """Python AST içindeki çağrı kenarları: (çağıran_sembol, çağrılan_ad, satır)."""
    for d in ast.iter_child_nodes(dugum):
        if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            alt = d.name if kapsam == "<modul>" else f"{kapsam}.{d.name}"
            for dec in d.decorator_list:
                if isinstance(dec, ast.Call):
                    hedef = _py_cagri_hedef(dec.func)
                    if hedef:
                        yield kapsam, hedef, getattr(dec, "lineno", d.lineno)
            yield from _py_cagrilar(d, alt)
        else:
            if isinstance(d, ast.Call):
                hedef = _py_cagri_hedef(d.func)
                if hedef:
                    yield kapsam, hedef, getattr(d, "lineno", 0)
            yield from _py_cagrilar(d, kapsam)


def _cagrilar(goreli: str, icerik: bytes) -> list[tuple[str, str, int]]:
    """Dosyadaki çağrı kenarları: (çağıran, çağrılan, satır). Ayrıştırılamayan dosya boş döner."""
    uzanti = posixpath.splitext(goreli)[1].lower()
    try:
        if uzanti == ".py":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                gorulen: set[tuple[str, str, int]] = set()
                sonuc: list[tuple[str, str, int]] = []
                for c in _py_cagrilar(ast.parse(icerik)):
                    if c not in gorulen:
                        gorulen.add(c)
                        sonuc.append(c)
                return sonuc
    except (SyntaxError, ValueError, RecursionError):
        return []
    if uzanti not in _JS:
        return []
    metin = _JS_YORUM.sub(lambda m: " " + "\n" * m[0].count("\n"), icerik.decode("utf-8", "replace"))
    tanimlar = [(metin.count("\n", 0, m.start()) + 1, m[2]) for m in _JS_SEMBOL.finditer(metin)]
    sonuc_js: list[tuple[str, str, int]] = []
    gorulen_js: set[tuple[str, str, int]] = set()
    for m in _JS_CAGRI.finditer(metin):
        ad = m[1]
        if ad in _JS_ANAHTAR:
            continue
        satir = metin.count("\n", 0, m.start()) + 1
        cagiran = "<modul>"
        for s_satir, s_ad in tanimlar:
            if s_satir <= satir:
                cagiran = s_ad
            else:
                break
        if ad == cagiran and any(s_satir == satir and s_ad == ad for s_satir, s_ad in tanimlar):
            continue
        kayit = (cagiran, ad, satir)
        if kayit not in gorulen_js:
            gorulen_js.add(kayit)
            sonuc_js.append(kayit)
    return sonuc_js


def _py_coz(goreli: str, ad: str, dosyalar: set[str], moduller: dict[str, list[str]]) -> str | None:
    modul, _, isim = ad.partition(":")
    duzey = len(modul) - len(modul.lstrip("."))
    parcalar = [p for p in modul[duzey:].split(".") if p]
    # önce `from a import b`deki b alt modül mü, değilse a'nın kendisi
    denenecek = [parcalar + [isim], parcalar] if isim and isim != "*" else [parcalar]
    ust = goreli.split("/")[:-1]
    if duzey:
        if duzey - 1 > len(ust):
            return None
        taban = ust[: len(ust) - duzey + 1]
        for p in denenecek:
            yol = "/".join(taban + p)
            for aday in (f"{yol}.py", f"{yol}/__init__.py" if yol else "__init__.py"):
                if aday in dosyalar:
                    return aday
        return None
    # Arama kökü paket olmayan klasördür (kök, `src/`, betiğin klasörü); en yakın üst kazanır, yoksa tek eşleşme.
    for p in denenecek:
        if not p:
            continue
        adaylar = moduller.get("/".join(p), [])
        for i in range(len(ust), -1, -1):
            onek = "".join(f"{x}/" for x in ust[:i])
            for aday in (f"{onek}{'/'.join(p)}.py", f"{onek}{'/'.join(p)}/__init__.py"):
                if aday in adaylar:
                    return aday
        if len(adaylar) == 1 and p[0] not in sys.stdlib_module_names:
            return adaylar[0]
    return None


def _yol_coz(taban: str, ad: str, dosyalar: set[str], ekler: tuple[str, ...] = ("",)) -> str | None:
    yol = posixpath.normpath(posixpath.join(taban, ad))
    return next((yol + e for e in ekler if yol + e in dosyalar), None)


def _js_coz(goreli: str, ad: str, dosyalar: set[str]) -> str | None:
    taban = posixpath.dirname(goreli)
    ekler = ("", *_JS, ".json", *(f"/index{u}" for u in _JS))
    bulunan = _yol_coz(taban, ad, dosyalar, ekler)
    govde, uzanti = posixpath.splitext(ad)
    if bulunan is None and uzanti in (".js", ".jsx", ".mjs", ".cjs"):  # TypeScript kaynağı `.js` adıyla anılır
        bulunan = _yol_coz(taban, govde, dosyalar, (".ts", ".tsx", ".mts", ".cts"))
    return bulunan


def _kenarlar(anilan: dict[str, list[str]], dosyalar: set[str]) -> set[tuple[str, str, str]]:
    """(kaynak, "import" | "referans", hedef): iki ucu da ağaçta olan kenarlar."""
    moduller: dict[str, list[str]] = {}  # "a/b" -> `import a.b` ile erişilebilecek dosyalar
    paketler = {posixpath.dirname(d) for d in dosyalar if posixpath.basename(d) == "__init__.py"}
    for dosya in sorted(dosyalar):
        if not dosya.endswith(".py"):
            continue
        p = dosya[:-3].split("/")
        if p[-1] == "__init__":
            p.pop()
        for i in range(len(p)):
            if i == 0 or "/".join(p[:i]) not in paketler:
                moduller.setdefault("/".join(p[i:]), []).append(dosya)
    sonuc: set[tuple[str, str, str]] = set()
    for goreli, adlar in anilan.items():
        uzanti = posixpath.splitext(goreli)[1].lower()
        tur = "referans" if uzanti in _VERI else "import"
        for ad in adlar:
            if uzanti == ".py":
                hedef = _py_coz(goreli, ad, dosyalar, moduller)
            elif uzanti in _JS:
                hedef = _js_coz(goreli, ad, dosyalar)
            else:  # önce dosyanın klasörüne, sonra köke göre
                yol = ad.replace("\\", "/")
                hedef = _yol_coz(posixpath.dirname(goreli), yol, dosyalar) or _yol_coz("", yol, dosyalar)
            if hedef is not None and hedef != goreli:
                sonuc.add((goreli, tur, hedef))
    return sonuc


def _git_degisen(kok: Path) -> set[str]:
    """`git diff --name-only HEAD`, köke göreli. Depo ya da git yoksa boş: karar mtime / boyuta kalır."""
    try:
        r = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(kok),
             "diff", "--name-only", "--no-renames", "--relative", "-z", "HEAD", "--"],
            capture_output=True,
            check=False,
        )  # fmt: skip
    except OSError:
        return set()
    if r.returncode != 0:
        return set()
    return set(r.stdout.decode("utf-8", "replace").split("\0")) - {""}


_Semboller = dict[str, list[tuple[str, str, int, int]]]
_Cagrilar = dict[str, list[tuple[str, str, int]]]


def _eski(db: Path) -> tuple[dict[str, tuple[int, int, str]], dict[str, list[str]], _Semboller, _Cagrilar]:
    """Önceki taramanın kayıtları; indeks yoksa, bozuksa ya da şeması farklıysa boş (tam tarama)."""
    if not db.is_file():
        return {}, {}, {}, {}
    try:
        with closing(sqlite3.connect(db)) as bag:
            if bag.execute("PRAGMA user_version").fetchone()[0] != SEMA_SURUMU:
                return {}, {}, {}, {}
            kayitlar = {s[0]: (s[1], s[2], s[3]) for s in bag.execute("SELECT yol, boyut, mtime_ns, sha256 FROM dosya")}
            anilan: dict[str, list[str]] = {}
            for yol, ad in bag.execute("SELECT yol, ad FROM anma"):
                anilan.setdefault(yol, []).append(ad)
            semboller: _Semboller = {}
            for yol, ad, tur, satir, bitis in bag.execute("SELECT yol, ad, tur, satir, bitis FROM sembol"):
                semboller.setdefault(yol, []).append((ad, tur, satir, bitis))
            cagrilar: _Cagrilar = {}
            for yol, cagiran, cagrilan, satir in bag.execute("SELECT yol, cagiran, cagrilan, satir FROM cagri"):
                cagrilar.setdefault(yol, []).append((cagiran, cagrilan, satir))
            return kayitlar, anilan, semboller, cagrilar
    except sqlite3.Error:
        return {}, {}, {}, {}


def indeksle(kok: Path) -> Sonuc:
    """`kok` ağacını tarar, yalnız değişeni okur ve indeksi tek işlemde yeniler; yarıda kalırsa eskisi durur."""
    kok = kok.resolve()
    if not kok.is_dir():
        raise YhHata(f"klasör yok: {kok}")
    db = db_yolu(kok)
    atlanan: list[str] = []
    satirlar: list[tuple[str, int, int, str]] = []
    eski, eski_anilan, eski_sembol, eski_cagri = _eski(db)
    anilan: dict[str, list[str]] = {}
    semboller: _Semboller = {}
    cagrilar: _Cagrilar = {}
    degisen = _git_degisen(kok) if eski else set()
    okunan = 0
    for yol in _gez(kok, db.parent.resolve(), atlanan):
        goreli = yol.relative_to(kok).as_posix()
        try:
            goreli.encode("utf-8")
            kayit = eski.get(goreli)
            if kayit is not None and goreli not in degisen:
                st = yol.stat()
                if (st.st_size, st.st_mtime_ns) != kayit[:2]:
                    kayit = None
            else:
                kayit = None
            if kayit is None:
                boyut, mtime, sha, icerik = _kayit(yol)
                kayit = (boyut, mtime, sha)
                okunan += 1
                adlar = [] if icerik is None else _anilanlar(goreli, icerik)
                tanimlar = [] if icerik is None else _semboller(goreli, icerik)
                cagri_listesi = [] if icerik is None else _cagrilar(goreli, icerik)
            else:
                adlar = eski_anilan.get(goreli, [])
                tanimlar = eski_sembol.get(goreli, [])
                cagri_listesi = eski_cagri.get(goreli, [])
            if adlar:
                anilan[goreli] = adlar
            if tanimlar:
                semboller[goreli] = tanimlar
            if cagri_listesi:
                cagrilar[goreli] = cagri_listesi
            satirlar.append((goreli, *kayit))
        except (OSError, UnicodeEncodeError):
            atlanan.append(goreli)
    kenarlar = _kenarlar(anilan, {s[0] for s in satirlar})
    try:
        db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db)) as bag, bag:
            bag.execute("BEGIN")
            bag.execute("DROP TABLE IF EXISTS dosya")
            bag.execute(
                "CREATE TABLE dosya (yol TEXT PRIMARY KEY, boyut INTEGER NOT NULL,"
                " mtime_ns INTEGER NOT NULL, sha256 TEXT NOT NULL)"
            )
            bag.executemany("INSERT INTO dosya VALUES (?, ?, ?, ?)", satirlar)
            bag.execute("DROP TABLE IF EXISTS anma")
            bag.execute("CREATE TABLE anma (yol TEXT NOT NULL, ad TEXT NOT NULL)")
            bag.executemany("INSERT INTO anma VALUES (?, ?)", [(y, a) for y, adlar in anilan.items() for a in adlar])
            bag.execute("DROP TABLE IF EXISTS sembol")
            bag.execute(
                "CREATE TABLE sembol (yol TEXT NOT NULL, ad TEXT NOT NULL, tur TEXT NOT NULL,"
                " satir INTEGER NOT NULL, bitis INTEGER NOT NULL)"
            )
            bag.executemany("INSERT INTO sembol VALUES (?, ?, ?, ?, ?)", [(y, *t) for y, ts in semboller.items() for t in ts])
            bag.execute("DROP TABLE IF EXISTS cagri")
            bag.execute(
                "CREATE TABLE cagri (yol TEXT NOT NULL, cagiran TEXT NOT NULL,"
                " cagrilan TEXT NOT NULL, satir INTEGER NOT NULL)"
            )
            bag.executemany("INSERT INTO cagri VALUES (?, ?, ?, ?)", [(y, *c) for y, cs in cagrilar.items() for c in cs])
            bag.execute("CREATE INDEX idx_cagri_cagrilan ON cagri(cagrilan)")
            bag.execute("CREATE INDEX idx_cagri_yol ON cagri(yol)")
            bag.execute("DROP TABLE IF EXISTS kenar")
            bag.execute(
                "CREATE TABLE kenar (kaynak TEXT NOT NULL, tur TEXT NOT NULL, hedef TEXT NOT NULL,"
                " PRIMARY KEY (kaynak, tur, hedef))"
            )
            bag.executemany("INSERT INTO kenar VALUES (?, ?, ?)", sorted(kenarlar))
            bag.execute(f"PRAGMA user_version = {SEMA_SURUMU}")
    except (OSError, sqlite3.Error) as e:
        raise YhHata(f"indeks yazılamadı: {db}: {e}") from e
    return Sonuc(db, len(satirlar), sum(s[1] for s in satirlar), tuple(atlanan), okunan)


class Sembol(NamedTuple):
    yol: str
    satir: int
    tur: str  # "def" | "function" | "class"
    ad: str


def ara(kok: Path, metin: str) -> list[Sembol]:
    """İndeksi tazeler, adında `metin` geçen sembolleri döner (büyük / küçük harf ayrımsız); tam ad eşleşmesi önde."""
    db = indeksle(kok).db
    try:
        with closing(sqlite3.connect(db)) as bag:
            hepsi = [Sembol(*s) for s in bag.execute("SELECT yol, satir, tur, ad FROM sembol")]
    except sqlite3.Error as e:
        raise YhHata(f"indeks okunamadı: {db}: {e}") from e
    aranan = metin.casefold()
    bulunan = [s for s in hepsi if aranan in s.ad.casefold()]
    return sorted(bulunan, key=lambda s: (s.ad.casefold().rpartition(".")[2] != aranan, s.yol, s.satir))

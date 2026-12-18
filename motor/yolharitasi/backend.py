"""Yarım projede mimari denetim, 2. soru (MOT-BAS-10b, F-0006): backend doğru kurulmuş mu.

`yh yarim backend` salt okuma denetim: katmanlar, veri, API, hata ve test, gizli bilgi. Dil bağımsız sezgisel tarama (Python ve
JS / TS içe aktarma ağı kod haritasından, EKL-KUR-1f); proje kodu / testi çalıştırılmaz, ağ yok. Her bulgu ya `sorun` (şimdi kırık
ya da risk: git'teki gizli dosya, kodda gizli bilgi, SQL dize birleştirme) ya da `madde` (düzeltme / iyileştirme).
`--uygula --dugum <ID>` bulguları haritaya yazar: sorun → `yh sorun <dugum> --tur engel --cozum yeni` (P0 çözüm maddesi), madde →
`bulundu:: <dugum>`. Her yazılan madde `ice:: denetim:backend:…` anahtarı taşır; yeniden çalışınca yalnız eksik eklenir.
Gizli değerin kendisi hiçbir çıktıya yazılmaz (yalnız tür ve dosya:satır). Büyük madde (birden çok alan / kod çekirdeği klasörü)
`kisi:: karar` ile yazılır; tek turda kişiye soru `bulgular.py` (MOT-BAS-10d).
"""

from __future__ import annotations

import ast
import re
import warnings
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from . import olay
from .ayar import Ayar
from .git import _git
from .harita import Harita
from .hata import YhHata
from .katman import GIZLI_DESEN, _dosyalar, envanter, isletim, profil, veritabani

KONULAR = (
    ("katman", "Katmanlar"),
    ("veri", "Veri"),
    ("api", "API"),
    ("hata", "Hata"),
    ("test", "Test"),
    ("gizli", "Gizli bilgi"),
    ("isletim", "İşletim riski"),
)
ANAHTAR_ON = "denetim:backend:"
DOSYA_SINIR = 400_000  # bayt; üstündeki dosya taranmaz
KANIT_SINIR = 3  # bulgu başına gösterilen yer

KATMAN = {
    "giris": {"api", "apis", "routes", "router", "routers", "controllers", "controller", "handlers", "views", "endpoints"},
    "is": {"services", "service", "domain", "usecases", "use_cases", "logic", "business"},
    "veri": {"models", "model", "db", "database", "repositories", "repository", "repo", "dao", "entities", "store", "orm"},
}
CATI = {
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "starlette": "Starlette",
    "aiohttp": "aiohttp",
    "tornado": "Tornado",
    "sanic": "Sanic",
    "express": "Express",
    "fastify": "Fastify",
    "koa": "Koa",
    "hono": "Hono",
    "@nestjs/core": "NestJS",
}
ARAYUZ_CATI = frozenset({"react", "vue", "svelte", "next", "nuxt", "@angular/core", "vite", "electron", "typescript"})
ENVANTER_SATIR = 220  # karakter; rapor 3 KB, envanter bulguları dışarı itmesin
ORM = {
    "sqlalchemy": "SQLAlchemy",
    "sqlmodel": "SQLModel",
    "peewee": "peewee",
    "tortoise-orm": "Tortoise",
    "django": "Django ORM",
    "prisma": "Prisma",
    "@prisma/client": "Prisma",
    "typeorm": "TypeORM",
    "sequelize": "Sequelize",
    "mongoose": "Mongoose",
    "knex": "Knex",
    "drizzle-orm": "Drizzle",
}
DOGRULAYICI = {
    "pydantic",
    "marshmallow",
    "webargs",
    "wtforms",
    "flask-smorest",
    "cerberus",
    "jsonschema",
    "zod",
    "joi",
    "yup",
    "ajv",
    "celebrate",
    "express-validator",
    "class-validator",
    "valibot",
    "superstruct",
}
DB_KOD = re.compile(
    r"\b(sqlite3\.connect|psycopg2?\.connect|pymysql\.connect|create_engine\(|MongoClient\(|new Pool\(|createConnection\()"
)
GOC_KLASOR = {"migrations", "alembic", "migrate", "migration"}
VT_UZANTI = (".db", ".sqlite", ".sqlite3")
ORNEK_ADI = re.compile(r"(?i)(example|sample|template|dist|schema)(\.|$)")

ROTA_PY = re.compile(r"""@\w+(?:\.\w+)*\.(get|post|put|patch|delete|route|api_route|websocket)\(\s*r?['"]([^'"]*)['"]""")
ROTA_DJ = re.compile(r"""\b(?:re_)?path\(\s*r?['"]([^'"]*)['"]""")
ROTA_JS = re.compile(r"""\b(?:app|router|server|fastify|api|route)\.(get|post|put|patch|delete|all)\(\s*['"`]([^'"`]+)['"`]""")
YAZAN = {"post", "put", "patch", "route", "api_route", "all"}

SQL = r"\b(?:SELECT|INSERT|UPDATE|DELETE)\b[^\"'`\n]*\b(?:FROM|INTO|SET|WHERE)\b"
SQL_DIZE = re.compile(SQL)


def _sql_ici(q: str) -> str:
    """`q` tırnaklı dizenin içindeki SQL: öteki tırnak (SQL literali, `WHERE ad = '…'`) dizeyi kapatmaz (MOT-BAS-59)."""
    return rf"\b(?:SELECT|INSERT|UPDATE|DELETE)\b[^{q}\n]*\b(?:FROM|INTO|SET|WHERE)\b"


SQL_BIRLESTIR = (
    *(re.compile(rf"\bf{q}[^{q}\n]*" + _sql_ici(q) + rf"[^{q}\n]*\{{") for q in "\"'"),  # Python f-dizesi
    *(  # % / + / .format: dize kendi tırnağıyla kapanır, sonra birleştirme
        re.compile(rf"{q}[^{q}\n]*" + _sql_ici(q) + rf"[^{q}\n]*{q}\s*(?:%\s*[\w(]|\+\s*\w|\.format\()")
        for q in "\"'"
    ),
    re.compile(r"`[^`]*" + SQL + r"[^`]*\$\{"),  # JS şablon dizesi
)
# MOT-BAS-167: `# noqa: S608` satırı ve tüm değerleri `?` ile bağlanan sabit kolonlu SQL yanlış alarm sayılmaz.
SQL_NOQA = re.compile(r"(?i)#\s*noqa\s*:\s*[^#\n]*\bS608\b")
SQL_DEGER_EK = re.compile(
    r"""(?i)(?:[=<>!]+|\bLIKE\b)\s*(?:['"][^'"\n]*)?(?:\{|\$\{|%\(?[\w]*\)?[sd]|["']\s*\+)"""
    r"""|\bVALUES\s*\([^)\n]*(?:['"]\s*(?:\{|\$\{|%[sd])|\{[^}\n?]*\})"""
)

GIZLI_KALIP = (
    ("AWS erişim anahtarı", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("özel anahtar", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("GitHub belirteci", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}")),
    ("Slack belirteci", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Google API anahtarı", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("Stripe anahtarı", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}")),
    ("API anahtarı (sk-)", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}")),
)
GIZLI_ATAMA = re.compile(
    r"""(?i)\b(\w*(?:password|passwd|secret|api_?key|access_?token|auth_?token)\w*)["']?\s*[:=]\s*["']([^"'\s]{8,})["']"""
)
GIZLI_AD_DISLA = re.compile(r"(?i)_(?:env|sha256)$")  # MOT-BAS-167: ortam değişkeni adı ve özet alanı gizli değer değil
YER_TUTUCU = re.compile(r"(?i)(x{3,}|your|example|change.?me|dummy|placeholder|test|fake|\*{3,}|<|\$\{|\{\{)")
CONFIG_UZANTI = (".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".properties")
TEST_YOL = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$")
# MOT-BAS-127: gizli bilgi taramasında sınama verisi sayılan yol (test + fixture + değerlendirme takımı); biçimli anahtar
# burada çoğunlukla temizleyici / sızıntı testinin sahte değeridir: kritik değil, düşük ciddiyetle ayrı başlık.
SINAMA_YOL = re.compile(
    r"(^|/)(fixtures?|__fixtures__|testdata|mocks?|evals?|evaluation)/|" + TEST_YOL.pattern
)
# MOT-BAS-127: `tokens.json` adı tek başına gizli değil (tasarım jetonu dosyası da böyle adlanır); içerikte belirteç yoksa düşer.
TOKEN_ADI = re.compile(r"(?i)(^|[._-])tokens?\.(json|txt|env)$")
TOKEN_ICERIK = re.compile(r"(?i)(access|refresh|id|auth|bearer|api)[_-]?token|client[_-]?secret|private[_-]?key|password")
JS_BOS_CATCH = re.compile(
    r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|\.catch\(\s*(?:\(\s*\w*\s*\)|\w+)\s*=>\s*(?:\{\s*\}|null|undefined)\s*\)"
)


@dataclass
class Bulgu:
    konu: str  # KONULAR anahtarı
    tur: str  # sorun | madde
    baslik: str
    oneri: str
    kanit: list[str] = field(default_factory=list)  # dosya[:satır]
    anahtar: str = ""

    @property
    def dosyalar(self) -> list[str]:
        return sorted({p.split(":")[0].strip() for k in self.kanit for p in k.split("→")})  # "a.py → b.py": iki dosya


@dataclass
class Denetim:
    backend: bool
    belirtiler: list[str]  # backend var dedirten kanıtlar
    cati: list[str]
    orm: list[str]
    rotalar: list[tuple[str, int, str, str]]  # (dosya, satır, yöntem, yol)
    katmanlar: dict[str, list[str]]  # katman → dosyalar
    bulgular: list[Bulgu]
    taranan: int
    envanter: dict[str, Any] = field(default_factory=dict)  # katman.envanter (MOT-DVR-7a)
    vt: dict[str, Any] = field(default_factory=dict)  # katman.veritabani; boş = veritabanı yok (MOT-DVR-7c)


def _yer(g: str, satir: int = 0) -> str:
    return f"{g}:{satir}" if satir else g


def _anahtar(konu: str, ad: str) -> str:
    return ANAHTAR_ON + konu + ":" + re.sub(r"[^\w.-]+", "-", ad.lower()).strip("-")[:60]


def _proje_dosyasi(ayar: Ayar, g: str) -> bool:
    from .yarim import _proje_dosyasi as pd

    return pd(ayar, g)


def _izlenen(ayar: Ayar) -> list[str] | None:
    """git'in izlediği dosyalar; git deposu değilse None."""
    if (_git(ayar.kod_kok, "rev-parse", "--is-inside-work-tree") or "").strip() != "true":
        return None
    return [s for s in (_git(ayar.kod_kok, "ls-files") or "").splitlines() if s]


def _mevcut(ayar: Ayar) -> list[str]:
    kok = ayar.kod_kok
    return sorted(p.relative_to(kok).as_posix() for p in _dosyalar(kok))


def _oku(ayar: Ayar, g: str) -> str:
    p = ayar.kod_kok / g
    try:
        if p.stat().st_size > DOSYA_SINIR:
            return ""
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def katman_of(g: str) -> str:
    """Dosyanın katmanı: yol parçası ya da dosya adı (uzantısız) KATMAN adlarından birine uyarsa; yoksa boş."""
    parca = [x.lower() for x in PurePosixPath(g).with_suffix("").parts]
    for p in reversed(parca):
        for ad, adlar in KATMAN.items():
            if p in adlar:
                return ad
    return ""


def _bagimliliklar(ayar: Ayar) -> set[str]:
    sonuc: set[str] = set()
    for b in profil(ayar).get("bagimlilik", []):
        _, _, ad = str(b).partition(":")
        ad = ad.strip()
        isim = ad if ad.startswith("@") and "/" in ad else re.split(r"[<>=!~\[ ;@]", ad)[0]
        if isim:
            sonuc.add(isim.lower())
    return sonuc


def _rotalar(g: str, metin: str) -> list[tuple[str, int, str, str]]:
    sonuc: list[tuple[str, int, str, str]] = []
    dj = PurePosixPath(g).name == "urls.py"
    for i, s in enumerate(metin.splitlines(), 1):
        if g.endswith(".py"):
            for m in ROTA_PY.finditer(s):
                sonuc.append((g, i, m.group(1), m.group(2)))
            if dj:
                for m in ROTA_DJ.finditer(s):
                    sonuc.append((g, i, "path", m.group(1)))
        else:
            for m in ROTA_JS.finditer(s):
                sonuc.append((g, i, m.group(1), m.group(2)))
    return sonuc


def _yutulan_py(metin: str) -> list[int]:
    """`except:` ya da gövdesi yalnız pass / ... olan except satırları."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            agac = ast.parse(metin)
    except (SyntaxError, ValueError):
        return []
    sonuc = []
    for d in ast.walk(agac):
        if isinstance(d, ast.ExceptHandler):
            bos = all(isinstance(x, ast.Pass) or (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)) for x in d.body)
            if d.type is None or bos:
                sonuc.append(d.lineno)
    return sonuc


def _satir(metin: str, konum: int) -> int:
    return metin.count("\n", 0, konum) + 1


SINAMA_BASLIK = "Sınama verisinde biçimli anahtar"


def _jeton_dosyasi(ayar: Ayar, g: str, ad: str) -> bool:
    """`tokens.json` gibi adlı ama içinde belirteç / anahtar olmayan dosya (ör. tasarım jetonları): gizli dosya sayılmaz.
    Okunamayan dosya gizli sayılır (MOT-BAS-127)."""
    if not TOKEN_ADI.search(ad):
        return False
    metin = _oku(ayar, g)
    if not metin:
        return False
    return not TOKEN_ICERIK.search(metin) and not any(k.search(metin) for _, k in GIZLI_KALIP)


def _sql_guvenli(parca: str) -> bool:
    """`# noqa: S608` satırı ya da değerleri `?` parametresiyle bağlanan sabit kolonlu SQL (MOT-BAS-167)."""
    if SQL_NOQA.search(parca):
        return True
    return "?" in parca and not SQL_DEGER_EK.search(parca)


def _sql_birlestir_satirlar(metin: str) -> list[int]:
    """SQL dize birleştirme bulgusu veren satır numaraları (`# noqa: S608` ve sabit kolonlu `?` sorgular dışlanır)."""
    satirlar = metin.splitlines()
    bulunan: list[int] = []
    for kalip in SQL_BIRLESTIR:
        for x in kalip.finditer(metin):
            n = _satir(metin, x.start())
            son = _satir(metin, x.end())
            parca = "\n".join(satirlar[n - 1 : son])
            if parca and _sql_guvenli(parca):
                continue
            bulunan.append(n)
    return bulunan


def _gizli_kod(g: str, metin: str, test: bool) -> list[tuple[str, int]]:
    """(tür, satır). Değer döndürülmez."""
    sonuc: list[tuple[str, int]] = []
    for i, s in enumerate(metin.splitlines(), 1):
        for ad, kalip in GIZLI_KALIP:
            if kalip.search(s):
                sonuc.append((ad, i))
        if test:
            continue
        for m in GIZLI_ATAMA.finditer(s):
            ad, deger = m.group(1), m.group(2)
            if GIZLI_AD_DISLA.search(ad) or YER_TUTUCU.search(deger) or len(set(deger)) < 4:
                continue
            sonuc.append(("parola / anahtar ataması", i))
    return sonuc


def denetle(ayar: Ayar) -> Denetim:
    """Salt okuma denetim (yazmaz)."""
    from .kesif import kod_dosyalari, kod_haritasi
    from .yarim import koddan_kararlar

    kok = ayar.kod_kok
    izlenen = _izlenen(ayar)
    mevcut = [g for g in _mevcut(ayar) if _proje_dosyasi(ayar, g)]
    tum = sorted(set(mevcut) | {g for g in (izlenen or []) if _proje_dosyasi(ayar, g)})
    kod = [g for g in (p.relative_to(kok).as_posix() for p in kod_dosyalari(kok)) if _proje_dosyasi(ayar, g)]
    testler = [g for g in tum if TEST_YOL.search(g)]
    test_kumesi = set(testler)
    asil = [g for g in kod if g not in test_kumesi]
    metinler = {g: _oku(ayar, g) for g in kod}
    bag = _bagimliliklar(ayar)
    cati = sorted({CATI[b] for b in bag if b in CATI})
    orm = sorted({ORM[b] for b in bag if b in ORM})
    rotalar = [r for g in asil for r in _rotalar(g, metinler[g])]
    katmanlar: dict[str, list[str]] = {}
    for g in asil:
        if k := katman_of(g):
            katmanlar.setdefault(k, []).append(g)
    db_kod = sorted(g for g in asil if DB_KOD.search(metinler[g]))
    belirtiler: list[str] = []
    if cati:
        belirtiler.append("çatı " + ", ".join(cati))
    if rotalar:
        belirtiler.append(f"{len(rotalar)} uç nokta")
    if orm:
        belirtiler.append("veri " + ", ".join(orm))
    if db_kod:
        belirtiler.append(f"veritabanı bağlantısı {len(db_kod)} dosyada (tek başına backend sayılmaz)")
    if "giris" in katmanlar or "veri" in katmanlar:
        belirtiler.append("katman klasörleri " + ", ".join(sorted(katmanlar)))
    backend = bool(cati or rotalar or orm)
    b: list[Bulgu] = []

    # --- katmanlar ---
    kh = kod_haritasi(ayar)
    moduller: dict[str, Any] = kh.get("moduller", {})
    if backend:
        ters = [
            (g, h) for g in katmanlar.get("veri", []) for h in moduller.get(g, {}).get("import", []) if katman_of(h) == "giris"
        ]
        if ters:
            b.append(
                Bulgu(
                    "katman",
                    "madde",
                    "Veri katmanı giriş katmanını (uç noktaları) içe aktarıyor: yönü çevir",
                    "veri katmanı yalnız kendi modellerine bağlı olsun; ortak tipler ayrı modüle",
                    [f"{g} → {h}" for g, h in ters],
                )
            )
        if "is" in katmanlar:
            atlayan = [
                (g, h)
                for g in katmanlar.get("giris", [])
                for h in moduller.get(g, {}).get("import", [])
                if katman_of(h) == "veri"
            ]
            if atlayan:
                b.append(
                    Bulgu(
                        "katman",
                        "madde",
                        f"Giriş katmanı iş katmanını atlayıp veriye doğrudan erişiyor ({len(atlayan)} içe aktarma)",
                        "uç nokta → servis → veri; uç noktada veri erişimi servise taşınsın",
                        [f"{g} → {h}" for g, h in atlayan],
                    )
                )
        rota_dosya = sorted({r[0] for r in rotalar})
        if not ({"is", "veri"} & set(katmanlar)) and (len(rotalar) >= 8 or len(rota_dosya) >= 3):
            b.append(
                Bulgu(
                    "katman",
                    "madde",
                    f"Katman yok: {len(rotalar)} uç nokta, iş ve veri aynı dosyalarda",
                    "uç noktalar ince kalsın; iş kuralları servis, veri erişimi depo (repository) modülüne",
                    rota_dosya,
                )
            )

    # --- veri ---
    birlestir: list[str] = []
    giris_sql: list[str] = []
    for g in asil:
        m = metinler[g]
        birlestir += [_yer(g, n) for n in _sql_birlestir_satirlar(m)]
        if katman_of(g) == "giris" and SQL_DIZE.search(m):
            giris_sql.append(_yer(g, _satir(m, SQL_DIZE.search(m).start())))  # type: ignore[union-attr]
    if birlestir:
        b.append(
            Bulgu(
                "veri",
                "sorun",
                f"SQL sorgusu dize birleştirmeyle kuruluyor ({len(birlestir)} yer): enjeksiyon riski",
                "parametreli sorgu (? / %s / $1) ya da ORM sorgusu",
                sorted(set(birlestir)),
            )
        )
    if giris_sql:
        b.append(
            Bulgu(
                "veri",
                "madde",
                "Giriş katmanında ham SQL: veri erişimi uç noktaya karışmış",
                "sorguları veri katmanına (depo / model) taşı",
                giris_sql,
            )
        )
    goc = [g for g in tum if GOC_KLASOR & set(g.lower().split("/")[:-1])]
    if orm and not goc and not any("prisma/migrations" in g for g in tum):
        b.append(
            Bulgu(
                "veri",
                "madde",
                "Veri şeması göçü (migration) yok: şema değişikliği elle",
                "ORM'in göç aracı (Alembic, prisma migrate, Django migrations …) ile şema sürümlensin",
                db_kod[:KANIT_SINIR] or ["manifest: " + ", ".join(orm)],
            )
        )
    vt = [g for g in (izlenen or []) if g.lower().endswith(VT_UZANTI) and _proje_dosyasi(ayar, g)]
    # --- veritabanı (MOT-DVR-7c): şema, migration zinciri, yedek / geri yükleme; eksikler tek bulgu ---
    vtb: dict[str, Any] = {}
    if orm or db_kod:
        vtb = veritabani(kok, [g for g in tum if not SINAMA_YOL.search(g)], [g for g in asil if not SINAMA_YOL.search(g)])
        eksik_vt = [] if vtb["sema"] else ["şema dosyası"]
        # ORM'de göç klasörü hiç yoksa yukarıdaki göç bulgusu zaten söyler
        if not vtb["gocler"] and not (orm and not goc):
            eksik_vt.append("migration zinciri")
        if not backend and not vtb["yedek"]:  # backend'de yedek İşletim riski bulgusunda
            eksik_vt.append("yedek betiği")
        if not vtb["geri"]:
            eksik_vt.append("geri yükleme betiği")
        if eksik_vt:
            b.append(
                Bulgu(
                    "veri",
                    "madde",
                    f"Veritabanı: iz yok: {', '.join(eksik_vt)}",
                    "şema ve migration depoda sürümlensin; yedek ve geri yükleme betikle yazılıp bir kez denensin",
                    db_kod[:KANIT_SINIR] or ["manifest: " + ", ".join(orm)],
                    anahtar=ANAHTAR_ON + "veri:eksik",  # eksik listesi değişse de ikinci madde açılmaz
                )
            )
        if vtb["kopuk"]:
            b.append(
                Bulgu(
                    "veri",
                    "madde",
                    f"Migration zinciri kopuk ({len(vtb['kopuk'])} kusur)",
                    "önceki revizyonu geri getir ya da uçları birleştir (alembic merge heads)",
                    vtb["kopuk"],
                    anahtar=ANAHTAR_ON + "veri:zincir",
                )
            )
    if vt:
        b.append(
            Bulgu(
                "veri",
                "madde",
                "Veritabanı dosyası git'te: canlı veri depoya giriyor",
                "dosyayı izlemeden çıkar (.gitignore), örnek veri tohum (seed) betiğiyle",
                vt,
            )
        )

    # --- API ---
    if rotalar:
        api_belge = [g for g in tum if re.search(r"(?i)(^|/)(openapi|swagger)[^/]*\.(json|ya?ml)$|\.openapi\.(json|ya?ml)$", g)]
        if not api_belge and "FastAPI" not in cati and "NestJS" not in cati:
            b.append(
                Bulgu(
                    "api",
                    "madde",
                    f"API sözleşmesi yok: {len(rotalar)} uç nokta belgesiz (OpenAPI)",
                    "OpenAPI şeması (elle ya da çatının üreticisiyle); istemci ve test buna bağlansın",
                    sorted({r[0] for r in rotalar}),
                )
            )
        yazan = [r for r in rotalar if r[2] in YAZAN]
        if yazan and not (bag & DOGRULAYICI) and "FastAPI" not in cati and "Django" not in cati:
            b.append(
                Bulgu(
                    "api",
                    "madde",
                    f"Girdi doğrulama kütüphanesi yok: {len(yazan)} yazan uç nokta",
                    "istek gövdesi şemayla doğrulansın (pydantic / marshmallow / zod / joi …), hata 4xx dönsün",
                    [_yer(g, i) for g, i, _, _ in yazan],
                )
            )
        test_metni = "\n".join(_oku(ayar, g) for g in testler)
        testsiz = []
        for g, i, _, yol in rotalar:
            sabit = re.split(r"[{<:(]", yol, maxsplit=1)[0]
            if len(sabit) > 1 and sabit not in test_metni:
                testsiz.append((g, i, yol))
        if testsiz:
            b.append(
                Bulgu(
                    "test",
                    "madde",
                    f"Testsiz uç nokta: {len(testsiz)}/{len(rotalar)} (yolu hiçbir testte geçmiyor)",
                    "her uç noktaya en az bir istek testi (başarılı + hatalı girdi)",
                    [f"{_yer(g, i)} {y}" for g, i, y in testsiz],
                )
            )

    # --- hata ---
    yutulan: list[str] = []
    for g in asil:
        m = metinler[g]
        if g.endswith(".py"):
            yutulan += [_yer(g, n) for n in _yutulan_py(m)]
        else:
            yutulan += [_yer(g, _satir(m, x.start())) for x in JS_BOS_CATCH.finditer(m)]
    if yutulan:
        b.append(
            Bulgu(
                "hata",
                "madde",
                f"Hata yutuluyor: {len(yutulan)} yerde boş except / catch",
                "hatayı ya ele al ya günlüğe yaz ve yukarı ilet; yutulacaksa nedenini yorumla",
                yutulan,
            )
        )

    # --- test ---
    if asil and not testler:
        b.append(Bulgu("test", "madde", "Test yok: hiç test dosyası bulunamadı", "önce en riskli yola bir duman testi", []))
    elif testler and not any(k.konu == "test" for k in koddan_kararlar(ayar)):
        b.append(
            Bulgu(
                "test",
                "madde",
                f"Test komutu tanımsız: {len(testler)} test dosyası var, manifestte komut yok",
                "test komutunu manifeste yaz (scripts.test / pyproject); yh bitti_komut buna bağlansın",
                testler[:KANIT_SINIR],
            )
        )

    # --- gizli bilgi ---
    gizli_dosya = [
        g
        for g in tum
        if GIZLI_DESEN.search(ad := PurePosixPath(g).name) and not ORNEK_ADI.search(ad) and not _jeton_dosyasi(ayar, g, ad)
    ]
    if izlenen is not None:
        izl = set(izlenen)
        gitte = [g for g in gizli_dosya if g in izl]
        if gitte:
            b.append(
                Bulgu(
                    "gizli",
                    "sorun",
                    f"Gizli dosya git'te ({len(gitte)}): geçmişte kalır",
                    "anahtarları döndür (yenile), dosyayı izlemeden çıkar, .gitignore'a ekle; örnek dosya .example ile",
                    gitte,
                )
            )
        disarida = [g for g in gizli_dosya if g not in izl]
        if disarida:
            yok_sayilan = set((_git(kok, "check-ignore", *disarida) or "").splitlines())
            acik = [g for g in disarida if g not in yok_sayilan]
            if acik:
                b.append(
                    Bulgu(
                        "gizli",
                        "madde",
                        f"Gizli dosya .gitignore'da değil ({len(acik)}): bir sonraki commit'e girebilir",
                        ".gitignore'a ekle",
                        acik,
                    )
                )
    elif gizli_dosya:
        gi = _oku(ayar, ".gitignore")
        acik = [g for g in gizli_dosya if PurePosixPath(g).name not in gi]
        if acik:
            b.append(
                Bulgu(
                    "gizli",
                    "madde",
                    f"Gizli dosya .gitignore'da değil ({len(acik)})",
                    ".gitignore'a ekle; depo açılmadan önce",
                    acik,
                )
            )
    taranacak = kod + [g for g in tum if g.lower().endswith(CONFIG_UZANTI) and g not in metinler]
    turler: dict[str, list[str]] = {}
    sinama: dict[str, list[str]] = {}
    for g in taranacak:
        m = metinler[g] if g in metinler else _oku(ayar, g)
        snm = g in test_kumesi or bool(SINAMA_YOL.search(g))
        for ad, n in _gizli_kod(g, m, snm):
            (sinama if snm else turler).setdefault(ad, []).append(_yer(g, n))
    for ad, yerler in turler.items():
        b.append(
            Bulgu(
                "gizli",
                "sorun",
                f"Kodda gizli bilgi: {ad} ({len(yerler)} yer)",
                "anahtarı döndür; ortam değişkeni ya da gizli kasa (secret manager) ile oku",
                yerler,
            )
        )
    for ad, yerler in sinama.items():
        b.append(
            Bulgu(
                "gizli",
                "sorun",
                f"{SINAMA_BASLIK}: {ad} ({len(yerler)} yer)",
                "sahte değer mi bak; gerçekse döndür. Sahte değeri parça parça kur, taramaya takılmasın",
                yerler,
            )
        )
    # --- işletim riski (MOT-DVR-7b): yalnız çalışan hizmette (backend) anlamlı; eksikler tek bulgu ---
    if backend:
        etiketler = None if izlenen is None else (_git(kok, "tag", "--list") or "").split()
        iz = isletim(kok, tum, asil, etiketler)
        if not (orm or db_kod):
            iz.pop("yedek")  # veri yoksa yedek aranmaz
        if eksik := [ad for ad, yer in iz.items() if not yer]:
            b.append(
                Bulgu(
                    "isletim",
                    "madde",
                    f"İşletim riski: iz yok: {', '.join(eksik)}",
                    "eksiği kur ya da bilerek yok diye yaz: log, hata izleme, CI, deploy, rollback, yedek, sürüm etiketi",
                    anahtar=ANAHTAR_ON + "isletim:eksik",  # eksik listesi değişse de ikinci madde açılmaz
                )
            )
    for x in b:
        x.anahtar = x.anahtar or _anahtar(x.konu, re.sub(r"\d+", "", x.baslik))  # sayılar değişse de anahtar aynı
    env = envanter(kok, [g for g in mevcut if g not in test_kumesi], set(CATI) | set(ORM) | ARAYUZ_CATI)
    return Denetim(backend, belirtiler, cati, orm, rotalar, katmanlar, b, len(kod), env, vtb)


def cevap(d: Denetim, konu: str) -> str:
    bs = [x for x in d.bulgular if x.konu == konu]
    if not d.backend and konu in ("katman", "veri", "api", "isletim") and not bs:
        return "uygulanmaz (backend yok)"
    if not bs:
        return "temiz"
    s = sum(x.tur == "sorun" for x in bs)
    return f"{len(bs)} bulgu" + (f", {s} sorun" if s else "")


def envanter_satirlari(env: dict[str, Any]) -> list[str]:
    """Rapor satırları: giriş noktası, sürüm, lockfile, env adı (değer yok). Uzun liste `(+n)` ile kısalır."""

    def kisa(ogeler: list[str]) -> str:
        secilen: list[str] = []
        for x in ogeler:
            if secilen and len(" · ".join([*secilen, x])) > ENVANTER_SATIR:
                break
            secilen.append(x[:ENVANTER_SATIR])
        kalan = len(ogeler) - len(secilen)
        return (" · ".join(secilen) or "bulunamadı") + (f" (+{kalan})" if kalan else "")

    kilit = kisa(env.get("kilit", []))
    if env.get("kilitsiz"):
        kilit += " · kilitsiz manifest: " + kisa(env["kilitsiz"])
    st = [
        f"**Giriş noktaları:** {kisa(env.get('giris', []))}",
        f"**Sürümler:** {kisa(env.get('surumler', []))}",
        f"**Lockfile:** {kilit}",
        f"**Env adları (değer yazılmaz):** {kisa(env.get('env_adlari', []))}",
    ]
    if env.get("env_ornekte_yok"):
        st.append(f"**Kodda okunup örnek env dosyasında olmayan:** {kisa(env['env_ornekte_yok'])}")
    return st


def veritabani_satiri(vt: dict[str, Any]) -> str:
    yok = "bulunamadı"
    return (
        f"**Veritabanı:** şema {vt['sema'] or yok} · migration {len(vt['gocler']) or yok}"
        f" · yedek {vt['yedek'] or yok} · geri yükleme {vt['geri'] or yok}"
    )


def metin(d: Denetim, yazildi: dict[str, Any] | None = None) -> str:
    st = ["# Mimari denetim 2/3: backend (MOT-BAS-10b)", ""]
    if d.backend:
        st.append("**Backend:** var · " + " · ".join(d.belirtiler))
    else:
        st.append(
            "**Backend:** bulunamadı (çatı, uç nokta, ORM yok)"
            + (" · " + " · ".join(d.belirtiler) if d.belirtiler else "")
            + "; hata, test, gizli bilgi, SQL yine tarandı"
        )
    st.append(f"Taranan kod dosyası: {d.taranan}")
    if d.envanter:
        st += ["", *envanter_satirlari(d.envanter)]
    if d.vt:
        st.append(veritabani_satiri(d.vt))
    for k, ad in KONULAR:
        st.append("")
        st.append(f"**{ad}:** {cevap(d, k)}")
        for x in (x for x in d.bulgular if x.konu == k):
            yer = ", ".join(x.kanit[:KANIT_SINIR]) + (f" (+{len(x.kanit) - KANIT_SINIR})" if len(x.kanit) > KANIT_SINIR else "")
            st.append(f"- [{x.tur}] {x.baslik}" + (f" · {yer}" if yer else "") + f" · öneri: {x.oneri}")
    st.append("")
    if yazildi is not None:
        st.append(
            f"Yazıldı: {yazildi['madde']} madde, {yazildi['sorun']} sorun"
            + (f", {yazildi['buyuk']} büyük (kisi:: karar; tek soru: yh yarim bulgular)" if yazildi.get("buyuk") else "")
            + (f" · zaten vardı: {yazildi['var']}" if yazildi["var"] else "")
        )
        st += [f"- {s}" for s in yazildi["satirlar"][:12]]
    elif d.bulgular:
        st.append(
            "Sıradaki: yh yarim backend --uygula --dugum <ID> (sorun → engel + P0 çözüm maddesi; madde → bulundu:: <ID>);"
            " büyük değişiklik kişiye MOT-BAS-10d"
        )
    else:
        st.append("Sıradaki: dosya yapısı (MOT-BAS-10c)")
    return "\n".join(st)[:3072]


def uygula(ayar: Ayar, d: Denetim, dugum: str, alan: str | None = None, olc: Any = None) -> dict[str, Any]:
    """Bulguları haritaya yazar: sorun → engel + P0 çözüm (`bulundu::`), madde → `bulundu::`; büyük madde (MOT-BAS-10d
    ölçütü: `bulgular.Olcut`) `kisi:: karar`. Var olan anahtara dokunmaz."""
    from . import islem
    from .bulgular import Olcut, yaz

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    olc = olc or Olcut.kur(ayar, h, h.alan_bul(alan).kod if alan else dm.alan.kod)
    var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    sonuc: dict[str, Any] = {"madde": 0, "buyuk": 0, "sorun": 0, "var": 0, "satirlar": []}
    for x in d.bulgular:
        if x.anahtar in var:
            sonuc["var"] += 1
            continue
        hedef = olc.alan(x.dosyalar[0]) if x.dosyalar else olc.varsayilan
        yer = ", ".join(x.kanit[:KANIT_SINIR])
        if x.tur == "sorun":
            r = islem.sorun(
                ayar, dm.id, x.baslik, "engel", cozum="yeni", alan=hedef, belirti=x.baslik, kanit=yer, etiket="denetim"
            )
            cid = Harita.yukle(ayar).madde(r["cozum"]).id
            for ad, deger in (("ice", x.anahtar), ("bulundu", dm.id), ("not", f"öneri: {x.oneri}")):
                islem._alan(ayar, cid, ad, deger)
            if x.dosyalar:
                islem._alan(ayar, cid, "dosyalar", ", ".join(x.dosyalar[:KANIT_SINIR]))
            sonuc["sorun"] += 1
            sonuc["satirlar"].append(f"sorun {r['sorun']} · çözüm {r['cozum']} (P0): {x.baslik}")
        else:
            neden = olc.neden(x.dosyalar, x.kanit)
            kid = yaz(ayar, olc, dm.id, x.baslik, x.oneri, x.kanit, x.dosyalar, x.anahtar, neden)
            sonuc["buyuk" if neden else "madde"] += 1
            sonuc["satirlar"].append(f"{'büyük' if neden else 'madde'} {kid.upper()}: {x.baslik}")
        var.add(x.anahtar)
    olay.yaz(ayar.durum_dizini, "yarim_backend", dugum=dm.id, madde=sonuc["madde"], sorun=sonuc["sorun"], var=sonuc["var"])
    return sonuc


def calistir(ayar: Ayar, uygula_: bool, dugum: str | None, alan: str | None) -> str:
    d = denetle(ayar)
    if uygula_:
        if not dugum:
            raise YhHata("--uygula için --dugum <ID> gerekli (bulguların bulunduğu madde, bulundu::)")
        return metin(d, uygula(ayar, d, dugum, alan))
    return metin(d)

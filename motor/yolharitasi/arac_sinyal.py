"""Araç sinyal tablosu (MOT-BAS-71a, F-0037): proje dosyası / bağımlılık sinyali → (tür, ad, neden) önerisi.

Saf veri: tablo + profil çıkarma + seçim. Dosyaya yazmaz, ağa çıkmaz. Türler: kanca (biçimlendirici, linter, tür
denetimi, ilgili test, `.env` ve kilit dosyası koruması), MCP, LSP eklentisi (dil başına), alt ajan, skill.
Kategori (tür) başına en çok `KATEGORI_SINIR` öneri; kurulu olan önerilmez. Tablo sırası önceliktir.
"""

from __future__ import annotations

import contextlib
import json
import re
import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

KATEGORI_SINIR = 2
TURLER = ("kanca", "mcp", "lsp", "ajan", "skill")
ATLA_DIZIN = frozenset({".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".yh-is"})
TARAMA_SINIR = 5000
DIL_UZANTI = {
    "python": (".py",),
    "typescript": (".ts", ".tsx", ".js", ".jsx", ".mjs"),
    "go": (".go",),
    "rust": (".rs",),
}
KILIT = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Cargo.lock", "go.sum")
WEB = ("react", "next", "vue", "svelte", "vite")


@dataclass
class Profil:
    """Projenin sinyalleri: kökten göreli dosya yolları (küçük harf, `/`), bağımlılık adları, diller, kaynak sayısı."""

    dosyalar: set[str] = field(default_factory=set)
    bagimlilik: set[str] = field(default_factory=set)
    diller: set[str] = field(default_factory=set)
    kaynak_sayisi: int = 0

    def var(self, *adlar: str) -> bool:
        """Ad (taban adı) ya da göreli yol öneki eşleşen dosya var mı."""
        for ad in adlar:
            a = ad.lower()
            if any(d == a or d.endswith("/" + a) or d.startswith(a.rstrip("/") + "/") for d in self.dosyalar):
                return True
        return False

    def bag(self, *adlar: str) -> bool:
        return any(a.lower() in self.bagimlilik for a in adlar)


@dataclass(frozen=True)
class Oneri:
    tur: str
    ad: str
    neden: str


@dataclass(frozen=True)
class Sinyal:
    tur: str
    ad: str
    neden: str
    kosul: Callable[[Profil], bool]


def _web(p: Profil) -> bool:
    return p.bag(*WEB)


def _ruff(p: Profil) -> bool:
    return "python" in p.diller and (p.bag("ruff") or p.var("ruff.toml", "pyproject.toml"))


def _eslint(p: Profil) -> bool:
    return p.bag("eslint") or p.var(".eslintrc", ".eslintrc.json", "eslint.config.js", "eslint.config.mjs")


def _test(p: Profil) -> bool:
    return p.var("tests/", "test/", "__tests__/")


def _postgres(p: Profil) -> bool:
    return p.bag("pg", "psycopg", "psycopg2", "asyncpg", "prisma")


def _gizli(p: Profil) -> bool:
    return p.var(".env") or p.bag("jsonwebtoken", "passport", "bcrypt", "pyjwt", "authlib")


TABLO: tuple[Sinyal, ...] = (
    # kanca
    Sinyal("kanca", "env-koruma", "`.env` var: düzenleme / okuma engellenir", lambda p: p.var(".env")),
    Sinyal("kanca", "prettier", "biçimlendirici: düzenleme sonrası çalışır", lambda p: p.bag("prettier") or p.var(".prettierrc")),
    Sinyal("kanca", "ruff", "Python linter / biçimlendirici: düzenleme sonrası", _ruff),
    Sinyal("kanca", "eslint", "JS/TS linter: düzenleme sonrası", _eslint),
    Sinyal("kanca", "mypy", "Python tür denetimi", lambda p: p.bag("mypy") or p.var("mypy.ini")),
    Sinyal("kanca", "tsc", "TypeScript tür denetimi", lambda p: p.var("tsconfig.json")),
    Sinyal("kanca", "gofmt", "Go biçimlendirici", lambda p: p.var("go.mod")),
    Sinyal("kanca", "rustfmt", "Rust biçimlendirici", lambda p: p.var("cargo.toml")),
    Sinyal("kanca", "ilgili-test", "test dizini var: değişen dosyanın testi çalışır", _test),
    Sinyal("kanca", "kilit-koruma", "kilit dosyası var: elle düzenleme engellenir", lambda p: p.var(*KILIT)),
    # mcp
    Sinyal("mcp", "playwright", "web arayüzü var: tarayıcıda deneme", _web),
    Sinyal("mcp", "github", "GitHub iş akışı var: PR / issue", lambda p: p.var(".github/")),
    Sinyal("mcp", "postgres", "PostgreSQL bağımlılığı: şema / sorgu", _postgres),
    Sinyal("mcp", "context7", "çok bağımlılık: güncel kitaplık belgesi", lambda p: len(p.bagimlilik) >= 10),
    # lsp (dil başına)
    Sinyal("lsp", "pyright-lsp", "Python kodu: tanım / referans gezintisi", lambda p: "python" in p.diller),
    Sinyal("lsp", "typescript-lsp", "TS/JS kodu: tanım / referans gezintisi", lambda p: "typescript" in p.diller),
    Sinyal("lsp", "gopls-lsp", "Go kodu: tanım / referans gezintisi", lambda p: "go" in p.diller),
    Sinyal("lsp", "rust-analyzer-lsp", "Rust kodu: tanım / referans gezintisi", lambda p: "rust" in p.diller),
    # alt ajan
    Sinyal("ajan", "kod-inceleyici", "kaynak dosya çok: değişiklik incelemesi", lambda p: p.kaynak_sayisi >= 20),
    Sinyal("ajan", "guvenlik-denetcisi", "gizli değer / kimlik doğrulama var", _gizli),
    Sinyal("ajan", "test-yazici", "test dizini var: eksik testi yazar", _test),
    # skill
    Sinyal("skill", "frontend-design", "web arayüzü var", _web),
    Sinyal("skill", "api-belgesi", "OpenAPI şeması var", lambda p: p.var("openapi.yaml", "openapi.json", "swagger.json")),
    Sinyal("skill", "dagitim", "Docker dosyası var", lambda p: p.var("dockerfile", "docker-compose.yml", "compose.yaml")),
    Sinyal("skill", "ci", "CI iş akışı var", lambda p: p.var(".github/workflows/", ".gitlab-ci.yml")),
)


def _json(yol: Path) -> dict[str, Any]:
    try:
        v = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _paket_adi(satir: str) -> str:
    return re.split(r"[\s<>=!~\[;@]", satir.strip(), maxsplit=1)[0].lower()


def _bagimliliklar(kok: Path) -> set[str]:
    sonuc: set[str] = set()
    pj = _json(kok / "package.json")
    for anahtar in ("dependencies", "devDependencies"):
        bolum = pj.get(anahtar)
        if isinstance(bolum, dict):
            sonuc |= {str(a).lower() for a in bolum}
    with contextlib.suppress(OSError, tomllib.TOMLDecodeError):
        py = tomllib.loads((kok / "pyproject.toml").read_text(encoding="utf-8"))
        proje = py.get("project", {})
        satirlar = list(proje.get("dependencies", []))
        for grup in (proje.get("optional-dependencies") or {}).values():
            satirlar += list(grup)
        sonuc |= {_paket_adi(s) for s in satirlar if isinstance(s, str)}
        sonuc |= {a for a in (py.get("tool") or {}) if a in ("ruff", "mypy")}
    with contextlib.suppress(OSError):
        for s in (kok / "requirements.txt").read_text(encoding="utf-8").splitlines():
            if s.strip() and not s.lstrip().startswith(("#", "-")):
                sonuc.add(_paket_adi(s))
    sonuc.discard("")
    return sonuc


def profil_cikar(kok: Path) -> Profil:
    """Kökten dosya ağacı (atlanan dizinler hariç, en çok `TARAMA_SINIR` dosya) ve bağımlılıklar."""
    p = Profil(bagimlilik=_bagimliliklar(kok))
    yigin = [kok]
    while yigin and len(p.dosyalar) < TARAMA_SINIR:
        dizin = yigin.pop()
        try:
            girdiler = sorted(dizin.iterdir())
        except OSError:
            continue
        for g in girdiler:
            if g.is_dir():
                if g.name not in ATLA_DIZIN:
                    yigin.append(g)
                continue
            p.dosyalar.add(g.relative_to(kok).as_posix().lower())
            for dil, uzanti in DIL_UZANTI.items():
                if g.suffix.lower() in uzanti:
                    p.diller.add(dil)
                    p.kaynak_sayisi += 1
    return p


def _kok_ad(ad: str) -> str:
    return re.split(r"[@:]", ad.strip(), maxsplit=1)[0].lower()


def oner(profil: Profil, kurulu: Iterable[str] = (), sinir: int = KATEGORI_SINIR) -> list[Oneri]:
    """Tablo sırasıyla uyan sinyaller; kurulu ad (`ad@pazar` kökü de) atlanır; tür başına en çok `sinir`."""
    kurulu_k = {_kok_ad(a) for a in kurulu}
    sayac: dict[str, int] = {}
    sonuc: list[Oneri] = []
    for s in TABLO:
        if sayac.get(s.tur, 0) >= sinir or s.ad in kurulu_k or not s.kosul(profil):
            continue
        sayac[s.tur] = sayac.get(s.tur, 0) + 1
        sonuc.append(Oneri(s.tur, s.ad, s.neden))
    return sonuc


def tara(kok: Path, kurulu: Iterable[str] = ()) -> list[Oneri]:
    return oner(profil_cikar(kok), kurulu)

"""Bilgi katmanı (TASARIM §23.1): profil, belge dizini, sözlük, tarif, ders bağları, oturum maliyeti.

Dizinler önbellekte (git dışı) durur ve karmayla tutulur: kaynak değişmedikçe yeniden hesaplanmaz.
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from datetime import datetime
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import not_yaz
from .envanter import _junction_mi
from .hata import YhHata
from .metin import kapsama, sade

MANIFESTLER = ("pyproject.toml", "package.json", "requirements.txt", "Cargo.toml", "go.mod", "Makefile", "setup.cfg")
GIZLI_DESEN = re.compile(r"(?i)(^\.env(\.|$)|\.pem$|\.key$|\.p12$|credentials?\.|secrets?\.|(^|[._-])tokens?\.(json|txt|env)$)")
DIL_UZANTI = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".rs": "Rust",
    ".go": "Go",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
    ".java": "Java",
    ".kt": "Kotlin",
    ".gd": "GDScript",
    ".lua": "Lua",
}
UC_B_UZANTI = frozenset(
    {".stl", ".blend", ".3mf", ".obj", ".ply", ".fbx", ".step", ".stp", ".iges", ".igs", ".scad", ".f3d", ".fcstd", ".gcode"}
    | {".kicad_pcb", ".kicad_sch", ".ino"}
)
UC_B_KITAPLIK = re.compile(
    r"(?m)^\s*(?:import|from)\s+(bpy|bmesh|mathutils|trimesh|cadquery|build123d|open3d|pymeshlab|solid2?|stl|OCP|FreeCAD)\b"
)
ATLA = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".mypy_cache", ".ruff_cache", ".yolharitasi"}
BLOK_BAS = "<!-- yh:{ad} -->"
BLOK_SON = "<!-- /yh:{ad} -->"


def karma(veri: bytes | str) -> str:
    return hashlib.sha256(veri.encode("utf-8") if isinstance(veri, str) else veri).hexdigest()[:16]


def onbellek_dizini(ayar: Ayar) -> Path:
    d = ayar.ham.get("onbellek", {}).get("yer")
    return Path(str(d)).expanduser() if d else ayar.kok / ".yolharitasi" / "onbellek"


def yh_yollari(ayar: Ayar) -> list[str]:
    """Projede yh'nin kendi yazdığı yollar, köke göreli: harita, `.yolharitasi/` (önbellek), ayar dosyası (MOT-BAS-58).
    Toplama bunları kişinin commit'siz işi saymaz, yan dala taşımaz: taşınırsa ana dalda ayar kalmaz, zincir kırılır."""
    from .ayar import AYAR_ADI

    sonuc: list[str] = []
    # `.yh-is` (iş ağaçları) ve `.yh-yuva` (yuva işareti) da yh'nin yazdığı yollar (MOT-BAS-102)
    for d in (
        ayar.harita,
        ayar.kok / ".yolharitasi",
        onbellek_dizini(ayar),
        ayar.kok / AYAR_ADI,
        ayar.kok / ".yh-is",
        ayar.kok / ".yh-yuva",
    ):
        try:
            g = d.resolve().relative_to(ayar.kok.resolve()).as_posix()
        except ValueError:
            continue
        if g and g != "." and g not in sonuc:
            sonuc.append(g)
    return sonuc


def _oku_json(yol: Path) -> dict[str, Any]:
    try:
        v = json.loads(yol.read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def _yaz_json(yol: Path, veri: dict[str, Any]) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def blok_yaz(yol: Path, ad: str, satirlar: list[str], baslik: list[str]) -> None:
    """Dosyada yalnız `<!-- yh:ad -->` bloğunu değiştirir; dışındaki (kişinin) metne dokunmaz."""
    bas, son = BLOK_BAS.format(ad=ad), BLOK_SON.format(ad=ad)
    blok = [bas, *satirlar, son]
    if yol.is_file():
        eski = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        if eski and eski[-1] == "":
            eski.pop()
        if bas in eski and son in eski:
            i, j = eski.index(bas), eski.index(son)
            yeni = eski[:i] + blok + eski[j + 1 :]
        else:
            yeni = [*eski, "", *blok]
    else:
        yeni = [*baslik, *blok]
    not_yaz(yol, yeni)


# --- proje profili ---


def _dosyalar(kok: Path, sinir: int = 20000) -> list[Path]:
    """Junction ve sembolik bağ klasörlerine girmez (kök dışına çıkılmaz)."""
    sonuc: list[Path] = []
    yigin = [kok]
    while yigin and len(sonuc) < sinir:
        d = yigin.pop()
        try:
            for p in d.iterdir():
                if p.name in ATLA or p.name.startswith(".") and p.is_dir():
                    continue
                if not p.is_dir():
                    sonuc.append(p)
                elif not _junction_mi(p):
                    yigin.append(p)
        except OSError:
            continue
    return sonuc


def _bag_altinda(kok: Path, p: Path) -> bool:
    """`glob` junction'ı izler: kök ile dosya arasındaki klasörlerden biri bağ mı."""
    return any(_junction_mi(kok / u) for u in p.relative_to(kok).parents if u.parts)


def profil(ayar: Ayar, zorla: bool = False) -> dict[str, Any]:
    """Manifest karması değişmedikçe yeniden hesaplanmaz."""
    kok = ayar.kok
    adaylar = (p for ad in MANIFESTLER for p in [kok / ad, *kok.glob(f"*/{ad}"), *kok.glob(f"*/*/{ad}")])
    manifestler = sorted(p for p in adaylar if p.is_file() and not _bag_altinda(kok, p))
    imza = karma("".join(str(p.relative_to(kok)) + karma(p.read_bytes()) for p in manifestler))
    yol = onbellek_dizini(ayar) / "profil.json"
    eski = _oku_json(yol)
    if not zorla and eski.get("karma") == imza:
        return eski
    diller: dict[str, int] = {}
    gizli: list[str] = []
    cikti: set[str] = set()
    for p in _dosyalar(kok):
        if dil := DIL_UZANTI.get(p.suffix.lower()):
            diller[dil] = diller.get(dil, 0) + 1
        if GIZLI_DESEN.search(p.name):
            gizli.append(p.relative_to(kok).as_posix())
    for ad in ("dist", "build", "out", "runtime"):
        if (kok / ad).is_dir():
            cikti.add(ad)
    bagimlilik: list[str] = []
    komutlar: dict[str, str] = {}
    lisans = ""
    for m in manifestler:
        g = m.relative_to(kok).as_posix()
        if m.name == "package.json":
            try:
                v = json.loads(m.read_text(encoding="utf-8"))
            except ValueError:
                continue
            lisans = lisans or str(v.get("license", ""))
            bagimlilik += [f"{g}:{d}" for d in list(v.get("dependencies", {}))[:30]]
            for s in dict(v.get("scripts", {})):
                if s in ("test", "build", "dev", "start", "lint", "typecheck"):
                    on = f"npm --prefix {m.parent.relative_to(kok).as_posix()} run " if m.parent != kok else "npm run "
                    komutlar.setdefault(s, on + s)
        elif m.name == "pyproject.toml":
            try:
                v2 = tomllib.loads(m.read_text(encoding="utf-8"))
            except (ValueError, tomllib.TOMLDecodeError):
                continue
            pr = v2.get("project", {})
            lisans = lisans or str(
                pr.get("license", "") if not isinstance(pr.get("license"), dict) else pr["license"].get("text", "")
            )
            bagimlilik += [f"{g}:{d}" for d in list(pr.get("dependencies", []))[:30]]
            if "tool" in v2 and "ruff" in v2["tool"]:
                komutlar.setdefault("lint", "uvx ruff check .")
            if "tool" in v2 and "mypy" in v2["tool"]:
                komutlar.setdefault("tip", "uvx --from mypy python -m mypy .")
        elif m.name == "requirements.txt":
            bagimlilik += [
                f"{g}:{s.strip()}" for s in m.read_text(encoding="utf-8").splitlines()[:30] if s.strip() and not s.startswith("#")
            ]
    if (kok / "tests").is_dir() and "Python" in diller:
        komutlar.setdefault("test", "python -m unittest discover -s tests -t .")
    korunan_aday = [p for p in (".github/CODEOWNERS", "CODEOWNERS", ".gitignore") if (kok / p).is_file()]
    v = {
        "karma": imza,
        "zaman": olay.simdi(),
        "diller": dict(sorted(diller.items(), key=lambda x: -x[1])),
        "manifestler": [p.relative_to(kok).as_posix() for p in manifestler],
        "bagimlilik": bagimlilik[:120],
        "lisans": lisans,
        "komutlar": komutlar,
        "cikti_klasorleri": sorted(cikti),
        "gizli_adaylar": gizli[:50],
        "korunan_adaylar": korunan_aday,
    }
    _yaz_json(yol, v)
    return v


# --- teknik envanter (MOT-DVR-7a, F-0069) ---

KILIT_ADLARI = (
    "package-lock.json",
    "npm-shrinkwrap.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "bun.lock",
    "bun.lockb",
    "uv.lock",
    "poetry.lock",
    "pdm.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
    "composer.lock",
    "Gemfile.lock",
)
KILIT_AILESI = {
    "package.json": ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb"),
    "pyproject.toml": ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock"),
    "Cargo.toml": ("Cargo.lock",),
    "go.mod": ("go.sum",),
}
GIRIS_PY = frozenset({"main.py", "app.py", "server.py", "cli.py", "run.py"})
GIRIS_JS = re.compile(r"^(?:src/)?(?:index|main|server|app)\.(?:[cm]?js|tsx?|jsx)$")
ANA_BLOK = re.compile(r"""(?m)^if\s+__name__\s*==\s*['"]__main__['"]""")
ENV_KOD = re.compile(
    r"""(?:os\.environ(?:\.get\(|\[)\s*|os\.getenv\(\s*|\benv::var\(\s*|\bos\.(?:Getenv|LookupEnv)\(\s*|"""
    r"""\b(?:process\.env|import\.meta\.env)\[\s*)['"]([A-Za-z_]\w*)['"]|\b(?:process\.env|import\.meta\.env)\.([A-Za-z_]\w*)"""
)
ENV_SATIR = re.compile(r"^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*|[a-z_][a-z0-9_]*)\s*=(?!=)\s*(.*)$")
ENV_ORNEK = re.compile(r"(?i)(example|sample|template|dist)")
ENV_YERLESIK = frozenset({"MODE", "DEV", "PROD", "SSR", "BASE_URL"})  # import.meta.env'in kendi alanları


def _metin(yol: Path, sinir: int = 400_000) -> str:
    try:
        if yol.stat().st_size > sinir:
            return ""
        return yol.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _toml(yol: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(_metin(yol, 5_000_000))
    except ValueError:
        return {}


def env_adlari(metin: str) -> list[str]:
    """`.env` biçimli metinden yalnız değişken adları. Değer hiç döndürülmez; çok satırlı tırnaklı değerin ve PEM
    bloğunun satırları ad sayılmaz."""
    adlar: list[str] = []
    tirnak = ""
    pem = False
    for s in metin.splitlines():
        if pem:
            pem = "-----END" not in s
            continue
        if tirnak:
            if tirnak in s:
                tirnak = ""
            continue
        m = ENV_SATIR.match(s)
        if m and len(m.group(1)) <= 64:
            adlar.append(m.group(1))
            deger = m.group(2)
            if deger[:1] in ("'", '"', "`") and deger[0] not in deger[1:]:
                tirnak = deger[0]
                continue
        pem = "-----BEGIN" in s and "-----END" not in s
    return list(dict.fromkeys(adlar))


def _giris_noktalari(kok: Path, dosyalar: list[str]) -> list[str]:
    bildirilen: list[str] = []
    sezilen: list[str] = []
    for g in dosyalar:
        p = kok / g
        ad = p.name
        if ad == "package.json":
            v = _oku_json(p)
            if isinstance(v.get("main"), str):
                bildirilen.append(f"{g} main: {v['main']}")
            b = v.get("bin")
            for k, h in (b.items() if isinstance(b, dict) else [("bin", b)] if isinstance(b, str) else []):
                bildirilen.append(f"{g} bin {k}: {h}")
            betik = v.get("scripts")
            if isinstance(betik, dict):
                bildirilen += [f"{g} scripts.{k}: {str(betik[k])[:60]}" for k in ("start", "dev", "serve") if k in betik]
        elif ad == "pyproject.toml":
            pr = _toml(p).get("project", {})
            for tablo in ("scripts", "gui-scripts"):
                bildirilen += [f"{g} {tablo} {k}: {h}" for k, h in dict(pr.get(tablo, {})).items()]
        elif ad == "Procfile":
            bildirilen += [f"{g} {s.strip()[:70]}" for s in _metin(p).splitlines() if re.match(r"^\w+:", s)]
        elif ad == "Dockerfile":
            bildirilen += [f"{g} {s.strip()[:70]}" for s in _metin(p).splitlines() if re.match(r"^(CMD|ENTRYPOINT)\b", s)]
        elif ad in ("__main__.py", "manage.py", "wsgi.py", "asgi.py"):
            sezilen.append(g)
        elif ad.endswith(".py"):
            if (ad in GIRIS_PY or "/" not in g) and ANA_BLOK.search(_metin(p)):
                sezilen.append(g)
        elif ad == "main.go":
            if re.search(r"(?m)^package\s+main\b", _metin(p)):
                sezilen.append(g)
        elif g.endswith("src/main.rs") or GIRIS_JS.match(g):
            sezilen.append(g)
    return bildirilen + sezilen


def _kilitli_surumler(kok: Path, kilitler: list[str]) -> dict[str, str]:
    """ad → kilitteki sürüm; yalnız package-lock / uv / poetry / pdm / Cargo (ötekiler yalnız listelenir)."""
    sonuc: dict[str, str] = {}
    for g in kilitler:
        ad = Path(g).name
        if ad in ("package-lock.json", "npm-shrinkwrap.json"):
            for k, v in dict(_oku_json(kok / g).get("packages", {})).items():
                if k.startswith("node_modules/") and k.count("node_modules/") == 1 and isinstance(v, dict) and v.get("version"):
                    sonuc.setdefault(k.removeprefix("node_modules/").lower(), str(v["version"]))
        elif ad in ("uv.lock", "poetry.lock", "pdm.lock", "Cargo.lock"):
            for paket in _toml(kok / g).get("package", []):
                if paket.get("name") and paket.get("version"):
                    sonuc.setdefault(str(paket["name"]).lower(), str(paket["version"]))
    return sonuc


def _bildirilen_surumler(kok: Path, dosyalar: list[str]) -> list[tuple[str, str, str]]:
    """(manifest, ad, bildirilen aralık); çalışma zamanı sürümleri (python, node, go) dahil."""
    sonuc: list[tuple[str, str, str]] = []

    def pep508(g: str, satir: str) -> None:
        m = re.match(r"^\s*([A-Za-z0-9][\w.-]*)\s*(?:\[[^\]]*\])?\s*([^;#]*)", satir)
        if m:
            sonuc.append((g, m.group(1).lower(), m.group(2).strip()))

    for g in dosyalar:
        p = kok / g
        ad = p.name
        if ad == "package.json":
            v = _oku_json(p)
            for tablo in ("dependencies", "devDependencies"):
                sonuc += [(g, str(k).lower(), str(s)) for k, s in dict(v.get(tablo, {})).items()]
            if node := dict(v.get("engines", {})).get("node"):
                sonuc.append((g, "node", str(node)))
        elif ad == "pyproject.toml":
            v = _toml(p)
            pr = v.get("project", {})
            for s in pr.get("dependencies", []):
                pep508(g, str(s))
            if py := pr.get("requires-python"):
                sonuc.append((g, "python", str(py)))
            for k, s in dict(v.get("tool", {}).get("poetry", {}).get("dependencies", {})).items():
                sonuc.append((g, str(k).lower(), str(s.get("version", "") if isinstance(s, dict) else s)))
        elif re.fullmatch(r"requirements[\w.-]*\.txt", ad):
            for s in _metin(p).splitlines():
                if not s.lstrip().startswith(("#", "-")) and "://" not in s:
                    pep508(g, s)
        elif ad in (".nvmrc", ".node-version", ".python-version"):
            if satir := _metin(p).strip().splitlines()[:1]:
                sonuc.append((g, "python" if "python" in ad else "node", satir[0].strip()))
        elif ad == "go.mod" and (m := re.search(r"(?m)^go\s+(\S+)", _metin(p))):
            sonuc.append((g, "go", m.group(1)))
    return sonuc


def envanter(kok: Path, dosyalar: list[str], catilar: set[str]) -> dict[str, Any]:
    """Teknik envanter, salt okuma, önbelleksiz. `dosyalar`: köke göreli proje dosyaları (testler hariç); `catilar`:
    sürümü gösterilecek bağımlılık adları (çalışma zamanı her zaman gösterilir). Env değeri hiçbir alana girmez."""
    kilitler = sorted(g for g in dosyalar if Path(g).name in KILIT_ADLARI)
    kilitli = _kilitli_surumler(kok, kilitler)
    bildirilen = _bildirilen_surumler(kok, dosyalar)
    surumler: list[str] = []
    for g, ad, aralik in bildirilen:
        if ad in catilar or ad in ("python", "node", "go"):
            kil = "" if ad in ("python", "node", "go") else kilitli.get(ad, "")
            surumler.append(f"{ad} {aralik or '(sürümsüz)'}" + (f" → kilitte {kil}" if kil else "") + f" ({g})")
    kilitsiz: list[str] = []
    bagimli = {g for g, ad, _ in bildirilen if ad not in ("python", "node", "go")}
    for g in sorted(bagimli):
        aile = KILIT_AILESI.get(Path(g).name)
        if aile is None:
            continue
        ustler = {u.as_posix() for u in Path(g).parents}  # çalışma alanı: kilit üst klasörde olabilir
        if not any(Path(k).name in aile and Path(k).parent.as_posix() in ustler for k in kilitler):
            kilitsiz.append(g)
    env_dosya = sorted(g for g in dosyalar if re.match(r"(?i)^\.env(\.|$)|.+\.env$", Path(g).name))
    tanimli: dict[str, list[str]] = {g: env_adlari(_metin(kok / g)) for g in env_dosya}
    kullanilan: set[str] = set()
    for g in dosyalar:
        if Path(g).suffix.lower() in (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".rs", ".go", ".vue", ".svelte"):
            kullanilan.update(a or b for a, b in ENV_KOD.findall(_metin(kok / g)))
    kullanilan -= ENV_YERLESIK
    ornek = {a for g, adlar in tanimli.items() if ENV_ORNEK.search(Path(g).name) for a in adlar}
    return {
        "giris": _giris_noktalari(kok, dosyalar),
        "surumler": list(dict.fromkeys(surumler)),
        "kilit": kilitler,
        "kilitsiz": kilitsiz,
        "env_dosyalari": env_dosya,
        "env_adlari": sorted(kullanilan | {a for adlar in tanimli.values() for a in adlar}),
        "env_ornekte_yok": sorted(kullanilan - ornek) if any(ENV_ORNEK.search(Path(g).name) for g in env_dosya) else [],
    }


# --- işletim riski (MOT-DVR-7b, F-0069) ---

LOG_KUTUPHANE = ("structlog", "loguru", "winston", "pino", "bunyan", "log4js", "morgan", "serilog", "tracing")
LOG_KOD = re.compile(
    r"""(?m)^\s*(?:import\s+logging\b|from\s+logging\b|use\s+(?:log|tracing)::)|\blogging\.getLogger\(|"log/slog\""""
)
IZLEME_KUTUPHANE = (
    "sentry",
    "@sentry/",
    "rollbar",
    "bugsnag",
    "@bugsnag/",
    "honeybadger",
    "ddtrace",
    "dd-trace",
    "newrelic",
    "opentelemetry",
    "@opentelemetry/",
    "elastic-apm",
)
CI_DOSYA = (
    ".gitlab-ci.yml",
    "azure-pipelines.yml",
    "bitbucket-pipelines.yml",
    "Jenkinsfile",
    ".drone.yml",
    ".woodpecker.yml",
    ".circleci/config.yml",
)
DEPLOY_YOL = re.compile(
    r"(?i)(^|/)(Dockerfile|(docker-)?compose[\w.-]*\.ya?ml|Procfile|fly\.toml|vercel\.json|netlify\.toml|render\.yaml|"
    r"serverless\.ya?ml|app\.yaml|[^/]*deploy[^/]*\.(sh|ps1|py|js|ts|ya?ml))$|(^|/)(k8s|kubernetes|helm)/|\.tf$"
)
BETIK_UZANTI = r"[^/]*\.(sh|ps1|py|js|ts|sql|bat|cmd|ya?ml|md)$"
GERI_AD = re.compile(r"(?i)(^|/)[^/]*(rollback|geri[_-]?al)" + BETIK_UZANTI)
YEDEK_AD = re.compile(r"(?i)(^|/)[^/]*(backup|restore|yedek|pg_dump)" + BETIK_UZANTI)
GERI_BASLIK = re.compile(r"(?im)^#{1,6}[^\n]*(rollback|roll back|geri al)")
YEDEK_BASLIK = re.compile(r"(?im)^#{1,6}[^\n]*(backup|restore|yedek)")


def isletim(kok: Path, dosyalar: list[str], kod: list[str], etiketler: list[str] | None) -> dict[str, str]:
    """İşletim izleri, salt okuma: ad → ilk kanıt (dosya, bağımlılık, etiket); boş = iz yok. `dosyalar`: köke göreli
    proje dosyaları; `kod`: log çağrısı aranacak kaynaklar; `etiketler`: git etiketleri, None = git yok (aranmaz)."""
    bagimli = [(ad, g) for g, ad, _ in _bildirilen_surumler(kok, dosyalar)]

    def kutuphane(adlar: tuple[str, ...]) -> str:
        for ad, g in bagimli:
            if any(ad == a or ad.startswith(a if a.endswith("/") else a + "-") for a in adlar):
                return f"{ad} ({g})"
        return ""

    def yol(desen: re.Pattern[str]) -> str:
        return next((g for g in dosyalar if desen.search(g)), "")

    def baslik(desen: re.Pattern[str]) -> str:
        return next((g for g in dosyalar if g.lower().endswith(".md") and desen.search(_metin(kok / g))), "")

    # nokta klasörleri proje dosyası listesine girmez: CI doğrudan diskten
    akislar = sorted(p.relative_to(kok).as_posix() for p in kok.glob(".github/workflows/*.y*ml"))
    ci = next(iter(akislar), "") or next((d for d in CI_DOSYA if (kok / d).is_file()), "")
    betik = ""
    for g in dosyalar:
        if Path(g).name == "package.json":
            s = _oku_json(kok / g).get("scripts")
            if isinstance(s, dict) and any(str(a).startswith("deploy") for a in s):
                betik = f"{g} scripts.deploy"
                break
    deploy = yol(DEPLOY_YOL) or betik or next((a for a in akislar if re.search(r"(?i)deploy|release", Path(a).name)), "")
    geri = yol(GERI_AD) or baslik(GERI_BASLIK) or next((a for a in akislar if "rollback" in _metin(kok / a).lower()), "")
    sonuc = {
        "log": kutuphane(LOG_KUTUPHANE) or next((g for g in kod if LOG_KOD.search(_metin(kok / g))), ""),
        "hata izleme": kutuphane(IZLEME_KUTUPHANE),
        "CI": ci,
        "deploy": deploy,
        "rollback": geri,
        "yedek": yol(YEDEK_AD) or baslik(YEDEK_BASLIK),
    }
    if etiketler is not None:
        sonuc["sürüm etiketi"] = etiketler[0] if etiketler else ""
    return sonuc


# --- veritabanı (MOT-DVR-7c, F-0069) ---

SEMA_AD = re.compile(r"(?i)(^|/)((schema|structure|sema)[\w.-]*\.(sql|prisma|rb)|(db|drizzle)/schema\.[jt]s)$")
SEMA_KOD = re.compile(
    r"(?i:\bCREATE\s+TABLE\b)|\b__tablename__\s*=|\(models\.Model\)|\btable\s*=\s*True\b|"
    r"\b(?:pgTable|mysqlTable|sqliteTable)\(|\bnew\s+(?:mongoose\.)?Schema\(|@Entity\(|\bsequelize\.define\("
)
GOC_YOL = re.compile(r"(?i)(^|/)(migrations?|migrate|alembic/versions|drizzle)/(.+/)?[^/]+\.(py|sql|[cm]?[jt]s|rb)$")
GOC_DEGIL = frozenset({"__init__.py", "env.py"})
VT_YEDEK_AD = re.compile(r"(?i)(^|/)[^/]*(backup|yedek|pg_dump|mysqldump|db[_-]?dump)" + BETIK_UZANTI)
VT_YUKLE_AD = re.compile(r"(?i)(^|/)[^/]*(restore|geri[_-]?y[uü]kle|pg_restore)" + BETIK_UZANTI)
VT_YEDEK_BASLIK = re.compile(r"(?im)^#{1,6}[^\n]*(backup|yedek)")
VT_YUKLE_BASLIK = re.compile(r"(?im)^#{1,6}[^\n]*(restore|geri y[uü]kle)")
REVIZYON = re.compile(r"""(?m)^revision\s*(?::[^=\n]+)?=\s*['"]([^'"]+)['"]""")
ONCEKI_REVIZYON = re.compile(r"""(?m)^down_revision\s*(?::[^=\n]+)?=\s*(\([^)]*\)|\[[^\]]*\]|[^\n]+)""")


def _zincir_kopuklari(kok: Path, gocler: list[str]) -> list[str]:
    """Alembic revizyon zinciri, klasör başına: olmayan önceki revizyon ve birden çok uç (head)."""
    klasorler: dict[str, dict[str, tuple[str, list[str]]]] = {}
    for g in gocler:
        if not g.endswith(".py"):
            continue
        m = _metin(kok / g)
        r, o = REVIZYON.search(m), ONCEKI_REVIZYON.search(m)
        if r and o:
            onceki = re.findall(r"""['"]([^'"]+)['"]""", o.group(1).split("#")[0])
            klasorler.setdefault(Path(g).parent.as_posix(), {})[r.group(1)] = (g, onceki)
    kopuk: list[str] = []
    for klasor, revler in sorted(klasorler.items()):
        for g, onceki in revler.values():
            kopuk += [f"{g}: önceki revizyon yok ({x})" for x in onceki if x not in revler]
        gosterilen = {x for _, onceki in revler.values() for x in onceki}
        uclar = sorted(g for r, (g, _) in revler.items() if r not in gosterilen)
        if len(uclar) > 1:
            kopuk.append(f"{klasor}: {len(uclar)} uç (head): " + ", ".join(Path(g).name for g in uclar))
    return kopuk


def veritabani(kok: Path, dosyalar: list[str], kod: list[str]) -> dict[str, Any]:
    """Veritabanı izleri, salt okuma. `sema`, `yedek`, `geri`: ilk kanıt dosyası (boş = iz yok); `gocler`: migration
    dosyaları; `kopuk`: Alembic zincir kusurları. `dosyalar`: test dışı proje dosyaları; `kod`: şema tanımı aranacak kaynaklar."""
    gocler = [g for g in dosyalar if GOC_YOL.search(g) and Path(g).name not in GOC_DEGIL]

    def ilk(ad: re.Pattern[str], baslik: re.Pattern[str]) -> str:
        return next((g for g in dosyalar if ad.search(g)), "") or next(
            (g for g in dosyalar if g.lower().endswith(".md") and baslik.search(_metin(kok / g))), ""
        )

    goc_kumesi = set(gocler)
    sema = next((g for g in dosyalar if SEMA_AD.search(g)), "") or next(
        (
            g
            for g in [*(d for d in dosyalar if d.lower().endswith(".sql")), *kod]
            if g not in goc_kumesi and SEMA_KOD.search(_metin(kok / g))
        ),
        "",
    )
    return {
        "sema": sema,
        "gocler": gocler,
        "kopuk": _zincir_kopuklari(kok, gocler),
        "yedek": ilk(VT_YEDEK_AD, VT_YEDEK_BASLIK),
        "geri": ilk(VT_YUKLE_AD, VT_YUKLE_BASLIK),
    }


# --- belge dizini ---


def _belgeler(ayar: Ayar) -> list[Path]:
    kaynak = ayar.ham.get("kaynaklar", {})
    desenler = [str(kaynak.get("planlar", "docs/plans/*.md")), *[str(x) for x in kaynak.get("belgeler", [])]]
    yollar: set[Path] = set()
    for d in desenler:
        yollar.update(p for p in ayar.kok.glob(d) if p.is_file())
    return sorted(yollar)


def _ilk_cumle(satirlar: list[str]) -> str:
    for s in satirlar:
        s = s.strip().lstrip("-*> ").strip()
        if s and not s.startswith(("|", "```", "<!--", "#")):
            m = re.match(r"(.+?[.!?])(\s|$)", s)
            return (m.group(1) if m else s)[:160]
    return ""


def bolumler(metin: str) -> list[dict[str, Any]]:
    satirlar = metin.replace("\r\n", "\n").split("\n")
    basliklar = []
    kod = False
    for i, s in enumerate(satirlar):
        if s.startswith("```"):
            kod = not kod
        elif not kod and (m := re.match(r"^(#{1,6})\s+(.+?)\s*$", s)):
            basliklar.append((i, len(m.group(1)), m.group(2)))
    sonuc = []
    for n, (i, seviye, baslik) in enumerate(basliklar):
        son = len(satirlar) - 1
        for j, sv, _ in basliklar[n + 1 :]:
            if sv <= seviye:
                son = j - 1
                break
        govde = satirlar[i + 1 : son + 1]
        sonuc.append(
            {
                "baslik": baslik,
                "seviye": seviye,
                "bas": i + 1,
                "son": son + 1,
                "ozet": _ilk_cumle(govde),
                "karma": karma("\n".join(govde)),
            }
        )
    return sonuc


def belge_dizini(ayar: Ayar) -> dict[str, Any]:
    """Yalnız karması değişen belgeler yeniden ayrıştırılır. Dönüş: {'dosyalar': {...}, 'yenilenen': n}."""
    yol = onbellek_dizini(ayar) / "belge-dizini.json"
    eski = _oku_json(yol).get("dosyalar", {})
    yeni: dict[str, Any] = {}
    yenilenen = 0
    for p in _belgeler(ayar):
        g = p.relative_to(ayar.kok).as_posix()
        ham = p.read_bytes()
        k = karma(ham)
        if g in eski and eski[g].get("karma") == k:
            yeni[g] = eski[g]
            continue
        yenilenen += 1
        yeni[g] = {"karma": k, "bolumler": bolumler(ham.decode("utf-8", errors="replace"))}
    if not ayar.salt_okuma:
        _yaz_json(yol, {"zaman": olay.simdi(), "dosyalar": yeni})
    return {"dosyalar": yeni, "yenilenen": yenilenen}


# --- sözlük ---

KALIN_RE = re.compile(r"\*\*([^*\n]{2,40})\*\*")
KOD_TERIM_RE = re.compile(r"\b((?:ADR|MADR|R|DEV|OP|PHASE)-\d{2,4})\b")


def sozluk_kur(ayar: Ayar, dizin: dict[str, Any] | None = None) -> dict[str, dict[str, str]]:
    """Kalın terimler (≥ 2 kez) ve ADR / R başlıkları → tek satır tanım + kaynak. Kişinin yazdığı satırlar önce gelir."""
    dizin = dizin or belge_dizini(ayar)
    sayac: dict[str, int] = {}
    tanim: dict[str, dict[str, str]] = {}
    for g, v in dizin["dosyalar"].items():
        try:
            metin = (ayar.kok / g).read_text(encoding="utf-8")
        except OSError:
            continue
        satirlar = metin.split("\n")
        for i, s in enumerate(satirlar):
            for m in KALIN_RE.finditer(s):
                t = m.group(1).strip().rstrip(":")
                if len(t.split()) > 4 or t[0].isdigit():
                    continue
                sayac[t] = sayac.get(t, 0) + 1
                if t not in tanim:
                    cumle = re.sub(r"\*\*", "", s).strip().lstrip("-* ").strip()
                    tanim[t] = {"tanim": cumle[:140], "kaynak": f"{g}:{i + 1}"}
        for b in v["bolumler"]:
            for m in KOD_TERIM_RE.finditer(b["baslik"]):
                if b["seviye"] <= 2 and m.group(1) not in tanim:
                    tanim[m.group(1)] = {"tanim": b["baslik"][:140], "kaynak": f"{g}:{b['bas']}"}
                    sayac[m.group(1)] = 2
    return {t: d for t, d in tanim.items() if sayac.get(t, 0) >= 2}


def sozluk_yaz(ayar: Ayar, terimler: dict[str, dict[str, str]]) -> Path:
    yol = ayar.harita / "Sözlük.md"
    satirlar = [f"- **{t}**: {d['tanim']} ({d['kaynak']})" for t, d in sorted(terimler.items(), key=lambda x: sade(x[0]))][:400]
    blok_yaz(
        yol,
        "sozluk",
        ["## Önerilen terimler (kod üretir)", "", *satirlar],
        ["# Sözlük", "", "Kişinin yazdığı tanımlar bu satırın altına, bloğun dışına: `- **terim**: tanım`.", ""],
    )
    return yol


def sozluk_oku(ayar: Ayar) -> list[tuple[str, str, bool]]:
    """(terim, tanım, kişinin mi)."""
    yol = ayar.harita / "Sözlük.md"
    if not yol.is_file():
        return []
    sonuc = []
    blokta = False
    for s in yol.read_text(encoding="utf-8").splitlines():
        if s.startswith("<!-- yh:sozluk"):
            blokta = True
        elif s.startswith("<!-- /yh:sozluk"):
            blokta = False
        elif m := re.match(r"^- \*\*(.+?)\*\*:\s*(.+)$", s):
            sonuc.append((m.group(1), m.group(2), not blokta))
    return sorted(sonuc, key=lambda x: not x[2])


def nedir(ayar: Ayar, terim: str) -> str:
    t = terim.strip().strip("?").strip()
    for ad, tanim, kisi in sozluk_oku(ayar):
        if sade(ad) == sade(t):
            return f"{ad}: {tanim}" + ("" if kisi else " (önerilen tanım)")
    adaylar = [(kapsama(t, ad), ad, tanim) for ad, tanim, _ in sozluk_oku(ayar)]
    adaylar = sorted((a for a in adaylar if a[0] >= 0.5), key=lambda x: -x[0])
    if adaylar:
        return "\n".join(f"{ad}: {tanim}" for _, ad, tanim in adaylar[:3])
    for g, v in belge_dizini(ayar)["dosyalar"].items():
        for b in v["bolumler"]:
            if sade(t) in sade(b["baslik"]):
                return f"{b['baslik']}: {b['ozet']} ({g}:{b['bas']})"
    return f'"{t}" sözlükte yok (Sözlük.md\'ye ekleyin).'


# --- tarif ---

EYLEM_ESLEME = [
    (r"test", "test"),
    (r"lint|ruff|bicim", "lint"),
    (r"tip|mypy|typecheck", "tip"),
    (r"derle|build|paketle", "build"),
    (r"calistir|baslat|ac|run|dev|start", "calistir"),
    (r"yeniden bas|restart", "yeniden_baslat"),
]


def tarif(ayar: Ayar) -> dict[str, dict[str, str]]:
    """Komut adı → {komut, kaynak, son}. Kaynak: ayar `[tarif]` > geçen doğrulama komutları > profil."""
    sonuc: dict[str, dict[str, str]] = {}
    for ad, k in profil(ayar).get("komutlar", {}).items():
        sonuc[ad] = {"komut": k, "kaynak": "profil", "son": ""}
    for k in olay.oku(ayar.durum_dizini):
        if k.get("olay") == "bitti":
            for komut in k.get("komutlar", []) or []:
                ad = next((e for d, e in EYLEM_ESLEME if re.search(d, sade(komut))), "dogrulama")
                sayi = next((x.get("sayi") for x in k.get("sonuclar") or [] if x.get("komut") == komut), None)
                sonuc[ad] = {
                    "komut": komut,
                    "kaynak": "geçen doğrulama",
                    "son": str(k.get("zaman", ""))[:16],
                    "sayi": "" if sayi is None else str(sayi),
                }
    for ad, komut in dict(ayar.ham.get("tarif", {})).items():
        onceki = sonuc.get(str(ad), {})
        sonuc[str(ad)] = {"komut": str(komut), "kaynak": "ayar", "son": onceki.get("son", ""), "sayi": onceki.get("sayi", "")}
    return sonuc


def tarif_yaz(ayar: Ayar) -> Path:
    t = tarif(ayar)
    yol = ayar.harita / "Tarif.md"
    satirlar = ["| ne | komut | kaynak | son başarılı |", "|---|---|---|---|"]
    for ad, d in sorted(t.items()):
        son = (d["son"] + (" · " + d["sayi"] if d.get("sayi") else "")) if d["son"] else "—"
        satirlar.append(f"| {ad} | `{d['komut']}` | {d['kaynak']} | {son} |")
    blok_yaz(yol, "tarif", satirlar, ["# Tarif", "", "Çalıştır / test / derle komutları. Kişinin notları bloğun dışına.", ""])
    return yol


def nasil(ayar: Ayar, eylem: str) -> str:
    t = tarif(ayar)
    s = sade(eylem)
    for desen, ad in EYLEM_ESLEME:
        if re.search(desen, s) and ad in t:
            d = t[ad]
            return f"{ad}: {d['komut']} ({d['kaynak']}{', son ' + d['son'] if d['son'] else ''})"
    for ad, d in t.items():
        if sade(ad) in s:
            return f"{ad}: {d['komut']} ({d['kaynak']})"
    return f'"{eylem}" için tarif yok (`.yolharitasi.toml` [tarif] ya da Tarif.md).'


# --- ders bağları ---

YOL_RE = re.compile(r"[\w./\\-]+\.(?:py|ts|tsx|js|json|toml|md|ps1|cs|gd|cpp|h)\b")


def ders_baglari(ayar: Ayar) -> dict[str, list[str]]:
    """BEYİN / proje hafıza notlarındaki dosya yolları ve etiketler → not. Not karması değişmedikçe yeniden okunmaz.

    Önbellekte her notun kapsamı da durur (MOT-VRM-7a): BEYİN notu `genel` (yalnız okunur), hafıza dersi ön bilgisindeki
    `kapsam:` (etiketsiz eski ders `belirsiz`). Bakınız `ders_kapsamlari`.
    """
    from . import kalip
    from .hafiza import kural_metni

    kokler = [(p, beyin) for p, beyin in ((ayar.baglayici("beyin"), True), (ayar.baglayici("hafiza"), False)) if p]
    yol = onbellek_dizini(ayar) / "ders-baglari.json"
    eski = _oku_json(yol).get("notlar", {})
    notlar: dict[str, Any] = {}
    for kok, beyin in kokler:
        if not kok.is_dir():
            continue
        for p in kok.rglob("*.md"):
            if p.name in ("MEMORY.md", "00_INDEX.md"):
                continue
            k = karma(p.read_bytes())
            g = str(p)
            if g in eski and eski[g]["karma"] == k and "kapsam" in eski[g]:
                notlar[g] = eski[g]
                continue
            ham = p.read_text(encoding="utf-8", errors="replace")
            metin = ham if beyin else kural_metni(ham)  # P12: hafızada yalnız [soylendi] satırlar kuraldır
            yollar = sorted({m.replace("\\", "/").lstrip("./") for m in YOL_RE.findall(metin)})
            etiket = sorted(set(re.findall(r"(?<![\w&])#([A-Za-zçğıöşü][\w-]+)", metin)))
            kapsam = kalip.GENEL if beyin else kalip.kapsam_ust(kalip.ust_bilgi(ham))
            notlar[g] = {"karma": k, "yollar": yollar[:50], "etiketler": etiket[:20], "kapsam": kapsam}
    _yaz_json(yol, {"zaman": olay.simdi(), "notlar": notlar})
    ters: dict[str, list[str]] = {}
    for g, v in notlar.items():
        for y in v["yollar"]:
            ters.setdefault(y, []).append(g)
        for e in v["etiketler"]:
            ters.setdefault("#" + e, []).append(g)
    return ters


def ders_kapsamlari(ayar: Ayar) -> dict[str, str]:
    """Not yolu → kapsam (proje | süreç | genel-aday | genel | belirsiz); `ders_baglari` önbelleğinden. Yazma yok
    (önbellek dışında); belirsiz ders listede kalır, düşmez."""
    ders_baglari(ayar)
    notlar = _oku_json(onbellek_dizini(ayar) / "ders-baglari.json").get("notlar", {})
    return {g: str(v.get("kapsam", "belirsiz")) for g, v in notlar.items()}


def dersler(ayar: Ayar, dosyalar: list[str], etiketler: list[str] | None = None, sinir: int = 3) -> list[str]:
    ters = ders_baglari(ayar)
    puan: dict[str, int] = {}
    for d in dosyalar:
        d = d.replace("\\", "/").lstrip("./")
        for y, notlar in ters.items():
            if not y.startswith("#") and (y.endswith(d) or d.endswith(y) or Path(y).name == Path(d).name):
                for n in notlar:
                    puan[n] = puan.get(n, 0) + 2
    for e in etiketler or []:
        for n in ters.get("#" + e.lstrip("#"), []):
            puan[n] = puan.get(n, 0) + 1
    return [n for n, _ in sorted(puan.items(), key=lambda x: -x[1])[:sinir]]


# --- oturum maliyeti ---


def maliyet_yaz(ayar: Ayar, bayt: int, oturum: str = "", madde: str = "", sure: float = 0.0, yuzde: int | None = None) -> int:
    """Stop kancası çağırır: bağlam yüzdesi (`yuzde` verilmezse konuşma boyutundan kaba tahmin; eşik ayarda, §18)."""
    if yuzde is None:
        tam = int(ayar.ham.get("devir", {}).get("baglam_bayt", 1_200_000))
        yuzde = min(100, round(100 * bayt / tam)) if tam else 0
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    _yaz_json(ayar.durum_dizini / "baglam.json", {"yuzde": yuzde, "bayt": bayt, "oturum": oturum, "zaman": olay.simdi()})
    onbellek_dizini(ayar).mkdir(parents=True, exist_ok=True)
    kayit = {"zaman": olay.simdi(), "oturum": oturum, "bayt": bayt, "yuzde": yuzde, "madde": madde, "sure": sure}
    with (onbellek_dizini(ayar) / "maliyet.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return yuzde


def maliyet_ozet(ayar: Ayar) -> dict[str, Any]:
    yol = onbellek_dizini(ayar) / "maliyet.jsonl"
    if not yol.is_file():
        return {"oturum": 0}
    # P27: iş satırları (`tur = "is"`) oturum değildir; bozuk satır okumayı düşürmez
    satirlar = [k for k in maliyet_kayitlari(ayar) if k.get("tur") != IS_TURU and "bayt" in k and "zaman" in k]
    son_oturum: dict[str, dict[str, Any]] = {}
    for s in satirlar:
        son_oturum[s.get("oturum") or s["zaman"]] = s
    baytlar = [int(s["bayt"]) for s in son_oturum.values()]
    return {
        "oturum": len(son_oturum),
        "ortalama_bayt": sum(baytlar) // len(baytlar) if baytlar else 0,
        "son": datetime.fromisoformat(satirlar[-1]["zaman"]).isoformat(timespec="minutes") if satirlar else "",
    }


def sablon_oner(kok: Path, sinir: int = 20000) -> tuple[str, str]:
    """Klasör içeriğinden şablon önerisi + gerekçe (§22.3 madde 2, MOT-BAS-15). 3B / donanım puanı = 3B dosya (stl, blend,
    scad, kicad …) + 3B kitaplığı (bpy, trimesh, cadquery …) kullanan kod dosyası; en az 3 ve öbür kod dosyalarından az değilse
    `donanim-3b`, yoksa `yazilim`. Salt okuma."""
    uc_b = kitap = kod = 0
    for p in _dosyalar(kok, sinir):
        uz = p.suffix.lower()
        if uz in UC_B_UZANTI:
            uc_b += 1
        elif uz in DIL_UZANTI:
            kod += 1
            try:
                with p.open(encoding="utf-8", errors="replace") as f:
                    bas = f.read(20000)
            except OSError:
                continue
            if UC_B_KITAPLIK.search(bas):
                kitap += 1
    puan = uc_b + kitap
    if puan >= 3 and puan >= kod - kitap:
        return "donanim-3b", f"3B / donanım: {uc_b} model dosyası, {kitap}/{kod} kod dosyası 3B kitaplığı kullanıyor"
    return "yazilim", f"yazılım: {kod} kod dosyası, 3B işareti {puan}"


# --- iş maliyeti ve bütçe (P27) ---
# `maliyet.jsonl` iki tür satır taşır: Stop kancasının oturum satırı (`bayt`, `yuzde`; eski biçim) ve koşu denemesinin iş
# satırı (`tur = "is"`: motor, model, madde, girdi / çıktı token'ı, süre, TL ücret). Okuyan her işlev öbür türü atlar.

MOTORLAR = ("claude", "opencode", "yerel")
BILINMIYOR = "bilinmiyor"
IS_TURU = "is"
BUTCE_SORU = "Bugünkü bütçe doldu; devam mı, yarın mı?"
BUTCE_DEVAM, BUTCE_YARIN = "Devam", "Yarın"
BUTCE_SORU_TURU = "bitmis_hal"
_YEREL_IZ = ("yerel", "local", "lmstudio", "lm-studio", "ollama", "gguf")


def motor_bul(model: str, motor: str = "") -> str:
    """Verilen motor geçerliyse o; yoksa model adından: `opencode/…` → opencode, yerel iz → yerel, öbürü claude."""
    if motor in MOTORLAR:
        return motor
    m = model.lower()
    if m.startswith("opencode"):
        return "opencode"
    if any(iz in m for iz in _YEREL_IZ):
        return "yerel"
    return "claude"


def _fiyat_cifti(deger: Any) -> tuple[float, float] | None:
    """`{girdi, cikti}` (TL / 1 milyon token) ya da tek sayı (ikisi aynı). Negatif ya da sayı değilse None."""
    if isinstance(deger, bool):
        return None
    if isinstance(deger, int | float):
        return (float(deger), float(deger)) if deger >= 0 else None
    if isinstance(deger, dict):
        g, c = deger.get("girdi"), deger.get("cikti")
        if isinstance(g, int | float) and isinstance(c, int | float) and not isinstance(g, bool) and g >= 0 and c >= 0:
            return float(g), float(c)
    return None


def fiyat_bul(ayar: Ayar, model: str) -> tuple[float, float] | None:
    """`[butce.fiyat]`: önce modelin tam adı, yoksa adda geçen en uzun anahtar (`opus` → `claude-opus-5-5`)."""
    tablo = ayar.ham.get("butce", {}).get("fiyat", {})
    if not isinstance(tablo, dict) or not model:
        return None
    if model in tablo:
        return _fiyat_cifti(tablo[model])
    m = model.lower()
    for anahtar in sorted((str(k) for k in tablo), key=len, reverse=True):
        if anahtar and anahtar.lower() in m:
            return _fiyat_cifti(tablo[anahtar])
    return None


def ucret_hesapla(ayar: Ayar, motor: str, model: str, girdi: int, cikti: int) -> float | str:
    """TL ücret: yerel motor 0; fiyatı ayarda olmayan model `bilinmiyor`."""
    if motor == "yerel":
        return 0.0
    fiyat = fiyat_bul(ayar, model)
    if fiyat is None:
        return BILINMIYOR
    return round((girdi * fiyat[0] + cikti * fiyat[1]) / 1_000_000, 4)


def maliyet_kayitlari(ayar: Ayar) -> list[dict[str, Any]]:
    """`maliyet.jsonl`'nin bütün satırları (iki tür); bozuk ya da sözlük olmayan satır atlanır."""
    yol = onbellek_dizini(ayar) / "maliyet.jsonl"
    if not yol.is_file():
        return []
    sonuc: list[dict[str, Any]] = []
    for s in yol.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict):
            sonuc.append(k)
    return sonuc


def is_maliyeti_yaz(
    ayar: Ayar,
    model: str,
    madde: str,
    girdi: int,
    cikti: int,
    sure: float = 0.0,
    motor: str = "",
    anahtar: str = "",
    zaman: str = "",
) -> dict[str, Any] | None:
    """Koşu denemesinin iş satırını ekler, kaydı döner. Aynı `anahtar`lı satır varsa (aynı deneme iki kez kaydedildi)
    yazmaz, None döner: bütçe iki kez sayılmasın."""
    if anahtar and any(k.get("anahtar") == anahtar for k in maliyet_kayitlari(ayar) if k.get("tur") == IS_TURU):
        return None
    motor = motor_bul(model, motor)
    girdi, cikti = max(0, int(girdi)), max(0, int(cikti))
    kayit: dict[str, Any] = {
        "tur": IS_TURU,
        "zaman": zaman or olay.simdi(),
        "motor": motor,
        "model": model or BILINMIYOR,
        "madde": madde,
        "girdi": girdi,
        "cikti": cikti,
        "sure": round(float(sure), 1),
        "ucret": ucret_hesapla(ayar, motor, model, girdi, cikti),
    }
    if anahtar:
        kayit["anahtar"] = anahtar
    onbellek_dizini(ayar).mkdir(parents=True, exist_ok=True)
    with (onbellek_dizini(ayar) / "maliyet.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit


def _yerel_gun(zaman: Any) -> str:
    """Kaydın yerel takvim günü (`YYYY-AA-GG`); okunamazsa boş."""
    try:
        z = datetime.fromisoformat(str(zaman))
    except ValueError:
        return ""
    return (z.astimezone() if z.tzinfo else z).date().isoformat()


def _is_kayitlari(ayar: Ayar) -> list[dict[str, Any]]:
    return [k for k in maliyet_kayitlari(ayar) if k.get("tur") == IS_TURU and _yerel_gun(k.get("zaman"))]


def _tl(k: dict[str, Any]) -> float | None:
    u = k.get("ucret")
    return float(u) if isinstance(u, int | float) and not isinstance(u, bool) else None


def _topla(kayitlar: list[dict[str, Any]]) -> dict[str, Any]:
    tl = [_tl(k) for k in kayitlar]
    girdi = sum(int(k.get("girdi") or 0) for k in kayitlar)
    cikti = sum(int(k.get("cikti") or 0) for k in kayitlar)
    return {
        "is": len(kayitlar),
        "girdi": girdi,
        "cikti": cikti,
        "token": girdi + cikti,
        "tl": round(sum(t for t in tl if t is not None), 2),
        "bilinmiyor": sum(1 for t in tl if t is None),
    }


def maliyet_raporu(ayar: Ayar, gun: int = 7, bugun: str = "") -> dict[str, Any]:
    """Son `gun` günün (bugün dahil) iş satırları: toplam, gün ve motor bazında döküm, en pahalı 5 iş (madde başına
    denemeler toplanır; sıra TL, eşitlikte token). Eski oturum satırları sayılır ama toplama girmez."""
    from datetime import date, timedelta

    if gun < 1:
        raise YhHata("maliyet: --gun en az 1")
    son = date.fromisoformat(bugun) if bugun else datetime.now().astimezone().date()
    bas = son - timedelta(days=gun - 1)
    hepsi = maliyet_kayitlari(ayar)
    secili = [k for k in _is_kayitlari(ayar) if bas.isoformat() <= _yerel_gun(k.get("zaman")) <= son.isoformat()]
    gunler = [
        {"tarih": t, **_topla([k for k in secili if _yerel_gun(k.get("zaman")) == t])}
        for t in ((bas + timedelta(days=i)).isoformat() for i in range(gun))
    ]
    motorlar = [
        {"motor": mt, **_topla([k for k in secili if k.get("motor") == mt])}
        for mt in sorted({str(k.get("motor") or "claude") for k in secili})
    ]
    isler: dict[str, list[dict[str, Any]]] = {}
    for k in secili:
        isler.setdefault(str(k.get("madde") or "-"), []).append(k)
    pahali = []
    for madde, ks in isler.items():
        t = _topla(ks)
        pahali.append(
            {
                "madde": madde,
                "motor": ", ".join(sorted({str(k.get("motor")) for k in ks})),
                "model": ", ".join(sorted({str(k.get("model")) for k in ks})),
                "deneme": t["is"],
                "token": t["token"],
                "tl": t["tl"],
                "bilinmiyor": t["bilinmiyor"],
            }
        )
    pahali.sort(key=lambda p: (-p["tl"], -p["token"], p["madde"]))
    return {
        "gun": gun,
        "bas": bas.isoformat(),
        "son": son.isoformat(),
        "toplam": _topla(secili),
        "gunler": gunler,
        "motorlar": motorlar,
        "en_pahali": pahali[:5],
        "eski_kayit": sum(1 for k in hepsi if k.get("tur") != IS_TURU),
    }


def _tl_metni(t: float) -> str:
    return f"{t:,.2f}".replace(",", " ").replace(".", ",") + " TL"


def _token_metni(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def maliyet_metni(r: dict[str, Any]) -> str:
    """`yh maliyet` metni: toplam, günler, motorlar, en pahalı işler."""
    def satir(ad: str, t: dict[str, Any]) -> str:
        ek = f" (+{t['bilinmiyor']} iş fiyatı bilinmiyor)" if t["bilinmiyor"] else ""
        return f"{ad}: {t['is']} iş · {_token_metni(t['token'])} token · {_tl_metni(t['tl'])}{ek}"

    st = [f"maliyet {r['bas']} – {r['son']} ({r['gun']} gün)", satir("toplam", r["toplam"])]
    if not r["toplam"]["is"]:
        st.append("bu aralıkta iş kaydı yok")
    else:
        st.append("günler:")
        st += [f"  {satir(g['tarih'], g)}" for g in r["gunler"] if g["is"]]
        st.append("motorlar:")
        st += [f"  {satir(m['motor'], m)}" for m in r["motorlar"]]
        st.append("en pahalı işler:")
        for i, p in enumerate(r["en_pahali"], 1):
            tl = _tl_metni(p["tl"]) + (" + bilinmeyen" if p["bilinmiyor"] else "")
            st.append(f"  {i}. {p['madde']} · {p['motor']} · {p['deneme']} deneme · {_token_metni(p['token'])} token · {tl}")
    if r["eski_kayit"]:
        st.append(f"eski oturum kaydı: {r['eski_kayit']} (token / ücret taşımaz, toplama girmez)")
    return "\n".join(st)


def gunluk_harcama(ayar: Ayar, gun: str) -> dict[str, Any]:
    """`gun` (`YYYY-AA-GG`) için iş satırlarının toplamı."""
    return _topla([k for k in _is_kayitlari(ayar) if _yerel_gun(k.get("zaman")) == gun])


def _butce_sinirlari(ayar: Ayar) -> tuple[float | None, int | None]:
    b = ayar.ham.get("butce", {})
    if not isinstance(b, dict):
        return None, None
    tl, tok = b.get("gunluk_tl"), b.get("gunluk_token")
    tl_s = float(tl) if isinstance(tl, int | float) and not isinstance(tl, bool) and tl > 0 else None
    tok_s = int(tok) if isinstance(tok, int) and not isinstance(tok, bool) and tok > 0 else None
    return tl_s, tok_s


def _butce_sorulari(ayar: Ayar) -> list[dict[str, Any]]:
    from . import kutu

    kok = str(ayar.kok.resolve()).lower()
    return [k for k in kutu.oku() if k.get("soru") == BUTCE_SORU and str(Path(str(k.get("kok", ""))).resolve()).lower() == kok]


def butce_kapisi(ayar: Ayar, bugun: str = "") -> str | None:
    """Günlük bütçe (`[butce] gunluk_tl` / `gunluk_token`) doldu mu. Ayar yoksa hep None (davranış aynı). Dolduysa ve
    kişi bugün "Devam" demediyse neden metni döner (koşu yeni iş başlatmaz); kutuya günde en çok bir soru düşer."""
    from . import kutu

    tl_s, tok_s = _butce_sinirlari(ayar)
    if tl_s is None and tok_s is None:
        return None
    gun = bugun or datetime.now().astimezone().date().isoformat()
    h = gunluk_harcama(ayar, gun)
    asim = []
    if tl_s is not None and h["tl"] >= tl_s:
        asim.append(f"{_tl_metni(h['tl'])} / {_tl_metni(tl_s)}")
    if tok_s is not None and h["token"] >= tok_s:
        asim.append(f"{_token_metni(h['token'])} / {_token_metni(tok_s)} token")
    if not asim:
        return None
    sorular = _butce_sorulari(ayar)
    if any(
        k.get("durum") == kutu.DURUM_KAPANDI and k.get("cevap") == BUTCE_DEVAM and _yerel_gun(k.get("zaman")) == gun
        for k in sorular
    ):
        return None  # bugünün sorusuna "Devam" dendi (dünkü soruya bugün verilen cevap yalnız dünü açar)
    bugunku = [k for k in sorular if _yerel_gun(k.get("zaman")) == gun or k.get("durum") == kutu.DURUM_BEKLIYOR]
    if bugunku:
        soru = bugunku[-1]
    else:
        soru = kutu.ekle(
            ayar.ad, ayar.kok, BUTCE_SORU, [BUTCE_DEVAM, BUTCE_YARIN], BUTCE_YARIN, ajan="yh kos", serbest=False,
            tur=BUTCE_SORU_TURU,
        )
    return f"bütçe: bugünkü bütçe doldu ({'; '.join(asim)}); yeni iş başlamaz · kutu {soru['kimlik']}: {BUTCE_SORU}"

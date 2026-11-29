"""Toplama envanteri, ölü kod (MOT-BAS-31c, F-0027): Python için vulture, JS / TS için knip.

Salt okuma: araçlar yalnız kodu okur; kod değişmez, silinmez (tek yazılan yh'nin `_durum/toplama.json`'u, `yaz`).
Araç yoksa (uvx / npx) çalışmaz, kurmaz: Türkçe kurulum adımı söyler (30b). Ağdan indirme `uvx` / `npx` ilk çalışmasında olur:
bu yüzden komut kişi isteğiyle çalışır, kendiliğinden değil.

Bulgular dosya başına gruplanır; kalem = dosya (kararlı no: yoldan). Ölü kod kişi onayı olmadan silinmez (F-0027).
`calistir` sınama için değiştirilebilir: (argüman listesi, çalışma klasörü) → (çıkış kodu, stdout).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata
from .toplama_git import DOSYA_SINIRI, kalem_no

TUR = "olu_kod"
ZAMAN_ASIMI = 600  # saniye; bir araç bundan uzun sürerse bulgu yerine uyarı
ATLA: frozenset[str] = frozenset(
    {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", ".ruff_cache", "dist", "build"}
)
_VULTURE = re.compile(r"^(?P<dosya>.+?):(?P<satir>\d+): (?P<ne>.+?) \((?P<guven>\d+)% confidence\)\s*$")
_NE_TR = {
    "unused function": "kullanılmayan işlev",
    "unused class": "kullanılmayan sınıf",
    "unused method": "kullanılmayan yöntem",
    "unused variable": "kullanılmayan değişken",
    "unused import": "kullanılmayan içe aktarma",
    "unused attribute": "kullanılmayan öznitelik",
    "unused property": "kullanılmayan özellik",
    "unreachable code": "erişilemeyen kod",
    "unsatisfiable": "hiç sağlanmayan koşul",
}

Calistir = Callable[[list[str], Path], tuple[int, str]]


def _calistir(argv: list[str], cwd: Path) -> tuple[int, str]:
    try:
        r = subprocess.run(
            argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False, timeout=ZAMAN_ASIMI
        )
    except subprocess.TimeoutExpired:
        return 124, ""
    return r.returncode, r.stdout


def _dosyalar_var(kok: Path, uzantilar: tuple[str, ...]) -> bool:
    for _ust, dizinler, dosyalar in os.walk(kok):
        dizinler[:] = [d for d in dizinler if d not in ATLA]
        if any(f.endswith(uzantilar) for f in dosyalar):
            return True
    return False


def vulture_oku(cikti: str, kok: Path) -> list[dict[str, Any]]:
    """vulture satırları → [{dosya, satir, tur, ad, guven}]. Yol kökten göreli, `/` ayraçlı."""
    bulgular: list[dict[str, Any]] = []
    for satir in cikti.splitlines():
        m = _VULTURE.match(satir.strip())
        if not m:
            continue
        ne = m["ne"]
        tur, _, ad = ne.partition(" '")
        ad = ad.rstrip("'")
        yol = Path(m["dosya"])
        try:
            goreli = yol.relative_to(kok).as_posix() if yol.is_absolute() else yol.as_posix()
        except ValueError:
            goreli = yol.as_posix()
        bulgular.append(
            {"dosya": goreli.removeprefix("./"), "satir": int(m["satir"]), "tur": _NE_TR.get(tur, tur), "ad": ad or tur,
             "guven": int(m["guven"]), "arac": "vulture"}
        )
    return bulgular


def knip_oku(cikti: str) -> list[dict[str, Any]]:
    """knip `--reporter json` çıktısı → bulgu listesi (kullanılmayan dosya, dışa aktarım, tür, bağımlılık)."""
    try:
        veri = json.loads(cikti)
    except ValueError:
        return []
    bulgular: list[dict[str, Any]] = []
    if not isinstance(veri, dict):
        return bulgular
    for f in veri.get("files") or []:
        if isinstance(f, str):
            bulgular.append(
                {"dosya": f.replace("\\", "/"), "satir": 0, "tur": "kullanılmayan dosya", "ad": f, "guven": 100, "arac": "knip"}
            )
    eslem = (
        ("exports", "kullanılmayan dışa aktarım"),
        ("types", "kullanılmayan tür"),
        ("dependencies", "kullanılmayan bağımlılık"),
        ("devDependencies", "kullanılmayan geliştirme bağımlılığı"),
        ("unlisted", "package.json'da olmayan bağımlılık"),
    )
    for kayit in veri.get("issues") or []:
        if not isinstance(kayit, dict):
            continue
        dosya = str(kayit.get("file", "")).replace("\\", "/")
        for anahtar, tur in eslem:
            for o in kayit.get(anahtar) or []:
                if isinstance(o, dict):
                    bulgular.append(
                        {"dosya": dosya, "satir": int(o.get("line") or 0), "tur": tur, "ad": str(o.get("name", "")),
                         "guven": 100, "arac": "knip"}
                    )
    return bulgular


def envanter(
    ayar: Ayar,
    calistir: Calistir = _calistir,
    bul: Callable[[str], str | None] = shutil.which,
    guven: int = 80,
) -> dict[str, Any]:
    """Salt okuma ölü kod envanteri. {"bulgular": [...], "araclar": [{ad, durum, not}]}.

    Durum: calisti | yok (araç eksik, kurulum adımı `not`ta) | gerekmez (o dilde dosya yok) | hata (araç çıkış kodu ile düştü).
    """
    kok = ayar.kok
    if not kok.is_dir():
        raise YhHata(f"klasör yok: {kok}")
    bulgular: list[dict[str, Any]] = []
    araclar: list[dict[str, str]] = []

    if not _dosyalar_var(kok, (".py",)):
        araclar.append({"ad": "vulture", "durum": "gerekmez", "not": "Python dosyası yok"})
    elif not bul("uvx"):
        araclar.append({"ad": "vulture", "durum": "yok", "not": "uvx yok: `winget install astral-sh.uv` ile kurulur; kurmadım"})
    else:
        rc, c = calistir(["uvx", "vulture", ".", f"--min-confidence={guven}", "--exclude", ",".join(sorted(ATLA))], kok)
        # vulture: 0 temiz, 3 bulgu var; öteki kodlar araç hatası
        if rc in (0, 3):
            b = vulture_oku(c, kok)
            bulgular += b
            araclar.append({"ad": "vulture", "durum": "calisti", "not": f"{len(b)} bulgu"})
        else:
            araclar.append({"ad": "vulture", "durum": "hata", "not": f"çıkış kodu {rc}"})

    if not (kok / "package.json").is_file():
        araclar.append({"ad": "knip", "durum": "gerekmez", "not": "package.json yok (JS / TS projesi değil)"})
    elif not bul("npx"):
        araclar.append({"ad": "knip", "durum": "yok", "not": "npx yok: `winget install OpenJS.NodeJS.LTS` ile kurulur; kurmadım"})
    else:
        rc, c = calistir(["npx", "knip", "--reporter", "json", "--no-progress"], kok)
        # knip: 0 temiz, 1 bulgu var
        if rc in (0, 1) and (not c.strip() or c.lstrip().startswith("{")):
            b = knip_oku(c)
            bulgular += b
            araclar.append({"ad": "knip", "durum": "calisti", "not": f"{len(b)} bulgu"})
        else:
            araclar.append({"ad": "knip", "durum": "hata", "not": f"çıkış kodu {rc}"})
    return {"bulgular": bulgular, "araclar": araclar}


def kalemler(env: dict[str, Any]) -> list[dict[str, Any]]:
    """Panel kalemleri: dosya başına bir kalem. Öneri boş: kalem başına öneri MOT-BAS-33a'nın işi."""
    gruplar: dict[str, list[dict[str, Any]]] = {}
    for b in env["bulgular"]:
        gruplar.setdefault(b["dosya"], []).append(b)
    sonuc = []
    for dosya in sorted(gruplar):
        g = sorted(gruplar[dosya], key=lambda x: (x["satir"], x["ad"]))
        tur_say: dict[str, int] = {}
        for x in g:
            tur_say[x["tur"]] = tur_say.get(x["tur"], 0) + 1
        ozet = f"{len(g)} ölü kod bulgusu: " + ", ".join(f"{n} {t}" for t, n in sorted(tur_say.items()))
        sonuc.append(
            {
                "id": kalem_no("ok", dosya),
                "tur": TUR,
                "ad": dosya,
                "ozet": ozet,
                "oneri": "",
                "neden": "",
                "ayrinti": {"dosya": dosya, "sayi": len(g), "bulgular": g[:DOSYA_SINIRI]},
            }
        )
    return sonuc


def yaz(ayar: Ayar, env: dict[str, Any], uretildi: str) -> Path:
    """`_durum/toplama.json`'a yalnız ölü kod türünü yazar; öteki türlerin sayı ve kalemi kalır."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama envanteri yazılmaz")
    from . import toplama

    yol = toplama.veri_yolu(ayar)
    eski = toplama._json(yol)
    eski = eski if isinstance(eski, dict) else {}
    e = eski.get("envanter")
    say = dict(e) if isinstance(e, dict) else {}
    kal_yeni = kalemler(env)
    say[TUR] = len(kal_yeni)
    kal = [x for x in eski.get("kalemler") or [] if isinstance(x, dict) and x.get("tur") != TUR]
    veri = dict(eski)
    veri.update({"uretildi": uretildi, "envanter": say, "kalemler": kal + kal_yeni})
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)
    return yol


def metin(env: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet; eksik araç varsa onu da söyler."""
    k = kalemler(env)
    s = [f"{len(env['bulgular'])} ölü kod bulgusu, {len(k)} dosyada"]
    s += [f"- {x['ad']}: {x['ozet']}" for x in k]
    for a in env["araclar"]:
        if a["durum"] != "calisti":
            s.append(f"{a['ad']}: {a['durum']} — {a['not']}")
    return "\n".join(s)

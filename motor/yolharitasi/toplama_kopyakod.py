"""Toplama envanteri, kopya kod (MOT-BAS-31d, F-0027): jscpd ile kopyala yapıştır kümeleri.

Salt okuma: jscpd yalnız kodu okur; raporunu proje dışında geçici klasöre yazar, kod değişmez
(tek yazılan `_durum/toplama.json`).
Araç yoksa (npx) çalışmaz, kurmaz: Türkçe kurulum adımı söyler (30b).
İlk `npx` çalışması indirme yapar: komut kişi isteğiyle çalışır.

Aynı parça (jscpd `fragment`, boşluktan arınmış karma) bir küme olur; kalem = küme.
Kopya kod kişi onayı olmadan silinmez (F-0027).
`calistir` sınama için değiştirilebilir: (argüman listesi, çalışma klasörü) → (çıkış kodu, stdout).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata
from .toplama_git import DOSYA_SINIRI, kalem_no
from .toplama_olu import ATLA, Calistir, _calistir

TUR = "kopya_kod"
MIN_SATIR = 8
MIN_TOKEN = 70
UZANTILAR: tuple[str, ...] = (
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".c", ".cpp", ".cs", ".rb", ".php",
)


def _kod_var(kok: Path) -> bool:
    for _ust, dizinler, dosyalar in os.walk(kok):
        dizinler[:] = [d for d in dizinler if d not in ATLA]
        if any(f.endswith(UZANTILAR) for f in dosyalar):
            return True
    return False


def _goreli(ad: str, kok: Path) -> str:
    yol = Path(ad)
    try:
        g = yol.relative_to(kok).as_posix() if yol.is_absolute() else yol.as_posix()
    except ValueError:
        g = yol.as_posix()
    return g.removeprefix("./")


def rapor_oku(metin_: str, kok: Path) -> list[dict[str, Any]]:
    """jscpd `jscpd-report.json` → kümeler [{anahtar, satir, token, bicim, yerler: [{dosya, bas, son}]}].

    Aynı parçayı gösteren çiftler tek kümede birleşir. Bozuk rapor boş döner.
    """
    try:
        veri = json.loads(metin_)
    except ValueError:
        return []
    if not isinstance(veri, dict):
        return []
    kume: dict[str, dict[str, Any]] = {}
    for d in veri.get("duplicates") or []:
        if not isinstance(d, dict):
            continue
        parca = re.sub(r"\s+", " ", str(d.get("fragment", ""))).strip()
        ham = parca or json.dumps(d, sort_keys=True, default=str)
        anahtar = hashlib.sha1(ham.encode("utf-8")).hexdigest()[:12]
        k = kume.setdefault(
            anahtar,
            {
                "anahtar": anahtar,
                "satir": int(d.get("lines") or 0),
                "token": int(d.get("tokens") or 0),
                "bicim": str(d.get("format", "")),
                "yerler": {},
            },
        )
        for alan in ("firstFile", "secondFile"):
            f = d.get(alan)
            if not isinstance(f, dict) or not f.get("name"):
                continue
            dosya = _goreli(str(f["name"]), kok)
            bas = int(f.get("start") or (f.get("startLoc") or {}).get("line") or 0)
            son = int(f.get("end") or (f.get("endLoc") or {}).get("line") or bas)
            k["yerler"][(dosya, bas)] = {"dosya": dosya, "bas": bas, "son": son}
    sonuc = []
    for k in kume.values():
        k["yerler"] = sorted(k["yerler"].values(), key=lambda y: (y["dosya"], y["bas"]))
        if len(k["yerler"]) >= 2:
            sonuc.append(k)
    return sorted(sonuc, key=lambda k: (-k["satir"] * len(k["yerler"]), k["anahtar"]))


def envanter(
    ayar: Ayar,
    calistir: Calistir = _calistir,
    bul: Callable[[str], str | None] = shutil.which,
    min_satir: int = MIN_SATIR,
    min_token: int = MIN_TOKEN,
) -> dict[str, Any]:
    """Salt okuma kopya kod envanteri. {"kumeler": [...], "araclar": [{ad, durum, not}]}.

    Durum: calisti | yok (npx eksik, kurulum adımı `not`ta) | gerekmez (kod dosyası yok) | hata (araç düştü ya da rapor yok).
    """
    kok = ayar.kok
    if not kok.is_dir():
        raise YhHata(f"klasör yok: {kok}")
    if not _kod_var(kok):
        return {"kumeler": [], "araclar": [{"ad": "jscpd", "durum": "gerekmez", "not": "kod dosyası yok"}]}
    if not bul("npx"):
        yok = "npx yok: `winget install OpenJS.NodeJS.LTS` ile kurulur; kurmadım"
        return {"kumeler": [], "araclar": [{"ad": "jscpd", "durum": "yok", "not": yok}]}
    with tempfile.TemporaryDirectory(prefix="yh-jscpd-") as cikti:
        argv = [
            "npx", "jscpd", ".", "--reporters", "json", "--output", cikti, "--silent", "--gitignore",
            "--min-lines", str(min_satir), "--min-tokens", str(min_token),
            "--ignore", ",".join(f"**/{d}/**" for d in sorted(ATLA)),
        ]
        rc, _ = calistir(argv, kok)
        rapor = Path(cikti) / "jscpd-report.json"
        if rc != 0 or not rapor.is_file():
            ne = "var" if rapor.is_file() else "yok"
            hata = {"ad": "jscpd", "durum": "hata", "not": f"çıkış kodu {rc}, rapor {ne}"}
            return {"kumeler": [], "araclar": [hata]}
        kumeler = rapor_oku(rapor.read_text(encoding="utf-8", errors="replace"), kok)
    return {"kumeler": kumeler, "araclar": [{"ad": "jscpd", "durum": "calisti", "not": f"{len(kumeler)} küme"}]}


def kalemler(env: dict[str, Any]) -> list[dict[str, Any]]:
    """Panel kalemleri: küme başına bir kalem. Öneri boş: kalem başına öneri MOT-BAS-33a'nın işi."""
    sonuc = []
    for k in env["kumeler"]:
        yerler = k["yerler"]
        ilk = yerler[0]
        dosyalar = sorted({y["dosya"] for y in yerler})
        sonuc.append(
            {
                "id": kalem_no("kk", k["anahtar"]),
                "tur": TUR,
                "ad": f"{ilk['dosya']}:{ilk['bas']}",
                "ozet": f"{k['satir']} satırlık parça {len(yerler)} yerde, {len(dosyalar)} dosyada",
                "oneri": "",
                "neden": "",
                "ayrinti": {
                    "satir": k["satir"],
                    "token": k["token"],
                    "bicim": k["bicim"],
                    "sayi": len(yerler),
                    "yerler": yerler[:DOSYA_SINIRI],
                },
            }
        )
    return sonuc


def yaz(ayar: Ayar, env: dict[str, Any], uretildi: str) -> Path:
    """`_durum/toplama.json`'a yalnız kopya kod türünü yazar; öteki türlerin sayı ve kalemi kalır."""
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
    s = [f"{len(k)} kopya kod kümesi"]
    s += [f"- {x['ad']}: {x['ozet']}" for x in k]
    for a in env["araclar"]:
        if a["durum"] != "calisti":
            s.append(f"{a['ad']}: {a['durum']} — {a['not']}")
    return "\n".join(s)

"""Toplama envanteri, kopya ve yedek klasörler (MOT-BAS-31b, F-0027).

Salt okuma: dosya ağacı gezilir, dosyalar okunup karması (sha1) alınır; hiçbir şey yazılmaz, silinmez (tek yazılan yh'nin
kendi `_durum/toplama.json`'u, `yaz`; okuma kipinde o da yok).

Aday klasör: adı kopya / yedek desenine uyan (yedek, backup, bak, old, eski, kopya, copy, `(1)`, `.orig`, tarih sonekli...).
Her adayın her dosyası ana kodla (adayın dışındaki dosyalar) karşılaştırılır:
  - aynı: ana kodda aynı yolda, aynı karmada dosya var ya da aynı karmalı dosya başka yerde var (kayıpsız atılabilir)
  - farklı: ana kodda aynı yolda dosya var ama içerik başka (kişi bakmalı: yeni olan hangisi)
  - yok: ana kodda ne aynı yol ne aynı karma var (yalnız burada duran iş: kaybolmamalı)
İç içe aday yalnız en dıştaki sayılır. Kalem no'su klasör yolundan kararlı (onay yeniden taramada kalır).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .envanter import _junction_mi
from .hata import YhHata
from .toplama_git import DOSYA_SINIRI, kalem_no

TUR = "kopya_klasor"
# Hiç girilmeyen klasörler: sürüm denetimi, bağımlılık, önbellek.
ATLA: frozenset[str] = frozenset(
    {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", ".ruff_cache", ".pytest_cache", ".tox", ".idea"}
)
KARMA_SINIRI = 20 * 1024 * 1024  # bundan büyük dosyanın karması alınmaz: boyuta bakılır
DOSYA_TAVANI = 50_000  # tarama üst sınırı; aşılırsa `kesildi` işaretlenir

_AD_DESENI = re.compile(
    r"""(?ix)
    (?:^|[\s._()\-])(?:yedek|backup|bak|bkp|old|eski|kopya|copy|orig|arsiv|archive|tmp-?kopya)(?:$|[\s._()\-\d])
    | \(\d+\)$                 # "klasor (1)"
    | \s-\s(?:copy|kopya)\b    # "klasor - Copy"
    | [._-](?:v?\d+|\d{4}-?\d{2}-?\d{2}(?:[-_]?\d+)?)$   # "_v2", "_20261120"
    | ~$
    """
)
_SONEK = re.compile(
    r"""(?ix)
    (?:[\s._()\-]*(?:yedek|backup|bak|bkp|old|eski|kopya|copy|orig|arsiv|archive)[\s._()\-\d]*
      | \s*\(\d+\)
      | \s-\s(?:copy|kopya)
      | [._-](?:v?\d+|\d{4}-?\d{2}-?\d{2}(?:[-_]?\d+)?)
      | ~)$
    """
)


def ad_uygun(ad: str) -> bool:
    """Klasör adı kopya / yedek desenine uyuyor mu."""
    return bool(_AD_DESENI.search(ad))


def temel_ad(ad: str) -> str:
    """Kopya adından olası özgün adı çıkarır (`src_yedek` → `src`); sonek yoksa adın kendisi."""
    t = _SONEK.sub("", ad).strip(" ._-")
    return t or ad


def _karma(yol: Path) -> str | None:
    try:
        if yol.stat().st_size > KARMA_SINIRI:
            return f"boyut:{yol.stat().st_size}"
        h = hashlib.sha1()
        with yol.open("rb") as f:
            for blok in iter(lambda: f.read(1 << 20), b""):
                h.update(blok)
        return h.hexdigest()
    except OSError:
        return None


def _gez(kok: Path, atla_yollar: frozenset[Path]) -> Iterator[tuple[Path, list[str], list[str]]]:
    """`os.walk`, ama atlanan klasörlere, junction ve sembolik bağlara inmez (`os.walk` junction'ı izler)."""
    for ust, dizinler, dosyalar in os.walk(kok):
        up = Path(ust)
        dizinler[:] = sorted(d for d in dizinler if d not in ATLA and (up / d) not in atla_yollar and not _junction_mi(up / d))
        yield up, dizinler, sorted(dosyalar)


def _adaylar(kok: Path, atla_yollar: frozenset[Path]) -> list[Path]:
    """Ad deseni uyan en dıştaki klasörler; bulununca içine inilmez."""
    bulunan: list[Path] = []
    for ust, dizinler, _ in _gez(kok, atla_yollar):
        kalan = []
        for d in dizinler:
            if ad_uygun(d):
                bulunan.append(ust / d)
            else:
                kalan.append(d)
        dizinler[:] = kalan
    return bulunan


def _dosya_haritasi(kok: Path, disla: list[Path], atla_yollar: frozenset[Path], tavan: int) -> tuple[dict[str, str | None], bool]:
    """Ana kod: adayların dışındaki dosyalar. {kökten göreli yol: karma}. Ikinci değer: tavana takıldı mı."""
    harita: dict[str, str | None] = {}
    for ust, dizinler, dosyalar in _gez(kok, atla_yollar):
        dizinler[:] = [d for d in dizinler if (ust / d) not in disla]
        for f in dosyalar:
            if len(harita) >= tavan:
                return harita, True
            harita[(ust / f).relative_to(kok).as_posix()] = None  # karma gerektiğinde alınır
    return harita, False


def _tara_aday(kok: Path, aday: Path, ana: dict[str, str | None], karmalar: dict[str, set[str]], on: Path) -> dict[str, Any]:
    """Tek adayın dosyalarını ana kodla karşılaştırır."""
    ust_goreli = aday.parent.relative_to(kok).as_posix()
    ust_goreli = "" if ust_goreli == "." else ust_goreli
    temel = temel_ad(aday.name)
    aynilar: list[str] = []
    farklilar: list[str] = []
    yoklar: list[str] = []
    boyut = 0
    for ust, _, dosyalar in _gez(aday, frozenset()):
        for f in dosyalar:
            yol = ust / f
            goreli = yol.relative_to(aday).as_posix()
            with contextlib.suppress(OSError):
                boyut += yol.stat().st_size
            kar = _karma(yol)
            # Ana koddaki olası karşılıklar: kardeş özgün klasör, aynı üst klasör, kök.
            karsilik = [
                p
                for p in dict.fromkeys(
                    [
                        "/".join(x for x in (ust_goreli, temel, goreli) if x) if temel != aday.name else "",
                        "/".join(x for x in (ust_goreli, goreli) if x),
                        goreli,
                    ]
                )
                if p and p in ana
            ]
            durum = "yok"
            if kar is not None and kar in karmalar.get("*", set()):
                durum = "ayni"
            for p in karsilik:
                pk = _onbellek_karma(kok, p, ana)
                if pk is not None and pk == kar:
                    durum = "ayni"
                    break
                if durum == "yok":
                    durum = "farkli"
            gor = yol.relative_to(on).as_posix()
            {"ayni": aynilar, "farkli": farklilar, "yok": yoklar}[durum].append(gor)
    return {
        "yol": aday.relative_to(kok).as_posix(),
        "dosya_sayisi": len(aynilar) + len(farklilar) + len(yoklar),
        "ayni": len(aynilar),
        "farkli": len(farklilar),
        "yok": len(yoklar),
        "farkli_dosyalar": farklilar[:DOSYA_SINIRI],
        "yok_dosyalar": yoklar[:DOSYA_SINIRI],
        "boyut": boyut,
        "ozgun": temel if temel != aday.name else "",
    }


def _onbellek_karma(kok: Path, goreli: str, ana: dict[str, str | None]) -> str | None:
    k = ana.get(goreli)
    if k is None:
        k = _karma(kok / goreli)
        ana[goreli] = k
    return k


def envanter(ayar: Ayar) -> dict[str, Any]:
    """Salt okuma kopya / yedek klasör envanteri. {"kopya": [...], "kesildi": bool}."""
    kok = ayar.kok
    if not kok.is_dir():
        raise YhHata(f"klasör yok: {kok}")
    atla_yollar = frozenset({ayar.durum_dizini})
    adaylar = _adaylar(kok, atla_yollar)
    ana, kesildi = _dosya_haritasi(kok, adaylar, atla_yollar, DOSYA_TAVANI)
    # Karma → ana kodda var mı: yalnız adaylarda gerçekten kullanılırsa pahalı; adayın dosya karmaları önce toplanır.
    karmalar: dict[str, set[str]] = {"*": set()}
    if adaylar:
        gerekli: set[str] = set()
        for a in adaylar:
            for ust, _, dosyalar in _gez(a, frozenset()):
                for f in dosyalar:
                    k = _karma(ust / f)
                    if k:
                        gerekli.add(k)
        for goreli in ana:
            k = _onbellek_karma(kok, goreli, ana)
            if k and k in gerekli:
                karmalar["*"].add(k)
    kopya = [_tara_aday(kok, a, ana, karmalar, a) for a in adaylar]
    return {"kopya": kopya, "kesildi": kesildi}


def _boyut_metni(b: int) -> str:
    return f"{b / 1048576:.1f} MB" if b >= 1048576 else f"{max(1, b // 1024) if b else 0} KB"


def _ozet(k: dict[str, Any]) -> str:
    p = [f"{k['dosya_sayisi']} dosya", f"{k['ayni']} ana kodda aynı"]
    if k["farkli"]:
        p.append(f"{k['farkli']} farklı")
    if k["yok"]:
        p.append(f"{k['yok']} ana kodda yok")
    p.append(_boyut_metni(k["boyut"]))
    if not k["dosya_sayisi"]:
        return "boş klasör"
    if not k["farkli"] and not k["yok"]:
        p.append("tamamı ana kodda: kayıpsız atılabilir")
    return ", ".join(p)


def kalemler(env: dict[str, Any]) -> list[dict[str, Any]]:
    """Panel kalemleri (TASARIM §28 sözleşmesi). Öneri boş: kalem başına öneri MOT-BAS-33a'nın işi."""
    return [
        {
            "id": kalem_no("kk", k["yol"]),
            "tur": TUR,
            "ad": k["yol"],
            "ozet": _ozet(k),
            "oneri": "",
            "neden": "",
            "ayrinti": k,
        }
        for k in env["kopya"]
    ]


def yaz(ayar: Ayar, env: dict[str, Any], uretildi: str) -> Path:
    """`_durum/toplama.json`'a yalnız kopya klasör türünü yazar; öteki türlerin sayı ve kalemi kalır."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama envanteri yazılmaz")
    from . import toplama

    yol = toplama.veri_yolu(ayar)
    eski = toplama._json(yol)
    eski = eski if isinstance(eski, dict) else {}
    e = eski.get("envanter")
    say = dict(e) if isinstance(e, dict) else {}
    say[TUR] = len(env["kopya"])
    kal = [x for x in eski.get("kalemler") or [] if isinstance(x, dict) and x.get("tur") != TUR]
    veri = dict(eski)
    veri.update({"uretildi": uretildi, "envanter": say, "kalemler": kal + kalemler(env)})
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)
    return yol


def metin(env: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    k = kalemler(env)
    s = [f"{len(k)} kopya / yedek klasör" + (" (tarama sınırda kesildi)" if env.get("kesildi") else "")]
    s += [f"- {x['ad']}: {x['ozet']}" for x in k]
    return "\n".join(s)

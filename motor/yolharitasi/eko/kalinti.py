"""EKO-DSK-8a: Claude kalıntı taraması (ekran görüntüsü, ara görsel, log, geçici dosya).

Salt okur: hiçbir şey yazılmaz, silinmez, taşınmaz (toplama 8b'nin işi). Verilen proje köklerinde ve ek köklerde
(örn. `~/.claude`) kalıntı adaylarını bulur; her aday için türü, boyutu, değişim zamanı, üreten araç (yol ve ad
ipuçlarından) ve bağımlılık (aynı köklerdeki metin dosyalarında adı geçiyor mu) raporlanır. Git'in izlediği dosya
kalıntı sayılmaz. Satır içeriği yazılmaz. Makine adı ya da kişisel yol sabiti yok: hepsi çağırandan gelir.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from . import tasima

ADAY_SINIRI = 500  # bağımlılık araması en çok bu kadar aday için yapılır
GORSEL = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"})
GECICI = frozenset({".tmp", ".temp", ".bak", ".swp", ".orig"})
EKRAN_AD = re.compile(r"screen\s?shot|ekran|snip|capture|^ss[-_ ]|^image[-_ ]?\d|^page-\d{4}", re.IGNORECASE)
EKRAN_KLASOR = frozenset({"screenshots", "screenshot", "ekran-goruntuleri", ".playwright-mcp", "playwright-mcp"})
URETICILER: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"playwright", re.IGNORECASE), "playwright"),
    (re.compile(r"devtools|puppeteer|chrome", re.IGNORECASE), "tarayıcı aracı"),
    (re.compile(r"\.claude|claude", re.IGNORECASE), "claude"),
    (re.compile(r"screen\s?shot|snip", re.IGNORECASE), "ekran görüntüsü aracı"),
)


@dataclass(frozen=True)
class Kalinti:
    yol: str
    proje: str
    tur: str  # ekran | gorsel | log | gecici
    boyut: int
    degisim: str  # UTC, ISO
    uretici: str  # bilinmiyorsa ""
    bagimli: tuple[tasima.Referans, ...]
    karar: str  # toplanir | dikkat (bir yerde adı geçiyor)


@dataclass(frozen=True)
class Tarama:
    kalintilar: tuple[Kalinti, ...]
    toplam: int
    okunamayan: tuple[str, ...]


def _tur(ad: str, klasorler: Iterable[str], kok_duzeyi: bool) -> str:
    uz = os.path.splitext(ad)[1].lower()
    alt = ad.lower()
    if uz in GORSEL:
        if EKRAN_AD.search(ad) or EKRAN_KLASOR & {k.lower() for k in klasorler}:
            return "ekran"
        return "gorsel" if kok_duzeyi else ""  # alt klasördeki görsel çoğu kez projenin kendi varlığı
    if uz == ".log":
        return "log"
    if uz in GECICI or alt.endswith("~") or alt.startswith(("tmp-", "tmp_", "temp-", "temp_")):
        return "gecici"
    return ""


def _uretici(yol: str) -> str:
    for desen, ad in URETICILER:
        if desen.search(yol):
            return ad
    return ""


def _izlenen(kok: Path) -> set[str] | None:
    """Git'in izlediği dosyalar (kökten göreli, `/`); depo değilse None."""
    cikti = tasima._git(kok, "ls-files", "-z")
    if cikti is None:
        return None
    return {p for p in cikti.split("\0") if p}


def _adaylar(kok: Path) -> tuple[list[tuple[str, str, Path, str]], list[Path], list[str]]:
    """(göreli yol, tür, yol, ad) adayları, metin dosyası adayları (bağımlılık için), okunamayanlar."""
    adaylar: list[tuple[str, str, Path, str]] = []
    metinler: list[Path] = []
    hatali: list[str] = []
    izli = _izlenen(kok)
    yigin = [""]
    while yigin:
        goreli = yigin.pop()
        try:
            with os.scandir(tasima._uzun(kok / goreli)) as it:
                girdiler = list(it)
        except OSError:
            hatali.append(f"{kok}/{goreli}".rstrip("/"))
            continue
        for g in girdiler:
            y = f"{goreli}/{g.name}" if goreli else g.name
            try:
                if tasima._baglanti(g):
                    continue
                if g.is_dir(follow_symlinks=False):
                    if g.name not in tasima.TARANMAYAN:
                        yigin.append(y)
                elif g.is_file(follow_symlinks=False):
                    tur = _tur(g.name, y.split("/")[:-1], not goreli)
                    if tur and (izli is None or y not in izli):
                        adaylar.append((y, tur, kok / y, g.name))
                    elif not tur:
                        metinler.append(kok / y)
            except OSError:
                hatali.append(f"{kok}/{y}")
    return adaylar, metinler, hatali


def _bagimlilar(adlar: dict[str, list[int]], metinler: Iterable[Path], sonuc: list[list[tasima.Referans]]) -> None:
    """Metin dosyalarında aday adlarını arar; `adlar` ad → aday indeksleri. Yalnız ad geçişi sayılır (içerik yazılmaz)."""
    for p in metinler:
        for no, satir in enumerate(tasima._satirlar(p), 1):
            alt = satir.lower()
            for ad, indeksler in adlar.items():
                if ad in alt:
                    for i in indeksler:
                        if len(sonuc[i]) < 20:
                            sonuc[i].append(tasima.Referans(str(p), no))


def tara(kokler: Iterable[Path], ek_kokler: Iterable[Path] = ()) -> Tarama:
    """Köklerdeki kalıntı adayları. `ek_kokler` (örn. `~/.claude`) da taranır; proje adı klasör adıdır."""
    toplu: list[tuple[str, str, str, Path, str]] = []  # proje, göreli, tür, yol, ad
    metinler: list[Path] = []
    hatali: list[str] = []
    for k in [*kokler, *ek_kokler]:
        k = Path(k)
        if not k.is_dir():
            continue
        a, m, h = _adaylar(k)
        toplu += [(k.name, y, t, p, ad) for y, t, p, ad in a]
        metinler += m
        hatali += h
    toplu = toplu[: ADAY_SINIRI * 4]
    adlar: dict[str, list[int]] = {}
    for i, (_, _, _, _, ad) in enumerate(toplu[:ADAY_SINIRI]):
        adlar.setdefault(ad.lower(), []).append(i)
    refs: list[list[tasima.Referans]] = [[] for _ in toplu]
    _bagimlilar(adlar, metinler, refs)
    liste: list[Kalinti] = []
    for i, (proje, goreli, tur, yol, _) in enumerate(toplu):
        try:
            st = yol.stat()
        except OSError:
            hatali.append(str(yol))
            continue
        zaman = datetime.fromtimestamp(st.st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        b = tuple(refs[i])
        liste.append(Kalinti(str(yol), proje, tur, st.st_size, zaman, _uretici(f"{proje}/{goreli}"), b,
                             "dikkat" if b else "toplanir"))
    liste.sort(key=lambda x: (x.proje, x.yol))
    return Tarama(tuple(liste), sum(x.boyut for x in liste), tuple(sorted(hatali)))

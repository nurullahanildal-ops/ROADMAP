"""EKO-DSK-7a: yol etkisi sorgusu ("bu klasörü silersem ya da taşırsam ne bozulur?").

Salt okur: hiçbir şey yazılmaz, silinmez, taşınmaz. Bir yol için şunları toplar: var mı, kaç dosya / kaç bayt, git
durumu (kaydedilmemiş / itilmemiş iş, zula, iş ağacı), bağlantılar (symlink / junction), `taranacak` klasörlerdeki
(öteki projeler) ve `ek` dosyalardaki (ayar, hook, görev) mutlak yol referansları. Sonuç `guvenli`, `dikkat` ya da
`dur`dur; `dur` karar kişinindir. Satır içeriği yazılmaz (gizli değer sızmasın). Makine adı ya da kişisel yol sabiti
yok: hepsi çağırandan gelir.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from . import tasima

REFERANS_SINIRI = tasima.REFERANS_SINIRI


@dataclass(frozen=True)
class Etki:
    yol: str
    var: bool
    dosya: int
    boyut: int
    git: tasima.GitDurumu
    baglantilar: tuple[str, ...]
    referanslar: tuple[tasima.Referans, ...]
    riskler: tuple[str, ...]
    karar: str  # guvenli | dikkat | dur


def _dosyalar(kok: Path) -> tuple[list[tuple[str, Path]], int, int, list[str]]:
    """(göreli ad, yol) listesi, dosya sayısı, bayt, bağlantılar. Özet hesaplanmaz; bağlantının içine girilmez."""
    liste: list[tuple[str, Path]] = []
    boyut = 0
    baglantilar: list[str] = []
    yigin = [""]
    while yigin:
        goreli = yigin.pop()
        try:
            with os.scandir(tasima._uzun(kok / goreli)) as it:
                girdiler = list(it)
        except OSError:
            continue
        for g in girdiler:
            y = f"{goreli}/{g.name}" if goreli else g.name
            try:
                if tasima._baglanti(g):
                    baglantilar.append(y)
                elif g.is_dir(follow_symlinks=False):
                    if g.name not in tasima.TARANMAYAN:
                        yigin.append(y)
                elif g.is_file(follow_symlinks=False):
                    liste.append((y, kok / y))
                    boyut += g.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return liste, len(liste), boyut, sorted(baglantilar)


def _boyut_say(kok: Path) -> tuple[int, int]:
    """`.git` dahil gerçek dosya sayısı ve bayt (boyut raporu için; referans taramasından ayrı)."""
    sayi = toplam = 0
    yigin = [kok]
    while yigin:
        k = yigin.pop()
        try:
            with os.scandir(tasima._uzun(k)) as it:
                for g in it:
                    try:
                        if tasima._baglanti(g):
                            continue
                        if g.is_dir(follow_symlinks=False):
                            yigin.append(Path(g.path.removeprefix("\\?\\")))
                        elif g.is_file(follow_symlinks=False):
                            sayi += 1
                            toplam += g.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return sayi, toplam


def _disarida(yol: Path, kok: Path) -> bool:
    """`kok`, sorgulanan yolun kendisi ya da içindeyse onun içindeki anma silinince birlikte gider: dış sayılmaz."""
    try:
        kok.resolve().relative_to(yol.resolve())
    except ValueError:
        return True
    return False


def sorgula(yol: Path, taranacak: Iterable[Path] = (), ek: Iterable[Path] = ()) -> Etki:
    """`yol`u silmenin / taşımanın etkisi. `taranacak` öteki proje klasörleri, `ek` ayrıca okunacak dosyalar."""
    yol = Path(yol)
    if not yol.exists():
        return Etki(str(yol), False, 0, 0, tasima.GitDurumu(), (), (), ("yol yok: etkilenecek bir şey bulunamadı",), "guvenli")
    if yol.is_file():
        sayi, boyut = 1, yol.stat().st_size
        baglantilar: list[str] = []
        git = tasima.GitDurumu()
    else:
        sayi, boyut = _boyut_say(yol)
        baglantilar = _dosyalar(yol)[3]
        git = tasima.git_durumu(yol)
    desen = tasima._desen(yol)
    bulunan: list[tasima.Referans] = []
    adaylar: list[tuple[str, Path]] = [(str(p), Path(p)) for p in ek]
    for k in taranacak:
        k = Path(k)
        if not k.is_dir() or not _disarida(yol, k):
            continue
        liste = _dosyalar(k)[0]
        adaylar += [(f"{k}/{ad}", p) for ad, p in liste]
    for ad, p in adaylar:
        if p.is_dir() or (yol.is_dir() and _icinde(p, yol)):
            continue
        for no, satir in enumerate(tasima._satirlar(p), 1):
            if desen.search(satir):
                bulunan.append(tasima.Referans(ad, no))
        if len(bulunan) >= REFERANS_SINIRI:
            bulunan = bulunan[:REFERANS_SINIRI]
            break
    riskler, karar = _degerlendir(git, tuple(baglantilar), tuple(bulunan))
    return Etki(str(yol), True, sayi, boyut, git, tuple(baglantilar), tuple(bulunan), riskler, karar)


def _icinde(p: Path, yol: Path) -> bool:
    try:
        p.resolve().relative_to(yol.resolve())
    except ValueError:
        return False
    return True


def _degerlendir(
    g: tasima.GitDurumu, baglantilar: tuple[str, ...], refs: tuple[tasima.Referans, ...]
) -> tuple[tuple[str, ...], str]:
    dur: list[str] = []
    dikkat: list[str] = []
    if baglantilar:
        dur.append(f"{len(baglantilar)} bağlantı (symlink / junction): hedefi de etkilenebilir, kişiye sorulur")
    if g.depo:
        if g.hata:
            dur.append(f"git durumu okunamadı: {g.hata}")
        if g.degisen:
            dur.append(f"{g.degisen} kaydedilmemiş değişiklik: silinirse kaybolur")
        if g.itilmemis:
            dur.append(f"{g.itilmemis} itilmemiş commit: silinirse kaybolur")
        if g.zula:
            dur.append(f"{g.zula} zula (stash) kaydı: silinirse kaybolur")
        if g.is_agaci:
            dur.append("bağlı git iş ağacı var: öteki klasörler de bozulur")
        if not g.uzak:
            dikkat.append("git uzağı yok: tek kopya olabilir")
    if refs:
        dikkat.append(f"{len(refs)} yerde bu yola mutlak başvuru var: yol değişirse kırılır")
    karar = "dur" if dur else "dikkat" if dikkat else "guvenli"
    return tuple(dur + dikkat), karar

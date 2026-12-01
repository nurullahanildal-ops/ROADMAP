"""Önce bak, dokunma (MOT-BAS-2a, TASARIM §22.2, §22.4): yarım projede keşif + yarım iş özeti + anlık görüntü.

`yh kur --kesif --yarim` keşif özetine (§22.2) yarım iş bölümünü ekler: son commit, geçerli dal, açık dallar (önde commit,
son tarih, dosya sayısı), commit'lenmemiş iş (durum kodlu), stash, ilerleme defterleri (STATE / JOURNAL / PROGRESS / HANDOFF
…: başlıklar ve son kayıt). Projeye yazmaz, proje kodunu çalıştırmaz, ağ kullanmaz; gizli dosyanın içeriği okunmaz.

Anlık görüntü (§22.4 "kurduğumuzda neredeydik") kullanıcının önbelleğine yazılır (`anlik-kurulum.json`): HEAD, dallar, değişen
dosyaların karması, defterlerin karması. İlk anlık korunur; sonraki çalıştırma üzerine yazmaz, o zamandan beri değişeni söyler.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import kesif, olay
from .katman import GIZLI_DESEN, _dosyalar, _oku_json, _yaz_json, karma, onbellek_dizini

DEFTER_RE = re.compile(
    r"(?i)^(state|journal|progress|handoff|devir|ilerleme|durum|session|notes?|worklog|gunluk|günlük|devam)([-_ .].*)?$"
    r"|^(.+[-_ .])(state|journal|progress|handoff|devir|ilerleme|worklog|gunluk|günlük|devam)([-_ .].*)?$"
)
DEFTER_UZANTI = (".md", ".txt")
ANLIK = "anlik-kurulum.json"
YARIM_SINIR = 2048  # yarım iş bölümü; keşif özeti ayrıca ≤ 3 KB
DEGISEN_SINIR = 500


def _satirlar(kok: Path, *argv: str) -> list[str]:
    return [s for s in kesif._git(kok, *argv).splitlines() if s.strip()]


def son_commit(kok: Path) -> dict[str, str]:
    s = kesif._git(kok, "log", "-1", "--format=%h%x09%cs%x09%an%x09%s").strip().split("\t")
    return dict(zip(("sha", "tarih", "yazar", "konu"), s, strict=False)) if len(s) >= 4 else {}


def dallar(kok: Path) -> tuple[str, list[dict[str, Any]]]:
    """(geçerli dal, öteki yerel dallar: ad, sha, son tarih, önde / geride commit, değişen dosya sayısı)."""
    simdi = kesif._git(kok, "rev-parse", "--abbrev-ref", "HEAD").strip()
    sonuc = []
    for s in _satirlar(kok, "branch", "--format=%(refname:short)%09%(objectname:short)%09%(committerdate:short)"):
        ad, sha, tarih = (s.split("\t") + ["", ""])[:3]
        if ad == simdi:
            continue
        sayi = kesif._git(kok, "rev-list", "--left-right", "--count", f"HEAD...{ad}").split()
        geride, onde = (int(sayi[0]), int(sayi[1])) if len(sayi) == 2 and all(x.isdigit() for x in sayi) else (0, 0)
        dosya = len(_satirlar(kok, "-c", "core.quotePath=false", "diff", "--name-only", f"HEAD...{ad}")) if onde else 0
        sonuc.append({"ad": ad, "sha": sha, "tarih": tarih, "onde": onde, "geride": geride, "dosya": dosya})
    return simdi, sonuc


def degisenler(kok: Path) -> list[tuple[str, str]]:
    """(durum kodu, yol): `git status --porcelain -uall`, en çok DEGISEN_SINIR."""
    sonuc = []
    for s in _satirlar(kok, "-c", "core.quotePath=false", "status", "--porcelain", "-uall")[:DEGISEN_SINIR]:
        if len(s) > 3:
            sonuc.append((s[:2].strip() or "?", s[3:].split(" -> ")[-1].strip().strip('"').replace("\\", "/")))
    return sonuc


def defterler(kok: Path) -> list[Path]:
    """STATE / JOURNAL / PROGRESS / HANDOFF … adlı not dosyaları (en çok 3 seviye, gizli klasör dışı)."""
    bulunan = []
    for p in _dosyalar(kok, 50000):
        if p.suffix.lower() not in DEFTER_UZANTI or GIZLI_DESEN.search(p.name):
            continue
        if len(p.relative_to(kok).parts) <= 4 and DEFTER_RE.match(p.stem):
            bulunan.append(p)
    return sorted(bulunan, key=lambda p: (len(p.relative_to(kok).parts), p.relative_to(kok).as_posix()))[:12]


KALDIK_RE = re.compile(r"^(siradaki( adim| adimlar| is)?|next steps?|kaldigimiz yer|where we left off|devam noktasi)\b")
KARAR_BOLUM_RE = re.compile(r"^((kesinlesmis|verilmis|alinan|kullanici) )?kararlar?\b|^decisions?\b")
DURUM_DEFTERI = re.compile(r"(?i)^(state|handoff|devir|progress|durum|ilerleme)")


@dataclass
class Bolum:
    """Defterde bir başlığın altı: birinci düzey maddeler (madde imi atılmış) ve `dosya:satır` kaynağı."""

    baslik: str
    maddeler: list[str]
    kaynak: str


def defter_bolumu(kok: Path, desen: re.Pattern[str]) -> Bolum | None:
    """Defterlerde (STATE / HANDOFF önce, JOURNAL sonra) sadeleşmiş başlığı `desen`e uyan ilk bölüm. Başlık altı bir
    sonraki aynı / üst düzey başlığa dek; girintili satırlar bir önceki maddeye eklenir. Gizli dosya okunmaz."""
    from .metin import sade

    sirali = sorted(defterler(kok), key=lambda p: (not DURUM_DEFTERI.match(p.stem), len(p.relative_to(kok).parts)))
    for p in sirali:
        try:
            satirlar = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, s in enumerate(satirlar):
            m = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", s)
            if not m or not desen.match(sade(m.group(2)).strip(" :*_")):
                continue
            duzey, ilk = len(m.group(1)), 0
            maddeler: list[str] = []
            for j in range(i + 1, len(satirlar)):
                t = satirlar[j]
                b = re.match(r"^(#{1,6})\s", t)
                if b and len(b.group(1)) <= duzey:
                    break
                if not t.strip() or t.strip().startswith("<!--"):
                    continue
                madde = re.match(r"^(?:[-*+]|\d+[.)])\s+(.+)$", t)
                if madde or not maddeler:
                    maddeler.append((madde.group(1) if madde else t).strip())
                    ilk = ilk or j + 1
                else:
                    maddeler[-1] += " " + t.strip()
            if maddeler:
                return Bolum(m.group(2).strip(), maddeler, f"{p.relative_to(kok).as_posix()}:{ilk}")
    return None


def defter_ozeti(p: Path) -> dict[str, Any]:
    """Başlıklar (## en çok 6) ve son başlık altındaki ilk dolu satır; dosya bütün yazılmaz."""
    try:
        metin = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"satir": 0, "basliklar": [], "son": ""}
    satirlar = metin.splitlines()
    basliklar = [(i, s.lstrip("#").strip()) for i, s in enumerate(satirlar) if re.match(r"^#{1,3} \S", s)]
    son = ""
    if basliklar:
        i, b = basliklar[-1]
        ilk = next((s.strip() for s in satirlar[i + 1 :] if s.strip()), "")
        son = f"{b}: {ilk}" if ilk else b
    else:
        son = next((s.strip() for s in reversed(satirlar) if s.strip()), "")
    return {
        "satir": len(satirlar),
        "basliklar": [b for _, b in basliklar][:6],
        "son": son[:140],
        "karma": karma(metin),
    }


def _dosya_izi(kok: Path, yol: str) -> str:
    p = kok / yol
    if not p.is_file():
        return "-"
    if GIZLI_DESEN.search(p.name):
        st = p.stat()
        return f"boyut:{st.st_size}"  # gizli dosyanın içeriği okunmaz
    try:
        return karma(p.read_bytes())
    except OSError:
        return "?"


def anlik_veri(kok: Path) -> dict[str, Any]:
    simdi, dal = dallar(kok)
    return {
        "zaman": olay.simdi(),
        "head": kesif._git(kok, "rev-parse", "HEAD").strip(),
        "dal": simdi,
        "dallar": {d["ad"]: d["sha"] for d in dal},
        "degisen": {y: [d, _dosya_izi(kok, y)] for d, y in degisenler(kok)},
        "defterler": {p.relative_to(kok).as_posix(): defter_ozeti(p).get("karma", "") for p in defterler(kok)},
    }


def anlik_farki(eski: dict[str, Any], yeni: dict[str, Any]) -> list[str]:
    st = []
    if eski.get("head") != yeni.get("head"):
        st.append(f"HEAD {str(eski.get('head'))[:7]} → {str(yeni.get('head'))[:7]}")
    if eski.get("dal") != yeni.get("dal"):
        st.append(f"dal {eski.get('dal')} → {yeni.get('dal')}")
    ed, yd = eski.get("dallar", {}), yeni.get("dallar", {})
    st += [f"+dal {d}" for d in yd if d not in ed] + [f"-dal {d}" for d in ed if d not in yd]
    st += [f"~dal {d}" for d in yd if d in ed and ed[d] != yd[d]]
    eg, yg = eski.get("degisen", {}), yeni.get("degisen", {})
    yeni_d = [y for y in yg if y not in eg]
    giden = [y for y in eg if y not in yg]
    oynayan = [y for y in yg if y in eg and eg[y] != yg[y]]
    if yeni_d or giden or oynayan:
        st.append(f"commit'lenmemiş +{len(yeni_d)} −{len(giden)} ~{len(oynayan)}")
    ef, yf = eski.get("defterler", {}), yeni.get("defterler", {})
    st += [f"defter değişti: {d}" for d in yf if ef.get(d) != yf[d]]
    return st


def anlik(kok: Path, onbellek: Path) -> tuple[str, list[str]]:
    """İlk anlık korunur. (durum satırı, o zamandan beri değişenler)."""
    yol = onbellek / ANLIK
    yeni = anlik_veri(kok)
    eski = _oku_json(yol)
    if eski and eski.get("zaman"):
        fark = anlik_farki(eski, yeni)
        return f"anlık var ({str(eski['zaman'])[:16]}); o zamandan beri: {len(fark)} değişiklik", fark
    _yaz_json(yol, yeni)
    return f"anlık alındı: {yol.name} ({yeni['zaman'][:16]})", []


def _liste(x: list[str], sinir: int) -> str:
    return ", ".join(x[:sinir]) + (f" (+{len(x) - sinir})" if len(x) > sinir else "")


def yarim_bolumu(kok: Path, onbellek: Path) -> str:
    st = ["", "## Yarım iş (önce bak, dokunma)"]
    sc = son_commit(kok)
    simdi, dal = dallar(kok)
    if sc:
        st.append(f"**Son commit:** {sc['sha']} {sc['tarih']} · {sc['konu'][:70]} · dal {simdi or '?'}")
    else:
        st.append("**Son commit:** yok (git yok ya da commit yok)")
    acik = [d for d in dal if d["onde"]]
    if dal:
        parca = [f"{d['ad']} (+{d['onde']}/−{d['geride']}, {d['tarih']}, {d['dosya']} dosya)" for d in acik]
        st.append(f"**Açık dallar:** {_liste(parca, 6) or '—'} · birleşmiş/boş {len(dal) - len(acik)}")
    deg = degisenler(kok)
    if deg:
        say: dict[str, int] = {}
        for d, _ in deg:
            say[d] = say.get(d, 0) + 1
        ozet = " ".join(f"{d}:{n}" for d, n in sorted(say.items()))
        st.append(f"**Commit'lenmemiş:** {len(deg)} ({ozet}) · {_liste([y for _, y in deg], 8)}")
    else:
        st.append("**Commit'lenmemiş:** —")
    stash = _satirlar(kok, "stash", "list")
    if stash:
        st.append(f"**Stash:** {len(stash)} · son: {stash[0][:70]}")
    df = defterler(kok)
    if df:
        st.append("**Defterler (STATE / JOURNAL …):**")
        for p in df[:5]:
            o = defter_ozeti(p)
            b = f" · başlıklar: {_liste(o['basliklar'], 4)}" if o["basliklar"] else ""
            st.append(f"- {p.relative_to(kok).as_posix()} ({o['satir']} satır){b} · son: {o['son']}")
        if len(df) > 5:
            st.append(f"- (+{len(df) - 5} defter)")
    else:
        st.append("**Defterler (STATE / JOURNAL …):** —")
    durum, fark = anlik(kok, onbellek)
    st.append(f"**Anlık görüntü:** {durum}" + (f" · {_liste(fark, 6)}" if fark else ""))
    metin = "\n".join(st)
    while len(metin.encode("utf-8")) > YARIM_SINIR:
        metin = metin[: len(metin) - 100]
    return metin


def bak(kok: Path) -> str:
    """`yh kur --kesif --yarim`: keşif (≤ 3 KB) + yarım iş (≤ 2 KB) + amaç adayı / sapma (MOT-BAS-2b). Projeye yazmaz."""
    from .amac import kesif_satiri

    kok = kok.resolve()
    ozet = kesif.kesif(kok)
    return ozet + "\n" + yarim_bolumu(kok, onbellek_dizini(kesif.gecici_ayar(kok))) + "\n" + kesif_satiri(kok)

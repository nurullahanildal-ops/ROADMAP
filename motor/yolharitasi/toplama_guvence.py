"""Toplama kayıpsızlık güvencesi (MOT-BAS-32a, F-0027, TASARIM §28 adım 3).

Yıkıcı ilk adımdan (dal silme, stash atma, ölü kod silme) önce bir kez:
1. Her ucun arşiv etiketi: yerel dal, uzak dal, her stash girdisi (yalnız reflog'da duran `stash@{1..}` dahil), ayrık HEAD,
   commit'siz iş (hazırlanmış + değişmiş + izlenmeyen; kişinin index'ine ve çalışma ağacına dokunmadan, geçici index ile
   stash biçiminde iki commit: index + çalışma ağacı). Etiket `refs/tags/yh-arsiv/<damga>/<tür>/<ad>`, hafif etiket.
2. Bütün geçmişin tek `git bundle` dosyası (`--all`: etiketler dahil). Dosya `git bundle verify` ile ve başlık listesiyle
   doğrulanır: her etiket bundle'da olmalı (başlıktaki `HEAD` satırı sayılmaz: BEYİN dersi, ref sayısı +1).
3. Kayıt `_durum/toplama_guvence.json`. Uçlar değişmediyse ikinci çağrı yeni etiket / bundle yapmaz ("bir kez").

Silmez, dal / stash / index / çalışma ağacı değiştirmez; yalnız etiket ve nesne ekler. Yıkıcı adım `sart` ile güvenceyi
ister (K-0129). Yok sayılan (.gitignore) dosyalar yedeğe girmez; metinde söylenir.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

ON_EK = "refs/tags/yh-arsiv"
_KIMLIK = {"GIT_AUTHOR_NAME": "yh", "GIT_AUTHOR_EMAIL": "yh@yerel", "GIT_COMMITTER_NAME": "yh", "GIT_COMMITTER_EMAIL": "yh@yerel"}
_SIFIR = "0" * 40


def _g(kok: Path, *argv: str, ortam: dict[str, str] | None = None) -> tuple[int, str, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), "-c", "core.quotePath=false", *argv],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=(os.environ | ortam) if ortam else None,
        check=False,
    )
    return r.returncode, r.stdout, r.stderr


def _c(kok: Path, *argv: str, ortam: dict[str, str] | None = None) -> str:
    rc, out, _ = _g(kok, *argv, ortam=ortam)
    return out.strip() if rc == 0 else ""


def kayit_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "toplama_guvence.json"


def _worktreeler(kok: Path) -> list[dict[str, str]]:
    sonuc: list[dict[str, str]] = []
    for b in _c(kok, "worktree", "list", "--porcelain").replace("\r", "").split("\n\n"):
        w: dict[str, str] = {}
        for s in b.splitlines():
            k, _, v = s.partition(" ")
            w[k] = v
        if w.get("worktree"):
            sonuc.append(w)
    return sonuc


def _dolu(wt: Path) -> int:
    return len([s for s in _c(wt, "status", "--porcelain", "-z", "-uall").split("\0") if len(s) > 3])


def _anlik(wt: Path, nesne_yaz: bool) -> dict[str, str] | None:
    """Commit'siz işin index'e dokunmadan anlık görüntüsü: (index ağacı, çalışma ağacı ağacı); `nesne_yaz` ise iki commit."""
    taban = _c(wt, "rev-parse", "--verify", "--quiet", "HEAD")
    index = _c(wt, "rev-parse", "--path-format=absolute", "--git-path", "index")
    if not index:
        return None
    with tempfile.TemporaryDirectory(prefix="yh-guvence-") as d:
        agaclar: list[str] = []
        for ad, ekle in (("index", False), ("agac", True)):
            gecici = Path(d) / ad
            if Path(index).is_file():
                shutil.copyfile(index, gecici)
            ortam = {"GIT_INDEX_FILE": str(gecici)}
            if not Path(index).is_file():
                _g(wt, "read-tree", taban or "--empty", ortam=ortam)
            if ekle and _g(wt, "add", "-A", ortam=ortam)[0] != 0:
                return None
            agac = _c(wt, "write-tree", ortam=ortam)
            if not agac:  # çakışmalı index: write-tree yazamaz
                return None
            agaclar.append(agac)
    sonuc = {"taban": taban, "index_agac": agaclar[0], "agac": agaclar[1], "sha": ""}
    if nesne_yaz:
        ust = ["-p", taban] if taban else []
        ic = _c(wt, "commit-tree", agaclar[0], *ust, "-m", "yh arşiv: commit'siz iş (index)", ortam=_KIMLIK)
        mesaj = f"yh arşiv: commit'siz iş ({wt.name})"  # tam yerel yol (kullanıcı adı) commit'e girmez
        sonuc["sha"] = _c(wt, "commit-tree", agaclar[1], *ust, "-p", ic, "-m", mesaj, ortam=_KIMLIK)
    return sonuc


def uclar(ayar: Ayar, nesne_yaz: bool = False) -> list[dict[str, Any]]:
    """Etiketlenecek her uç: {tur, ad, sha, kaynak} (+ commit'siz işte taban, agac). Yalnız okur; `nesne_yaz` nesne ekler."""
    kok = ayar.kok
    sonuc: list[dict[str, Any]] = []
    bicim = "--format=%(refname)%09%(objectname)%09%(symref)"
    for s in _c(kok, "for-each-ref", bicim, "refs/heads", "refs/remotes").splitlines():
        ref, sha, sym = (s.split("\t") + ["", ""])[:3]
        if not ref or sym:
            continue
        if ref.startswith("refs/heads/"):
            sonuc.append({"tur": "dal", "ad": ref.removeprefix("refs/heads/"), "sha": sha, "kaynak": ref})
        else:
            sonuc.append({"tur": "uzak", "ad": ref.removeprefix("refs/remotes/"), "sha": sha, "kaynak": ref})
    for i, s in enumerate(_c(kok, "stash", "list", "--format=%H%x09%gd").splitlines()):
        sha, gd = (s.split("\t") + [""])[:2]
        if sha:
            sonuc.append({"tur": "stash", "ad": str(i), "sha": sha, "kaynak": gd or f"stash@{{{i}}}"})
    for i, w in enumerate(_worktreeler(kok)):
        yol = Path(w["worktree"])
        if "detached" in w and w.get("HEAD"):
            sonuc.append({"tur": "ayrik", "ad": str(i), "sha": w["HEAD"], "kaynak": f"{yol} HEAD"})
        if not yol.is_dir() or "bare" in w:
            continue
        n = _dolu(yol)
        if not n:
            continue
        a = _anlik(yol, nesne_yaz)
        if a is None:
            sonuc.append({"tur": "commitsiz", "ad": str(i), "sha": "", "kaynak": str(yol), "dosya": n, "hata": "anlık alınamadı"})
        else:
            sonuc.append({"tur": "commitsiz", "ad": str(i), "kaynak": str(yol), "dosya": n} | a)
    return sonuc


def _imza(u: dict[str, Any]) -> str:
    """Ucu kapsama karşılaştırması için: commit'siz işte sha her seferinde değişir, ağaçlar değişmez."""
    if u["tur"] == "commitsiz":
        return f"commitsiz:{u['kaynak']}:{u.get('taban', '')}:{u.get('index_agac', '')}:{u.get('agac', '')}"
    return f"{u['tur']}:{u['sha']}"


def _sha256(yol: Path) -> str:
    h = hashlib.sha256()
    with yol.open("rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def oku(ayar: Ayar) -> dict[str, Any]:
    try:
        v = json.loads(kayit_yolu(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def bundle_basliklar(kok: Path, yol: Path) -> dict[str, str] | None:
    """`git bundle verify` geçerse {ref: sha}; `HEAD` satırı sayılmaz. Geçmezse None."""
    if _g(kok, "bundle", "verify", "--quiet", str(yol))[0] != 0:
        return None
    bas: dict[str, str] = {}
    for s in _c(kok, "bundle", "list-heads", str(yol)).splitlines():
        sha, _, ref = s.partition(" ")
        if ref and ref != "HEAD":
            bas[ref] = sha
    return bas


def gecerli(ayar: Ayar, kayit: dict[str, Any] | None = None) -> str:
    """Son güvence hâlâ geçerli mi: boş metin = geçerli; değilse neden."""
    kok = ayar.kok
    k = kayit if kayit is not None else oku(ayar).get("son") or {}
    if not k:
        return "güvence alınmamış"
    yol = Path(k.get("bundle", {}).get("yol", ""))
    if not yol.is_file():
        return f"bundle dosyası yok: {yol}"
    if _sha256(yol) != k["bundle"].get("sha256"):
        return "bundle dosyası değişmiş (sha256 tutmuyor)"
    for e in k.get("etiketler", []):
        if _c(kok, "rev-parse", "--verify", "--quiet", e["etiket"]) != e["sha"]:
            return f"arşiv etiketi yok ya da kaymış: {e['etiket']}"
    imzalar = {e["imza"] for e in k.get("etiketler", [])}
    for u in uclar(ayar):
        if u["tur"] == "commitsiz" and not u.get("agac"):
            return f"commit'siz iş anlık alınamadı: {u['kaynak']}"
        if _imza(u) not in imzalar:
            return f"güvenceden sonra yeni uç: {u['tur']} {u['ad']} ({u['kaynak']})"
    return ""


def _damga(kok: Path, simdi: datetime) -> str:
    taban = simdi.astimezone(UTC).strftime("%Y%m%d-%H%M%S")
    d, i = taban, 1
    while _c(kok, "for-each-ref", "--count=1", f"{ON_EK}/{d}"):
        i += 1
        d = f"{taban}-{i}"
    return d


def _etiket_adi(damga: str, u: dict[str, Any]) -> str:
    return f"{ON_EK}/{damga}/{u['tur']}/{u['ad']}"


def guvence(ayar: Ayar, hedef: Path | None = None, dene: bool = False, simdi: datetime | None = None) -> dict[str, Any]:
    """Arşiv etiketleri + tek bundle. Geçerli güvence varsa yeniden yapmaz (`yeni: False`). `dene`: yalnız uçları gösterir."""
    if shutil.which("git") is None:
        raise YhHata("git bulunamadı: güvence alınamaz (yh toplama-arac kurulum adımını söyler)")
    kok = ayar.kok
    if _g(kok, "rev-parse", "--git-dir")[0] != 0:
        raise YhHata(f"git deposu değil: {kok}")
    if _g(kok, "rev-parse", "--is-shallow-repository")[1].strip() == "true":
        raise YhHata("sığ (shallow) depo: bütün geçmiş yerelde yok, bundle eksik olur; önce `git fetch --unshallow`")
    if dene:
        return {"yeni": False, "dene": True, "uclar": uclar(ayar)}
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde arşiv etiketi ve bundle yazılmaz")
    eski = oku(ayar)
    if eski.get("son") and not gecerli(ayar, eski["son"]):
        return {"yeni": False, **eski["son"]}
    simdi = simdi or datetime.now(UTC)
    liste = uclar(ayar, nesne_yaz=True)
    eksik = [u for u in liste if not u.get("sha")]
    if eksik:
        raise YhHata("commit'siz iş anlık alınamadı (çakışmalı index?): " + ", ".join(u["kaynak"] for u in eksik))
    if not any(u["tur"] in ("dal", "uzak", "ayrik") for u in liste):
        raise YhHata("depoda commit yok: yedeklenecek geçmiş yok")
    damga = _damga(kok, simdi)
    etiketler: list[dict[str, Any]] = []
    for u in liste:
        ad = _etiket_adi(damga, u)
        rc, _, err = _g(kok, "update-ref", "-m", "yh arşiv etiketi", ad, u["sha"], _SIFIR)
        if rc != 0:
            raise YhHata(f"arşiv etiketi yazılamadı: {ad}: {err.strip()}")
        etiketler.append({"etiket": ad, "sha": u["sha"], "tur": u["tur"], "ad": u["ad"], "kaynak": u["kaynak"], "imza": _imza(u)})
    ortak = Path(_c(kok, "rev-parse", "--path-format=absolute", "--git-common-dir") or kok / ".git")
    dizin = hedef or ortak / "yh-arsiv"
    dizin.mkdir(parents=True, exist_ok=True)
    yol = (dizin / f"{damga}.bundle").resolve()
    rc, _, err = _g(kok, "bundle", "create", "--quiet", str(yol), "--all")
    if rc != 0:
        raise YhHata(f"bundle yazılamadı: {err.strip()} · etiketler yerinde: {ON_EK}/{damga}/")
    bas = bundle_basliklar(kok, yol)
    if bas is None:
        raise YhHata(f"bundle doğrulanamadı: {yol}")
    kayip = [e["etiket"] for e in etiketler if bas.get(e["etiket"]) != e["sha"]]
    if kayip:
        raise YhHata("bundle'da olmayan etiket: " + ", ".join(kayip))
    kayit: dict[str, Any] = {
        "damga": damga,
        "zaman": simdi.astimezone(UTC).isoformat(timespec="seconds"),
        "etiketler": etiketler,
        "bundle": {"yol": str(yol), "boyut": yol.stat().st_size, "sha256": _sha256(yol), "ref_sayisi": len(bas)},
    }
    gecmis = [x for x in eski.get("gecmis") or [] if isinstance(x, dict)]
    veri = {"son": kayit, "gecmis": [*gecmis, {"damga": damga, "bundle": kayit["bundle"]["yol"]}]}
    k = kayit_yolu(ayar)
    k.parent.mkdir(parents=True, exist_ok=True)
    gecici = k.with_name(k.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, k)
    return {"yeni": True, **kayit}


def sart(ayar: Ayar) -> dict[str, Any]:
    """Yıkıcı adımın kapısı (K-0129): geçerli güvence yoksa YhHata. Geçerliyse son kaydı döner."""
    neden = gecerli(ayar)
    if neden:
        raise YhHata(f"yıkıcı adım durdu: {neden}; önce `yh toplama-guvence`")
    return dict(oku(ayar)["son"])


def metin(s: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    if s.get("dene"):
        u = s["uclar"]
        return "\n".join([f"Etiketlenecek {len(u)} uç (yazılmadı):"] + [f"- {x['tur']} {x['ad']}: {x['kaynak']}" for x in u])
    b = s["bundle"]
    bas = "Yeni güvence alındı" if s.get("yeni") else "Geçerli güvence var, yeniden alınmadı"
    sat = [
        f"{bas} ({s['damga']}): {len(s['etiketler'])} arşiv etiketi, bundle {b['ref_sayisi']} ref, {b['boyut']} bayt",
        f"Bundle: {b['yol']}",
        f"Etiketler: {ON_EK.removeprefix('refs/tags/')}/{s['damga']}/",
        "Geri getirme: git clone <bundle> ya da git fetch <bundle> 'refs/tags/yh-arsiv/*:refs/tags/yh-arsiv/*'",
        "Not: .gitignore ile yok sayılan dosyalar yedeğe girmez.",
    ]
    sat += [f"- {e['tur']} {e['ad']}: {e['sha'][:7]} ({e['kaynak']})" for e in s["etiketler"]]
    return "\n".join(sat)

"""Toplama geri alma (MOT-BAS-32c, F-0027, TASARIM §28 adım 6).

Güvencedeki (MOT-BAS-32a) her ucu arşiv etiketinden eski hâline döndürür; tek komut, kayıpsız:
- dal: ref eski commit'e döner (silindiyse yeniden açılır). Bir worktree'de açık dal `git reset --keep` ile döner: commit'siz
  değişiklik varsa ve çakışırsa git reddeder, o adım atlanır (hiçbir şey ezilmez).
- uzak: yerel uzak izleyici ref'i döner (ağa çıkılmaz).
- stash: listede olmayan eski girdi `git stash store` ile yeniden eklenir (eski sıra, eski mesaj).
- commit'siz iş: worktree temizse ve HEAD anlık görüntünün tabanındaysa çalışma ağacı ve index görüntüden kurulur;
  izlenmeyen dosyalar yine izlenmeyen kalır. Değilse atlanır, elle dönüş komutu söylenir.
- ayrık HEAD: kendiliğinden değiştirilmez, etiketin adı söylenir.
Güvenceden sonra açılan dal / stash silinmez. Etiket yoksa commit nesnesi kullanılır; nesne de yoksa bundle'dan getirilir.
Dal aracının (git-town) kendi geri alması `dal_araci=True` ile önce çalışır (`git town undo`: son git-town komutunu geri alır);
araç yoksa kurulum adımı söylenir. `dene`: yalnız planı gösterir, hiçbir şey yazmaz. Sonuç `_durum/toplama_guvence.json`
içine `geri` olarak yazılır.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata
from .toplama_arac import ARACLAR
from .toplama_guvence import _c, _g, _worktreeler, kayit_yolu, oku


def _commit_var(kok: Path, sha: str) -> bool:
    return bool(sha) and _g(kok, "cat-file", "-e", f"{sha}^{{commit}}")[0] == 0


def _hedef(kok: Path, e: dict[str, Any], bundle: str, dene: bool) -> tuple[str, str]:
    """(sha, nereden): etiket → nesne → bundle. Erişilemezse ("", neden)."""
    sha = e["sha"]
    if _c(kok, "rev-parse", "--verify", "--quiet", e["etiket"]) == sha and _commit_var(kok, sha):
        return sha, "etiket"
    if _commit_var(kok, sha):
        return sha, "nesne"
    if bundle and Path(bundle).is_file():
        if dene:
            return sha, "bundle"
        if _g(kok, "fetch", "--quiet", "--no-tags", bundle, e["etiket"])[0] == 0 and _commit_var(kok, sha):
            return sha, "bundle"
    return "", "etiket, nesne ve bundle'da yok"


def _acik_dallar(kok: Path) -> dict[str, Path]:
    """{dal adı: açık olduğu worktree yolu}."""
    return {
        w["branch"].removeprefix("refs/heads/"): Path(w["worktree"])
        for w in _worktreeler(kok)
        if w.get("branch", "").startswith("refs/heads/")
    }


def _durum_dolu(wt: Path) -> bool:
    return any(len(s) > 3 for s in _c(wt, "status", "--porcelain", "-z", "-uall").split("\0"))


def _dal(kok: Path, e: dict[str, Any], sha: str, acik: dict[str, Path], dene: bool) -> dict[str, Any]:
    ref = f"refs/heads/{e['ad']}"
    simdi = _c(kok, "rev-parse", "--verify", "--quiet", ref)
    if simdi == sha:
        return {"durum": "yerinde"}
    wt = acik.get(e["ad"])
    if wt is not None:
        komut = f'git -C "{wt}" reset --keep {sha}'
        if dene:
            return {"durum": "donecek", "komut": komut}
        rc, _, err = _g(wt, "reset", "--keep", sha)
        if rc != 0:
            return {
                "durum": "atlandi",
                "neden": f"açık dalda commit'siz değişiklik çakışıyor: {err.strip()[:200]}",
                "komut": komut,
            }
        return {"durum": "dondu", "once": simdi}
    komut = f"git update-ref {ref} {sha}"
    if dene:
        return {"durum": "donecek", "komut": komut}
    rc, _, err = _g(kok, "update-ref", "-m", "yh geri", ref, sha)
    if rc != 0:
        return {"durum": "atlandi", "neden": err.strip()[:200], "komut": komut}
    return {"durum": "dondu", "once": simdi or "yoktu"}


def _uzak(kok: Path, e: dict[str, Any], sha: str, dene: bool) -> dict[str, Any]:
    ref = f"refs/remotes/{e['ad']}"
    simdi = _c(kok, "rev-parse", "--verify", "--quiet", ref)
    if simdi == sha:
        return {"durum": "yerinde"}
    komut = f"git update-ref {ref} {sha}"
    if dene:
        return {"durum": "donecek", "komut": komut}
    rc, _, err = _g(kok, "update-ref", "-m", "yh geri", ref, sha)
    if rc != 0:
        return {"durum": "atlandi", "neden": err.strip()[:200], "komut": komut}
    return {"durum": "dondu", "once": simdi or "yoktu"}


def _stashler(kok: Path) -> set[str]:
    return {s for s in _c(kok, "stash", "list", "--format=%H").splitlines() if s}


def _stash(kok: Path, e: dict[str, Any], sha: str, mevcut: set[str], dene: bool) -> dict[str, Any]:
    if sha in mevcut:
        return {"durum": "yerinde"}
    mesaj = _c(kok, "log", "-1", "--format=%s", sha) or f"yh geri: {e['kaynak']}"
    komut = f'git stash store -m "{mesaj}" {sha}'
    if dene:
        return {"durum": "donecek", "komut": komut}
    rc, _, err = _g(kok, "stash", "store", "-m", mesaj, sha)
    if rc != 0:
        return {"durum": "atlandi", "neden": err.strip()[:200], "komut": komut}
    mevcut.add(sha)
    return {"durum": "dondu"}


def _anlik_agac(wt: Path) -> str:
    """Şimdiki çalışma ağacının (izlenmeyen dahil) ağaç kimliği; index'e dokunmaz."""
    from .toplama_guvence import _anlik

    a = _anlik(wt, nesne_yaz=False)
    return a["agac"] if a else ""


def _commitsiz(kok: Path, e: dict[str, Any], sha: str, dene: bool) -> dict[str, Any]:
    wt = Path(e["kaynak"])
    agac = _c(kok, "rev-parse", f"{sha}^{{tree}}")
    taban = _c(kok, "rev-parse", "--verify", "--quiet", f"{sha}^1")
    index_agac = _c(kok, "rev-parse", "--verify", "--quiet", f"{sha}^2^{{tree}}")
    elle = f'git -C "{wt}" stash apply --index {sha}'
    if not wt.is_dir():
        return {"durum": "atlandi", "neden": f"worktree yok: {wt}", "komut": f"git worktree add <yol> {sha}"}
    if not (agac and taban and index_agac):
        return {"durum": "atlandi", "neden": "anlık görüntü commit'i beklenen biçimde değil", "komut": elle}
    head = _c(wt, "rev-parse", "--verify", "--quiet", "HEAD")
    if _durum_dolu(wt):
        if head == taban and _anlik_agac(wt) == agac:
            return {"durum": "yerinde"}
        return {"durum": "atlandi", "neden": "worktree'de başka commit'siz değişiklik var; ezilmez", "komut": elle}
    if head != taban:
        return {"durum": "atlandi", "neden": f"HEAD görüntünün tabanında değil ({taban[:7]})", "komut": elle}
    if dene:
        return {"durum": "donecek", "komut": elle}
    rc, _, err = _g(wt, "read-tree", "--reset", "-u", agac)
    if rc == 0:
        rc, _, err = _g(wt, "read-tree", index_agac)
    if rc != 0:
        return {"durum": "atlandi", "neden": err.strip()[:200], "komut": elle}
    return {"durum": "dondu"}


def _dal_araci(kok: Path, bul: Callable[[str], str | None], dene: bool) -> dict[str, Any]:
    kurulum = next(a[3] for a in ARACLAR if a[0] == "git-town")
    if bul("git-town") is None:
        return {"durum": "yok", "neden": "git-town kurulu değil", "kurulum": kurulum}
    if dene:
        return {"durum": "donecek", "komut": "git town undo"}
    rc, out, err = _g(kok, "town", "undo")
    if rc != 0:
        return {"durum": "atlandi", "neden": (err or out).strip()[:200], "komut": "git town undo"}
    return {"durum": "dondu", "komut": "git town undo"}


def geri(
    ayar: Ayar,
    dene: bool = False,
    dal_araci: bool = False,
    bul: Callable[[str], str | None] = shutil.which,
    simdi: datetime | None = None,
) -> dict[str, Any]:
    """Son güvencedeki uçları eski hâline döndürür. {damga, dene, dal_araci, adimlar, dondu, yerinde, atlandi, zaman}."""
    kok = ayar.kok
    if _g(kok, "rev-parse", "--git-dir")[0] != 0:
        raise YhHata(f"git deposu değil: {kok}")
    if ayar.salt_okuma and not dene:
        raise YhHata("okuma kipinde geri alınmaz; planı görmek için `--dene`")
    veri = oku(ayar)
    son = veri.get("son") or {}
    if not son.get("etiketler"):
        raise YhHata("güvence alınmamış: dönülecek arşiv etiketi yok (`yh toplama-guvence`)")
    arac = _dal_araci(kok, bul, dene) if dal_araci else None
    bundle = (son.get("bundle") or {}).get("yol", "")
    acik = _acik_dallar(kok)
    mevcut = _stashler(kok)
    sira = {"uzak": 0, "dal": 1, "stash": 3, "ayrik": 4}
    etiketler = sorted(
        son["etiketler"],
        # commit'siz iş en son (dal dönünce HEAD tabana gelir); stash eski sırayla: en büyük no önce saklanır
        key=lambda e: (sira.get(e["tur"], 2 if e["tur"] != "commitsiz" else 5), -int(e["ad"]) if e["tur"] == "stash" else 0),
    )
    adimlar: list[dict[str, Any]] = []
    for e in etiketler:
        a = {k: e.get(k, "") for k in ("etiket", "sha", "tur", "ad", "kaynak")}
        sha, nereden = _hedef(kok, e, bundle, dene)
        if not sha:
            adimlar.append(a | {"durum": "atlandi", "neden": nereden})
            continue
        a["nereden"] = nereden
        if e["tur"] == "dal":
            a |= _dal(kok, e, sha, acik, dene)
        elif e["tur"] == "uzak":
            a |= _uzak(kok, e, sha, dene)
        elif e["tur"] == "stash":
            a |= _stash(kok, e, sha, mevcut, dene)
        elif e["tur"] == "commitsiz":
            a |= _commitsiz(kok, e, sha, dene)
        else:
            a |= {"durum": "elle", "neden": "ayrık HEAD kendiliğinden değiştirilmez", "komut": f"git checkout {e['etiket']}"}
        adimlar.append(a)
    sayi = {d: sum(1 for a in adimlar if a["durum"] == d) for d in ("dondu", "donecek", "yerinde", "atlandi", "elle")}
    sonuc: dict[str, Any] = {
        "damga": son.get("damga", ""),
        "dene": dene,
        "zaman": (simdi or datetime.now(UTC)).astimezone(UTC).isoformat(timespec="seconds"),
        "dal_araci": arac,
        "adimlar": adimlar,
        **sayi,
    }
    if not dene and not ayar.salt_okuma:
        veri["geri"] = {k: sonuc[k] for k in ("damga", "zaman", "dondu", "yerinde", "atlandi", "elle")} | {
            "atlananlar": [a["etiket"] for a in adimlar if a["durum"] == "atlandi"]
        }
        k = kayit_yolu(ayar)
        gecici = k.with_name(k.name + f".{os.getpid()}.tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(gecici, k)
    return sonuc


_SOZ = {"dondu": "döndü", "donecek": "dönecek", "yerinde": "zaten yerinde", "atlandi": "ATLANDI", "elle": "elle"}


def metin(s: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    toplam = len(s["adimlar"])
    if s["dene"]:
        bas = f"Geri alma planı ({s['damga']}, yazılmadı): {s['donecek']} uç dönecek, {s['yerinde']} zaten yerinde"
    else:
        bas = f"Geri alındı ({s['damga']}): {s['dondu']} / {toplam} uç döndü, {s['yerinde']} zaten yerindeydi"
    if s["atlandi"]:
        bas += f", {s['atlandi']} atlandı"
    sat = [bas]
    if s["dal_araci"]:
        d = s["dal_araci"]
        if d["durum"] == "yok":
            sat.append(f"Dal aracı yok: {d['neden']}. Kurulum: {d['kurulum']}")
        else:
            sat.append(f"Dal aracı (git town undo): {_SOZ[d['durum']]}" + (f" · {d['neden']}" if d.get("neden") else ""))
    for a in s["adimlar"]:
        if a["durum"] == "yerinde":
            continue
        sat.append(f"- {a['tur']} {a['ad']} ({a['kaynak']}): {_SOZ[a['durum']]}" + (f" · {a['neden']}" if a.get("neden") else ""))
        if a["durum"] in ("atlandi", "elle", "donecek") and a.get("komut"):
            sat.append(f"  komut: {a['komut']}")
    sat.append("Güvenceden sonra açılan dal ve stash silinmedi; arşiv etiketleri yerinde.")
    return "\n".join(sat)

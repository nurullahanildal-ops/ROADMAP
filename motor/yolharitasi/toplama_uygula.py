"""Toplama uygula (MOT-BAS-34a, F-0027, TASARIM §28 adım 5): onaylı kalemler sırayla, her adımdan sonra taban testleri.

Kapı: kişi onayı (`onay`: proje testleri çalışır, git durumu değişir) ve arşiv etiketi + bundle (K-0129; geçerli güvence yoksa
önce alınır). Taban başta bir kez, o anki hâlde koşar. Her adımdan sonra ana çalışma ağacı değiştiyse taban yeniden koşar ve
kıyaslanır: tabanda yeşil olup kırmızıya dönen komut ya da tabanda olmayan yeni kırmızı test = adım kırmızı. Kırmızıda (ya da
birleştirme çatışmasında) adım geri alınır, ağacın adım öncesi hâline döndüğü denetlenir, düğüme sorun açılır ve sıradaki
kaleme geçilir. Geri alma tutmazsa koşu durur.

Yalnız ref değiştiren adım (dal silme, stash'i dala alma, worktree'de commit) ana ağaca dokunmaz: test gerekmez.
Haritanın kendi dizini (`ayar.harita`: notlar, `_durum/`) temizlik ve iz kıyasının dışındadır: yh koşarken oraya yazar.
Ölü kod silme en sonda, dosya başına tek commit (MOT-BAS-34b, `toplama_olusil`); kopya kod ve `kisiye` önerisi kişide kalır.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import olay, taban, toplama, toplama_git, toplama_guvence
from .ayar import Ayar
from .hata import YhHata
from .katman import yh_yollari

# Uygulama sırası: önce ağacı temizleyen taşımalar, sonra birleştirmeler, en son silmeler (silinen şey önce katılmış olsun).
SIRA: tuple[tuple[str, str], ...] = (
    ("commitsiz", "tasi"),
    ("worktree", "tasi"),
    ("stash", "tasi"),
    ("stash", "arsivle_sil"),
    ("dal", "birlestir"),
    ("worktree", "birlestir"),
    ("dal", "arsivle_sil"),
    ("worktree", "arsivle_sil"),
    ("kopya_klasor", "tasi"),
    ("kopya_klasor", "arsivle_sil"),
    ("olu_kod", "arsivle_sil"),
)
BEKLEYEN_TUR = {"kopya_kod": "kopya kod kişide"}
ON_DAL = "yh-topla"
_SIFIR = "0" * 40
_KIMLIK = toplama_guvence._KIMLIK

Kos = Callable[[Ayar], dict[str, dict[str, Any]]]
Adim = dict[str, Any]


def kayit_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "toplama_uygulama.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    d = toplama._json(kayit_yolu(ayar))
    return d if isinstance(d, dict) else {}


def _yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    yol = kayit_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


# --- git yardımcıları ---------------------------------------------------------------------------------------------------


def _g(yer: Path, *argv: str, girdi: str | None = None, ortam: dict[str, str] | None = None) -> tuple[int, str, str]:
    r = subprocess.run(
        ["git", "-C", str(yer), "-c", "core.quotePath=false", *argv],
        input=girdi,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=(os.environ | ortam) if ortam else None,
        check=False,
    )
    return r.returncode, r.stdout, r.stderr


def _c(yer: Path, *argv: str, ortam: dict[str, str] | None = None) -> str:
    rc, out, _ = _g(yer, *argv, ortam=ortam)
    return out.strip() if rc == 0 else ""


def _kimlik(yer: Path) -> dict[str, str] | None:
    """Depoda commit kimliği yoksa yh kimliği; varsa kişinin kendi kimliği kullanılır."""
    return None if _c(yer, "config", "user.email") and _c(yer, "config", "user.name") else dict(_KIMLIK)


def _haric(ayar: Ayar, kopya: bool = True) -> list[str]:
    """Pathspec: harita ve yh önbelleği dizini dışarıda (yh koşarken oraya yazar; toplama onu taşımaz, kirli saymaz).
    `kopya` ise yedek klasör kalemleri de dışarıda: onları kendi kalemi toplar; commit'siz iş taşınırken süpürülmez."""
    spec = ["."] + [f":(exclude){g}" for g in yh_yollari(ayar)]  # MOT-BAS-58: ayar dosyası da yh'nin
    if kopya:
        veri = toplama._json(toplama.veri_yolu(ayar))
        for k in veri.get("kalemler") or [] if isinstance(veri, dict) else []:
            if isinstance(k, dict) and k.get("tur") == "kopya_klasor" and (k.get("ayrinti") or {}).get("yol"):
                spec.append(f":(exclude){k['ayrinti']['yol']}")
    return spec


def _kirli(ayar: Ayar, yer: Path | None = None, haric_yol: str = "") -> list[str]:
    """Commit'siz yollar (harita dizini ve `haric_yol` altı sayılmaz)."""
    yer = yer or ayar.kok
    spec = _haric(ayar) if yer == ayar.kok else ["."]
    out = _c(yer, "status", "--porcelain", "-z", "-uall", "--", *spec)
    yollar = [s[3:] for s in out.split("\0") if len(s) > 3]
    if haric_yol:
        on = haric_yol.rstrip("/") + "/"
        yollar = [y for y in yollar if not (y == haric_yol or y.startswith(on))]
    return yollar


def _iz(ayar: Ayar) -> str:
    """Ana ağacın izi: HEAD + index ağacı + çalışma ağacı ağacı (izlenmeyen dahil, harita hariç). Index'e dokunmaz."""
    kok = ayar.kok
    head = _c(kok, "rev-parse", "--verify", "--quiet", "HEAD")
    index = _c(kok, "rev-parse", "--path-format=absolute", "--git-path", "index")
    with tempfile.TemporaryDirectory(prefix="yh-uygula-") as d:
        gecici = Path(d) / "index"
        if index and Path(index).is_file():
            shutil.copyfile(index, gecici)
        else:
            _g(kok, "read-tree", head or "--empty", ortam={"GIT_INDEX_FILE": str(gecici)})
        ortam = {"GIT_INDEX_FILE": str(gecici)}
        ic = _c(kok, "write-tree", ortam=ortam)
        _g(kok, "add", "-A", "--", *_haric(ayar, kopya=False), ortam=ortam)
        dis = _c(kok, "write-tree", ortam=ortam)
    return f"{head}:{ic}:{dis}"


def _sha(yer: Path, ref: str) -> str:
    return _c(yer, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")


def _ata(yer: Path, ref: str) -> bool:
    return _g(yer, "merge-base", "--is-ancestor", ref, "HEAD")[0] == 0


def _hata(err: str) -> str:
    satir = [s.strip() for s in err.replace("\r", "").splitlines() if s.strip()]
    return " · ".join(satir[:3])[:200] or "git başarısız"


def _sonuc(durum: str, neden: str = "", geri: Callable[[], str] | None = None, geri_yolu: str = "") -> Adim:
    return {"durum": durum, "neden": neden, "geri": geri, "geri_yolu": geri_yolu}


# --- eylemler -----------------------------------------------------------------------------------------------------------


def _commitsiz_tasi(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    """Ana ağaçtaki commit'siz işi (harita hariç) yeni dala commit olarak alır, ana ağaç HEAD'e döner."""
    kok = ayar.kok
    if not _kirli(ayar):
        return _sonuc("zaten", "çalışma ağacı temiz")
    head = _sha(kok, "HEAD")
    if not head:
        return _sonuc("atlandi", "depoda commit yok")
    dal = f"{ON_DAL}/commitsiz-{damga}"
    if _sha(kok, f"refs/heads/{dal}"):
        return _sonuc("atlandi", f"dal zaten var: {dal}")
    index_agac = _c(kok, "write-tree")
    if not index_agac:
        return _sonuc("atlandi", "index çakışmalı: önce çakışmayı çöz")
    spec = _haric(ayar)
    with tempfile.TemporaryDirectory(prefix="yh-uygula-") as d:
        ortam = {"GIT_INDEX_FILE": str(Path(d) / "index")}
        _g(kok, "read-tree", head, ortam=ortam)
        rc, _, err = _g(kok, "add", "-A", "--", *spec, ortam=ortam)
        agac = _c(kok, "write-tree", ortam=ortam) if rc == 0 else ""
    if not agac:
        return _sonuc("atlandi", _hata(err) if rc else "ağaç yazılamadı")
    mesaj = f"yh topla: commit'siz iş {dal} dalına taşındı\n\nGeri: git checkout {dal} -- . (ya da yh toplama-geri)"
    sha = _c(kok, "commit-tree", agac, "-p", head, "-m", mesaj, ortam=_kimlik(kok))
    if not sha or _g(kok, "update-ref", f"refs/heads/{dal}", sha, _SIFIR)[0] != 0:
        return _sonuc("atlandi", "dal yazılamadı")
    # ana ağacı HEAD'e döndür (harita hariç); iş dalda ve arşiv etiketinde
    for argv in (("reset", "-q", "HEAD", "--", *spec), ("checkout", "-q", "--", *spec), ("clean", "-fdq", "--", *spec)):
        rc, _, err = _g(kok, *argv)
        if rc != 0:
            return _sonuc("atlandi", f"ağaç temizlenemedi: {_hata(err)} · iş {dal} dalında")

    def geri() -> str:
        rc, _, err = _g(kok, "checkout", "-q", sha, "--", *spec)
        if rc != 0:
            return _hata(err)
        silinen = _c(kok, "diff", "--name-only", "-z", "--diff-filter=D", head, sha).split("\0")
        for y in filter(None, silinen):
            (kok / y).unlink(missing_ok=True)
        rc, _, err = _g(kok, "read-tree", index_agac)
        if rc != 0:
            return _hata(err)
        _g(kok, "update-ref", "-d", f"refs/heads/{dal}", sha)
        return ""

    return _sonuc("yapildi", f"{dal} dalına alındı", geri, f"git checkout {dal} -- .")


def _worktree_tasi(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    a = k.get("ayrinti") or {}
    wt = Path(str(a.get("ad", "")))
    if not wt.is_dir():
        return _sonuc("atlandi", f"worktree klasörü yok: {wt}")
    if not _kirli(ayar, wt):
        return _sonuc("zaten", "worktree temiz")
    ek = ""
    if not _c(wt, "symbolic-ref", "--quiet", "--short", "HEAD"):
        dal = f"{ON_DAL}/wt-{toplama_git.kalem_no('', wt.name).lstrip('.')}-{damga}"
        rc, _, err = _g(wt, "switch", "-q", "-c", dal)
        if rc != 0:
            return _sonuc("atlandi", _hata(err))
        ek = f", yeni dal {dal}"
    rc, _, err = _g(wt, "add", "-A")
    if rc == 0:
        rc, _, err = _g(wt, "commit", "-q", "--no-verify", "-m", "yh topla: worktree'deki commit'siz iş", ortam=_kimlik(wt))
    if rc != 0:
        return _sonuc("atlandi", _hata(err))
    return _sonuc("yapildi", f"worktree'de commit'e alındı{ek}", geri_yolu=f'git -C "{wt}" reset --soft HEAD~1')


def _stash_no(kok: Path, sha: str) -> int:
    liste = _c(kok, "stash", "list", "--format=%H").splitlines()
    return liste.index(sha) if sha in liste else -1


def _stash_tasi(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    """Stash'in işini (izlenmeyen dosyaları dahil) tabanı üstünde bir dala commit olarak alır, stash girdisini düşürür."""
    kok = ayar.kok
    sha = str((k.get("ayrinti") or {}).get("sha", ""))
    if not sha or _stash_no(kok, sha) < 0:
        return _sonuc("atlandi", "stash artık listede yok")
    taban_ = _sha(kok, f"{sha}^1")
    izsiz = _c(kok, "rev-parse", "--verify", "--quiet", f"{sha}^3^{{tree}}")
    with tempfile.TemporaryDirectory(prefix="yh-uygula-") as d:
        ortam = {"GIT_INDEX_FILE": str(Path(d) / "index")}
        rc, _, err = _g(kok, "read-tree", f"{sha}^{{tree}}", ortam=ortam)
        if rc == 0 and izsiz:
            # -z: Windows'ta metin kipi stdin'i `\r\n` yapar, yol `ad\r` olur ve git yok sayar
            girdi = _g(kok, "ls-tree", "-r", "-z", izsiz)[1]
            rc, _, err = _g(kok, "update-index", "--add", "-z", "--index-info", girdi=girdi, ortam=ortam)
        agac = _c(kok, "write-tree", ortam=ortam) if rc == 0 else ""
    if not agac or not taban_:
        return _sonuc("atlandi", _hata(err) if rc else "stash beklenen biçimde değil")
    dal = f"{ON_DAL}/stash-{sha[:7]}"
    konu = str((k.get("ayrinti") or {}).get("konu", "")) or sha[:7]
    yeni = _c(kok, "commit-tree", agac, "-p", taban_, "-m", f"yh topla: stash {konu}", ortam=_kimlik(kok))
    if not yeni or _g(kok, "update-ref", f"refs/heads/{dal}", yeni, _SIFIR)[0] != 0:
        return _sonuc("atlandi", f"dal yazılamadı: {dal}")
    sil = _stash_sil(ayar, k, damga)
    if sil["durum"] != "yapildi":
        return _sonuc("yapildi", f"{dal} dalına alındı; stash düşürülemedi: {sil['neden']}")
    return _sonuc("yapildi", f"{dal} dalına alındı, stash düşürüldü", geri_yolu=f"git stash store -m \"{konu}\" {sha}")


def _stash_sil(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    kok = ayar.kok
    sha = str((k.get("ayrinti") or {}).get("sha", ""))
    no = _stash_no(kok, sha) if sha else -1
    if no < 0:
        return _sonuc("zaten", "stash artık listede yok")
    rc, _, err = _g(kok, "stash", "drop", "-q", f"stash@{{{no}}}")
    if rc != 0:
        return _sonuc("atlandi", _hata(err))
    return _sonuc("yapildi", "stash düşürüldü (arşiv etiketinde)", geri_yolu=f"git stash store {sha}")


def _birlestir_ref(ayar: Ayar, ref: str, ad: str) -> Adim:
    """`ref`'i ana dala `--no-ff` katar. Çatışmada birleştirme iptal edilir (`catisma`). Geri: `reset --keep` önceki uca."""
    kok = ayar.kok
    ana = toplama_git.ana_dal(ayar)
    simdiki = _c(kok, "symbolic-ref", "--quiet", "--short", "HEAD")
    if simdiki != ana:
        return _sonuc("atlandi", f"ana ağaç {ana} dalında değil ({simdiki or 'ayrık HEAD'}); önce ana dala geç")
    if _kirli(ayar):
        return _sonuc("atlandi", "ana ağaçta commit'siz iş var; önce onu taşı")
    sha = _sha(kok, ref)
    if not sha:
        return _sonuc("atlandi", f"uç bulunamadı: {ref}")
    if _ata(kok, sha):
        return _sonuc("zaten", "zaten ana dalda")
    onceki = _sha(kok, "HEAD")
    mesaj = f"yh topla: {ad} ana dala katıldı\n\nGeri: git revert -m 1 <bu commit> (son commit ise reset --keep {onceki[:12]})"
    rc, _, err = _g(kok, "merge", "--no-ff", "--no-edit", "--no-verify", "-m", mesaj, sha, ortam=_kimlik(kok))
    if rc != 0:
        if _sha(kok, "MERGE_HEAD"):
            catisan = _c(kok, "diff", "--name-only", "--diff-filter=U").splitlines()
            _g(kok, "merge", "--abort")
            return _sonuc("catisma", "çatışma: " + ", ".join(catisan[:5]) + (" …" if len(catisan) > 5 else ""))
        return _sonuc("atlandi", _hata(err))

    def geri() -> str:
        rc, _, err = _g(kok, "reset", "-q", "--keep", onceki)
        return "" if rc == 0 else _hata(err)

    return _sonuc("yapildi", f"{ana} dalına katıldı", geri, f"git revert -m 1 {_sha(kok, 'HEAD')[:12]}")


def _dal_birlestir(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    a = k.get("ayrinti") or {}
    if a.get("yer") == "ayrik":
        sha = _sha(ayar.kok, str(a.get("uc", "")))
        if not sha:
            return _sonuc("atlandi", "ayrık uç bulunamadı")
        dal = f"{ON_DAL}/ayrik-{sha[:7]}"
        if _g(ayar.kok, "update-ref", f"refs/heads/{dal}", sha, _SIFIR)[0] != 0:
            return _sonuc("atlandi", f"dal yazılamadı: {dal}")
        ne = f"ayrık uç {dal} dalına bağlandı; katmak için envanteri yenile"
        return _sonuc("yapildi", ne, geri_yolu=f"git branch -D {dal}")
    return _birlestir_ref(ayar, str(a.get("ref") or a.get("ad") or ""), str(k.get("ad") or ""))


def _worktree_birlestir(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    a = k.get("ayrinti") or {}
    wt = Path(str(a.get("ad", "")))
    ref = f"refs/heads/{a['dal']}" if a.get("dal") else (_sha(wt, "HEAD") if wt.is_dir() else str(a.get("uc", "")))
    return _birlestir_ref(ayar, ref, str(a.get("dal") or wt.name))


def _dal_sil(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    kok = ayar.kok
    a = k.get("ayrinti") or {}
    ad, yer = str(a.get("ad", "")), a.get("yer")
    if yer == "ayrik":
        return _sonuc("zaten", "ayrık uç: silinecek ref yok, arşiv etiketinde")
    if yer == "uzak":
        uzak, _, kisa = ad.partition("/")
        return _sonuc("atlandi", f"uzak dal silmek ağ ister; elle: git push {uzak} --delete {kisa}")
    sha = _sha(kok, f"refs/heads/{ad}")
    if not sha:
        return _sonuc("zaten", "dal yok")
    etiketli = {e.get("sha") for e in (toplama_guvence.oku(ayar).get("son") or {}).get("etiketler", []) if e.get("tur") == "dal"}
    if sha not in etiketli:
        return _sonuc("atlandi", "dalın ucu arşiv etiketinde değil (güvenceden sonra değişti); yeniden güvence al")
    rc, _, err = _g(kok, "branch", "-D", ad)
    if rc != 0:
        return _sonuc("atlandi", _hata(err))
    return _sonuc("yapildi", "dal silindi (arşiv etiketinde)", geri_yolu=f"git branch {ad} {sha}")


def _worktree_sil(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    a = k.get("ayrinti") or {}
    wt = str(a.get("ad", ""))
    geri_yolu = f'git worktree add "{wt}" {a.get("dal") or a.get("uc", "")}'
    if a.get("budanabilir") or not Path(wt).is_dir():
        rc, _, err = _g(ayar.kok, "worktree", "prune")
        return _sonuc("yapildi", "worktree kaydı budandı", geri_yolu=geri_yolu) if rc == 0 else _sonuc("atlandi", _hata(err))
    rc, _, err = _g(ayar.kok, "worktree", "remove", wt)  # --force yok: commit'siz iş varsa git reddeder
    if rc != 0:
        return _sonuc("atlandi", _hata(err))
    return _sonuc("yapildi", "worktree kaldırıldı, dalı yerinde", geri_yolu=geri_yolu)


def _kopya(ayar: Ayar, k: dict[str, Any], damga: str, tasi: bool) -> Adim:
    """Yedek klasör: `tasi` ise ana kodda olmayan dosyalar özgün yere kopyalanır; klasör git dışı arşive taşınır
    (`<git-ortak>/yh-arsiv/klasor/<damga>/`). İzlenen değişiklik varsa tek commit. Geri: commit `reset --keep`, klasör geri."""
    kok = ayar.kok
    a = k.get("ayrinti") or {}
    goreli = str(a.get("yol", ""))
    yol = kok / goreli
    if not goreli or not yol.is_dir():
        return _sonuc("zaten", "klasör yok")
    if _kirli(ayar, haric_yol=goreli):
        return _sonuc("atlandi", "ana ağaçta başka commit'siz iş var; önce onu taşı")
    hedefler: list[tuple[Path, Path]] = []
    if tasi:
        if a.get("farkli"):
            return _sonuc("atlandi", "ana koddan farklı dosya var: hangisinin güncel olduğuna kişi karar verir")
        yoklar = [str(x) for x in a.get("yok_dosyalar") or []]
        if int(a.get("yok") or 0) > len(yoklar):
            return _sonuc("atlandi", "taşınacak dosya listesi kesik; kişiye")
        ust = Path(goreli).parent
        hedef_kok = (kok / ust / str(a["ozgun"])) if a.get("ozgun") else kok
        for g in yoklar:
            kaynak, hedef = yol / g, hedef_kok / g
            if not kaynak.is_file():
                return _sonuc("atlandi", f"kaynak dosya yok: {goreli}/{g}")
            if hedef.exists():
                return _sonuc("atlandi", f"hedef zaten var: {hedef.relative_to(kok).as_posix()}")
            hedefler.append((kaynak, hedef))
    izli = bool(_c(kok, "ls-files", "--", goreli))
    onceki = _sha(kok, "HEAD")
    ortak = Path(_c(kok, "rev-parse", "--path-format=absolute", "--git-common-dir") or kok / ".git")
    arsiv = ortak / "yh-arsiv" / "klasor" / damga / goreli
    if arsiv.exists():
        return _sonuc("atlandi", f"arşiv yeri dolu: {arsiv}")
    kopyalanan: list[Path] = []
    commit = False

    def geri() -> str:
        if commit:
            rc, _, err = _g(kok, "reset", "-q", "--keep", onceki)
            if rc != 0:
                return _hata(err)
        for p in sorted(arsiv.rglob("*")) if arsiv.is_dir() else []:
            if p.is_file():
                t = yol / p.relative_to(arsiv)
                if not t.exists():
                    t.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(p), str(t))
        yol.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(arsiv, ignore_errors=True)
        for h in kopyalanan:
            h.unlink(missing_ok=True)
        return ""

    try:
        for kaynak, hedef in hedefler:
            hedef.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef)
            kopyalanan.append(hedef)
        arsiv.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(yol), str(arsiv))
    except OSError as e:
        geri()
        return _sonuc("atlandi", f"dosya işlemi başarısız: {e}")
    yollar = [h.relative_to(kok).as_posix() for h in kopyalanan] + ([goreli] if izli else [])
    if yollar:
        rc, _, err = _g(kok, "add", "-A", "--", *yollar)
        if rc == 0 and _g(kok, "diff", "--cached", "--quiet", "--", *yollar)[0] != 0:
            ne = f"{len(kopyalanan)} dosya ana koda taşındı, " if kopyalanan else ""
            mesaj = f"yh topla: {goreli} toplandı: {ne}klasör arşive\n\nGeri: git revert <bu commit>; klasör: {arsiv}"
            rc, _, err = _g(kok, "commit", "-q", "--no-verify", "-m", mesaj, "--", *yollar, ortam=_kimlik(kok))
            commit = rc == 0
        if rc != 0:
            _g(kok, "reset", "-q", "--", *yollar)
            geri()
            return _sonuc("atlandi", _hata(err))
    ne = f"{len(kopyalanan)} dosya taşındı, " if kopyalanan else ""
    return _sonuc("yapildi", f"{ne}klasör arşive: {arsiv}", geri, f"klasör: {arsiv}" + (" · git revert HEAD" if commit else ""))


def _olu_sil(ayar: Ayar, k: dict[str, Any], damga: str) -> Adim:
    from . import toplama_olusil

    return toplama_olusil.sil(ayar, k, damga)


EYLEMLER: dict[tuple[str, str], Callable[[Ayar, dict[str, Any], str], Adim]] = {
    ("commitsiz", "tasi"): _commitsiz_tasi,
    ("worktree", "tasi"): _worktree_tasi,
    ("stash", "tasi"): _stash_tasi,
    ("stash", "arsivle_sil"): _stash_sil,
    ("dal", "birlestir"): _dal_birlestir,
    ("worktree", "birlestir"): _worktree_birlestir,
    ("dal", "arsivle_sil"): _dal_sil,
    ("worktree", "arsivle_sil"): _worktree_sil,
    ("kopya_klasor", "tasi"): lambda ay, k, d: _kopya(ay, k, d, True),
    ("kopya_klasor", "arsivle_sil"): lambda ay, k, d: _kopya(ay, k, d, False),
    ("olu_kod", "arsivle_sil"): _olu_sil,
}


# --- taban --------------------------------------------------------------------------------------------------------------


def kos(ayar: Ayar) -> dict[str, dict[str, Any]]:
    """Taban komutlarını (`taban.komutlar`) o anki hâlde koşar; `taban.json`'a yazmaz (o yarım projenin ilk tabanıdır)."""
    sonuc: dict[str, dict[str, Any]] = {}
    for ad, komut in taban.komutlar(ayar).items():
        ok, cikti = taban._calistir(komut, ayar.kok, ayar.zaman_asimi)
        sonuc[ad] = {"komut": komut, "ok": ok, **({} if ok else taban.ayristir(ad, cikti, ayar.kok))}
    return sonuc


def kirildi(onceki: dict[str, dict[str, Any]], simdi: dict[str, dict[str, Any]]) -> list[str]:
    """Tabana göre yeni kırmızılar: yeşilken kırılan komut ya da tabanda olmayan kırmızı test. Önceden kırık kalan sayılmaz."""
    sonuc: list[str] = []
    for ad, s in simdi.items():
        if s.get("ok"):
            continue
        o = onceki.get(ad) or {}
        if not o or o.get("ok"):
            sonuc.append(f"{ad}: {s.get('ozet') or 'çıkış kodu sıfır değil'}")
            continue
        yeni = [x for x in s.get("kirmizi") or [] if x not in set(o.get("kirmizi") or [])]
        if yeni:
            sonuc.append(f"{ad}: yeni kırmızı " + ", ".join(yeni[:5]) + (" …" if len(yeni) > 5 else ""))
    return sonuc


# --- plan ve koşu -------------------------------------------------------------------------------------------------------


def plan(ayar: Ayar) -> list[dict[str, Any]]:
    """Onaylı kalemler uygulama sırasında: {kalem, tur, ad, eylem, durum: sirada|bekliyor|tamam, neden}. Yazmaz."""
    veri = toplama._json(toplama.veri_yolu(ayar))
    if not isinstance(veri, dict) or not isinstance(veri.get("kalemler"), list):
        raise YhHata("toplama.json yok: önce envanter ve öneri (yh toplama-envanter, yh toplama-oneri)")
    on = toplama.onaylar(ayar)
    eski = oku(ayar).get("kalemler") or {}
    sirada: list[tuple[int, dict[str, Any]]] = []
    diger: list[dict[str, Any]] = []
    for k in veri["kalemler"]:
        if not isinstance(k, dict):
            continue
        kid = str(k.get("id", ""))
        karar = on.get(kid) or {}
        if karar.get("karar") != "onay":
            continue
        tur, oneri = str(k.get("tur") or ""), str(k.get("oneri") or "kisiye")
        s = {"kalem": kid, "tur": tur, "ad": str(k.get("ad") or kid), "eylem": oneri, "durum": "sirada", "neden": ""}
        e = eski.get(kid) or {}
        if e.get("durum") in ("yapildi", "zaten", "donduruldu"):
            diger.append(s | {"durum": "tamam", "neden": f"önceki koşuda {e.get('durum')} ({str(e.get('zaman', ''))[:16]})"})
        elif e.get("durum") == "geri_alindi" and str(karar.get("zaman", "")) <= str(e.get("zaman", "")):
            diger.append(s | {"durum": "bekliyor", "neden": "önceki koşuda geri alındı; sorunu çöz, yeniden onayla"})
        elif str(karar.get("oneri") or "kisiye") != oneri:
            diger.append(s | {"durum": "bekliyor", "neden": f"öneri değişti (onayda {karar.get('oneri')}); yeniden onay gerek"})
        elif tur in BEKLEYEN_TUR:
            diger.append(s | {"durum": "bekliyor", "neden": BEKLEYEN_TUR[tur]})
        elif oneri == "kisiye":
            diger.append(s | {"durum": "bekliyor", "neden": "öneri kişiye: ne yapılacağı elle seçilir"})
        elif oneri == "dondur":
            sirada.append((len(SIRA), s))
        elif (tur, oneri) in EYLEMLER:
            sirada.append((SIRA.index((tur, oneri)), s))
        else:
            diger.append(s | {"durum": "bekliyor", "neden": f"bu tür için eylem yok: {tur} {oneri}"})
    return [s for _, s in sorted(sirada, key=lambda x: x[0])] + diger


def _sorun(ayar: Ayar, dugum: str, s: dict[str, Any]) -> str:
    from . import islem

    baslik = f"Toplama adımı geri alındı: {s['eylem']} {s['ad']}"
    belirti = f"{s['neden']} · adım geri alındı, ağaç adım öncesi hâlde"
    kanit = "; ".join(s.get("kirmizi") or []) or s["neden"]
    so = islem.sorun(ayar, dugum, baslik, "engel", cozum="yeni", belirti=belirti, kanit=kanit, etiket="toplama")
    return str(so.get("sorun", ""))


def uygula(ayar: Ayar, onay: bool, dugum: str | None = None, dene: bool = False, kos_: Kos | None = None) -> dict[str, Any]:
    """Onaylı kalemleri sırayla uygular. {plan, adimlar, taban, guvence, durdu, zaman}. `dene`: yalnız planı döner."""
    p = plan(ayar)
    if dene:
        return {"dene": True, "plan": p, "adimlar": [], "durdu": ""}
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama uygulanmaz")
    if not onay:
        raise PermissionError("uygula git durumunu değiştirir ve proje testlerini koşar: kişi onayıyla --onay")
    if not dugum:
        raise YhHata("kırmızıda sorun açılacak düğüm gerek: --dugum <ID>")
    from .harita import Harita

    Harita.yukle(ayar).madde(dugum)  # yoksa hemen hata, yarıda değil
    kos_ = kos_ or kos
    sirada = [s for s in p if s["durum"] == "sirada"]
    if not sirada:
        return {"dene": False, "plan": p, "adimlar": [], "durdu": "", "taban": {}}
    if not taban.komutlar(ayar):
        raise YhHata("taban komutu yok (test / lint / tip): tarif'e komut ekle; testsiz uygulama yapılmaz")
    from .yarim import _kod_ayari

    kod = _kod_ayari(ayar)  # EKO-CKR-18: git işleri kod deposunda; harita yazıları `ayar` ile
    g = toplama_guvence.guvence(kod)
    damga = str(g.get("damga", ""))
    ham = (toplama._json(toplama.veri_yolu(ayar)) or {}).get("kalemler", [])
    kalemler = {str(k.get("id")): k for k in ham if isinstance(k, dict)}
    tab = kos_(kod)
    kayit = oku(ayar)
    kk: dict[str, Any] = dict(kayit.get("kalemler") or {})
    adimlar: list[dict[str, Any]] = []
    durdu = ""
    for s in sirada:
        k = kalemler[s["kalem"]]
        a: dict[str, Any] = {**s, "test": "gerekmedi", "geri_yolu": "", "sorun": ""}
        if s["eylem"] == "dondur":
            a |= {"durum": "donduruldu", "neden": "dokunulmadı, işaretlendi"}
        else:
            once = _iz(kod)
            r = EYLEMLER[(s["tur"], s["eylem"])](kod, k, damga)
            a |= {"durum": r["durum"], "neden": r["neden"], "geri_yolu": r["geri_yolu"]}
            kirmizi: list[str] = []
            if r["durum"] == "catisma":
                kirmizi = [r["neden"]]
            elif r["durum"] == "yapildi" and _iz(kod) != once:
                yeni = kos_(kod)
                kirmizi = kirildi(tab, yeni)
                a["test"] = "kirmizi" if kirmizi else "yesil"
                if not kirmizi:
                    tab = yeni  # sonraki adım bu hâle göre kıyaslanır
            if kirmizi:
                hata = r["geri"]() if r.get("geri") else ""
                a |= {"durum": "geri_alindi", "kirmizi": kirmizi, "neden": "; ".join(kirmizi)[:300]}
                if hata or _iz(kod) != once:
                    durdu = f"{s['kalem']} geri alınamadı: {hata or 'ağaç adım öncesi hâle dönmedi'}; elle: {r['geri_yolu']}"
                    a["neden"] += f" · {durdu}"
                a["sorun"] = _sorun(ayar, dugum, a)
        a["zaman"] = olay.simdi()
        adimlar.append(a)
        kk[s["kalem"]] = {x: a[x] for x in ("durum", "eylem", "neden", "test", "geri_yolu", "sorun", "zaman")}
        _yaz(ayar, {"son": {"zaman": a["zaman"], "damga": damga, "adimlar": adimlar, "durdu": durdu}, "kalemler": kk})
        olay.yaz(
            ayar.durum_dizini, "toplama_adim", kalem=s["kalem"], eylem=s["eylem"], durum=a["durum"], sorun=a["sorun"] or None
        )
        if durdu:
            break
    say: dict[str, int] = {}
    for a in adimlar:
        say[a["durum"]] = say.get(a["durum"], 0) + 1
    olay.yaz(ayar.durum_dizini, "toplama_uygula", damga=damga, sayi=say, durdu=durdu or None)
    return {"dene": False, "plan": p, "adimlar": adimlar, "durdu": durdu, "guvence": damga, "sayi": say}


_SOZ = {
    "sirada": "sırada",
    "bekliyor": "bekliyor",
    "tamam": "tamam",
    "yapildi": "yapıldı",
    "zaten": "zaten yapılmış",
    "donduruldu": "donduruldu",
    "atlandi": "ATLANDI",
    "geri_alindi": "GERİ ALINDI",
    "catisma": "çatışma",
}
_TEST = {"yesil": " · test yeşil", "kirmizi": " · test kırmızı", "gerekmedi": ""}


def metin(s: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    sat: list[str] = []
    if s.get("dene"):
        n = sum(1 for x in s["plan"] if x["durum"] == "sirada")
        sat.append(f"toplama planı (deneme, hiçbir şey değişmedi): {n} adım sırada")
        for x in s["plan"]:
            ne = toplama.ONERILER.get(x["eylem"], x["eylem"])
            neden = f" — {x['neden']}" if x["neden"] else ""
            sat.append(f"- {_SOZ.get(x['durum'], x['durum'])}: {ne} · {x['tur']} {x['ad']}{neden}")
        return "\n".join(sat)
    if not s["adimlar"]:
        sat.append("uygulanacak onaylı kalem yok")
    else:
        sayi = ", ".join(f"{_SOZ.get(d, d)} {n}" for d, n in sorted((s.get("sayi") or {}).items()))
        sat.append(f"toplama uygulandı (arşiv {s.get('guvence', '')}): {sayi}")
    for a in s["adimlar"]:
        ne = toplama.ONERILER.get(a["eylem"], a["eylem"])
        sat.append(
            f"- {_SOZ.get(a['durum'], a['durum'])}: {ne} · {a['tur']} {a['ad']}{_TEST.get(a['test'], '')}"
            + (f" — {a['neden']}" if a["neden"] else "")
            + (f" · sorun {a['sorun']}" if a["sorun"] else "")
        )
    for x in s["plan"]:
        if x["durum"] == "bekliyor":
            sat.append(f"- bekliyor: {x['tur']} {x['ad']} — {x['neden']}")
    if s.get("durdu"):
        sat.append(f"DURDU: {s['durdu']}")
    return "\n".join(sat)

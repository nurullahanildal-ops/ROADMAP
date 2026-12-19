"""Dal ve iş ağacı bekçisi (`yh dal-bekci`): unutulan branch'leri ve tekrar kod yazmayı önler.

Güvenlik kuralları:
- `git push`, `git branch -D` veya `git reset --hard` KESİNLİKLE yok.
- `tasi --uygula`: yalnız `git merge-tree --write-tree` çakışmasız VE geçici izole iş ağacında
  test komutu 0 ile geçen dalları yerel ana dala (`merge --no-ff`) taşır, öncesinde
  `yh/arsiv/<dal>-<zaman>` etiketi alır.
- `temizle-agac`: kirli veya ana dala birleşmemiş iş ağaçlarına asla dokunmaz.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import tempfile
import time
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

ARSIV_ONEK = "yh/arsiv/"


def _git(kok: Path, *argv: str, timeout: int = 60) -> tuple[int, str, str]:
    try:
        r = subprocess.run(
            ["git", "-C", str(kok), *argv],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def ana_dal_bul(kok: Path, ayar_ad: str = "") -> str:
    adaylar = [ayar_ad] if ayar_ad else ["main", "master"]
    for d in adaylar:
        if d and _git(kok, "rev-parse", "--verify", "--quiet", f"refs/heads/{d}")[0] == 0:
            return d
    return ""


def _aktif_dal(kok: Path) -> str:
    rc, c, _ = _git(kok, "symbolic-ref", "--quiet", "--short", "HEAD")
    return c if rc == 0 else ""


def _degisen_dosyalar(kok: Path, ana: str, dal: str) -> list[str]:
    rc, c, _ = _git(kok, "diff", "--name-only", f"{ana}...{dal}")
    if rc != 0 or not c:
        return []
    return [s.strip().replace("\\", "/") for s in c.splitlines() if s.strip()]


def _cakisma_sina(kok: Path, ana: str, dal: str) -> tuple[bool, list[str], str]:
    """İş ağacına dokunmadan `git merge-tree --write-tree` ile çakışma sınar."""
    rc, out, err = _git(kok, "merge-tree", "--write-tree", ana, dal)
    if rc == 0:
        agac = out.splitlines()[0].strip() if out else ""
        return True, [], agac
    dosyalar: list[str] = []
    for satir in (out + "\n" + err).splitlines():
        if "CONFLICT" in satir and " in " in satir:
            dosyalar.append(satir.rsplit(" in ", 1)[-1].strip())
    return False, sorted(set(dosyalar)), ""


def _worktree_listesi(kok: Path, ana: str) -> list[dict[str, Any]]:
    rc, out, _ = _git(kok, "worktree", "list", "--porcelain")
    if rc != 0 or not out:
        return []
    bloklar = [b for b in out.split("\n\n") if b.strip()]
    sonuc: list[dict[str, Any]] = []
    kok_res = kok.resolve()
    for blok in bloklar:
        yol_s = ""
        branch = ""
        detached = False
        prunable = False
        for s in blok.splitlines():
            if s.startswith("worktree "):
                yol_s = s[len("worktree ") :].strip()
            elif s.startswith("branch "):
                branch = s[len("branch ") :].strip().removeprefix("refs/heads/")
            elif s == "detached":
                detached = True
            elif s.startswith("prunable"):
                prunable = True
        p = Path(yol_s)
        ana_agac = False
        with contextlib.suppress(OSError):
            ana_agac = p.resolve() == kok_res
        var_mi = p.exists()
        kirli_say = 0
        if var_mi and not prunable:
            rc_s, out_s, _ = _git(p, "status", "--porcelain", timeout=20)
            if rc_s == 0 and out_s:
                kirli_say = len([x for x in out_s.splitlines() if x.strip()])
        birlesmis = False
        if branch and ana and branch != ana:
            rc_m, cnt, _ = _git(kok, "rev-list", "--count", f"{ana}..{branch}")
            birlesmis = rc_m == 0 and cnt.strip() == "0"
        elif detached and ana:
            rc_c, out_c, _ = _git(p, "rev-list", "--count", f"{ana}..HEAD") if var_mi else (1, "", "")
            birlesmis = rc_c == 0 and out_c.strip() == "0"
        sonuc.append({
            "yol": yol_s,
            "dal": branch or ("(detached)" if detached else ""),
            "detached": detached,
            "ana_agac": ana_agac,
            "var": var_mi,
            "prunable": prunable or not var_mi,
            "kirli_dosya": kirli_say,
            "birlesmis": birlesmis,
        })
    return sonuc


def tara(ayar: Ayar) -> dict[str, Any]:
    """Yerel dalları (ana dala göre), çakışma durumunu ve iş ağaçlarını salt okuma tarar."""
    kok = ayar.kod_kok
    ana_ayar = str(ayar.ham.get("kos", {}).get("ana_dal") or "")
    ana = ana_dal_bul(kok, ana_ayar)
    if not ana:
        raise YhHata("ana dal bulunamadı (main / master)")
    simdi = time.time()
    rc, out, _ = _git(kok, "for-each-ref", "--format=%(refname:short)|%(committerdate:unix)", "refs/heads/")
    birlesmemis: list[dict[str, Any]] = []
    toplam_dal = 0
    if rc == 0 and out:
        for satir in out.splitlines():
            ad, _, ts_s = satir.partition("|")
            ad = ad.strip()
            if not ad:
                continue
            toplam_dal += 1
            if ad == ana:
                continue
            rc_n, n_s, _ = _git(kok, "rev-list", "--count", f"{ana}..{ad}")
            onde = int(n_s) if rc_n == 0 and n_s.isdigit() else 0
            if onde <= 0:
                continue
            temiz, cakis, _ = _cakisma_sina(kok, ana, ad)
            try:
                ts = float(ts_s)
                yas_saat = round(max(0.0, (simdi - ts) / 3600.0), 1)
            except ValueError:
                yas_saat = -1.0
            birlesmemis.append({
                "dal": ad,
                "onde": onde,
                "yas_saat": yas_saat,
                "eski_24s": yas_saat >= 24.0,
                "cakisma_yok": temiz,
                "cakisan_dosyalar": cakis[:15],
                "dosya_sayisi": len(_degisen_dosyalar(kok, ana, ad)),
            })
    agaclar = _worktree_listesi(kok, ana)
    return {
        "kok": str(kok),
        "ana_dal": ana,
        "aktif_dal": _aktif_dal(kok),
        "toplam_dal": toplam_dal,
        "birlesmemis": sorted(birlesmemis, key=lambda x: (-x["onde"], x["dal"])),
        "worktree_toplam": len(agaclar),
        "worktrees": agaclar,
        "olu_worktree": sum(1 for w in agaclar if w["prunable"]),
        "kirli_worktree": sum(1 for w in agaclar if not w["ana_agac"] and w["kirli_dosya"] > 0),
        "temiz_birlesmis_worktree": sum(
            1 for w in agaclar if not w["ana_agac"] and not w["prunable"] and w["birlesmis"] and w["kirli_dosya"] == 0
        ),
    }


def cakisma_denetle(ayar: Ayar, dosyalar: Sequence[str]) -> list[dict[str, Any]]:
    """Verilen dosyaların birleşmemiş başka yerel dallarda değiştirilip değiştirilmediğini denetler."""
    hedef_set = {str(d).strip().strip("`").replace("\\", "/").lstrip("./") for d in dosyalar if str(d).strip()}
    if not hedef_set:
        return []
    kok = ayar.kod_kok
    ana = ana_dal_bul(kok, str(ayar.ham.get("kos", {}).get("ana_dal") or ""))
    if not ana:
        return []
    aktif = _aktif_dal(kok)
    rc, out, _ = _git(kok, "for-each-ref", "--format=%(refname:short)", "refs/heads/")
    if rc != 0 or not out:
        return []
    uyarilar: list[dict[str, Any]] = []
    for dal in out.splitlines():
        dal = dal.strip()
        if not dal or dal in (ana, aktif):
            continue
        rc_n, n_s, _ = _git(kok, "rev-list", "--count", f"{ana}..{dal}")
        if rc_n != 0 or not n_s.isdigit() or int(n_s) <= 0:
            continue
        degisen = set(_degisen_dosyalar(kok, ana, dal))
        kesisim = sorted(d for d in hedef_set if d in degisen)
        if kesisim:
            uyarilar.append({"dal": dal, "dosyalar": kesisim, "onde": int(n_s)})
    return uyarilar


def _etiket_adi(dal: str) -> str:
    temiz = dal.replace("/", "-").replace(" ", "_")
    damga = datetime.now().strftime("%Y%m%d-%H%M")
    return f"{ARSIV_ONEK}{temiz}-{damga}"


def _test_komutu_coz(ayar: Ayar, verilen: str) -> str:
    if verilen.strip():
        return verilen.strip()
    for bolum in ("dogrulama", "proje", "kos"):
        ham = ayar.ham.get(bolum, {})
        if isinstance(ham, dict):
            komut = str(ham.get("test") or ham.get("test_komut") or "").strip()
            if komut:
                return komut
    return ""


def _bir_dal_tasi(ayar: Ayar, ana: str, dal: str, test_komut: str, uygula: bool) -> dict[str, Any]:
    kok = ayar.kod_kok
    rc_n, n_s, _ = _git(kok, "rev-list", "--count", f"{ana}..{dal}")
    onde = int(n_s) if rc_n == 0 and n_s.isdigit() else 0
    if onde == 0:
        return {"dal": dal, "durum": "atlandi", "neden": "ana daldan ileri commit yok"}

    temiz, cakis, agac = _cakisma_sina(kok, ana, dal)
    if not temiz:
        return {"dal": dal, "durum": "cakisma", "cakisan_dosyalar": cakis, "neden": "çakışma var, ana dala dokunulmadı"}

    if not uygula:
        return {"dal": dal, "durum": "hazir", "onde": onde, "agac": agac, "test_komut": test_komut or "(yok)"}

    # İzole geçici iş ağacında birleşmiş ağacı kur ve testi çalıştır
    with tempfile.TemporaryDirectory(prefix="yh-dal-bekci-") as tmp:
        wt = Path(tmp) / "agac"
        rc_a, _, err_a = _git(kok, "worktree", "add", "--detach", "-q", str(wt), ana)
        if rc_a != 0:
            return {"dal": dal, "durum": "hata", "neden": f"geçici iş ağacı açılamadı: {err_a[:160]}"}
        try:
            rc_m, _, err_m = _git(wt, "merge", "--no-ff", "--no-commit", dal)
            if rc_m != 0:
                _git(wt, "merge", "--abort")
                return {"dal": dal, "durum": "cakisma", "neden": f"merge başarısız: {err_m[:160]}"}
            if test_komut:
                r = subprocess.run(
                    test_komut,
                    cwd=wt,
                    shell=True,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=900,
                    check=False,
                )
                if r.returncode != 0:
                    kuyruk = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()[-300:]
                    return {"dal": dal, "durum": "test_kaldi", "neden": f"test rc={r.returncode}: {kuyruk}"}
        finally:
            _git(kok, "worktree", "remove", "--force", str(wt))
            _git(kok, "worktree", "prune")

    # Test geçti -> arşiv etiketi + ana dala güvenli merge --no-ff (push YOK)
    rc_ana_sha, ana_sha, _ = _git(kok, "rev-parse", f"refs/heads/{ana}")
    rc_dal_sha, dal_sha, _ = _git(kok, "rev-parse", f"refs/heads/{dal}")
    if rc_ana_sha != 0 or rc_dal_sha != 0:
        return {"dal": dal, "durum": "hata", "neden": "dal SHA okunamadı"}

    etiket = _etiket_adi(dal)
    _git(kok, "tag", etiket, dal_sha)

    rc_ct, commit_sha, err_ct = _git(
        kok, "commit-tree", agac, "-p", ana_sha, "-p", dal_sha, "-m", f"yh dal-bekci: {dal} -> {ana}"
    )
    if rc_ct != 0 or not commit_sha:
        _git(kok, "tag", "-d", etiket)
        return {"dal": dal, "durum": "hata", "neden": f"birleştirme commit'i kurulamadı: {err_ct[:160]}"}

    if _aktif_dal(kok) == ana:
        rc_ff, _, err_ff = _git(kok, "merge", "--ff-only", commit_sha)
        if rc_ff != 0:
            _git(kok, "tag", "-d", etiket)
            return {"dal": dal, "durum": "hata", "neden": f"ana dal güncellenemedi (kirli olabilir): {err_ff[:160]}"}
    else:
        rc_up, _, err_up = _git(kok, "update-ref", f"refs/heads/{ana}", commit_sha, ana_sha)
        if rc_up != 0:
            _git(kok, "tag", "-d", etiket)
            return {"dal": dal, "durum": "hata", "neden": f"ana dal ref güncellenemedi: {err_up[:160]}"}

    # Dal başka iş ağacında takılı değilse güvenli (-d) silmeyi dene
    rc_d, _, _ = _git(kok, "branch", "-d", dal)
    return {
        "dal": dal,
        "durum": "tasindi",
        "ana_dal": ana,
        "commit": commit_sha[:8],
        "etiket": etiket,
        "dal_silindi": rc_d == 0,
    }


def tasi(
    ayar: Ayar,
    dal: str = "",
    *,
    hepsi: bool = False,
    test_komut: str = "",
    uygula: bool = False,
) -> dict[str, Any]:
    """Çakışmasız ve testi geçen yan dalları yerel ana dala taşır (push YOK, -D YOK)."""
    kok = ayar.kod_kok
    if shutil.which("git") is None:
        raise YhHata("git bulunamadı")
    ana = ana_dal_bul(kok, str(ayar.ham.get("kos", {}).get("ana_dal") or ""))
    if not ana:
        raise YhHata("ana dal bulunamadı")
    komut = _test_komutu_coz(ayar, test_komut)
    if dal:
        hedefler = [dal]
    elif hepsi:
        rapor = tara(ayar)
        hedefler = [x["dal"] for x in rapor["birlesmemis"] if x["cakisma_yok"]]
    else:
        raise YhHata("--dal <ad> veya --hepsi gerekli")
    sonuclar = [_bir_dal_tasi(ayar, ana, d, komut, uygula=uygula) for d in hedefler]
    return {"ana_dal": ana, "uygula": uygula, "sonuclar": sonuclar}


def temizle_agac(ayar: Ayar, *, uygula: bool = False) -> dict[str, Any]:
    """Ölü kayıtları budar; yalnız TEMİZ ve ANA DALA BİRLEŞMİŞ ikincil iş ağaçlarını kaldırır."""
    kok = ayar.kod_kok
    ana = ana_dal_bul(kok, str(ayar.ham.get("kos", {}).get("ana_dal") or ""))
    agaclar = _worktree_listesi(kok, ana)
    prunable_olanlar = [w for w in agaclar if w["prunable"] and not w["ana_agac"]]
    silinecekler = [
        w
        for w in agaclar
        if not w["ana_agac"] and not w["prunable"] and w["birlesmis"] and w["kirli_dosya"] == 0
    ]
    korunanlar = [
        w
        for w in agaclar
        if not w["ana_agac"] and not w["prunable"] and (not w["birlesmis"] or w["kirli_dosya"] > 0)
    ]

    prune_cikti = ""
    kaldirilan: list[str] = []
    if uygula:
        _, p_out, p_err = _git(kok, "worktree", "prune", "-v")
        prune_cikti = (p_out + "\n" + p_err).strip()
        for w in silinecekler:
            rc, _, _ = _git(kok, "worktree", "remove", w["yol"])
            if rc == 0:
                kaldirilan.append(w["yol"])
    else:
        _, p_out, p_err = _git(kok, "worktree", "prune", "--dry-run", "-v")
        prune_cikti = (p_out + "\n" + p_err).strip()

    return {
        "uygula": uygula,
        "prune_cikti": prune_cikti,
        "olu_sayisi": len(prunable_olanlar),
        "temiz_birlesmis_aday": [w["yol"] for w in silinecekler],
        "kaldirilan": kaldirilan,
        "korunan": [
            {"yol": w["yol"], "dal": w["dal"], "kirli": w["kirli_dosya"], "birlesmis": w["birlesmis"]}
            for w in korunanlar
        ],
    }


def metin_tara(rapor: dict[str, Any]) -> str:
    satirlar = [
        f"DAL-BEKÇİ ({rapor['ana_dal']} · aktif: {rapor['aktif_dal'] or 'ayrık'})",
        f"- Toplam yerel dal: {rapor['toplam_dal']} · birleşmemiş: {len(rapor['birlesmemis'])}",
        (
            f"- İş ağacı (worktree): {rapor['worktree_toplam']} · ölü: {rapor['olu_worktree']} · "
            f"kirli: {rapor['kirli_worktree']} · temiz-birleşmiş: {rapor['temiz_birlesmis_worktree']}"
        ),
    ]
    for b in rapor["birlesmemis"][:25]:
        dur = "temiz" if b["cakisma_yok"] else f"ÇAKIŞMA({len(b['cakisan_dosyalar'])})"
        yas = f"{b['yas_saat']}sa" if b["yas_saat"] >= 0 else "?"
        satirlar.append(f"  - {b['dal']}: +{b['onde']} commit · {b['dosya_sayisi']} dosya · {yas} · {dur}")
    if len(rapor["birlesmemis"]) > 25:
        satirlar.append(f"  ... +{len(rapor['birlesmemis']) - 25} dal daha (--json ile tamamı)")
    return "\n".join(satirlar)


__all__ = ["ana_dal_bul", "cakisma_denetle", "metin_tara", "tara", "tasi", "temizle_agac"]

"""MOT-KOS-70a: iş ağacı yaşam döngüsü (F-0052). Her paralel iş kendi git worktree'sinde koşar: `.yh-is/<kod>`.

- aç: açık dal HEAD'inden yeni dal `yh/is/<KOD>` ve `.yh-is/<kod>` klasörü; içine `.yh-yuva` işareti yazılır.
- kapat: işaret silinir, ağaç kaldırılır; commit'siz iş varsa kaldırılmaz (ezmez). Dal, tabandan ileri commit taşıyorsa kalır.
- bayat: işareti eski ya da işareti olmayan ağaçlar temizlenir; commit'siz işi olan ağaç yerinde bırakılır, rapora yazılır.
Ana ağaca, indekse ve stash'e dokunulmaz: yalnız `worktree add/remove/prune` ve `branch -d`. Zorla silme yok.

MOT-KOS-105b (K-0269): `.yolharitasi.toml` içinde `[kos] is_klasoru = "E:/yh-is"` verilirse yeni ağaçlar ana diskte değil
`<is_klasoru>/<proje>-<iz>/<kod>` altında açılır (ikinci disk ya da kişinin kurduğu ağ paylaşımı). Öntanım kapalı (`.yh-is`).
Klasör yoksa yaratılmaz, ağaç açılmaz (iş ana kökte seri yürür). Eski `.yh-is` ağaçları taşınmaz, silinmez; bayat
temizlik ikisini de görür."""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
import tomllib
from pathlib import Path
from typing import Any

DIZIN = ".yh-is"
ISARET = ".yh-yuva"
DAL_ONEK = "yh/is/"
ALT_DAL_ONEK = "yh/dal/"
BAYAT_SN = 6 * 3600


class IsAgaciHata(Exception):
    pass


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr + r.stdout).strip()


def _ad(kod: str) -> str:
    ad = kod.strip().lower()
    if not ad or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in ad):
        raise IsAgaciHata(f"geçersiz kod: {kod!r}")
    return ad


def is_klasoru(kok: Path) -> Path | None:
    """`[kos] is_klasoru` ayarı (göreli yol köke göre); verilmemişse None."""
    try:
        ham = tomllib.loads((kok / ".yolharitasi.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    kos = ham.get("kos")
    v = kos.get("is_klasoru") if isinstance(kos, dict) else None
    if not isinstance(v, str) or not v.strip():
        return None
    p = Path(v.strip()).expanduser()
    return p if p.is_absolute() else kok / p


def dizin(kok: Path) -> Path:
    """Yeni iş ağaçlarının üst klasörü: ayar varsa `<is_klasoru>/<proje>-<iz>` (aynı adlı iki proje çakışmaz), yoksa `.yh-is`."""
    ust = is_klasoru(kok)
    if ust is None:
        return kok / DIZIN
    iz = hashlib.sha1(str(kok.resolve()).lower().encode("utf-8")).hexdigest()[:6]
    ad = "".join(c if c in "abcdefghijklmnopqrstuvwxyz0123456789-_" else "-" for c in kok.resolve().name.lower())
    return ust / f"{ad.strip('-')[:40] or 'proje'}-{iz}"


def yol(kok: Path, kod: str) -> Path:
    return dizin(kok) / _ad(kod)


def dal(kod: str) -> str:
    return DAL_ONEK + kod.strip().upper()


def alt_dal_adi(kod: str) -> str:
    """Alt dal (atomik teslimat paketi) için tek sıcak git dalı adı: `yh/dal/<ALT-DAL>`."""
    return ALT_DAL_ONEK + _ad(kod).upper()


def alt_dal_ac(kok: Path, kod: str, simdi: float | None = None) -> Path:
    """Alt dal için tek sıcak iş ağacı ve `yh/dal/<ALT-DAL>` dalı açar (varsa mevcut olanı döner)."""
    ad = _ad(kod)
    wt = dizin(kok) / f"dal-{ad}"
    d_adi = alt_dal_adi(kod)
    if wt.exists():
        isaretle_yol = wt / ISARET
        if not isaretle_yol.exists():
            _isaret_yaz(wt, f"DAL-{ad}", time.time() if simdi is None else simdi)
        return wt
    ust = is_klasoru(kok)
    if ust is not None and not ust.is_dir():
        raise IsAgaciHata(f"is_klasoru yok ya da erişilemiyor: {ust}")
    if _g(kok, "rev-parse", "-q", "--verify", f"refs/heads/{d_adi}")[0] == 0:
        rc, cikti = _g(kok, "worktree", "add", "-q", str(wt), d_adi)
    else:
        rc, cikti = _g(kok, "worktree", "add", "-q", "-b", d_adi, str(wt), "HEAD")
    if rc != 0:
        raise IsAgaciHata(f"alt dal iş ağacı açılamadı: {cikti[:200]}")
    _isaret_yaz(wt, f"DAL-{ad}", time.time() if simdi is None else simdi)
    return wt


def alt_dal_kapat(kok: Path, kod: str, dal_koru: bool = True) -> dict[str, str]:
    """Alt dal iş ağacını güvenli kapatır; kirliyse dokunmaz, ileri commit varsa dalı korur."""
    ad = _ad(kod)
    for wt in (dizin(kok) / f"dal-{ad}", kok / DIZIN / f"dal-{ad}"):
        if wt.exists():
            return _kaldir(kok, f"dal-{ad}", _taban(kok), dal_koru=dal_koru, wt=wt)
    return {"kod": kod.upper(), "durum": "yok", "neden": "alt dal iş ağacı yok"}


def _isaret_yaz(wt: Path, kod: str, simdi: float) -> None:
    (wt / ISARET).write_text(
        json.dumps({"kod": kod.strip().upper(), "baslangic": simdi, "son": simdi}, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def isaret_oku(wt: Path) -> dict[str, Any] | None:
    try:
        v = json.loads((wt / ISARET).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return v if isinstance(v, dict) else None


def isaretle(kok: Path, kod: str, simdi: float | None = None) -> bool:
    """Canlı iş ağacının işaretini tazeler (bayat sayılmasın). Ağaç yoksa False."""
    wt = yol(kok, kod)
    v = isaret_oku(wt)
    if v is None:
        return False
    v["son"] = time.time() if simdi is None else simdi
    (wt / ISARET).write_text(json.dumps(v, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def ac(kok: Path, kod: str, simdi: float | None = None) -> Path:
    """Açık dalın HEAD'inden iş ağacı açar; zaten varsa IsAgaciHata."""
    wt = yol(kok, kod)
    if wt.exists():
        raise IsAgaciHata(f"iş ağacı zaten var: {wt}")
    ust = is_klasoru(kok)
    if ust is not None and not ust.is_dir():
        raise IsAgaciHata(f"is_klasoru yok ya da erişilemiyor: {ust} (yaratılmaz; iş ana kökte yürür)")
    rc, cikti = _g(kok, "symbolic-ref", "-q", "HEAD")
    if rc != 0:
        raise IsAgaciHata("açık dal yok (ayrık HEAD): iş ağacı açılmaz")
    cikti = ""
    for bekle in ACMA_BEKLE:
        rc, cikti = _g(kok, "worktree", "add", "-q", "-b", dal(kod), str(wt), "HEAD")
        if rc == 0:
            _isaret_yaz(wt, kod, time.time() if simdi is None else simdi)
            return wt
        # 2026-12-11 (test_esdongu_71c): Windows'ta yükte `worktree add` yarıda düşüp klasörü işaretsiz bırakınca her
        # sonraki deneme "zaten var" diye düştü; iş iki denemede de kapanmadı. Bu çağrının yarattığı yarım ağaç kalkar.
        if not _yarim_kaldir(kok, kod, wt):
            break
        time.sleep(bekle)
    raise IsAgaciHata(f"worktree açılamadı: {cikti[:200]}")


ACMA_BEKLE = (0.5, 1.5, 0.0)  # `worktree add` en çok 3 kez; aralarda bekleme (son deneme sonrası yok)


def _yarim_kaldir(kok: Path, kod: str, wt: Path) -> bool:
    """Bu `ac` çağrısının yarım bıraktığı ağacı ve boş dalı kaldırır (zorlamasız: `worktree remove`, `branch -d`; kayıtsız
    klasör yalnız içinde işaret yoksa silinir, öncesinde yoktu). Yeniden denenebilirse True."""
    import shutil

    if wt.exists() and _g(kok, "worktree", "remove", str(wt))[0] != 0:
        _g(kok, "worktree", "prune")
        liste = _g(kok, "worktree", "list", "--porcelain")[1].replace("\\", "/").lower()
        kayitli = str(wt.resolve()).replace("\\", "/").lower() in liste
        if kayitli or isaret_oku(wt) is not None:
            return False  # git hâlâ tanıyor ya da canlı işaret var: dokunulmaz, iş seriye döner
        shutil.rmtree(wt, ignore_errors=True)
        if wt.exists():
            return False
    _g(kok, "worktree", "prune")
    if _g(kok, "rev-parse", "-q", "--verify", f"refs/heads/{dal(kod)}")[0] == 0:
        _g(kok, "branch", "-q", "-d", dal(kod))  # HEAD'den açıldı, commit yok: -d yeter
    return True


def _kirli(wt: Path) -> list[str]:
    rc, cikti = _g(wt, "status", "--porcelain")
    if rc != 0:
        return ["(durum okunamadı)"]
    return [s for s in cikti.splitlines() if s[3:].strip('"') != ISARET]


def _dal_sil(kok: Path, kod: str, taban: str) -> str:
    """Dalda tabandan ileri commit yoksa siler; varsa bırakır (iş kaybolmaz)."""
    d = dal(kod)
    rc, n = _g(kok, "rev-list", "--count", f"{taban}..{d}")
    if rc != 0:
        return "dal yok"
    if n.strip() != "0":
        return f"dal kaldı ({n.strip()} commit)"
    _g(kok, "branch", "-q", "-D", d)
    return "dal silindi"


def _kaldir(kok: Path, kod: str, taban: str, dal_koru: bool = False, wt: Path | None = None) -> dict[str, str]:
    wt = yol(kok, kod) if wt is None else wt
    kirli = _kirli(wt) if wt.exists() else []
    if kirli:
        return {"kod": kod.upper(), "durum": "kaldi", "neden": f"commit'siz iş var ({len(kirli)} dosya)"}
    (wt / ISARET).unlink(missing_ok=True)
    rc, cikti = _g(kok, "worktree", "remove", str(wt))
    if rc != 0:
        return {"kod": kod.upper(), "durum": "kaldi", "neden": f"kaldırılamadı: {cikti[:120]}"}
    _g(kok, "worktree", "prune")
    return {"kod": kod.upper(), "durum": "kapandi", "neden": "dal korundu" if dal_koru else _dal_sil(kok, kod, taban)}


def _taban(kok: Path) -> str:
    return "HEAD"


def kapat(kok: Path, kod: str, dal_koru: bool = False) -> dict[str, str]:
    for wt in (yol(kok, kod), kok / DIZIN / _ad(kod)):  # ayar sonradan verildiyse eski `.yh-is` ağacı da kapanır
        if wt.exists():
            return _kaldir(kok, kod, _taban(kok), dal_koru, wt)
    return {"kod": kod.upper(), "durum": "yok", "neden": "iş ağacı yok"}


def listele(kok: Path) -> list[Path]:
    """Açık iş ağaçları: ayarlı klasör ve eski `.yh-is` birlikte."""
    sonuc: set[Path] = set()
    for d in {dizin(kok), kok / DIZIN}:
        if d.is_dir():
            sonuc.update(p for p in d.iterdir() if p.is_dir())
    return sorted(sonuc)


def bul(kok: Path, kod: str) -> Path | None:
    """P22: işin açık iş ağacı (ayarlı klasör, yoksa eski `.yh-is`); yoksa None."""
    ad = _ad(kod)
    return next((p for p in (yol(kok, kod), kok / DIZIN / ad) if p.is_dir()), None)


def ac_komutu(kok: Path, kod: str) -> str:
    """`yh is ac`: iş ağacını VS Code'da açan komut (çalıştırılmaz, kişi ya da panel çalıştırır). Ağaç yoksa `YhHata`."""
    from .hata import YhHata

    wt = bul(kok, kod)
    if wt is None:
        raise YhHata(f"{kod}: iş ağacı yok (beklenen yer: {yol(kok, kod)})")
    return f'code "{wt}"'


def bayat_temizle(
    kok: Path, simdi: float | None = None, sure: float = BAYAT_SN, canli: set[str] | None = None
) -> list[dict[str, str]]:
    """Bayat ağaçları kaldırır: işareti yok / `son` süreyi aşmış ve `canli` kodlar arasında değil. Rapor satırları döner."""
    t = time.time() if simdi is None else simdi
    canli = {c.upper() for c in (canli or set())}
    rapor: list[dict[str, str]] = []
    for p in listele(kok):
        v = isaret_oku(p)
        kod = str(v["kod"]) if v and v.get("kod") else p.name.upper()
        if kod.upper() in canli:
            continue
        son = v.get("son") if v else None
        if isinstance(son, (int, float)) and t - float(son) < sure:
            continue
        rapor.append(_kaldir(kok, p.name, _taban(kok), wt=p))
    _g(kok, "worktree", "prune")
    return rapor

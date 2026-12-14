"""MOT-KOS-71a: biten iş ağacının dalını açık dala birleştir (F-0052).

- `git merge --no-ff yh/is/<KOD>` ana kökte. Birleşecek commit yoksa hiçbir şey yapılmaz.
- Çakışma: `merge --abort`, dal korunur, çakışan dosyalar dosya kaydına (tahmine) eklenir, madde ara kaydıyla seri sıraya döner
  (dal commit'leri `önceki iz`de görünür; iş yeniden yazılmaz).
- Birleşim sonrası yalnız maddenin `dogrulama::` komutları + alanın bitti komutu koşar (tüm takım değil, K-0217).
  Kırılırsa birleşim `git revert -m 1` ile geri alınır (geçmiş silinmez) ve engel sorunu açılır; dal yine korunur.
- Başarıda iş ağacı kapatılır (dal birleşmiş olduğundan silinir).
Zorla işlem yok: reset, stash, checkout yok.
"""

from __future__ import annotations

import contextlib
import subprocess
from pathlib import Path
from typing import Any

from . import is_agaci
from .ayar import Ayar
from .hata import YhHata

MESAJ_ON = "yh kos birleşim"
REFLOG_ON = "merge " + is_agaci.DAL_ONEK


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr + r.stdout).strip()


def yama_esdeger(kok: Path, ana: str, dal: str) -> bool:
    """EKO-KSF-34: dalın her commit'inin eşi `ana`da mı (`git cherry` yalnız `-`). Ata ilişkisi olmasa da iş ana daldadır.
    Dal yoksa ya da önde commit'i yoksa False."""
    rc, c = _g(kok, "cherry", ana, dal)
    satirlar = c.splitlines()
    return rc == 0 and bool(satirlar) and all(s.startswith("-") for s in satirlar)


def _komutlar(ayar: Ayar, kod: str) -> list[str]:
    from .islem import _yukle

    h = _yukle(ayar)
    m = h.madde(kod)
    komutlar = [k.strip().strip("`") for k in m.alanlar.get("dogrulama", [])]
    kat = h.not_kategori_kodu(m.alan)
    if kat in ayar.bitti_komut:
        komutlar.append(ayar.bitti_komut[kat])
    return komutlar


def _kimlik(ayar: Ayar, kod: str) -> str:
    """Ara kayıt madde kimliğiyle adlanır (paket `ara.oku(ayar, m.id)` ile okur). Madde bulunamazsa kod kalır."""
    from .islem import _yukle

    try:
        return _yukle(ayar).madde(kod).id
    except YhHata:
        return kod


def _cakisma(ayar: Ayar, kod: str, dal: str, neden: str) -> dict[str, Any]:
    from . import ara, dosya_tahmin, olay

    kok = ayar.kok
    _, u = _g(kok, "diff", "--name-only", "--diff-filter=U")
    dosyalar = [s.strip() for s in u.splitlines() if s.strip()]
    _g(kok, "merge", "--abort")
    kayit = dosya_tahmin.kaydet_gercek(ayar, kod, dosyalar)
    ara.ekle(
        ayar, _kimlik(ayar, kod), kod,
        f"birleşim çakıştı ({', '.join(dosyalar[:3]) or neden[:60]}); dal {dal} korundu",
        sirada=f"seri sıra: dal {dal} üstüne ana dalı al, çakışmayı çöz, yeniden birleştir",
    )
    olay.yaz(ayar.durum_dizini, "birlesim_cakisma", id=kod, dal=dal, dosyalar=dosyalar[:10])
    is_agaci.kapat(kok, kod)
    return {"kod": kod, "durum": "cakisma", "dal": dal, "dosyalar": dosyalar, "kayit": kayit}


def _kirildi(ayar: Ayar, kod: str, dal: str, sha: str, komut: str, cikti: str) -> dict[str, Any]:
    from . import islem, olay

    kok = ayar.kok
    rc, c = _g(kok, "revert", "-m", "1", "--no-edit", sha)
    if rc != 0:
        _g(kok, "revert", "--abort")
    geri = "geri alındı" if rc == 0 else f"GERİ ALINAMADI: {c[:100]}"
    olay.yaz(ayar.durum_dizini, "birlesim_kirildi", id=kod, dal=dal, komut=komut, geri=geri)
    with contextlib.suppress(YhHata):
        islem.sorun(
            ayar, kod, f"Birleşim sonrası doğrulama geçmedi: {komut}"[:120], "engel",
            belirti=f"{dal} birleşimi {geri}; dal korundu. Çıktı: {cikti[-200:]}",
        )
    is_agaci.kapat(kok, kod, dal_koru=True)  # geri alınca dal "birleşmiş" görünür; silinirse iş kaybolur
    return {"kod": kod, "durum": "kirildi", "dal": dal, "komut": komut, "geri": geri}


def birlestir(ayar: Ayar, kod: str) -> dict[str, Any]:
    """İş dalını açık dala birleştirir. Durum: yok | bos | birlesti | cakisma | kirildi | hata."""
    from .kanit import komut_calistir

    kod = kod.strip().upper()
    kok = ayar.kok
    dal = is_agaci.dal(kod)
    if _g(kok, "rev-parse", "-q", "--verify", f"refs/heads/{dal}")[0] != 0:
        return {"kod": kod, "durum": "yok", "neden": "iş dalı yok"}
    if _g(kok, "symbolic-ref", "-q", "HEAD")[0] != 0:
        return {"kod": kod, "durum": "hata", "neden": "açık dal yok (ayrık HEAD)"}
    rc, n = _g(kok, "rev-list", "--count", f"HEAD..{dal}")
    if rc != 0 or n.strip() == "0":
        is_agaci.kapat(kok, kod)
        return {"kod": kod, "durum": "bos", "neden": "birleşecek commit yok"}
    rc, c = _g(kok, "merge", "--no-ff", "-m", f"{MESAJ_ON}: {kod}", dal)
    if rc != 0:
        if "CONFLICT" in c or _g(kok, "rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
            return _cakisma(ayar, kod, dal, c)
        return {"kod": kod, "durum": "hata", "neden": c[:200]}  # örn. kirli ağaç dosyası ezilecekti: birleşim başlamadı
    _, sha = _g(kok, "rev-parse", "HEAD")
    for komut in _komutlar(ayar, kod):
        ok, cikti = komut_calistir(komut, kok, ayar.zaman_asimi)
        if not ok:
            return _kirildi(ayar, kod, dal, sha, komut, cikti)
    is_agaci.kapat(kok, kod)
    return {"kod": kod, "durum": "birlesti", "dal": dal, "sha": sha[:10]}


def yeni_reflog(ayar: Ayar, once_reflog: str) -> list[str] | None:
    """`once_reflog` (`<sha> <ad>`) sonrası HEAD reflog girdilerinin konuları (yeniden eskiye); bulunamazsa None."""
    rc, s = _g(ayar.kod_kok, "reflog", "-n", "30", "--format=%H|%gs")
    if rc != 0 or not once_reflog:
        return None
    once = once_reflog.split()[0]
    yeni: list[str] = []
    for satir in s.splitlines():
        h, _, ad = satir.partition("|")
        if h == once:
            return yeni
        yeni.append(ad)
    return None


def surucu_birlesimi(ayar: Ayar, once_reflog: str, onekler: tuple[str, ...] = ()) -> bool:
    """İhlal izi için: `once_reflog` (`<sha> <ad>`) sonrası HEAD hareketlerinin hepsi sürücü birleşimi ya da geri alması mı.
    `onekler` verilirse kabul edilen reflog önekleri onlardır (ekip kapanış commit'i gibi)."""
    yeni = yeni_reflog(ayar, once_reflog)
    return bool(yeni) and all(a.startswith(onekler or (REFLOG_ON, "revert:")) for a in yeni or ())

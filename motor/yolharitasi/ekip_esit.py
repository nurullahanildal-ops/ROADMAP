"""Ekip kipinde iki makinenin kendiliğinden eşitlenmesi (kişi isteği 2026-12-06). `ekip dinle` her turda (dakikada
bir, fetch'ten sonra) çağırır. Bu makinede koşu sürüyorsa hiçbir şey yapılmaz: koşu kendi commit / push / `oto_al`
akışını yürütür. Koşu yoksa:

- Ana dal `origin/<ana>`'nın gerisindeyse ileri sarılır (`--ff-only`: yerel değişikliği ezecekse git reddeder).
- Üye: işi ana dala birleşmiş `yh/<makine>/*` dalında duruyorsa ana dala geçer, sonra ileri sarar.
- Ana: bekleyen ekip dalları sınanır, geçen birleştirilip itilir (`ekip_kos.oto_al`, `[ekip] oto_al`).
- Ana: yalnız harita notları değişmiş ve `SAKIN_SN` boyunca dokunulmamışsa commit'lenir (kişi Obsidian'da yazarken
  araya girilmez); ana dal uzaktan ilerideyse itilir (`ekip_kos.ana_it`, zorlamasız).

`dinle` turu bunu ayrı süreçte başlatır (`arka_baslat`, `yh ekip esitle`): dal sınaması dakikalar sürer, nabız ve
uzak istek beklemesin. Tur başına en çok bir ekip dalı sınanır; çakışan tur kilitle (`KILIT`) hemen çıkar.

Açma: `[ekip] oto_esitle = true`. Ağaçta harita notu dışında değişiklik varken, birleşme / rebase ortasında, ana
makine ana dalda değilken dokunulmaz. Force push yok.
"""

from __future__ import annotations

import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from . import ekip, ekip_kos, olay
from .ayar import Ayar
from .hata import YhHata

SAKIN_SN = 600  # harita notuna bu süre dokunulmamışsa commit'lenir
KILIT = "ekip_esit.kilit"
ONEK = "eşitleme"


def acik(ayar: Ayar) -> bool:
    return bool(ayar.ham.get("ekip", {}).get("oto_esitle")) and bool(ekip_kos.rol(ayar.kok))


def _g(kok: Path, *argv: str, zaman: int = 120) -> tuple[int, str, str]:
    return ekip_kos._git(kok, *argv, zaman=zaman)


def _sha(kok: Path, ref: str) -> str:
    kod, out, _ = _g(kok, "rev-parse", "--verify", "--quiet", ref, zaman=20)
    return out if kod == 0 else ""


def _ata_mi(kok: Path, ata: str, torun: str) -> bool:
    return _g(kok, "merge-base", "--is-ancestor", ata, torun, zaman=30)[0] == 0


def _ortada(kok: Path) -> bool:
    """Birleşme, rebase, cherry-pick ya da revert yarıda mı."""
    for ad in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        yol = _g(kok, "rev-parse", "--git-path", ad, zaman=20)[1]
        if yol and (kok / yol if not Path(yol).is_absolute() else Path(yol)).exists():
            return True
    return False


def _ileri_sar(kok: Path, ana: str) -> str:
    uzak = f"{ekip.uzak_adi(kok)}/{ana}"
    bas, son = _sha(kok, "HEAD"), _sha(kok, uzak)
    if not son or bas == son or not _ata_mi(kok, "HEAD", uzak):
        return ""
    kod, _, e = _g(kok, "merge", "--ff-only", "--quiet", uzak)
    if kod != 0:
        return f"{ONEK}: {ana} ileri sarılamadı: {e[:160]}"
    return f"{ONEK}: {ana} ileri sarıldı ({bas[:8]} → {son[:8]})"


def _uye_ana_dala(kok: Path, ana: str) -> str:
    """Üye, birleşmiş iş dalında boşta duruyorsa ana dala geçer. Birleşmemiş işi olan dala dokunulmaz."""
    dal = _g(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1]
    if not dal.startswith(f"yh/{ekip.makine_adi(kok)}/"):
        return ""
    if not _ata_mi(kok, "HEAD", f"{ekip.uzak_adi(kok)}/{ana}"):
        return ""
    kod, _, e = _g(kok, "checkout", "--quiet", ana)
    return f"{ONEK}: {dal} birleşmiş, {ana} dalına geçildi" if kod == 0 else f"{ONEK}: {ana} dalına geçilemedi: {e[:160]}"


def _uretilenleri_birak(ayar: Ayar, kirli: list[str]) -> list[str]:
    """Üye ana dalda: kodun bütünüyle ürettiği notlar (Roadmap, SIMDI, Bitiş, Tanıtım) ana makineden commit'li gelir.
    Yereldeki üretim farkı `--ff-only`'yi engelliyordu (2026-12-08: laptop ana dalı 5 commit geride kaldı); bu farklar
    geri alınır, sonraki `yh uret` yeniden yazar. Başka not ya da kod farkına dokunulmaz. Dönüş: geri alınan yollar."""
    from .uretilen import NOTLAR

    try:
        on = ayar.harita.resolve().relative_to(ayar.kok.resolve()).as_posix()
    except ValueError:
        return []
    uretilen = {f"{on}/{ad}" if on != "." else ad for ad in NOTLAR}
    birak = [y for y in kirli if y in uretilen]
    if birak and _g(ayar.kok, "checkout", "--quiet", "--", *birak, zaman=60)[0] != 0:
        return []
    return birak


def _notlari_commitle(ayar: Ayar, kirli: list[str], saat: Callable[[], float]) -> str:
    zamanlar = [(ayar.kok / y).stat().st_mtime for y in kirli if (ayar.kok / y).is_file()]
    if zamanlar and saat() - max(zamanlar) < SAKIN_SN:
        return ""
    _g(ayar.kok, "add", "-A", "--", *kirli, zaman=60)
    if _g(ayar.kok, "diff", "--cached", "--quiet", zaman=30)[0] == 0:
        return ""
    kod, _, e = _g(ayar.kok, "commit", "--quiet", "-m", "yh: harita notları (oto eşitleme)")
    return f"{ONEK}: harita notları commit'lendi ({len(kirli)} dosya)" if kod == 0 else f"{ONEK}: commit olmadı: {e[:160]}"


def _kosu_var(ayar: Ayar) -> bool:
    from . import ekip_uzak, kos

    return ekip_uzak._kosu(ayar, kos.yasiyor)[0]


def _tur(ayar: Ayar, saat: Callable[[], float]) -> list[str]:
    from . import engel_iz

    kok, rol, ana = ayar.kok, ekip_kos.rol(ayar.kok), ekip_kos.ana_dal(ayar)
    # 2026-12-11: iki koruma eskiden sessizdi (eşitleme durur, sebep görünmezdi); şimdi `koruma_engel` kaydına yazar
    if _ortada(kok):
        engel_iz.yaz(ayar, "esitle", "birleşme / rebase / cherry-pick ortasında: bitir ya da --abort")
        return []
    kirli = ekip_kos.kirli_yollar(kok)
    if kirli and not ekip_kos.yalniz_harita(ayar, kirli):  # kişinin ya da yarım işin kod değişikliği: dokunulmaz
        engel_iz.yaz(ayar, "esitle", engel_iz.kirli_neden([y for y in kirli if not ekip_kos.yalniz_harita(ayar, [y])]))
        return []
    engel_iz.sil(ayar, "esitle")
    satir: list[str] = []
    if rol == "uye" and (s := _uye_ana_dala(kok, ana)):
        satir.append(s)
    if _g(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1] != ana:
        return satir
    uzak_ana = f"{ekip.uzak_adi(ayar.kok)}/{ana}"
    if rol == "uye" and kirli and _sha(kok, "HEAD") != _sha(kok, uzak_ana) and _ata_mi(kok, "HEAD", uzak_ana):
        _uretilenleri_birak(ayar, kirli)
    if s := _ileri_sar(kok, ana):
        satir.append(s)
    if rol != "ana":
        return satir
    satir += ekip_kos.oto_al(ayar, en_cok=1, dur=lambda: _kosu_var(ayar))  # kapalıysa []
    kirli = ekip_kos.kirli_yollar(kok)
    if kirli and ekip_kos.yalniz_harita(ayar, kirli) and (s := _notlari_commitle(ayar, kirli, saat)):
        satir.append(s)
    uzak = f"{ekip.uzak_adi(ayar.kok)}/{ana}"
    if _sha(kok, "HEAD") != _sha(kok, uzak) and not _ata_mi(kok, "HEAD", uzak):
        satir.append(ekip_kos.ana_it(ayar).replace("ekip:", f"{ONEK}:", 1))
    return satir


def tur(ayar: Ayar, kosu: bool, saat: Callable[[], float] = time.time) -> list[str]:
    """Dinle turunun eşitleme adımı. Döner: olay satırları (bir şey yapılmadıysa boş)."""
    if kosu or not acik(ayar):
        return []
    kilit = olay.Kilit(ayar.durum_dizini, bekle=0.0, ad=KILIT)
    try:
        kilit.__enter__()
    except YhHata:  # kilit meşgul: başka tur sürüyor
        return []
    try:
        satir = _tur(ayar, saat)
    finally:
        kilit.__exit__(None, None, None)
    if satir:
        olay.yaz(ayar.durum_dizini, "ekip_esitle", satirlar=satir[:10])
    return satir


def arka_baslat(ayar: Ayar) -> str:
    """`yh ekip esitle`'yi penceresiz, beklemeden başlatır (dinle görevininkiyle aynı yol). Döner: tek satır not."""
    from . import ekip_uzak

    komut = [*ekip_uzak.gorev_komutu(ayar.kok)[:-1], "esitle"]  # ... ekip dinle -> ... ekip esitle
    ek: dict[str, object] = {"start_new_session": True}
    if os.name == "nt":  # kos.py ile aynı: gizli konsol çocuklara (git) miras kalır, pencere açılmaz
        ek = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    try:
        subprocess.Popen(  # noqa: S603  sabit komut: bu depo yh.py
            komut, cwd=ayar.kok, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            close_fds=True, **ek,  # type: ignore[call-overload]
        )
    except OSError as e:
        return f"{ONEK}: başlatılamadı: {e}"[:200]
    return ""


def komut(ayar: Ayar) -> str:
    """`yh ekip esitle`: tek tur, bu makinede koşu varsa hiçbir şey yapmaz."""
    satir = tur(ayar, _kosu_var(ayar))
    return " · ".join(satir) if satir else f"{ONEK}: yapılacak iş yok"

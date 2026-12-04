"""Sürücü yazma kuyruğu (MOT-KOS-32b, F-0014): sürücü canlıyken sohbetten gelen `yh` yazıları (fikir, karar, ekle, bagla)
ağaca yazılmaz, `_durum/kuyruk/` altına sıralı girer; sürücü madde arasında ve bitişte sırayla uygular, olay yazar."""

from __future__ import annotations

import contextlib
import io
import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .ayar import Ayar

KUYRUK_DIZINI = "kuyruk"
HATALI_DIZINI = "hatali"
UYGULA_ORTAM = "YH_KUYRUK_UYGULA"
YAZAN_KOMUTLAR = ("fikir", "karar", "ekle", "bagla")
FIKIR_OKUMA = ("havuz", "liste", "surdur")  # surdur canlı sürücüde salt durum döner (MOT-BAS-146)


def dizin(ayar: Ayar) -> Path:
    return ayar.durum_dizini / KUYRUK_DIZINI


def kuyruga_girer(argv: list[str]) -> bool:
    """Komut yazan türden mi (kuyruğa girebilir)? Okuma kipleri (`karar` listesi, `fikir liste`) girmez."""
    args = [x for x in argv]
    if "--kok" in args:
        i = args.index("--kok")
        del args[i : i + 2]
    args = [x for x in args if not x.startswith("--kok=")]
    if not args or args[0] not in YAZAN_KOMUTLAR:
        return False
    if args[0] == "fikir":
        return len(args) > 1 and args[1] not in FIKIR_OKUMA
    if args[0] == "karar":
        return len(args) > 1 and not args[1].startswith("-")
    return True


def surucu_canli(ayar: Ayar) -> bool:
    """Yaşayan sürücü var mı (taze canlı dosya, sürücü kaydı, pid yaşıyor)?"""
    from . import kos

    if os.environ.get("YH_KOS_SURUCU") or os.environ.get(UYGULA_ORTAM):
        return False
    v = kos.canli_oku(ayar)
    return isinstance(v.get("surucu"), dict) and kos.canli_bayat(ayar) is None


def fikir_durumu(ayar: Ayar, kimlik: str) -> dict[str, Any]:
    """Sürücü canlıyken `fikir surdur` (MOT-BAS-146): adım yürütülmez, kuyruğa kayıt girmez, kutu cevabı tüketilmez;
    dış ajana JSON durum döner. `kos` adımında bütün maddeler bittiyse kayıt kapanır (yalnız `_durum`)."""
    from . import kos, kutu, surucu

    kayit = surucu.oku(ayar, kimlik)
    if kayit.get("durum") == "bitti":
        return {**surucu._cikti(kayit), "durum": "bitti"}
    kid = kayit.get("bekleyen_kutu", "")
    k = kutu.bul(kid) if kid else None
    if k is not None and k.get("durum") == kutu.DURUM_BEKLIYOR:
        return surucu._cikti(kayit, "kutu", surucu._soru_ozeti(k))
    if kayit["adim"] != "kos":
        return {**surucu._cikti(kayit, "kos"), "ertelendi": True}
    kodlar = [str(x) for x in kayit["sonuc"].get("yerlestir", {}).get("maddeler", [])]
    d = kos.izle(ayar, kodlar)
    if d["biten"] == d["toplam"]:
        return surucu.kos_adimi(ayar, kayit)  # bitiş dalı: koşu devretmez
    sorular = surucu._madde_sorulari(ayar, kodlar)
    return {**surucu._cikti(kayit, "kutu" if sorular else "kos", sorular), "kos": {**d, "devir": ""}}


def ekle(ayar: Ayar, argv: list[str], saat: Callable[[], float] = time.time) -> Path:
    """Yazıyı kuyruğa alır; dosya adı sıra korur (zaman damgası + sayaç)."""
    from . import olay

    d = dizin(ayar)
    d.mkdir(parents=True, exist_ok=True)
    n = len(list(d.glob("*.json")))
    while True:
        yol = d / f"{int(saat() * 1000):015d}-{n:04d}.json"
        if not yol.exists():
            break
        n += 1
    yol.write_text(
        json.dumps({"argv": argv, "zaman": olay.simdi()}, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    olay.yaz(ayar.durum_dizini, "kos_kuyruk_ekle", dosya=yol.name, komut=argv[0] if argv else "")
    return yol


def bekleyen(ayar: Ayar) -> list[Path]:
    return sorted(dizin(ayar).glob("*.json")) if dizin(ayar).is_dir() else []


def uygula(ayar: Ayar, calistir: Callable[[list[str]], int] | None = None) -> list[str]:
    """Kuyruğu sırayla uygular. Başarılı: dosya silinir, `kos_kuyruk_uygula`; hata: `kuyruk/hatali/`'ya taşınır,
    `kos_kuyruk_hata` (kuyruk durmaz). Dönüş: uygulanan dosya adları."""
    from . import cli, olay

    calistir = calistir or cli.calistir
    yapilan: list[str] = []
    onceki = os.environ.get(UYGULA_ORTAM)
    os.environ[UYGULA_ORTAM] = "1"
    try:
        for yol in bekleyen(ayar):
            try:
                argv = [str(x) for x in json.loads(yol.read_text(encoding="utf-8"))["argv"]]
            except (OSError, ValueError, KeyError, TypeError):
                _hataliya(ayar, yol, "kayıt okunamadı")
                continue
            if "--kok" not in argv:
                argv = ["--kok", str(ayar.kok), *argv]
            cikti = io.StringIO()
            try:
                with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
                    rc = calistir(argv)
                hata = "" if rc == 0 else f"çıkış {rc}: {cikti.getvalue().strip()[:200]}"
            except Exception as e:  # noqa: BLE001 — bir yazının hatası kuyruğu durdurmaz
                hata = f"{type(e).__name__}: {e}"[:200]
            if hata:
                _hataliya(ayar, yol, hata)
            else:
                with contextlib.suppress(OSError):
                    yol.unlink()
                olay.yaz(ayar.durum_dizini, "kos_kuyruk_uygula", dosya=yol.name, komut=argv[2] if len(argv) > 2 else "")
                yapilan.append(yol.name)
    finally:
        if onceki is None:
            os.environ.pop(UYGULA_ORTAM, None)
        else:
            os.environ[UYGULA_ORTAM] = onceki
    return yapilan


def _hataliya(ayar: Ayar, yol: Path, neden: str) -> None:
    from . import olay

    hedef = dizin(ayar) / HATALI_DIZINI
    with contextlib.suppress(OSError):
        hedef.mkdir(parents=True, exist_ok=True)
        os.replace(yol, hedef / yol.name)
    olay.yaz(ayar.durum_dizini, "kos_kuyruk_hata", dosya=yol.name, neden=neden)
    _sorun_ac(ayar, yol.name, neden)


def _sorun_ac(ayar: Ayar, dosya: str, neden: str) -> None:
    """Uygulanamayan yazı kaybolmasın (MOT-KOS-32d): yürüyen maddeye `borc` sorunu açılır (madde engellenmez, çözüm
    maddesi eklenmez). Yürüyen madde yoksa ya da sorun açılamazsa yalnız olay kalır; kuyruk durmaz."""
    from . import islem, kos

    m = kos.canli_oku(ayar).get("madde")
    kod = str(m.get("kod", "")) if isinstance(m, dict) else ""
    if not kod:
        return
    with contextlib.suppress(Exception):
        islem.sorun(ayar, kod, f"Kuyruk yazısı uygulanamadı: {dosya}", "borc", belirti=neden, kanit=f"kuyruk/hatali/{dosya}")


def sayilar(ayar: Ayar) -> dict[str, int]:
    """Pano için: sırada bekleyen ve uygulanamayıp `hatali/`ya düşen yazı sayısı."""
    h = dizin(ayar) / HATALI_DIZINI
    return {"bekleyen": len(bekleyen(ayar)), "hatali": len(list(h.glob("*.json"))) if h.is_dir() else 0}

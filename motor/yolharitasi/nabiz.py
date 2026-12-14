"""Düğüm nabzı (P21): makinenin anlık boş kapasitesi `<onbellek>/dugumler/<makine>.json`'a yazılır.

`olc(ayar)`: CPU yüzdesi, boş RAM, GPU boş belleği (`nvidia-smi` yoksa None), bu makinede yürüyen iş sayısı (ve ağır olanlar),
kullanıcının başında olup olmadığı (Windows'ta son girişten bu yana 2 dk; başka sistemde None), ayardaki yetenekler ve bu
makinede bulunan depolar. CPU / RAM / GPU ölçümü `haritaveri.olcum_al`'dan gelir (tek ölçüm kodu); sayı uydurulmaz.

`yaz(ayar)` atomik yazar. Öteki makinelerin dosyası aynı klasöre ekip nabzından (`ekip_uzak`) ya da paylaşılan önbellekten
(`[onbellek] yer`) gelir. `yh dugum nabiz [--surekli --aralik 30]` yazar, `yh dugum durum` hepsini tek tabloda gösterir.
`CEVRIMDISI_SN`'den eski nabız çevrim dışıdır (`koordinator.puan` o düğüme iş vermez).
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar

DIZIN = "dugumler"
CEVRIMDISI_SN = 120
KULLANICI_AKTIF_SN = 120
AGIR_BOYUT = frozenset({"L", "XL"})


def dizin(ayar: Ayar) -> Path:
    from .katman import onbellek_dizini

    return onbellek_dizini(ayar) / DIZIN


def son_giris_sn() -> float | None:
    """Son klavye / fare girişinden bu yana geçen saniye (Windows `GetLastInputInfo`); başka sistemde None."""
    if sys.platform != "win32":
        return None
    import ctypes

    class Giris(ctypes.Structure):
        _fields_ = [("boy", ctypes.c_uint), ("zaman", ctypes.c_uint)]

    g = Giris()
    g.boy = ctypes.sizeof(g)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(g)):
        return None
    gecen_ms = int(ctypes.windll.kernel32.GetTickCount() - g.zaman) & 0xFFFFFFFF  # 49 günde bir sarar
    return gecen_ms / 1000.0


def kullanici_aktif(gecen: float | None = None) -> bool | None:
    gecen = son_giris_sn() if gecen is None else gecen
    return None if gecen is None else gecen < KULLANICI_AKTIF_SN


def agir_mi(m: Any) -> bool:
    """Ağır iş: `gerek:: gpu` ya da boyut L / XL."""
    from .uzak import gerekler

    return "gpu" in gerekler(m.alanlar) or str(m.deger("boyut") or "").upper() in AGIR_BOYUT


def calisan_isler(ayar: Ayar) -> list[dict[str, Any]]:
    """Bu makinede yürüyen işler (canlı kayıttaki yuvalar, yoksa tek madde): kod, ağır mı, GPU kullanıyor mu."""
    from . import kos
    from .harita import Harita
    from .uzak import gerekler

    v = kos.canli_oku(ayar)
    yuvalar = v.get("yuvalar")
    kayitlar: list[dict[str, Any]] = [y for y in yuvalar.values() if isinstance(y, dict)] if isinstance(yuvalar, dict) else []
    if not kayitlar and isinstance(tek := v.get("madde"), dict):
        kayitlar = [tek]
    if not kayitlar:
        return []
    h = None
    with contextlib.suppress(Exception):
        h = Harita.yukle(ayar)
    sonuc = []
    for k in kayitlar:
        m = h.maddeler.get(str(k.get("id", "")).lower()) if h is not None else None
        gpu = m is not None and "gpu" in gerekler(m.alanlar)
        sonuc.append({"kod": str(k.get("kod") or k.get("id") or "?"), "agir": bool(m is not None and agir_mi(m)), "gpu": gpu})
    return sonuc


def _gpu_bos(gpu: Any) -> int | None:
    bos = [g["toplam_mb"] - g["kullanilan_mb"] for g in gpu or [] if isinstance(g, dict)
           and isinstance(g.get("toplam_mb"), int) and isinstance(g.get("kullanilan_mb"), int)]
    return max(bos) if bos else None


def depolar(ayar: Ayar) -> list[str]:
    """Bu makinede bulunan depolar: bu proje ve kökü burada var olan `[[motor]]` kayıtları (küçük harf)."""
    from .ayar import motorlar

    adlar = {ayar.ad.casefold()} if ayar.ad else set()
    for m in motorlar(ayar):
        with contextlib.suppress(OSError):
            if m.kok.is_dir():
                adlar.add(m.ad.casefold())
    return sorted(adlar)


def olc(ayar: Ayar, olcum: dict[str, Any] | None = None, saat: Callable[[], float] = time.time) -> dict[str, Any]:
    """Anlık nabız. `olcum` verilirse (`haritaveri.olcum_al` biçimi) yeniden ölçülmez."""
    from . import ekip, haritaveri
    from .eko import koordinator

    o = haritaveri.olcum_al() if olcum is None else olcum
    ram = o.get("ram") if isinstance(o.get("ram"), dict) else None
    isler = calisan_isler(ayar)
    simdi = saat()
    yetenek = koordinator.yetenekler(ayar)
    return {
        "makine": ekip.makine_adi(ayar.kok),
        "zaman": datetime.fromtimestamp(simdi).astimezone().isoformat(timespec="seconds"),
        "cpu_yuzde": o.get("cpu_yuzde"),
        "bos_ram_mb": ram["toplam_mb"] - ram["kullanilan_mb"] if ram else None,
        "gpu_bos_mb": _gpu_bos(o.get("gpu")),
        "calisan_is": len(isler),
        "agir_isler": [i["kod"] for i in isler if i["agir"]],
        "gpu_isler": [i["kod"] for i in isler if i["gpu"]],
        "kullanici_aktif": kullanici_aktif(),
        "yetenek": sorted(yetenek) if yetenek is not None else None,
        "depolar": depolar(ayar),
    }


def _atomik(yol: Path, veri: dict[str, Any]) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=yol.parent, prefix=f".{yol.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(veri, ensure_ascii=False) + "\n")
        os.replace(gecici, yol)
    except BaseException:
        Path(gecici).unlink(missing_ok=True)
        raise


def kaydet(ayar: Ayar, nabiz: dict[str, Any]) -> Path:
    """Bir düğümün nabzını (bu makine ya da eşten gelen) atomik yazar."""
    from .makine import AD_BICIMI

    ad = str(nabiz.get("makine") or "")
    if not AD_BICIMI.fullmatch(ad):
        raise ValueError(f"düğüm adı geçersiz: {ad!r}")
    yol = dizin(ayar) / f"{ad}.json"
    _atomik(yol, nabiz)
    return yol


def yaz(ayar: Ayar, olcum: dict[str, Any] | None = None, saat: Callable[[], float] = time.time) -> dict[str, Any]:
    """Bu makinenin nabzını ölçer ve yazar; yazılanı döner."""
    n = olc(ayar, olcum, saat)
    kaydet(ayar, n)
    return n


def oku(ayar: Ayar) -> dict[str, dict[str, Any]]:
    """Klasördeki bütün düğümler (makine adı → nabız); bozuk dosya atlanır."""
    sonuc: dict[str, dict[str, Any]] = {}
    d = dizin(ayar)
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        with contextlib.suppress(OSError, ValueError):
            v = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(v, dict) and v.get("makine"):
                sonuc[str(v["makine"])] = v
    return sonuc


def yas(nabiz: dict[str, Any], simdi: float | None = None) -> float | None:
    try:
        return (time.time() if simdi is None else simdi) - datetime.fromisoformat(str(nabiz.get("zaman"))).timestamp()
    except ValueError:
        return None


def cevrimici(nabiz: dict[str, Any], simdi: float | None = None, sinir: float = CEVRIMDISI_SN) -> bool:
    y = yas(nabiz, simdi)
    return y is not None and y <= sinir


def surekli(
    ayar: Ayar, aralik: float = 30.0, tur: int | None = None, uyku: Callable[[float], None] = time.sleep,
    yazdir: Callable[[str], None] = print,
) -> int:
    """`--surekli`: `aralik` sn'de bir yazar (Ctrl+C ile durur). `tur` testler içindir. Döner: yazılan nabız sayısı."""
    n = 0
    while tur is None or n < tur:
        v = yaz(ayar)
        n += 1
        yazdir(satir(v, time.time()))
        if tur is not None and n >= tur:
            break
        uyku(max(1.0, aralik))
    return n


def _mb(v: Any) -> str:
    return "-" if not isinstance(v, int) else f"{v / 1024:.1f} GB".replace(".", ",")


def satir(n: dict[str, Any], simdi: float | None = None) -> str:
    y = yas(n, simdi)
    durum = "çevrim dışı" if not cevrimici(n, simdi) else "çevrim içi"
    kul = {True: "başında", False: "boşta", None: "?"}[n.get("kullanici_aktif")]
    cpu = f"%{n['cpu_yuzde']}" if isinstance(n.get("cpu_yuzde"), int) else "-"
    yas_m = "?" if y is None else (f"{int(y)} sn" if y < 120 else f"{int(y // 60)} dk")
    agir = f" (ağır: {', '.join(n['agir_isler'])})" if n.get("agir_isler") else ""
    return (f"{n.get('makine', '?'):<12} {durum:<11} {yas_m:>6}  CPU {cpu:<4}  boş RAM {_mb(n.get('bos_ram_mb')):<8}  "
            f"GPU boş {_mb(n.get('gpu_bos_mb')):<8}  iş {n.get('calisan_is', 0)}{agir}  kullanıcı {kul}")


def durum_metni(ayar: Ayar, simdi: float | None = None) -> str:
    """`yh dugum durum`: bütün düğümler tek tabloda."""
    dugumler = oku(ayar)
    if not dugumler:
        return "düğüm nabzı yok: `yh dugum nabiz` ile bu makinenin nabzını yaz"
    return "\n".join([f"düğümler ({len(dugumler)})", *(satir(n, simdi) for _, n in sorted(dugumler.items()))])

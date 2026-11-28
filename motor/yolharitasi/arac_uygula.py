"""Araç denetimi uygulaması (EKL-KUR-6d): kapat adaylarını tek soru turuyla proje ayarına yazar.

Yalnız `<kök>/.claude/settings.json` yazılır. Önce yedek alınır, `geri_al` yedeği döndürür.
Kullanıcı düzeyi (~/.claude) adaylar yalnız öneri metnidir: dosyaya dokunulmaz.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .hata import YhHata

TURLER = ("kanca", "mcp", "eklenti", "skill")
KAPSAMLAR = ("proje", "kullanici")
YEDEK_ON = "yh-arac-yedek-"


@dataclass(frozen=True)
class Aday:
    tur: str
    ad: str
    neden: str = ""
    kapsam: str = "proje"

    def __post_init__(self) -> None:
        if self.tur not in TURLER:
            raise YhHata(f"araç türü bilinmiyor: {self.tur}")
        if self.kapsam not in KAPSAMLAR:
            raise YhHata(f"araç kapsamı bilinmiyor: {self.kapsam}")
        if not self.ad.strip():
            raise YhHata("araç adı boş")


def ayar_yolu(kok: Path) -> Path:
    return kok / ".claude" / "settings.json"


def soru(adaylar: list[Aday]) -> str:
    """Tek soru turu metni: numaralı liste + tek cevap biçimi."""
    if not adaylar:
        return "Kapatılacak araç yok."
    satir = ["Bu araçlar bu projede gereksiz görünüyor. Hangileri kapatılsın?"]
    for i, a in enumerate(adaylar, 1):
        yer = "proje ayarına yazılır" if a.kapsam == "proje" else "yalnız öneri, dosyaya dokunulmaz"
        neden = f" — {a.neden}" if a.neden else ""
        satir.append(f"{i}. {a.tur} {a.ad}{neden} ({yer})")
    satir.append("Cevap: `hepsi`, numaralar (`1 3`) ya da `yok`. Yazmadan önce yedek alınır; geri alma var.")
    return "\n".join(satir)


def secim_coz(cevap: str, n: int) -> list[int]:
    """Cevabı 0 tabanlı sıra listesine çevirir. Anlaşılmayan cevap hata: sessizce hepsi yapılmaz."""
    c = cevap.strip().lower()
    if c in ("yok", "hayir", "hayır", ""):
        return []
    if c in ("hepsi", "evet"):
        return list(range(n))
    sonuc: list[int] = []
    for parca in c.replace(",", " ").split():
        if not parca.isdigit() or not 1 <= int(parca) <= n:
            raise YhHata(f"cevap anlaşılmadı: {parca!r} (1..{n}, hepsi ya da yok)")
        i = int(parca) - 1
        if i not in sonuc:
            sonuc.append(i)
    return sonuc


def _oku(yol: Path) -> dict[str, Any]:
    if not yol.exists():
        return {}
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise YhHata(f"proje ayarı okunamadı, dokunulmadı: {yol}") from e
    if not isinstance(veri, dict):
        raise YhHata(f"proje ayarı nesne değil, dokunulmadı: {yol}")
    return veri


def _yaz(yol: Path, veri: dict[str, Any]) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + ".yh-gecici")
    gecici.write_bytes((json.dumps(veri, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    os.replace(gecici, yol)


def _kanca_cikar(veri: dict[str, Any], ad: str) -> int:
    """Komutu `ad` geçen kanca girdilerini çıkarır; boşalan kümeleri de atar. Çıkan sayıyı döner."""
    kancalar = veri.get("hooks")
    if not isinstance(kancalar, dict):
        return 0
    cikan = 0
    for olay in list(kancalar):
        kumeler = kancalar[olay]
        if not isinstance(kumeler, list):
            continue
        kalan_kumeler = []
        for kume in kumeler:
            ic = kume.get("hooks") if isinstance(kume, dict) else None
            if not isinstance(ic, list):
                kalan_kumeler.append(kume)
                continue
            kalan = [h for h in ic if not (isinstance(h, dict) and ad in str(h.get("command", "")))]
            cikan += len(ic) - len(kalan)
            if kalan:
                kume["hooks"] = kalan
                kalan_kumeler.append(kume)
        if kalan_kumeler:
            kancalar[olay] = kalan_kumeler
        else:
            del kancalar[olay]
    if not kancalar:
        del veri["hooks"]
    return cikan


def _uygula_bir(veri: dict[str, Any], a: Aday) -> bool:
    """Adayı bellekteki ayara işler. Değişiklik olduysa True."""
    if a.tur == "kanca":
        return _kanca_cikar(veri, a.ad) > 0
    if a.tur == "eklenti":
        eklentiler = veri.setdefault("enabledPlugins", {})
        if eklentiler.get(a.ad) is False:
            return False
        eklentiler[a.ad] = False
        return True
    if a.tur == "mcp":
        liste = veri.setdefault("disabledMcpjsonServers", [])
        if a.ad in liste:
            return False
        liste.append(a.ad)
        return True
    izin = veri.setdefault("permissions", {})
    ret = izin.setdefault("deny", [])
    girdi = f"Skill({a.ad})"
    if girdi in ret:
        return False
    ret.append(girdi)
    return True


def yedekler(kok: Path) -> list[Path]:
    klasor = ayar_yolu(kok).parent
    if not klasor.is_dir():
        return []
    return sorted(klasor.glob(YEDEK_ON + "*.json"))


def _yedek_al(kok: Path) -> Path:
    yol = ayar_yolu(kok)
    var = yol.exists()
    kayit = {"var": var, "icerik": yol.read_text(encoding="utf-8") if var else ""}
    ad = f"{YEDEK_ON}{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 1_000_000:06d}.json"
    hedef = yol.parent / ad
    yol.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes((json.dumps(kayit, ensure_ascii=False) + "\n").encode("utf-8"))
    return hedef


def uygula(kok: Path, adaylar: list[Aday], secim: list[int]) -> dict[str, Any]:
    """Seçilen proje kapsamlı adayları yazar. Kullanıcı düzeyi adaylar öneri olarak döner.

    Dönüş: yazilan, degismedi (ayarda karşılığı yok / zaten kapalı), oneri, yedek (yol ya da None).
    """
    secilen = [adaylar[i] for i in secim]
    oneri = [a for a in secilen if a.kapsam == "kullanici"]
    proje = [a for a in secilen if a.kapsam == "proje"]
    sonuc: dict[str, Any] = {"yazilan": [], "degismedi": [], "oneri": oneri, "yedek": None}
    if not proje:
        return sonuc
    yol = ayar_yolu(kok)
    veri = _oku(yol)
    for a in proje:
        (sonuc["yazilan"] if _uygula_bir(veri, a) else sonuc["degismedi"]).append(a)
    if not sonuc["yazilan"]:
        return sonuc
    sonuc["yedek"] = _yedek_al(kok)
    _yaz(yol, veri)
    return sonuc


def geri_al(kok: Path) -> Path | None:
    """En yeni yedeği geri koyar ve yedek dosyasını siler. Yedek yoksa None."""
    liste = yedekler(kok)
    if not liste:
        return None
    son = liste[-1]
    try:
        kayit = json.loads(son.read_text(encoding="utf-8"))
        var, icerik = bool(kayit["var"]), str(kayit["icerik"])
    except (OSError, ValueError, KeyError) as e:
        raise YhHata(f"yedek okunamadı, dokunulmadı: {son}") from e
    yol = ayar_yolu(kok)
    if var:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(icerik.encode("utf-8"))
    elif yol.exists():
        yol.unlink()
    son.unlink()
    return son


def ozet(sonuc: dict[str, Any]) -> str:
    """Kişiye düz özet."""
    p = []
    if sonuc["yazilan"]:
        p.append("Kapatıldı: " + ", ".join(f"{a.tur} {a.ad}" for a in sonuc["yazilan"]) + ".")
    if sonuc["degismedi"]:
        p.append("Proje ayarında karşılığı yok ya da zaten kapalı: " + ", ".join(a.ad for a in sonuc["degismedi"]) + ".")
    if sonuc["oneri"]:
        p.append("Kullanıcı düzeyi, elle kapat (dokunulmadı): " + ", ".join(f"{a.tur} {a.ad}" for a in sonuc["oneri"]) + ".")
    if sonuc["yedek"]:
        p.append("Geri almak için: yedek " + Path(sonuc["yedek"]).name)
    return " ".join(p) or "Değişiklik yok."

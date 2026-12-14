"""Soru kutusu (MOT-KOS-97a): kişiye giden her soru ortak kutuda tek JSON satırı (`~/.yolharitasi/kutu.jsonl`).

Alanlar: kimlik, proje, kok, ajan, madde, soru, oneri, secenekler (tam iki şık), serbest (serbest metin izni), zaman,
isteğe bağlı tur (ör. `bitmis_hal`),
durum (`bekliyor` | `kapandi`), kapanista cevap + kapanis zamanı. Bütün projeler aynı dosyayı kullanır; yazma kilitli ve
atomik, bozuk satır okunurken atlanır. Aynı proje + madde + soru bekliyorsa yeni satır açılmaz (mevcut kayıt döner).
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .hata import YhHata
from .olay import Kilit

DURUM_BEKLIYOR = "bekliyor"
DURUM_KAPANDI = "kapandi"


def dizin() -> Path:
    """`YH_EV` (testler) yoksa kullanıcı dizini."""
    ev = os.environ.get("YH_EV")
    return Path(ev) if ev else Path.home() / ".yolharitasi"


def dosya() -> Path:
    return dizin() / "kutu.jsonl"


def _anahtar(kok: Path | str) -> str:
    return str(Path(kok).resolve()).lower()


def oku() -> list[dict[str, Any]]:
    """Bütün kayıtlar, dosya sırasıyla; bozuk satır atlanır."""
    yol = dosya()
    if not yol.is_file():
        return []
    sonuc: list[dict[str, Any]] = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict) and k.get("kimlik"):
            sonuc.append(k)
    return sonuc


def _yaz(kayitlar: list[dict[str, Any]]) -> None:
    yol = dosya()
    yol.parent.mkdir(parents=True, exist_ok=True)
    metin = "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar)
    fd, gecici = tempfile.mkstemp(dir=yol.parent, prefix=".kutu.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(metin)
        os.replace(gecici, yol)
    except BaseException:
        Path(gecici).unlink(missing_ok=True)
        raise


def _kilit() -> Kilit:
    return Kilit(dizin(), bekle=10.0, ad="kutu.kilit")


def _sonraki_kimlik(kayitlar: list[dict[str, Any]]) -> str:
    en_buyuk = 0
    for k in kayitlar:
        ad = str(k["kimlik"])
        if ad.startswith("Q-") and ad[2:].isdigit():
            en_buyuk = max(en_buyuk, int(ad[2:]))
    return f"Q-{en_buyuk + 1:04d}"


def ekle(
    proje: str,
    kok: Path | str,
    soru: str,
    secenekler: list[str],
    oneri: str,
    madde: str = "",
    ajan: str = "",
    serbest: bool = True,
    tur: str = "",
) -> dict[str, Any]:
    """Soruyu kutuya yazar, kaydı döner. Tam iki farklı şık ve şıklardan biri olan öneri şart. `tur` isteğe bağlı
    sınıftır (ör. `bitmis_hal`: koşunun bütçesi doldu); verilmezse kayıtta alan olmaz (eski biçim)."""
    soru = soru.strip()
    sik = [s.strip() for s in secenekler if s and s.strip()]
    if not soru:
        raise YhHata("kutu: soru boş")
    if len(sik) != 2 or sik[0] == sik[1]:
        raise YhHata("kutu: tam iki farklı şık gerekir")
    if oneri.strip() not in sik:
        raise YhHata("kutu: öneri şıklardan biri olmalı")
    anahtar = _anahtar(kok)
    with _kilit():
        kayitlar = oku()
        for k in kayitlar:
            if (
                k.get("durum") == DURUM_BEKLIYOR
                and _anahtar(k.get("kok", "")) == anahtar
                and k.get("madde", "") == madde
                and k.get("soru") == soru
            ):
                return k
        kayit: dict[str, Any] = {
            "kimlik": _sonraki_kimlik(kayitlar),
            "proje": proje,
            "kok": str(Path(kok).resolve()),
            "ajan": ajan,
            "madde": madde,
            "soru": soru,
            "oneri": oneri.strip(),
            "secenekler": sik,
            "serbest": bool(serbest),
            "zaman": datetime.now().isoformat(timespec="seconds"),
            "durum": DURUM_BEKLIYOR,
        }
        if tur.strip():
            kayit["tur"] = tur.strip()
        _yaz([*kayitlar, kayit])
        return kayit


def bekleyenler() -> list[dict[str, Any]]:
    return [k for k in oku() if k.get("durum") == DURUM_BEKLIYOR]


def bul(kimlik: str) -> dict[str, Any] | None:
    return next((k for k in oku() if k["kimlik"] == kimlik), None)


def kapat(kimlik: str, cevap: str = "", kaynak: str = "") -> dict[str, Any]:
    """Bekleyen soruyu kapatır (cevap metniyle); yoksa ya da zaten kapalıysa YhHata. `kaynak` "harita": soru
    kutudan değil haritadan cevaplandı (sonradan gelen telefon cevabı hata vermez, `suzgec.kutu_cevap`)."""
    with _kilit():
        kayitlar = oku()
        for k in kayitlar:
            if k["kimlik"] == kimlik:
                if k.get("durum") != DURUM_BEKLIYOR:
                    raise YhHata(f"kutu: {kimlik} zaten kapalı")
                k["durum"] = DURUM_KAPANDI
                k["cevap"] = cevap
                if kaynak:
                    k["kaynak"] = kaynak
                k["kapanis"] = datetime.now().isoformat(timespec="seconds")
                _yaz(kayitlar)
                return k
    raise YhHata(f"kutu: {kimlik} yok")


def coz(k: dict[str, Any], girdi: str) -> str:
    """Cevap girdisini metne çevirir: şık numarası (1, 2) şıkkın metni olur, şık metni aynen kalır, öteki serbest
    metindir ("diğer"; soru serbest cevaba kapalıysa hata). Boş girdi hata."""
    g = girdi.strip()
    if not g:
        raise YhHata("kutu: cevap boş")
    sik = [str(s) for s in k.get("secenekler", [])]
    if g.isdigit():
        n = int(g)
        if 1 <= n <= len(sik):
            return sik[n - 1]
        raise YhHata(f"kutu: şık numarası 1-{len(sik)} olmalı: {g}")
    for s in sik:
        if s.lower() == g.lower():
            return s
    if not k.get("serbest", True):
        raise YhHata("kutu: bu soru serbest cevap almaz; şık seç")
    return g


def satir(k: dict[str, Any]) -> str:
    """Tek soru için kısa okunur satır."""
    sik = " | ".join(str(s) for s in k.get("secenekler", []))
    yer = f"{k.get('proje', '')}" + (f" › {k['madde']}" if k.get("madde") else "")
    return f"{k['kimlik']} [{yer}] {k.get('soru', '')} · şıklar: {sik} · öneri: {k.get('oneri', '')}"


def metin(kayitlar: list[dict[str, Any]]) -> str:
    if not kayitlar:
        return "kutu: bekleyen soru yok"
    return "\n".join([f"kutu: {len(kayitlar)} bekleyen soru", *(satir(k) for k in kayitlar)])


def komut(json_cikti: bool = False) -> str:
    """`yh kutu [--json]`: bütün projelerin bekleyen soruları (ortak kutudan). JSON: `{"sozlesme": "v1", "sorular": [...]}`
    (P06; önceden düz listeydi)."""
    from .sozlesme import SURUM

    bekleyen = bekleyenler()
    if json_cikti:
        return json.dumps({"sozlesme": SURUM, "sorular": bekleyen}, ensure_ascii=False)
    return metin(bekleyen)

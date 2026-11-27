"""Geri bağ bloğu (MOT-AG-1c): sorun, karar, fikir ve ders notlarında kodun sahip olduğu `yh:baglar` bloğu.

Madde alanları (`sorun::`, `karar::`, `kaynak::`) ve notların gövdesindeki wikilinkler tersine çevrilir: hedef not,
kendine bağlanan madde / sorun / karar / fikir / ders listesini taşır
(Obsidian grafiğinde çift yönlü). Yalnız blok yazılır; gövdeye dokunulmaz.
Bağ yoksa blok yazılmaz, eski blok kalkar. Tekrar çalıştırmak aynı sonucu verir.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from .ayar import Ayar
from .bicim import _KOD_RE, link_adi, not_yaz
from .bilgi import klasor
from .harita import Harita

BASLA = "<!-- yh:baglar -->"
BITIR = "<!-- /yh:baglar -->"
_BLOK_RE = re.compile(re.escape(BASLA) + r".*?" + re.escape(BITIR) + r"\n?", re.DOTALL)
_LINK_RE = re.compile(r"\[\[([^\[\]]+)\]\]")
_YH_NOT_RE = re.compile(r"^[FKS]-\d{4}")
KAYNAK_ALANLARI = ("sorun", "karar", "kaynak")
BASLIKLAR = (("madde", "Maddeler"), ("sorun", "Sorunlar"), ("karar", "Kararlar"), ("fikir", "Fikirler"), ("ders", "Dersler"))


def _hedef_notlar(ayar: Ayar) -> dict[str, tuple[str, Path]]:
    """Geri bağ taşıyan notlar: yol dizgesi -> (tür, yol)."""
    kokler: list[tuple[str, Path | None]] = [
        ("sorun", ayar.harita / "sorunlar"),
        ("karar", klasor(ayar, "karar")),
        ("fikir", klasor(ayar, "fikir")),
        ("ders", ayar.baglayici("hafiza")),
    ]
    sonuc: dict[str, tuple[str, Path]] = {}
    for tur, kok in kokler:
        if kok is None or not kok.is_dir():
            continue
        for y in sorted(kok.glob("*.md")):
            if y.name not in ("00_INDEX.md", "MEMORY.md"):
                sonuc[str(y)] = (tur, y)
    return sonuc


def _coz(ad: str, adlar: dict[str, str], kodlar: dict[str, str]) -> str | None:
    """Link adı ya da düz kimlik -> hedef not yolu (dizge)."""
    ad = ad.strip()
    if ad in adlar:
        return adlar[ad]
    m = _KOD_RE.match(ad)
    return kodlar.get(m.group(0).upper()) if m else None


def _blok_disi(satirlar: list[str]) -> str:
    return _BLOK_RE.sub("", "\n".join(satirlar))


def hesapla(ayar: Ayar, h: Harita | None = None) -> dict[str, dict[str, list[str]]]:
    """Hedef not yolu -> {tür: [wikilink, ...]} (yalnız bağı olanlar)."""
    h = h or Harita.yukle(ayar)
    hedefler = _hedef_notlar(ayar)
    adlar = {y.stem: k for k, (_, y) in hedefler.items()}
    kodlar: dict[str, str] = {}
    for k, (_, y) in hedefler.items():
        eslesme = _KOD_RE.match(y.stem)
        if eslesme:
            kodlar.setdefault(eslesme.group(0).upper(), k)
    bag: dict[str, dict[str, set[str]]] = {}

    def ekle(hedef: str | None, tur: str, kaynak_yol: str, link: str) -> None:
        if hedef is None or hedef == kaynak_yol:
            return
        bag.setdefault(hedef, {}).setdefault(tur, set()).add(link)

    # 1) madde alanları
    for m in h.maddeler.values():
        link = f"[[{m.alan.yol.stem}#^{m.blok or m.id}|{m.kod}]]"
        for alan in KAYNAK_ALANLARI:
            for d in m.alanlar.get(alan, []):
                ad = link_adi(d) if d.strip().startswith("[[") else d
                ekle(_coz(ad, adlar, kodlar), "madde", "", link)
    # 2) hedef notların gövdesindeki wikilinkler (kendi bloğu sayılmaz)
    for k, (tur, y) in hedefler.items():
        govde = _blok_disi(y.read_text(encoding="utf-8", errors="replace").split("\n"))
        for ad in {link_adi(f"[[{x}]]") for x in _LINK_RE.findall(govde)}:
            ekle(_coz(ad, adlar, kodlar), tur, k, f"[[{y.stem}]]")
    return {k: {t: sorted(v) for t, v in d.items()} for k, d in bag.items()}


def blok_metni(bag: dict[str, list[str]]) -> list[str]:
    satirlar = [BASLA, "## Bağlar (yh üretti)"]
    for tur, baslik in BASLIKLAR:
        if bag.get(tur):
            satirlar.append(f"- {baslik}: " + ", ".join(bag[tur]))
    satirlar.append(BITIR)
    return satirlar


def blok_uygula(metin: str, bag: dict[str, list[str]]) -> str:
    """Notun metninde bloğu yazar / değiştirir / kaldırır; blok dışına dokunmaz."""
    var = _BLOK_RE.search(metin)
    if not bag:
        return _BLOK_RE.sub("", metin).rstrip("\n") + "\n" if var else metin
    yeni = "\n".join(blok_metni(bag)) + "\n"
    if var:
        return metin[: var.start()] + yeni + metin[var.end() :]
    return metin.rstrip("\n") + "\n\n" + yeni


def guncelle(ayar: Ayar) -> int:
    """Bütün geri bağ bloklarını yeniler; değişen not sayısını döner."""
    h = Harita.yukle(ayar)
    bag = hesapla(ayar, h)
    degisen = 0
    for k, (_, y) in _hedef_notlar(ayar).items():
        eski = y.read_bytes().decode("utf-8", errors="replace")
        crlf = "\r\n" in eski
        metin = eski.replace("\r\n", "\n")
        yeni = blok_uygula(metin, bag.get(k, {}))
        if yeni != metin:
            not_yaz(y, yeni.rstrip("\n").split("\n"))
            degisen += 1
        elif crlf:
            continue  # blok aynı; satır sonuna dokunma
    return degisen


def denetle(ayar: Ayar, h: Harita | None = None, yetim_bekleme: float = 86400.0) -> list[tuple[str, str, str]]:
    """Bağ denetimi: (tür, yer, mesaj). tür: kopuk | tek yönlü | yetim.

    kopuk: madde alanındaki [[…]] hedefi yok. tek yönlü: notun geri bağ bloğu olması gerekenden farklı.
    yetim: sorun / karar / fikir / ders notuna giden de çıkan da bağ yok; taze not (`yetim_bekleme` sn) sayılmaz. Yazmaz.
    """
    h = h or Harita.yukle(ayar)
    hedefler = _hedef_notlar(ayar)
    adlar = {y.stem: k for k, (_, y) in hedefler.items()}
    kodlar: dict[str, str] = {}
    for k, (_, y) in hedefler.items():
        e = _KOD_RE.match(y.stem)
        if e:
            kodlar.setdefault(e.group(0).upper(), k)
    sonuc: list[tuple[str, str, str]] = []
    for m in h.maddeler.values():
        for alan in KAYNAK_ALANLARI:
            for d in m.alanlar.get(alan, []):
                if not d.strip().startswith("[["):
                    continue
                ad = link_adi(d)
                if alan == "kaynak" and not _YH_NOT_RE.match(ad):
                    continue  # kaynak:: dış belgeye de bağlanabilir; yalnız F- / K- / S- notu kopuksa bildirilir
                if _coz(ad, adlar, kodlar) is None and ad not in h.maddeler and not _vault_notu(ayar, ad):
                    sonuc.append(("kopuk", m.kod, f"{alan}:: {d.strip()} hedefi yok"))
    bag = hesapla(ayar, h)
    for k, (tur, y) in hedefler.items():
        metin = y.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        var = _BLOK_RE.search(metin)
        beklenen = "\n".join(blok_metni(bag[k])) + "\n" if bag.get(k) else ""
        if (var.group(0) if var else "") != beklenen:
            sonuc.append(("tek yönlü", y.stem, "geri bağ bloğu eski / eksik (yh ag yay)"))
        govde = _blok_disi(metin.split("\n"))
        if not bag.get(k) and not _LINK_RE.search(govde) and time.time() - y.stat().st_mtime >= yetim_bekleme:
            sonuc.append(("yetim", y.stem, f"{tur} notuna giden ve çıkan bağ yok"))
    return sonuc


def _vault_notu(ayar: Ayar, ad: str) -> bool:
    """Link adı harita klasöründeki bir notun adı mı (alan notu, plan notu)?"""
    ad = ad.split("#")[0].split("|")[0].strip()
    return bool(ad) and any(True for _ in ayar.harita.rglob(ad + ".md"))


def durum_metni(ayar: Ayar, h: Harita | None = None, sinir: int = 1000, yetim_bekleme: float = 86400.0) -> str:
    """`yh ag durum`: en çok `sinir` bayt (≤ 1 KB). Sayılar + her türden ilk örnekler."""
    b = denetle(ayar, h, yetim_bekleme)
    sayi = {t: sum(1 for x in b if x[0] == t) for t in ("kopuk", "tek yönlü", "yetim")}
    satirlar = ["ağ: " + (" · ".join(f"{t} {n}" for t, n in sayi.items()) if b else "temiz (kopuk 0 · tek yönlü 0 · yetim 0)")]
    for t in sayi:
        for _, yer, msj in [x for x in b if x[0] == t][:3]:
            satirlar.append(f"  {t}: {yer[:60]} — {msj[:60]}")
    metin = "\n".join(satirlar)
    while len(metin.encode("utf-8")) > sinir and len(satirlar) > 1:
        satirlar.pop()
        metin = "\n".join(satirlar)
    return metin

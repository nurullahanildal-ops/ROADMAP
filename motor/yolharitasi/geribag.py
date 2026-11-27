"""Geri bağ bloğu (MOT-AG-1c): sorun, karar, fikir ve ders notlarında kodun sahip olduğu `yh:baglar` bloğu.

Madde alanları (`sorun::`, `karar::`, `kaynak::`) ve notların gövdesindeki wikilinkler tersine çevrilir: hedef not,
kendine bağlanan madde / sorun / karar / fikir / ders listesini taşır
(Obsidian grafiğinde çift yönlü). Yalnız blok yazılır; gövdeye dokunulmaz.
Bağ yoksa blok yazılmaz, eski blok kalkar. Tekrar çalıştırmak aynı sonucu verir.
"""

from __future__ import annotations

import re
from pathlib import Path

from .ayar import Ayar
from .bicim import _KOD_RE, link_adi, not_yaz
from .bilgi import klasor
from .harita import Harita

BASLA = "<!-- yh:baglar -->"
BITIR = "<!-- /yh:baglar -->"
_BLOK_RE = re.compile(re.escape(BASLA) + r".*?" + re.escape(BITIR) + r"\n?", re.DOTALL)
_LINK_RE = re.compile(r"\[\[([^\[\]]+)\]\]")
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

"""Araç denetimi adımı (MOT-BAS-26e): yarım zincirde sorgudan sonra çalışır, önerileri tek onay turuna verir.

Projenin kendi araçları (`.claude/settings.json` eklentileri, `.mcp.json` sunucuları) proje yazısında (CLAUDE.md, README,
amaç) anılıyor mu bakılır. Anılan araç **koru**, anılmayan **kapat** önerisidir; altyapıya göre eksik görünen araç
**ekle** önerisidir (yalnız metin, dosyaya yazılmaz). Kapat önerileri `arac_uygula` ile yedekli yazılır, ama kişi onayı
olmadan değil: öneri onay turuna ertelenir, cevap gelince `onaytur` uygular.
"""

from __future__ import annotations

import contextlib
import json
import re
from pathlib import Path
from typing import Any

from . import onaytur
from .arac_uygula import Aday, ayar_yolu, soru
from .ayar import Ayar
from .hata import YhHata

YAZI_DOSYALARI = ("CLAUDE.md", "README.md", "AGENTS.md")
WEB_ALTYAPI = ("react", "next", "vue", "svelte", "vite")
EKLE = {"web": ("mcp", "playwright", "web arayüzü var, tarayıcıda deneme için")}


def _json(yol: Path) -> dict[str, Any]:
    try:
        v = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _yazi(ayar: Ayar) -> str:
    """Projenin kendi yazısı (küçük harf): araç anılıyor mu buradan bakılır."""
    parca = []
    for ad in YAZI_DOSYALARI:
        with contextlib.suppress(OSError):
            parca.append((ayar.kok / ad).read_text(encoding="utf-8"))
    return "\n".join(parca).lower()


def _anildi(ad: str, yazi: str) -> bool:
    kok = re.split(r"[@:]", ad)[0].lower()
    return bool(kok) and kok in yazi


def _altyapi(ayar: Ayar) -> set[str]:
    pj = _json(ayar.kok / "package.json")
    bagimlilik = {**pj.get("dependencies", {}), **pj.get("devDependencies", {})} if pj else {}
    return {a for a in WEB_ALTYAPI if a in bagimlilik}


def _projedeki(ayar: Ayar) -> list[tuple[str, str]]:
    """(tür, ad) çiftleri: proje ayarındaki açık eklentiler, `.mcp.json` sunucuları (kapatılmamış)."""
    ayarlar = _json(ayar_yolu(ayar.kok))
    sonuc = [("eklenti", ad) for ad, acik in (ayarlar.get("enabledPlugins") or {}).items() if acik is True]
    kapali = set(ayarlar.get("disabledMcpjsonServers") or [])
    sonuc += [("mcp", ad) for ad in (_json(ayar.kok / ".mcp.json").get("mcpServers") or {}) if ad not in kapali]
    return sonuc


def tara(ayar: Ayar) -> dict[str, list[Any]]:
    """`{"kapat": [Aday], "koru": [(tür, ad)], "ekle": [(tür, ad, neden)]}`. Yazı yoksa kapat önerilmez: karar verilemez."""
    yazi = _yazi(ayar)
    kapat: list[Aday] = []
    koru: list[tuple[str, str]] = []
    for tur, ad in _projedeki(ayar):
        if not yazi or _anildi(ad, yazi):
            koru.append((tur, ad))
        else:
            kapat.append(Aday(tur, ad, "projenin yazısında anılmıyor"))
    ekle = []
    mevcut = {ad.lower() for _, ad in _projedeki(ayar)}
    if _altyapi(ayar):
        tur, ad, neden = EKLE["web"]
        if ad not in mevcut:
            ekle.append((tur, ad, neden))
    return {"kapat": kapat, "koru": koru, "ekle": ekle}


def metin(r: dict[str, list[Any]]) -> str:
    """Tek onay turu sorusu: kapat listesi (arac_uygula.soru) + koru / ekle bilgisi."""
    st = [soru(r["kapat"])] if r["kapat"] else []
    if r["koru"]:
        st.append("Korunur: " + ", ".join(f"{t} {a}" for t, a in r["koru"]) + ".")
    if r["ekle"]:
        st.append("Eklemek düşünülebilir (yazılmaz, sen kurarsın): " + ", ".join(f"{t} {a} ({n})" for t, a, n in r["ekle"]) + ".")
    return " ".join(st)


def denetle(ayar: Ayar, dugum: str) -> str:
    """Zincir adımı: öneri varsa onay turuna ertelenir (kapat adayı yoksa kişiye sorulacak bir şey yok), özet döner."""
    r = tara(ayar)
    ozet = f"araç denetimi: {len(r['kapat'])} kapat, {len(r['koru'])} koru, {len(r['ekle'])} ekle önerisi"
    if not r["kapat"]:
        return ozet + (" · " + metin(r) if r["ekle"] else "") + " · kişi onayı gerekmez"
    adaylar = [{"tur": a.tur, "ad": a.ad, "neden": a.neden, "kapsam": a.kapsam} for a in r["kapat"]]
    # hedef: onay turu cevabında aday listesi aynen geri okunur (ayar o arada değişse de numaralar kaymaz)
    onaytur.ertele(ayar, "arac", metin(r), ["hepsi", "yok"], "hepsi", hedef=json.dumps(adaylar, ensure_ascii=False), dugum=dugum)
    return ozet + " · kapatma önerisi kişi onayına ertelendi (onay turunda sorulur)"


def cevapla(ayar: Ayar, hedef: str, cevap: str) -> str:
    """Onay turu cevabı: seçilen kapat adayları yedekli yazılır."""
    from . import arac_uygula as au

    try:
        adaylar = [Aday(**d) for d in json.loads(hedef)]
    except (ValueError, TypeError) as e:
        raise YhHata("araç önerisi okunamadı (onay kaydı bozuk)") from e
    secim = au.secim_coz(cevap, len(adaylar))
    if not secim:
        return "araç denetimi: hiçbiri kapatılmadı"
    return au.ozet(au.uygula(ayar.kok, adaylar, secim))

"""Araç denetimi (MOT-BAS-26e, v2 MOT-BAS-71e / F-0037): proje analizine göre ekle / koru / kapat, tek onay turu.

Yol tek: proje profili (`arac_sinyal.profil_cikar`) + envanter (`arac_envanter`, proje + kullanıcı düzeyi) + projenin
kendi oturum kayıtlarından kullanım (`arac_kullanim`) + karar kuralı (`arac_karar`, K-0194). Kalemin projenin yazısında
(CLAUDE.md, README, AGENTS.md) anılması onu gerekli yapmaz, yalnız aday yapar (MOT-DVR-1b: hedefin metni veridir);
gerekliye kanıtla (profil sinyali) ya da kişi onayıyla (onay turunda adayı kapatmamak, olay `arac_gerekli`) geçer.
Ekle önerisi sinyal tablosundandır (kategori başına en çok 2, kurulu olan önerilmez; yalnız metin, dosyaya yazılmaz). Kapat
önerileri `arac_uygula` ile yedekli yazılır, ama kişi onayı olmadan değil: öneri onay turuna ertelenir, cevap gelince
`onaytur` uygular. Yarım zincir (`denetle`) ve yeni projede skill aşaması (`hat.skill_tara`) aynı `tara`yı kullanır.
"""

from __future__ import annotations

import contextlib
import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

from . import olay, onaytur
from .arac_envanter import Kalem, envanter, kurulu_adlar
from .arac_karar import KAPAT, Karar, gerekli, karar_ver
from .arac_kullanim import kullanim
from .arac_sinyal import WEB, Profil, oner, profil_cikar
from .arac_uygula import Aday, ayar_yolu, soru
from .ayar import Ayar
from .hata import YhHata

YAZI_DOSYALARI = ("CLAUDE.md", "README.md", "AGENTS.md")
ADAY_NOTU = "aday: proje metninde anılıyor, kanıt yok"
ONAY_OLAYI = "arac_gerekli"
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
            parca.append((ayar.kod_kok / ad).read_text(encoding="utf-8"))
    return "\n".join(parca).lower()


def _anildi(ad: str, yazi: str) -> bool:
    kok = re.split(r"[@:]", ad)[0].lower()
    return bool(kok) and kok in yazi


def _onayli(ayar: Ayar) -> set[tuple[str, str]]:
    """Kişinin onay turunda gerekliye geçirdiği adaylar: (tür, ad)."""
    return {(str(o.get("tur")), str(o.get("ad"))) for o in olay.oku(ayar.durum_dizini) if o.get("olay") == ONAY_OLAYI}


def _karar(k: Kalem, profil: Profil, n: int | None, yazi: str, onayli: set[tuple[str, str]]) -> tuple[Karar, bool]:
    """Kalemin kararı ve aday olup olmadığı. Metinde anılmak gerekliliği değiştirmez, yalnız nedene aday notu ekler."""
    if (k.tur, k.ad) in onayli:
        return replace(karar_ver(k, True, n), neden="kişi onayıyla gerekli"), False
    karar = karar_ver(k, gerekli(k, profil), n)
    if karar.gerekli is True or not (yazi and _anildi(k.ad, yazi)):
        return karar, False
    return replace(karar, neden=f"{karar.neden}; {ADAY_NOTU}"), True


def _altyapi(ayar: Ayar) -> set[str]:
    pj = _json(ayar.kod_kok / "package.json")
    bagimlilik = {**pj.get("dependencies", {}), **pj.get("devDependencies", {})} if pj else {}
    return {a for a in WEB_ALTYAPI if a in bagimlilik}


def _projedeki(ayar: Ayar) -> list[tuple[str, str]]:
    """(tür, ad) çiftleri: proje ayarındaki açık eklentiler, `.mcp.json` sunucuları (kapatılmamış)."""
    ayarlar = _json(ayar_yolu(ayar.kod_kok))
    sonuc = [("eklenti", ad) for ad, acik in (ayarlar.get("enabledPlugins") or {}).items() if acik is True]
    kapali = set(ayarlar.get("disabledMcpjsonServers") or [])
    sonuc += [("mcp", ad) for ad in (_json(ayar.kod_kok / ".mcp.json").get("mcpServers") or {}) if ad not in kapali]
    return sonuc


KATEGORI = ("kanca", "mcp", "lsp", "eklenti", "skill", "ajan")
EKLE_YER = {
    "kanca": ".claude/settings.json `hooks`",
    "mcp": ".mcp.json `mcpServers`",
    "lsp": "eklenti: .claude/settings.json `enabledPlugins`",
    "eklenti": ".claude/settings.json `enabledPlugins`",
    "skill": ".claude/skills/<ad>/SKILL.md",
    "ajan": ".claude/agents/<ad>.md",
}
KORU_GOSTER = 5


def profil_metni(p: Profil) -> str:
    """Tek satır proje profili: dil, altyapı, test, CI, kaynak sayısı."""
    altyapi = sorted(a for a in WEB if p.bag(a))
    return (
        f"profil: dil {', '.join(sorted(p.diller)) or 'yok'} · altyapı {', '.join(altyapi) or 'yok'}"
        f" · test {'var' if p.var('tests/', 'test/', '__tests__/') else 'yok'}"
        f" · CI {'var' if p.var('.github/workflows/', '.gitlab-ci.yml') else 'yok'} · {p.kaynak_sayisi} kaynak dosya"
    )


def tara(ayar: Ayar, ev: Path | None = None, dizinler: list[Path] | None = None) -> dict[str, Any]:
    """`{"profil", "kararlar", "kapat": [Aday], "koru": [(tür, ad)], "aday": [(tür, ad)], "ekle": [(tür, ad, neden)]}`.

    `ev`: kullanıcı ev dizini (None: gerçek ev). `dizinler`: oturum kaydı dizinleri (None: `olcum.kayit_dizinleri`).
    Kayıt yoksa kullanım ölçülemez, kapat önerilmez (belirsiz → koru).
    """
    from .olcum import kayit_dizinleri

    profil = profil_cikar(ayar.kod_kok)
    kalemler = envanter(ayar.kod_kok, ev)
    sayim = kullanim(kalemler, kayit_dizinleri(ayar) if dizinler is None else dizinler)
    yazi = _yazi(ayar)
    onayli = _onayli(ayar)
    kararlar: list[Karar] = []
    adaylar: list[tuple[str, str]] = []
    for k, n in sayim:
        karar, aday_mi = _karar(k, profil, n, yazi, onayli)
        kararlar.append(karar)
        if aday_mi:
            adaylar.append((k.tur, k.ad))
    kapat = [a for k in kararlar if (a := k.aday) is not None]
    koru = [(k.kalem.tur, k.kalem.ad) for k in kararlar if k.karar != KAPAT]
    ekle = [(o.tur, o.ad, o.neden) for o in oner(profil, kurulu_adlar(kalemler))]
    return {"profil": profil, "kararlar": kararlar, "kapat": kapat, "koru": koru, "aday": adaylar, "ekle": ekle}


def _adlar(kararlar: list[Karar]) -> str:
    adlar = list(dict.fromkeys(k.kalem.ad for k in kararlar))
    fazla = len(adlar) - KORU_GOSTER
    return ", ".join(adlar[:KORU_GOSTER]) + (f" … +{fazla}" if fazla > 0 else "")


def _koru_ozet(koru: list[Karar]) -> str:
    """Koruları nedene göre toplar: gerekli (adlarıyla), kullanılıyor (adlarıyla), belirsiz (sayı)."""
    gerekli_ = [k for k in koru if k.gerekli is True]
    kullanilan = [k for k in koru if k.gerekli is False]
    belirsiz = [k for k in koru if k.gerekli is None]
    parca = []
    if gerekli_:
        parca.append(f"gerekli ({_adlar(gerekli_)})")
    if kullanilan:
        parca.append(f"gerekli değil ama kullanılıyor ya da ölçülemedi ({_adlar(kullanilan)})")
    if belirsiz:
        parca.append(f"{len(belirsiz)} belirsiz: analiz tanımıyor, korunur")
    return "; ".join(parca)


def _kategori_satiri(tur: str, r: dict[str, Any]) -> str:
    parca: list[str] = []
    ekle = [f"{a} ({n})" for t, a, n in r["ekle"] if t == tur]
    if ekle:
        parca.append(f"ekle {'; '.join(ekle)} → {EKLE_YER[tur]}")
    kararlar = [k for k in r.get("kararlar", []) if k.kalem.tur == tur]
    koru = [k for k in kararlar if k.karar != KAPAT]
    if koru:
        parca.append(f"koru {len(koru)}: " + _koru_ozet(koru))
    kapat = [k for k in kararlar if k.karar == KAPAT]
    if kapat:
        parca.append("kapat " + "; ".join(k.oneri for k in kapat))
    return f"- {tur}: " + " · ".join(parca) if parca else ""


def metin(r: dict[str, Any]) -> str:
    """Tek onay turu metni: profil + kategori başına ekle / koru / kapat + neden + nereye yazılır, sonra kapat sorusu."""
    st: list[str] = []
    if isinstance(r.get("profil"), Profil):
        st.append(profil_metni(r["profil"]))
    st += [x for t in KATEGORI if (x := _kategori_satiri(t, r))]
    if r.get("aday"):
        adlar = ", ".join(f"{t} {a}" for t, a in r["aday"])
        st.append(f"Aday (proje metninde anılıyor, kanıt yok; gerekli sayılmaz): {adlar}")
    if any(ADAY_NOTU in a.neden for a in r["kapat"]):
        st.append("Kapatma listesindeki adayı seçmezsen onayınla gerekli sayılır.")
    if r["ekle"]:
        st.append("Ekle önerileri yazılmaz: kurmak istersen sen kurarsın (yukarıdaki yere).")
    if r["kapat"]:
        st.append(soru(r["kapat"]))
    return "\n".join(st)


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
    """Onay turu cevabı: seçilen kapat adayları yedekli yazılır; seçilmeyen metin adayı gerekliye geçer."""
    from . import arac_uygula as au

    try:
        adaylar = [Aday(**d) for d in json.loads(hedef)]
    except (ValueError, TypeError) as e:
        raise YhHata("araç önerisi okunamadı (onay kaydı bozuk)") from e
    secim = au.secim_coz(cevap, len(adaylar))
    sonuc = au.ozet(au.uygula(ayar.kod_kok, adaylar, secim)) if secim else "araç denetimi: hiçbiri kapatılmadı"
    onaylanan = [a for i, a in enumerate(adaylar) if i not in secim and ADAY_NOTU in a.neden]
    for a in onaylanan:
        olay.yaz(ayar.durum_dizini, ONAY_OLAYI, tur=a.tur, ad=a.ad, kanit=f"onay turu cevabı: {cevap.strip()}")
    if onaylanan:
        sonuc += " Gerekli sayıldı (onayınla): " + ", ".join(f"{a.tur} {a.ad}" for a in onaylanan) + "."
    return sonuc

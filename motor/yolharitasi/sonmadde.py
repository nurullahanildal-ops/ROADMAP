"""Son evre maddeleri şablondan (MOT-BAS-39a, F-0030).

Şablonun `[[son_madde]]` listesi (proje `.yolharitasi.toml` `[[son_madde]]` ile değiştirir; `son_madde = []` hiç açmaz)
başlangıç hattı kurulunca (`yh hat kur`, kısa hat değil) hattın alanına üst düzey madde olarak açılır: `evre:: son` +
`sonmadde:: <kod>`. Son evre kapısı (F-0028, `sira.son_kapisi`) onu proje bitene kadar sırada tutar.

`soru` taşıyan madde başlarken (`yh basla`) soruyu her zaman kişiye sorar: süzgeç önceki kararı kullanmaz, otonom kapsam
geçmez (`geri_donussuz`). `{acik}` o anki açık `guvenlik` sorunu sayısıdır. Madde `[?]` olur; kişi `yh cevap` verince
cevap `karar::` olarak yazılır ve aynı madde yeniden başlarken bir daha sorulmaz.

İlk kayıt `guvenlik-denetim`: kapsam = kayıtlı açıklar + tam denetim | yalnız kayıtlılar | atla. Kurulum ve istem sonraki
maddelerdedir (39b skill, 39c `yh guvenlik paket`, 39d `yh guvenlik al`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .ayar import Ayar, sablon_oku
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata
from .metin import sade

DENETIM = "guvenlik-denetim"
SORU_TURU = "son-madde"


@dataclass(frozen=True)
class Tanim:
    kod: str
    baslik: str
    sade: str = ""
    soru: str = ""
    secenek: list[str] = field(default_factory=list)
    oneri: str = ""


def tanimlar(ayar: Ayar) -> list[Tanim]:
    """Projenin `[[son_madde]]` listesi (anahtar varsa boş da olsa), yoksa şablonunki."""
    ham: list[dict[str, Any]] = (
        ayar.ham["son_madde"] if "son_madde" in ayar.ham else sablon_oku(ayar.sablon).get("son_madde") or []
    )
    sonuc: list[Tanim] = []
    for d in ham:
        kod, baslik = str(d.get("kod") or "").strip(), str(d.get("baslik") or "").strip()
        if not kod or not baslik:
            raise YhHata("[[son_madde]]: kod ve baslik gerekli")
        secenek = [str(s) for s in d.get("secenek") or []]
        oneri = str(d.get("oneri") or "")
        if len(secenek) > 3 or (oneri and secenek and oneri not in secenek):
            raise YhHata(f"[[son_madde]] {kod}: en çok 3 seçenek, öneri seçeneklerden biri")
        sonuc.append(Tanim(kod, baslik, str(d.get("sade") or ""), str(d.get("soru") or ""), secenek, oneri))
    return sonuc


def tanim(ayar: Ayar, kod: str) -> Tanim | None:
    return next((t for t in tanimlar(ayar) if t.kod == kod), None)


def bul(h: Harita, kod: str) -> Any:
    """`sonmadde:: <kod>` taşıyan, iptal edilmemiş madde (yoksa None)."""
    return next((m for m in h.maddeler.values() if m.deger("sonmadde") == kod and m.kutu != "-"), None)


def ac(ayar: Ayar, alan: str) -> list[str]:
    """Eksik son evre maddelerini alana açar (var olan yeniden açılmaz). Döner: açılan kimlikler."""
    from .islem import ekle

    acilan: list[str] = []
    for t in tanimlar(ayar):
        if bul(Harita.yukle(ayar), t.kod) is not None:
            continue
        alanlar = {"evre": "son", "sonmadde": t.kod, **({"sade": t.sade} if t.sade else {})}
        acilan.append(ekle(ayar, alan, t.baslik, alanlar=alanlar))
    return acilan


def acik_sayisi(h: Harita) -> int:
    return sum(1 for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik")


def soru_metni(h: Harita, t: Tanim) -> tuple[str, list[str], str]:
    """Sorunun o anki metni: `{acik}` açık güvenlik sorunu sayısıyla dolar."""
    n = str(acik_sayisi(h))
    return t.soru.replace("{acik}", n), [s.replace("{acik}", n) for s in t.secenek], t.oneri.replace("{acik}", n)


def baslarken(ayar: Ayar, kimlik: str) -> str:
    """`yh basla` sonrası: soru taşıyan son evre maddesi cevapsızsa soru her zaman kişiye gider (madde `[?]`).
    Döner: sorulan soru ya da boş."""
    from .suzgec import suz

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    kod = m.deger("sonmadde")
    t = tanim(ayar, str(kod)) if kod else None
    if t is None or not t.soru or m.deger("karar") or m.kutu != "/":
        return ""
    soru, secenek, oneri = soru_metni(h, t)
    r = suz(ayar, soru, m.id, secenek, oneri, tur=SORU_TURU, geri_donussuz=True)
    return r.metin if r.karar == "SOR" else ""


def cevabi(ayar: Ayar, m: Any) -> str:
    """Maddenin kişi cevabı (`karar::` notundan); yoksa boş."""
    from .bilgi import kararlar_bul

    kid = m.deger("karar")
    return kararlar_bul(ayar, str(kid)).cevap.strip() if kid else ""


def kapsam(cevap: str) -> str:
    """Kişi cevabı → kapsam: `tam` | `kayitli` | `atla` (tanınmazsa boş)."""
    s = sade(cevap)
    if s.startswith("atla") or s == "gec":
        return "atla"
    if "tam" in s:
        return "tam"
    if "yalniz" in s or "kayitli" in s:
        return "kayitli"
    return ""


def denetim_durumu(ayar: Ayar, alan: str = "") -> str:
    """`yh guvenlik denetim [--alan KAT-ALAN]`: son evre denetim maddesinin durumu + sıradaki adım. Madde yoksa açılır
    (alan verilmezse başlangıç hattının alanı)."""
    from .hat import hat_ustleri

    if tanim(ayar, DENETIM) is None:
        raise YhHata(f"son evre maddesi `{DENETIM}` şablonda ya da [[son_madde]] listesinde yok")
    h = Harita.yukle(ayar)
    m = bul(h, DENETIM)
    if m is None:
        if not alan:
            ustler = [u for u in hat_ustleri(h) if u.deger("hat") == "baslangic"]
            if not ustler:
                raise YhHata("genel güvenlik denetimi maddesi yok: --alan <KAT-ALAN> ver (madde oraya açılır)")
            alan = ustler[0].alan.kod
        ac(ayar, alan)
        h = Harita.yukle(ayar)
        m = bul(h, DENETIM)
        bas = f"{m.kod} açıldı (son evre): proje bitince sıraya girer, başlarken kapsam kişiye sorulur"
        return bas
    etkin = h.etkin(m)
    bas = f"{m.kod} genel güvenlik denetimi [{m.kutu}] · kayıtlı açık {acik_sayisi(h)}"
    if etkin in BITMIS:
        return f"{bas}\nkapandı"
    if m.kutu == "?":
        return f"{bas}\nkapsam sorusu kişide: {m.deger('soru') or ''}\nsıradaki: yh cevap {m.kod} \"<kapsam>\""
    cevap = cevabi(ayar, m)
    if not cevap:
        if m.kutu == "/":
            return f"{bas}\nkapsam sorulmadı: yh guvenlik denetim sor"
        return f"{bas}\nbaşlarken kapsam her zaman kişiye sorulur (yh basla {m.kod})"
    k = kapsam(cevap)
    bas += f" · kapsam: {cevap} ({m.deger('karar')})"
    if k == "atla":
        return f'{bas}\nkişi denetimi atladı: yh bitti {m.kod} --kanit "kişi: atla {m.deger("karar")}"'
    if k == "kayitli":
        return f"{bas}\nsıradaki: kayıtlı açıklar doğrulanır (denetim aracı kurulu mu, sonra istem)"
    return f"{bas}\nsıradaki: kayıtlı açıklar + tam denetim (denetim aracı kurulu mu, sonra istem)"


def sor(ayar: Ayar) -> str:
    """`yh guvenlik denetim sor`: başlamış ama cevapsız denetim maddesinin kapsam sorusunu kişiye sorar."""
    h = Harita.yukle(ayar)
    m = bul(h, DENETIM)
    if m is None:
        raise YhHata("genel güvenlik denetimi maddesi yok: yh guvenlik denetim --alan <KAT-ALAN>")
    if m.kutu != "/":
        raise YhHata(f"{m.kod} [{m.kutu}]: kapsam yalnız başlamış maddede sorulur (yh basla {m.kod})")
    if m.deger("karar"):
        raise YhHata(f"{m.kod} kapsam cevaplı ({m.deger('karar')}); yeni kapsam için yeni madde")
    soru = baslarken(ayar, m.id)
    return f"{m.kod} [?] kapsam sorusu kişiye: {soru}"

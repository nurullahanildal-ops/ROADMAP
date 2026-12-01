"""Son evre maddeleri şablondan (MOT-BAS-39a, F-0030).

Şablonun `[[son_madde]]` listesi (proje `.yolharitasi.toml` `[[son_madde]]` ile değiştirir; `son_madde = []` hiç açmaz)
başlangıç hattı kurulunca (`yh hat kur`, kısa hat değil) hattın alanına üst düzey madde olarak açılır: `evre:: son` +
`sonmadde:: <kod>`. Son evre kapısı (F-0028, `sira.son_kapisi`) onu proje bitene kadar sırada tutar.

`soru` taşıyan madde başlarken (`yh basla`) soruyu her zaman kişiye sorar: süzgeç önceki kararı kullanmaz, otonom kapsam
geçmez (`geri_donussuz`). `{acik}` o anki açık `guvenlik` sorunu sayısıdır. Madde `[?]` olur; kişi `yh cevap` verince
cevap `karar::` olarak yazılır ve aynı madde yeniden başlarken bir daha sorulmaz.

İlk kayıt `guvenlik-denetim`: kapsam = kayıtlı açıklar + tam denetim | yalnız kayıtlılar | atla. İstem ve sonuç sonraki
maddelerdedir (39c `yh guvenlik paket`, 39d `yh guvenlik al`).

Denetim aracı (MOT-BAS-39b): tanım `skill` taşıyorsa, kapsam denetim isteyince skill proje `.claude/skills`, kullanıcı
`~/.claude/skills` ve eklenti önbelleğinde aranır. Yoksa kurulum sorusu her zaman kişiye gider (proje | global | kurma; önceki
karar ve otonom kapsam geçmez). Kurulum ağdan indirir: yh komutu çalıştırmaz, seçilen komutu verir. Kurulum cevabı
`karar::` olur; kapsam kararı soru sorulmadan önce `kapsam::` alanına taşınır, kaybolmaz.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ayar import Ayar, sablon_oku
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata
from .metin import sade

DENETIM = "guvenlik-denetim"
SORU_TURU = "son-madde"
KURULUM_TURU = "skill-kurulum"
KURULUM_SECENEK = ["projeye kur", "global kur (tüm projeler)", "kurma: kayıtlı açıklar araçsız doğrulanır"]
SKILL_YERI = ("proje", "kullanıcı", "eklenti")


@dataclass(frozen=True)
class Tanim:
    kod: str
    baslik: str
    sade: str = ""
    soru: str = ""
    secenek: list[str] = field(default_factory=list)
    oneri: str = ""
    skill: str = ""
    kurulum: str = ""
    kurulum_global: str = ""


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
        skill = str(d.get("skill") or "").strip()
        kurulum, kurulum_global = str(d.get("kurulum") or "").strip(), str(d.get("kurulum_global") or "").strip()
        if skill and not (kurulum and kurulum_global):
            raise YhHata(f"[[son_madde]] {kod}: skill varsa kurulum ve kurulum_global komutu gerekli")
        sade_, soru = str(d.get("sade") or ""), str(d.get("soru") or "")
        sonuc.append(Tanim(kod, baslik, sade_, soru, secenek, oneri, skill, kurulum, kurulum_global))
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


def kapi_kapali(h: Harita, m: Any) -> str:
    """Son evre kapısı (MOT-KOS-60d): denetim maddesi proje bitmeden ya da kişi `yh evre ac son` demeden sorusunu sormaz,
    istem vermez, kapanmaz. Kapalıysa kişiye düz neden, açıksa boş."""
    from .sira import son_evre_aciklama, son_kapisi

    neden = son_kapisi(h, m)
    return son_evre_aciklama(neden) if neden else ""


def acik_sayisi(h: Harita) -> int:
    return sum(1 for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik")


def soru_metni(h: Harita, t: Tanim) -> tuple[str, list[str], str]:
    """Sorunun o anki metni: `{acik}` açık güvenlik sorunu sayısıyla dolar."""
    n = str(acik_sayisi(h))
    return t.soru.replace("{acik}", n), [s.replace("{acik}", n) for s in t.secenek], t.oneri.replace("{acik}", n)


def baslarken(ayar: Ayar, kimlik: str) -> str:
    """`yh basla` sonrası: soru taşıyan son evre maddesi cevapsızsa soru her zaman kişiye gider (madde `[?]`). Kapsam
    cevaplı, denetim istiyor ve araç (skill) kurulu değilse kurulum sorusu gider. Döner: sorulan soru ya da boş."""
    from .suzgec import suz

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    kod = m.deger("sonmadde")
    t = tanim(ayar, str(kod)) if kod else None
    if t is None or not t.soru or m.kutu != "/":
        return ""
    if m.deger("karar"):
        return kurulum_sor(ayar, m, t)
    soru, secenek, oneri = soru_metni(h, t)
    r = suz(ayar, soru, m.id, secenek, oneri, tur=SORU_TURU, geri_donussuz=True)
    return r.metin if r.karar == "SOR" else ""


def _cevap(ayar: Ayar, kid: Any) -> str:
    from .bilgi import kararlar_bul

    return kararlar_bul(ayar, str(kid)).cevap.strip() if kid else ""


def cevabi(ayar: Ayar, m: Any) -> str:
    """Maddenin kapsam cevabı (`kapsam::`, yoksa `karar::` notundan); yoksa boş."""
    return _cevap(ayar, m.deger("kapsam") or m.deger("karar"))


def kurulum_cevabi(ayar: Ayar, m: Any) -> str:
    """Kurulum sorusunun kişi cevabı: kapsam `kapsam::` alanına taşındıysa `karar::` kurulum kararıdır; yoksa boş."""
    kid, kap = m.deger("karar"), m.deger("kapsam")
    return _cevap(ayar, kid) if kap and kid and kid != kap else ""


def kurulum_secimi(cevap: str) -> str:
    """Kurulum cevabı → `proje` | `global` | `kurma` (tanınmazsa boş)."""
    s = sade(cevap)
    if s.startswith(("kurma", "atla", "gec", "hayir")):
        return "kurma"
    if "global" in s or "genel" in s or "kullanici" in s:
        return "global"
    if "proje" in s:
        return "proje"
    return ""


def skill_yeri(ayar: Ayar, ad: str, ev: Path | None = None) -> tuple[str, Path] | None:
    """Skill nerede kurulu: (`proje` | `kullanıcı` | `eklenti`, SKILL.md yolu); yoksa None. Ad `name` ya da klasör adı."""
    from .hat import kurulu_skiller, skill_kokleri

    for yer, kok in zip(SKILL_YERI, skill_kokleri(ayar, ev), strict=True):
        for s in kurulu_skiller([kok]):
            if ad in (s.ad, s.yol.parent.name):
                return yer, s.yol
    return None


def kurulum_sorusu(t: Tanim) -> tuple[str, list[str], str]:
    soru = (
        f"Genel denetim aracı ({t.skill} skill) kurulu değil. Kurulum ağdan indirir; nereye kurulsun? "
        f"Proje: {t.kurulum} · global: {t.kurulum_global}"
    )
    return soru, list(KURULUM_SECENEK), KURULUM_SECENEK[0]


def kurulum_sor(ayar: Ayar, m: Any, t: Tanim) -> str:
    """Kapsam denetim istiyor, skill kurulu değil, kurulum cevapsızsa kurulum sorusu her zaman kişiye (madde `[?]`).
    Kapsam kararı önce `kapsam::` alanına taşınır. Döner: sorulan soru ya da boş."""
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    if not t.skill or m.kutu == "?" or kapsam(cevabi(ayar, m)) not in ("tam", "kayitli"):
        return ""
    if kurulum_cevabi(ayar, m) or skill_yeri(ayar, t.skill) is not None:
        return ""
    if not m.deger("kapsam"):
        alan_yaz(m.alan.satirlar, m, "kapsam", str(m.deger("karar")))
        not_yaz(m.alan.yol, m.alan.satirlar)
    soru, secenek, oneri = kurulum_sorusu(t)
    r = suz(ayar, soru, m.id, secenek, oneri, tur=KURULUM_TURU, geri_donussuz=True)
    return r.metin if r.karar == "SOR" else ""


def arac_durumu(ayar: Ayar, m: Any, t: Tanim | None) -> str:
    """Denetim aracı satırları: kurulu (yer + yol) | kurulum kişide | seçilen komut | kişi kurmadı."""
    if t is None or not t.skill:
        return "sıradaki: istem (yh guvenlik paket)"
    yer = skill_yeri(ayar, t.skill)
    if yer is not None:
        return f"denetim aracı kurulu: {t.skill} ({yer[0]}: {yer[1]})\nsıradaki: istem (yh guvenlik paket)"
    if m.kutu == "?":
        return (
            f"denetim aracı {t.skill} kurulu değil; kurulum sorusu kişide\n"
            f'sıradaki: yh cevap {m.kod} "<proje | global | kurma>"'
        )
    cevap = kurulum_cevabi(ayar, m)
    secim = kurulum_secimi(cevap)
    if secim == "kurma":
        return (
            f"denetim aracı {t.skill} kurulu değil; kişi kurmadı ({m.deger('karar')})\n"
            "sıradaki: kayıtlı açıklar araçsız doğrulanır (yh guvenlik liste)"
        )
    if secim:
        komut = t.kurulum if secim == "proje" else t.kurulum_global
        return (
            f"denetim aracı {t.skill} kurulu değil; kişi onayı: {cevap} ({m.deger('karar')})\n"
            f"kur: {komut}  (proje kökünde; ağdan indirir)\nsonra: yh guvenlik denetim"
        )
    if m.kutu == "/":
        return (
            f"denetim aracı {t.skill} kurulu değil\n"
            "sıradaki: yh guvenlik denetim sor (kurulum onayı kişiye: proje ya da global)"
        )
    return f"denetim aracı {t.skill} kurulu değil\nbaşlarken kurulum onayı kişiye sorulur (yh basla {m.kod})"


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
    if kapali := kapi_kapali(h, m):
        return f"{bas}\n{kapali}"
    if m.kutu == "?" and not m.deger("kapsam"):
        return f"{bas}\nkapsam sorusu kişide: {m.deger('soru') or ''}\nsıradaki: yh cevap {m.kod} \"<kapsam>\""
    cevap = cevabi(ayar, m)
    if not cevap:
        if m.kutu == "/":
            return f"{bas}\nkapsam sorulmadı: yh guvenlik denetim sor"
        return f"{bas}\nbaşlarken kapsam her zaman kişiye sorulur (yh basla {m.kod})"
    k = kapsam(cevap)
    kid = m.deger("kapsam") or m.deger("karar")
    bas += f" · kapsam: {cevap} ({kid})"
    if k == "atla":
        return f'{bas}\nkişi denetimi atladı: yh bitti {m.kod} --kanit "kişi: atla {kid}"'
    hedef = "kayıtlı açıklar doğrulanır" if k == "kayitli" else "kayıtlı açıklar + tam denetim"
    return f"{bas}\nhedef: {hedef}\n{arac_durumu(ayar, m, tanim(ayar, DENETIM))}"


def sor(ayar: Ayar) -> str:
    """`yh guvenlik denetim sor`: başlamış denetim maddesinde cevapsız soruyu kişiye sorar: kapsam, kapsam cevaplıysa ve
    denetim aracı kurulu değilse kurulum (MOT-BAS-39b)."""
    h = Harita.yukle(ayar)
    m = bul(h, DENETIM)
    if m is None:
        raise YhHata("genel güvenlik denetimi maddesi yok: yh guvenlik denetim --alan <KAT-ALAN>")
    if kapali := kapi_kapali(h, m):
        raise YhHata(f"{m.kod}: soru sorulmaz: {kapali}")
    if m.kutu != "/":
        raise YhHata(f"{m.kod} [{m.kutu}]: soru yalnız başlamış maddede sorulur (yh basla {m.kod})")
    if m.deger("karar"):
        t = tanim(ayar, DENETIM)
        soru = kurulum_sor(ayar, m, t) if t is not None else ""
        if soru:
            return f"{m.kod} [?] kurulum sorusu kişiye: {soru}"
        raise YhHata(f"{m.kod} kapsam cevaplı ({m.deger('kapsam') or m.deger('karar')}); sorulacak soru yok")
    soru = baslarken(ayar, m.id)
    return f"{m.kod} [?] kapsam sorusu kişiye: {soru}"

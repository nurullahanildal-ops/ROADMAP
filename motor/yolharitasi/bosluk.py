"""Yarım projede boşluk analizi (MOT-BAS-2e, TASARIM §25): başlangıç hattı aşamaları ↔ var olan.

`yh yarim bosluk` salt okuma: hattın her aşaması (şablonun `[[asama]]` listesi) için projede ne var, ne eksik. Durum `var`
(kanıtıyla), `kısmen`, `eksik` ya da `sonra` (kapanış: dal başına kod kapısı). Eksik iki türlü: kişinin cevabı gereken
(soru) ve Claude'un kendisinin kapattığı (komut). Yalnız kişi gerekenler sorulur; aynı konuda önceki karar varsa sorulmaz.

Çelişki: hattın önerisi (şablon test komutu, çekirdek klasör adı, mimari kartın önerisi) var olanla ayrışırsa varsayılan
mevcut karardır; değişim maliyeti yazılır, sorulmaz. Değiştirmek kişinin isteğiyle olur.

`--sor --dugum <ID>` kişi gereken her boşluğa düğümün altında bir çocuk madde açar (`ice:: bosluk:<aşama>`) ve soruyu
süzgeçten geçirir: hepsi tek turda `[?]`. Yeniden çalışınca var olan çocuk yeniden açılmaz.
"""

from __future__ import annotations

import contextlib
import re
from dataclasses import dataclass, field
from typing import Any

from .ayar import Ayar
from .bicim import BITMIS
from .bilgi import Karar, kararlar
from .harita import Harita
from .hata import YhHata
from .metin import sade

ANAHTAR_ON = "bosluk:"
CIKTI_SINIR = 3072
UI_UZANTI = frozenset({".html", ".css", ".scss", ".sass", ".tsx", ".jsx", ".vue", ".svelte", ".qml", ".tscn", ".xaml", ".ui"})
DURUMLAR = ("var", "kısmen", "eksik", "sonra")
SARICI = re.compile(r"^(?:(?:uvx|npx|bunx|pipx run|poetry run|uv run|pnpm(?: dlx)?|yarn|py(?: -\d[.\d]*)?|python3?)(?: -m)?\s+)+")
BELGE_UZANTI = frozenset({".md", ".toml", ".cfg", ".ini", ".json", ".yml", ".yaml"})


@dataclass
class Asama:
    kod: str
    baslik: str
    durum: str = "eksik"  # DURUMLAR
    kanit: list[str] = field(default_factory=list)  # var olanın izi (karar kimliği, dosya, sayı)
    soru: str = ""  # kişi gerekiyorsa
    konu: str = ""  # sorunun karar konusu (süzgeç önceki kararı bununla bulur)
    secenekler: list[str] = field(default_factory=list)
    oneri: str = ""
    ajan: str = ""  # kişi gerekmeyen eksik: Claude'un kapatacağı komut


@dataclass
class Celiski:
    asama: str
    konu: str
    oneri: str  # hattın önerisi
    mevcut: str  # varsayılan
    maliyet: str  # değiştirmenin bedeli


@dataclass
class Analiz:
    asamalar: list[Asama]
    celiskiler: list[Celiski]

    @property
    def sorulacak(self) -> list[Asama]:
        return [a for a in self.asamalar if a.soru]


# --- yardımcılar ---


def _son_kararlar(ayar: Ayar) -> dict[str, Karar]:
    """Konu → en son karar (kimlik sırası)."""
    sonuc: dict[str, Karar] = {}
    for k in sorted(kararlar(ayar), key=lambda k: k.id):
        if k.konu:
            sonuc[sade(k.konu)] = k
    return sonuc


def _kisa(metin: str, sinir: int = 70) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= sinir else metin[: sinir - 1] + "…"


def _karar_izi(k: Karar) -> str:
    return f"{k.id} ({'koddan' if k.kaynak == 'kod' else k.kaynak}): {_kisa(k.cevap, 50)}"


def _ui_dosyalari(ayar: Ayar) -> list[str]:
    from .katman import _dosyalar
    from .yarim import _proje_dosyasi

    sonuc = []
    for p in _dosyalar(ayar.kod_kok):
        g = p.relative_to(ayar.kod_kok).as_posix()
        if p.suffix.lower() in UI_UZANTI and _proje_dosyasi(ayar, g):
            sonuc.append(g)
    return sorted(sonuc)


def arac(komut: str) -> str:
    """Komutun aracı: sarıcı (uvx, npx, py -3.12 -m …) atılır, ilk sözcük (`unittest`, `ruff`, `mypy`, `pytest`)."""
    kalan = SARICI.sub("", " ".join(komut.split()).strip("`"))
    return kalan.split(" ", 1)[0].lower() if kalan else ""


def _gecen(ayar: Ayar, komut: str) -> int:
    """Komutun geçtiği belge / yapılandırma dosyası (kök + .github/workflows): değişince bunlar da güncellenir."""
    adaylar = [*ayar.kod_kok.glob("*"), *ayar.kod_kok.glob("docs/*"), *(ayar.kod_kok / ".github" / "workflows").glob("*")]
    n = 0
    for p in adaylar:
        if p.is_file() and p.suffix.lower() in BELGE_UZANTI and p.stat().st_size < 200_000:
            with contextlib.suppress(OSError):
                n += komut in p.read_text(encoding="utf-8", errors="replace")
    return n


def _klasor_dosyasi(ayar: Ayar, klasor: str) -> int:
    return sum(1 for p in (ayar.kod_kok / klasor).rglob("*") if p.is_file() and "__pycache__" not in p.parts)


# --- aşama denetimleri ---


def _amac(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from . import amac

    km = len(h.kilometre_bilgi())
    if (k := kar.get("amac")) is not None:
        a.kanit.append(_karar_izi(k))
        a.kanit.append(f"kilometre taşı {km}")
        a.durum = "var" if km else "kısmen"
        if not km:
            a.ajan = "2–5 kilometre taşı öner, ilki MVP: yh kilometre … (amaç onaylı)"
        return
    adaylar = amac.cikar(ayar.kod_kok, ayar).adaylar
    a.konu = "amac"
    if adaylar:
        a.durum = "kısmen"
        a.kanit.append(f"aday ({', '.join(adaylar[0].kaynaklar)}): {_kisa(adaylar[0].cumle, 60)}")
        a.soru = "Projenin amacı bu tek cümle mi? (düzeltmek için kendi cümlenizi yazın)"
        a.secenekler = [x.cumle for x in adaylar[:2]]
        a.oneri = a.secenekler[0]
    else:
        a.soru = "Projenin amacı tek cümle: kim için, ne işe yarar?"


def _skill(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    if (k := kar.get("skill")) is not None:
        a.durum, a.kanit = "var", [_karar_izi(k)]
        return
    kurulu = sorted(p.parent.name for p in (ayar.kod_kok / ".claude" / "skills").glob("*/SKILL.md"))
    if kurulu:
        a.durum, a.kanit = "var", [f"projede skill: {', '.join(kurulu[:4])}"]
        return
    a.ajan = 'yh hat skill --sorgu "<İngilizce anahtar sözcükler>" (kurmak kişiye, yalnız aday çıkarsa)'


def _benzer(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from .mimari import mimari_karti

    kart = mimari_karti(ayar)
    if kart is None:
        a.ajan = "yh yarim mimari --fikir (benzer projeler, §21.2)"
        return
    a.kanit.append(f"{kart.id} ({kart.durum})")
    if kart.durum in ("kanitli", "yerlesti"):
        a.durum = "var"
    else:
        a.durum, a.ajan = "kısmen", f"kartı kanıtla: yh fikir dogrula {kart.id}"


def _indirme(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from .katman import profil
    from .yarim import _kod_ayari

    bag = profil(_kod_ayari(ayar)).get("bagimlilik", [])
    if bag:
        a.durum, a.kanit = "var", [f"manifest bağımlılığı {len(bag)} (kurulumla iner)"]
        return
    a.ajan = "bağımlılık yok: gereken dosya / model / depo varsa yh hat indirme ekle, yoksa geç"


def _dallar(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    yarim = [n for n in h.notlar if n.on_str("kaynak_tur") == "yarim"]
    alanlar = [n for n in h.notlar if n.on_str("tur") == "alan"]
    if yarim:
        a.durum, a.kanit = "var", [f"koddan {len(yarim)} ana dal (2d)"]
    elif alanlar:
        a.durum, a.kanit = "kısmen", [f"{len(alanlar)} alan notu, koddan dökülmedi"]
        a.ajan = "yh yarim agac --uygula"
    else:
        a.ajan = "yh yarim agac --uygula"


def _not_kararlari(ayar: Ayar) -> Any:
    """Defterdeki "Kesinleşmiş kararlar" / "Kararlar" / "Decisions" bölümü (en az bir madde) ya da None."""
    from .bak import KARAR_BOLUM_RE, defter_bolumu

    return defter_bolumu(ayar.kod_kok, KARAR_BOLUM_RE)


def _kararlar(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from .hat import brandkit_bul, karar_konulari
    from .yarim import _kod_ayari, koddan_kararlar

    kod = {k.konu: k for k in koddan_kararlar(ayar)}
    eksik: list[dict[str, str]] = []
    for d in karar_konulari(ayar):
        konu = d["konu"]
        if (k := kar.get(sade(konu))) is not None:
            a.kanit.append(f"{konu}: {_karar_izi(k)}")
        elif konu in kod:
            a.kanit.append(f"{konu}: koddan {_kisa(kod[konu].cevap, 40)}")
            a.ajan = "koddan kararlar yazılmadı: yh yarim agac --uygula"
        elif konu == "tasarim" and (bk := brandkit_bul(_kod_ayari(ayar))):
            a.kanit.append(f"tasarim: brandkit {bk[0].relative_to(ayar.kod_kok).as_posix()}")
        elif konu == "tasarim" and not _ui_dosyalari(ayar):
            a.kanit.append("tasarim: arayüz dosyası yok, gerek yok")
        else:
            eksik.append(d)
    if eksik and (b := _not_kararlari(ayar)) is not None:  # notta yazanı sorma: kişinin karar bölümü önce okunur
        a.kanit.append(f"kişi kararları notta: {b.kaynak} ({len(b.maddeler)} madde)")
        a.ajan = f"{', '.join(d['konu'] for d in eksik)}: önce {b.kaynak} kararlarıyla eşle (yh karar ekle), notta yoksa sor"
        eksik = []
    a.durum = "eksik" if not a.kanit else ("kısmen" if eksik or a.ajan else "var")
    if eksik:  # tek aşama tek soru: ilk eksik konu sorulur, ötekiler sonraki turda
        a.soru, a.konu = eksik[0]["soru"], eksik[0]["konu"]
        if len(eksik) > 1:
            a.kanit.append("sonra sorulacak: " + ", ".join(d["konu"] for d in eksik[1:]))


def _test(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from . import taban
    from .katman import tarif
    from .yarim import _kod_ayari

    komutlar = {x: y for x, y in tarif(_kod_ayari(ayar)).items() if x in ("test", "lint", "tip", "typecheck")}
    if (k := kar.get("test")) is not None:
        a.kanit.append(_karar_izi(k))
    elif komutlar:
        a.kanit.append("komut: " + ", ".join(komutlar))
    t = taban.oku(ayar).get("sonuc") or {}
    if t:
        kalan = {x: v for x, v in t.items() if isinstance(v, dict) and not v.get("ok")}
        kirik = [x for x, v in kalan.items() if not v.get("eksik")]
        eksik = [x for x, v in kalan.items() if v.get("eksik")]
        a.kanit.append(
            f"taban: {len(t)} komut, kırık {len(kirik)}"
            + (f" ({', '.join(kirik)})" if kirik else "")
            + (f", kurulum eksik {len(eksik)} ({', '.join(eksik)})" if eksik else "")
        )
    if not a.kanit:
        a.soru, a.konu = "Test / lint / tip komutları? (bitti tanımı: hangi komut geçince iş biter)", "test"
        return
    a.durum = "var" if t else "kısmen"
    if not t:
        a.ajan = "taban alınmadı: yh yarim taban (komutları çalıştırmak kişi onayıyla)"


def _hesap(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    from .hat import lisans_bul

    lis = kar.get("lisans")
    dosya, spdx = lisans_bul(ayar.kod_kok)
    if lis is not None:
        a.kanit.append(f"lisans: {_karar_izi(lis)}")
    elif dosya:
        a.kanit.append(f"lisans: {dosya}" + (f" ({spdx})" if spdx else ""))
    if (k := kar.get("hesap")) is not None:
        a.durum = "var"
        a.kanit.append(f"hesap: {_karar_izi(k)}")
        return
    a.durum = "kısmen" if a.kanit else "eksik"
    a.konu = "hesap"
    a.soru = "Hesaplar ve maliyet: ücretli servis, API anahtarı, abonelik var mı? (gizli değer yazmayın, yalnız adı)"


def _risk(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    if (k := kar.get("risk")) is not None:
        a.durum, a.kanit = "var", [_karar_izi(k)]
        return
    acik = [s for s in h.sorunlar.values() if s.durum == "acik"]
    deneme = [m for m in h.maddeler.values() if m.deger("deneme") and h.etkin(m) not in BITMIS]
    if acik or deneme:
        a.durum = "kısmen"
        a.kanit.append(f"açık sorun {len(acik)}, deneme {len(deneme)}")
    a.ajan = "belirsiz teknik karar varsa yh hat risk ekle …; yoksa risk yok (önce kırığı onar: 2g)"


def _maddeler(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    acik = [m for m in h.maddeler.values() if h.etkin(m) not in BITMIS]
    biten = len(h.maddeler) - len(acik)
    if acik:
        a.durum, a.kanit = "var", [f"açık {len(acik)}, biten {biten}"]
    elif biten:
        a.durum, a.kanit = "kısmen", [f"açık madde yok, biten {biten}"]
        a.ajan = "sıradaki iş için madde aç: yh ekle <alan> …"
    else:
        a.ajan = "yh yarim agac --uygula, sonra yarım işi ayıkla (2f)"


def _duzen(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    ice = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    denetim = sum(1 for v in ice if v.startswith("denetim:yapi:"))
    claude = (ayar.kod_kok / "CLAUDE.md").is_file() or (ayar.kod_kok / ".claude" / "CLAUDE.md").is_file()
    if claude:
        a.kanit.append("CLAUDE.md var")
    if denetim:
        a.kanit.append(f"yapı denetimi maddesi {denetim}")
    if claude:
        a.durum = "var"
    else:
        a.durum = "kısmen" if denetim else "eksik"
        a.ajan = "yh yarim yapi --uygula --dugum <ID> (CLAUDE.md taslağı onaylı yazım)"


def _sorgu(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    """Sorgu aşaması motor işi (MOT-SRG-1f): kişiye sorulmaz; tarama kaydı varsa kısmen, yoksa ajan komutu."""
    from . import sorgu

    if "motor" in sorgu.oku(ayar):
        a.durum, a.kanit = "kısmen", [sorgu.durum(ayar)]
    a.ajan = "yh sorgula tara; yh sorgula uygula; KRİTİK kalmayınca yh bitti"


def _guvenlik(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    """Güvenlik aşaması motor işi (MOT-BAS-38a): kişiye sorulmaz; tarama kaydı varsa kısmen, yoksa ajan komutu."""
    from . import guvenlik

    if (son := guvenlik.son_tarama(ayar)) is not None:
        a.durum, a.kanit = "kısmen", [f"son tarama {son.get('acik', 0)} açık, kritik {son.get('kritik', 0)}"]
    a.ajan = "yh guvenlik tara --dugum <ID>; kritik açık kalmayınca yh bitti"


def _planlar(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    """Faktör planları (F-0031, MOT-BAS-40b/41b): taslağı Claude yazar, onayı `yh hat planlar sor` tek turda alır; burada
    kişiye sorulmaz. Faktör tamam: plan dosyası onaylı (imza gövdeyi tutar) ya da haritada `gec::` ile geçilmiş. Hepsi tamamsa
    var; hiç plan ve geçilen yoksa eksik; arası kısmen. Onaydan sonra değişen plan (degisti) tamam sayılmaz."""
    from . import faktor

    kodlar = faktor.kodlar(ayar)
    if not kodlar:
        a.durum = "sonra"
        a.kanit.append("faktör tablosu boş")
        return
    gecilen = {
        str(m.deger("faktor")): str(m.deger("gec")) for m in h.maddeler.values() if m.deger("faktor") and m.deger("gec")
    }
    durumlar = {f: faktor.durum(ayar, f) for f in kodlar}
    iz, eksik = [], []
    for f in kodlar:
        d = durumlar[f]
        if d == "onayli":
            iz.append(f"{f} (onaylı)")
        elif f in gecilen:
            iz.append(f"{f} (geçildi: {_kisa(gecilen[f], 40)})")
        else:
            eksik.append(f"{f} ({d})")
    if iz:
        a.kanit.append(", ".join(iz))
    if not eksik:
        a.durum = "var"
        return
    a.kanit.append(f"eksik: {', '.join(eksik)}")
    baslamis = bool(iz) or any(d != "yok" for d in durumlar.values())
    a.durum = "kısmen" if baslamis else "eksik"
    adim = []
    if any(d == "yok" for f, d in durumlar.items() if f not in gecilen):
        adim.append("yh hat planlar ekle --sablon; yh hat planlar taslak (yarım projede: yh hat planlar yarim)")
    if any(d == "taslak" for f, d in durumlar.items() if f not in gecilen):
        adim.append("taslağı doldur; yh hat planlar sor (tek tur onay)")
    if any(d == "degisti" for f, d in durumlar.items() if f not in gecilen):
        adim.append("onaydan sonra değişen plan: yh hat planlar sor (yeniden onay)")
    a.ajan = " · ".join(adim) + "; sonra yh hat planlar uygula"


def _kapanis(a: Asama, ayar: Ayar, kar: dict[str, Karar], h: Harita) -> None:
    a.durum = "sonra"
    a.kanit.append("dal başına kod kapısı (2h); önce ayıklama (2f) ve yeni sıra (2g)")


DENETIM = {
    "amac": _amac,
    "skill": _skill,
    "benzer": _benzer,
    "indirme": _indirme,
    "dallar": _dallar,
    "kararlar": _kararlar,
    "planlar": _planlar,
    "test": _test,
    "guvenlik": _guvenlik,
    "hesap": _hesap,
    "risk": _risk,
    "maddeler": _maddeler,
    "duzen": _duzen,
    "sorgu": _sorgu,
    "kapanis": _kapanis,
}


# --- çelişkiler: hattın önerisi ↔ var olan; varsayılan mevcut ---


def celiskiler(ayar: Ayar, kar: dict[str, Karar]) -> list[Celiski]:
    from .ayar import sablon_oku
    from .katman import tarif
    from .yapi import TEST_ADI, cekirdek_karsilastir
    from .yarim import _kod_ayari, dal_yollari, kod_dosyalari

    sonuc: list[Celiski] = []
    dosyalar = kod_dosyalari(ayar)
    testler = [g for g in dosyalar if TEST_ADI.search(g.rsplit("/", 1)[-1])]
    # test: şablonun `dil` komutu ↔ projenin komutu
    dil = sade(kar["dil"].cevap) if "dil" in kar else ""
    if not dil:
        from .yarim import koddan_kararlar

        dil = next((sade(k.cevap) for k in koddan_kararlar(ayar) if k.konu == "dil"), "")
    mevcut = {x: y["komut"] for x, y in tarif(_kod_ayari(ayar)).items()}
    sab: list[dict[str, Any]] = ayar.ham.get("test_komut") or sablon_oku(ayar.sablon).get("test_komut") or []
    diller = {x.strip() for x in re.split(r"[,\s]+", dil) if x.strip()}
    for d in sab:
        ad, komut = str(d["ad"]), " ".join(str(d["komut"]).split())
        var = " ".join(str(mevcut.get(ad, "")).split())
        if not var or sade(str(d["dil"])) not in diller or arac(var) == arac(komut):
            continue  # aynı araç (sarıcı ya da yol farkı) çelişki değil
        maliyet = f"{len(testler)} test dosyası yeni çalıştırıcıya uyar" if ad == "test" else "araç ve yapılandırması değişir"
        maliyet += f", komutun geçtiği {_gecen(ayar, var)} belge"
        sonuc.append(Celiski("test", ad, f"`{komut}`", f"`{var}`", maliyet))
    # dosya düzeni: çekirdek klasör başka adla var
    klasorler = {p.name for p in ayar.kod_kok.iterdir() if p.is_dir() and not p.name.startswith(".")}
    yollar, _ = dal_yollari(ayar, dosyalar, bol=False)  # düzen sorusu üst klasöre bakar, alt dala (src/k16) değil
    for c in cekirdek_karsilastir(ayar, klasorler, [y for y in yollar if y != "."]):
        if c.durum == "esdeger":
            n = sum(_klasor_dosyasi(ayar, k) for k in c.karsilik)
            ad = ", ".join(f"{k}/" for k in c.karsilik)
            sonuc.append(Celiski("duzen", c.yol, f"{c.yol}/", ad, f"{n} dosya taşınır + içe aktarma / yol başvuruları"))
    # benzer: kanıtlı mimari kartı başka yol öneriyorsa
    from .bulgular import _kart_onerisi
    from .mimari import mimari_karti

    cevap, oneri = _kart_onerisi(mimari_karti(ayar))
    if cevap in ("kısmen", "değil"):
        sonuc.append(
            Celiski(
                "benzer",
                "mimari",
                _kisa(oneri, 60),
                "var olan mimari",
                f"{len(dosyalar)} kod dosyası, {len(yollar)} dal; büyük değişiklik kişiye (10d)",
            )
        )
    return sonuc


def analiz(ayar: Ayar) -> Analiz:
    from .hat import asamalar

    h = Harita.yukle(ayar)
    kar = _son_kararlar(ayar)
    sonuc: list[Asama] = []
    for kod, baslik in asamalar(ayar):
        a = Asama(kod, baslik)
        if (f := DENETIM.get(kod)) is not None:
            f(a, ayar, kar, h)
        else:  # projenin kendi aşaması: koddan çıkarılamaz, kişiye
            a.konu = kod
            a.soru = f"{baslik.split(':')[0]}: bu projede nasıl?"
        if a.soru and a.durum == "var":
            a.durum = "kısmen"
        sonuc.append(a)
    return Analiz(sonuc, celiskiler(ayar, kar))


# --- çıktı ---


def metin(an: Analiz, yazildi: dict[str, Any] | None = None) -> str:
    st = ["# Boşluk analizi (başlangıç hattı ↔ var olan)", ""]
    for a in an.asamalar:
        iz = " · ".join(a.kanit) or "iz yok"
        st.append(f"- **{a.kod}** {a.durum}: {iz}")
        if a.soru:
            st.append(f"  - sor ({a.konu}): {_kisa(a.soru, 90)}" + (f" · öneri: {_kisa(a.oneri, 40)}" if a.oneri else ""))
        if a.ajan:
            st.append(f"  - Claude: {a.ajan}")
    if an.celiskiler:
        st += ["", "**Çelişki** (varsayılan mevcut; değiştirmek kişinin isteğiyle, sorulmaz):"]
        for c in an.celiskiler:
            st.append(f"- {c.asama}/{c.konu}: öneri {c.oneri} ↔ mevcut {c.mevcut} · değişim maliyeti: {c.maliyet}")
    sor = an.sorulacak
    st += ["", f"Kişiye: {len(sor)} soru ({', '.join(a.kod for a in sor) or '—'}); tek turda: yh yarim bosluk --sor --dugum <ID>"]
    if yazildi is not None:
        st.append(
            f"yazıldı: soru {len(yazildi['soru'])} · önceki karar {len(yazildi['cevap'])} · zaten açık {len(yazildi['acik'])}"
        )
        for kod, cevap in yazildi["cevap"].items():
            st.append(f"  - {kod}: CEVAP {_kisa(cevap, 70)} (sorulmadı)")
    st.append("Sonra: yarım iş ayıklama (MOT-BAS-2f).")
    out = "\n".join(st)
    return out if len(out) <= CIKTI_SINIR else out[: CIKTI_SINIR - 1] + "…"


# --- tek turda soru ---


def sor(ayar: Ayar, an: Analiz, dugum: str) -> dict[str, Any]:
    """Kişi gereken her boşluğa düğümün altında çocuk madde + süzgeç. Önceki karar varsa CEVAP (madde açılmaz)."""
    from .islem import ekle
    from .suzgec import onceki_karar, suz, tamamla

    h = Harita.yukle(ayar)
    ust = h.madde(dugum)
    if h.etkin(ust) in BITMIS:
        raise YhHata(f"{ust.kod} bitmiş; boşluk soruları açık bir maddeye bağlanır")
    var = {v: m for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    sonuc: dict[str, Any] = {"soru": [], "cevap": {}, "acik": []}
    for a in an.sorulacak:
        anahtar = ANAHTAR_ON + a.kod
        if (m := var.get(anahtar)) is not None:
            sonuc["acik"].append(m.id)
            continue
        if (k := onceki_karar(ayar, h, a.soru, ust.id, a.konu)) is not None:
            sonuc["cevap"][a.kod] = f"{k.cevap} · kaynak {k.id}"
            continue
        kimlik = ekle(ayar, None, f"Boşluk: {a.kod} ({a.konu})", ust=ust.id, alanlar={"ice": anahtar})
        sec, one = tamamla(a.secenekler, a.oneri)
        r = suz(ayar, a.soru, kimlik, sec, one, "", a.konu)
        if r.karar == "SOR":
            sonuc["soru"].append(kimlik)
        else:
            sonuc["cevap"][a.kod] = r.metin
        h = Harita.yukle(ayar)
    return sonuc


def calistir(ayar: Ayar, sor_: bool, dugum: str | None) -> str:
    an = analiz(ayar)
    if not sor_:
        return metin(an)
    if not dugum:
        raise YhHata("yh yarim bosluk --sor: --dugum <ID> ver (sorular bir maddenin altına bağlanır)")
    return metin(an, sor(ayar, an, dugum))

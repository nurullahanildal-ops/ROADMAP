"""Güvenlik açıkları: kayıtlı `guvenlik` sorunlarının durum listesi (MOT-BAS-37b, F-0030).

Durum sorun kaydından türetilir, ayrı dosya tutulmaz:
- `acik`: `durum: acik`.
- `duzeldi`: `durum: kapali`, genel denetim eşlemesi yok.
- `dogrulandi`: `durum: kapali` + `dogrulama: dogrulandi` (düzeltme genel denetimle doğrulandı).
- `curutuldu`: `durum: kapali` + `dogrulama: curutuldu` (denetim açığın gerçek olmadığını gösterdi).

`dogrulama:` alanını genel denetim eşlemesi yazar (`yh guvenlik al`, MOT-BAS-39d). Açık kayıtta eşleme varsa durum `acik`
kalır, satıra `denetim:` olarak eklenir.

Kurulum taraması (MOT-BAS-38a): başlangıç hattının `guvenlik` aşaması (şablonda `test`ten sonra) `yh guvenlik tara` ile
kapanır. Tarama `backend.denetle`nin gizli bilgi, git ve SQL birleştirme bulgularını ciddiyetle `guvenlik` sorunu yapar;
kritik açık aşamayı durdurur (`[!]` + P0 çözüm), ötekiler kayıt olarak kalır, iş sürer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from . import olay
from .ayar import Ayar
from .backend import Bulgu
from .bicim import BITMIS
from .harita import Harita, Sorun
from .hata import YhHata
from .islem import CIDDIYETLER

DURUMLAR = ("acik", "duzeldi", "dogrulandi", "curutuldu")
DURUM_ADI = {"acik": "Açık", "duzeldi": "Düzeldi", "dogrulandi": "Doğrulandı", "curutuldu": "Çürütüldü"}
DOGRULAMALAR = ("dogrulandi", "curutuldu")


def durum(s: Sorun) -> str:
    if s.durum == "acik":
        return "acik"
    return s.dogrulama if s.dogrulama in DOGRULAMALAR else "duzeldi"


def _sira(s: Sorun) -> tuple[int, str]:
    c = CIDDIYETLER.index(s.ciddiyet) if s.ciddiyet in CIDDIYETLER else len(CIDDIYETLER)
    return c, s.id


def acikler(h: Harita) -> dict[str, list[Sorun]]:
    """Durum → ciddiyet sırasıyla (kritik önce) güvenlik sorunları; boş durum da anahtar olarak bulunur."""
    gruplar: dict[str, list[Sorun]] = {d: [] for d in DURUMLAR}
    for s in h.sorunlar.values():
        if s.tur == "guvenlik":
            gruplar[durum(s)].append(s)
    for liste_ in gruplar.values():
        liste_.sort(key=_sira)
    return gruplar


def _satir(h: Harita, s: Sorun) -> str:
    m = h.maddeler.get(s.madde)
    st = f"- {s.id} [{s.ciddiyet or '?'}] {s.baslik} · madde {m.kod if m else s.madde}"
    c = h.maddeler.get(s.cozum)
    if c is not None:
        st += f" · çözüm {c.kod}"
    if s.durum == "acik" and s.dogrulama:
        st += f" · denetim: {s.dogrulama}"
    return st


def liste(h: Harita, suzgec: str = "") -> str:
    """`yh guvenlik liste [--durum X]`: kayıtlı açıklar tek listede, durumlara göre gruplu (boş grup yazılmaz)."""
    if suzgec and suzgec not in DURUMLAR:
        raise YhHata(f"--durum {'|'.join(DURUMLAR)}")
    gruplar = acikler(h)
    toplam = sum(len(v) for v in gruplar.values())
    if not toplam:
        return "Kayıtlı güvenlik açığı yok."
    ozet = " · ".join(f"{DURUM_ADI[d].lower()} {len(v)}" for d, v in gruplar.items() if v)
    st = [f"Güvenlik açıkları: {toplam} ({ozet})"]
    for d in (suzgec,) if suzgec else DURUMLAR:
        if gruplar[d]:
            st.append(f"## {DURUM_ADI[d]} ({len(gruplar[d])})")
            st.extend(_satir(h, s) for s in gruplar[d])
    if suzgec and not gruplar[suzgec]:
        st.append(f"{DURUM_ADI[suzgec]} durumunda açık yok.")
    return "\n".join(st)


# --- kurulum taraması (MOT-BAS-38a): hat `guvenlik` aşaması, `yh guvenlik tara` ------------------------------------------

TARA_OLAY = "guvenlik_tara"
YER_SINIR = 3  # açık başına belirtiye yazılan yer


@dataclass
class Acik:
    """Taramanın bulduğu açık (henüz kayıt değil). Gizli değerin kendisi taşınmaz: yalnız tür ve dosya:satır."""

    ciddiyet: str
    baslik: str
    yerler: list[str]
    oneri: str
    kaynak: str = "yh"  # MOT-BAS-38b: gitleaks / osv-scanner


def _ciddiyet(b: Bulgu) -> str:
    """Backend bulgusunun güvenlik ciddiyeti; güvenlik dışı bulguda boş."""
    if b.konu == "gizli":
        if b.baslik.startswith("Gizli dosya git'te"):
            return "kritik"  # geçmişte kalır: anahtar döndürülmeli
        if b.baslik.startswith("Kodda gizli bilgi"):
            return "yuksek" if "ataması" in b.baslik else "kritik"  # ad = değer ataması sezgisel; biçimli anahtar kesin
        return "orta"  # .gitignore'da değil: henüz sızmadı
    if b.konu == "veri" and b.tur == "sorun" and b.baslik.startswith("SQL sorgusu dize"):
        return "yuksek"
    return ""


def bulgular(ayar: Ayar) -> list[Acik]:
    """yh taraması: `backend.denetle` gizli bilgi + git + SQL birleştirme bulguları, ciddiyet sırasıyla."""
    from .backend import denetle

    sonuc = [Acik(c, b.baslik, b.kanit, b.oneri) for b in denetle(ayar).bulgular if (c := _ciddiyet(b))]
    return sorted(sonuc, key=lambda a: (CIDDIYETLER.index(a.ciddiyet), a.baslik))


def _anahtar(baslik: str) -> str:
    """Aynı açığın anahtarı: sayılar (yer sayısı) değişse de aynı."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", "", baslik)).strip().casefold()


def _yer(a: Acik) -> str:
    fazla = len(a.yerler) - YER_SINIR
    return ", ".join(a.yerler[:YER_SINIR]) + (f" (+{fazla})" if fazla > 0 else "")


def tara(ayar: Ayar, dugum: str = "", kuru: bool = False) -> str:
    """`yh guvenlik tara [--dugum ID] [--kuru]`: projeyi tarar, her yeni açığı `guvenlik` sorunu olarak kaydeder (kritik =
    engel + P0 çözüm, öteki yalnız kayıt). Düğüm verilmezse açık hattın `guvenlik` aşaması. Açık durumda aynı başlıklı kayıt
    varsa yeniden kaydedilmez; kapanmış açık geri gelirse yeni kayıt olur (gerileme). `--kuru` yalnız gösterir."""
    from . import islem
    from .hat import _asama

    h = Harita.yukle(ayar)
    if dugum:
        dm = h.madde(dugum)
    elif (dm := _asama(h, "guvenlik")) is None and not kuru:
        raise YhHata("açık `guvenlik` aşaması yok: --dugum <ID> ver (bulgunun bağlanacağı madde) ya da --kuru")
    liste = bulgular(ayar)
    var = {_anahtar(s.baslik): s for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik"}
    st: list[str] = []
    yeni = 0
    for a in liste:
        yer = _yer(a)
        if (s := var.get(_anahtar(a.baslik))) is not None:
            st.append(f"- {s.id} [{a.ciddiyet}] {a.baslik} · zaten kayıtlı · {yer}")
            continue
        if kuru or dm is None:
            st.append(f"- [{a.ciddiyet}] {a.baslik} · {yer}")
            continue
        r = islem.sorun(
            ayar,
            dm.id,
            a.baslik,
            "guvenlik",
            ciddiyet=a.ciddiyet,
            belirti=f"{yer}: {a.baslik} · öneri: {a.oneri}",
            kanit=f"yh guvenlik tara ({a.kaynak})",
        )
        yeni += 1
        cozum = f" · çözüm {r['cozum']}" if r.get("cozum") else ""
        st.append(f"- {r['sorun']} [{a.ciddiyet}] {a.baslik}{cozum} · {yer}")
    sayim = " · ".join(f"{c} {n}" for c in CIDDIYETLER if (n := sum(a.ciddiyet == c for a in liste)))
    bas = f"Güvenlik taraması: {len(liste)} açık" + (f" ({sayim})" if sayim else "")
    bas += " · kuru: kayıt yok" if kuru else f" · yeni kayıt {yeni}, zaten kayıtlı {len(liste) - yeni}"
    if kuru:
        return "\n".join([bas, *st])
    h = Harita.yukle(ayar)
    kritik = [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]
    olay.yaz(ayar.durum_dizini, TARA_OLAY, dugum=dm.id if dm else "", acik=len(liste), yeni=yeni, kritik=len(kritik))
    return "\n".join([bas, *st, _sonraki(h, dm, len(liste), kritik)])


def _sonraki(h: Harita, dm: Any, acik: int, kritik: list[str]) -> str:
    if kritik:
        return (
            f"kritik açık {len(kritik)} ({', '.join(kritik[:5])}): düzelt, yh kapat <S-…>, sonra yh guvenlik tara; "
            "kritik açıkken aşama kapanmaz"
        )
    if dm is not None and dm.deger("asama") == "guvenlik" and h.etkin(dm) not in BITMIS:
        return f'aşama kapanabilir: yh bitti {dm.kod} --kanit "ölçüm: guvenlik tara {acik} açık, kritik açık 0"'
    return "kritik açık 0"


def son_tarama(ayar: Ayar) -> dict[str, Any] | None:
    """Son `yh guvenlik tara` kaydı (olay günlüğü); hiç taranmadıysa None."""
    return next((o for o in reversed(olay.oku(ayar.durum_dizini)) if o.get("olay") == TARA_OLAY), None)


def asama_durumu(ayar: Ayar) -> str:
    """`yh hat guvenlik`: aşamanın durumu + sıradaki adım."""
    from .hat import _asama

    h = Harita.yukle(ayar)
    m = _asama(h, "guvenlik")
    if m is None:
        raise YhHata("açık `guvenlik` aşaması yok (yh hat durum)")
    son = son_tarama(ayar)
    if son is None:
        return f"{m.kod} guvenlik · taranmadı\nsıradaki: yh guvenlik tara (açıklar bu aşamaya kaydedilir)"
    kritik = [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]
    bas = f"{m.kod} guvenlik · son tarama {str(son.get('zaman', ''))[:16]}: {son.get('acik', 0)} açık"
    return "\n".join([bas, _sonraki(h, m, int(son.get("acik", 0)), kritik)])

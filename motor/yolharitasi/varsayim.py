"""Varsayım kaydı (MOT-SRG-11a, F-0047): kararların dayandığı varsayımlar, en ucuz testleriyle `_durum/varsayimlar.json`
dosyasında tutulur. Kimlik `V-NNNN`; durum açık → doğrulandı | çürüdü. Sonuç kanıtsız yazılmaz: kanıt yoksa durum
değişmez. Ağaca yazılmaz; ayrı kilitle doğrudan yazılır. Sor niyeti `yh sor varsayimlar` (`ozet`, MOT-SRG-11c): ≤ 1 KB,
açık en eski önce.

Sorgula bağlantısı (MOT-SRG-11b): `yh sorgula bulgu` varsayım merceği bulgusunu kayda düşürür (`mercekten`; bulgu no ya da
aynı metinle tekilleşir, yeni dayananlar birleşir); çürüyen varsayımın dayananları motor taramasında K geçişi bulgusu olur
(`curuyen_dayananlar`, `sorgu_tara.gecis_k`)."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .ayar import Ayar

DOSYA = "varsayimlar.json"
KILIT = "varsayim.kilit"
DURUMLAR = ("acik", "dogrulandi", "curudu")
SONUCLAR = ("dogrulandi", "curudu")
AD = {"acik": "açık", "dogrulandi": "doğrulandı", "curudu": "çürüdü"}
_KIMLIK = re.compile(r"^V-(\d{4,})$")
_DAYANAN = re.compile(r"^[A-Za-z][A-Za-z0-9]*(-[A-Za-z0-9]+)+$")  # K-0012, MOT-SRG-11a
_BOS_KANIT = {"", "-", "—", "…", "...", "yok", "kanıt", "kanit", "?", "tbd", "todo"}


class VarsayimHatasi(ValueError):
    pass


@dataclass
class Varsayim:
    id: str
    metin: str
    test: str
    durum: str = "acik"
    dayanan: list[str] = field(default_factory=list)
    kanit: str = ""
    zaman: str = ""
    sonuc_zaman: str = ""
    gecmis: list[dict[str, str]] = field(default_factory=list)  # önceki sonuçlar: durum, kanıt, zaman
    kaynak: str = ""  # sorgula bulgu no (S-xxxxxx); elle eklenende boş
    yer: str = ""  # bulgunun kanıtı (dosya:satır)


def yol(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def liste(ayar: Ayar) -> list[Varsayim]:
    p = yol(ayar)
    if not p.is_file():
        return []
    try:
        ham = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise VarsayimHatasi(f"varsayım kaydı okunamadı ({p.name}): {e}") from e
    sonuc: list[Varsayim] = []
    for g in ham.get("varsayimlar", []) if isinstance(ham, dict) else []:
        try:
            sonuc.append(Varsayim(**g))
        except TypeError:
            continue  # bozuk satır listeyi düşürmez
    return sonuc


def _yaz(ayar: Ayar, kayit: list[Varsayim]) -> None:
    p = yol(ayar)
    p.parent.mkdir(parents=True, exist_ok=True)
    metin = json.dumps({"varsayimlar": [asdict(v) for v in kayit]}, ensure_ascii=False, indent=1) + "\n"
    gecici = p.with_name(f"{p.name}.tmp")
    gecici.write_text(metin, encoding="utf-8", newline="\n")
    gecici.replace(p)


def _sonraki_kimlik(kayit: list[Varsayim]) -> str:
    en = 0
    for v in kayit:
        m = _KIMLIK.match(v.id)
        if m:
            en = max(en, int(m.group(1)))
    return f"V-{en + 1:04d}"


def _sade(s: str) -> str:
    return " ".join(s.split()).casefold()


def kanit_gecerli(kanit: str) -> bool:
    """Boş, yer tutucu ya da yalnız noktalama kanıt sayılmaz."""
    k = kanit.strip()
    if _sade(k) in _BOS_KANIT:
        return False
    return any(c.isalnum() for c in k)


def ekle(ayar: Ayar, metin: str, test: str, dayanan: list[str] | None = None) -> tuple[Varsayim, bool]:
    """Varsayımı açık olarak kaydeder. Aynı metinle açık varsayım varsa onu döndürür, yeni dayananları ekler."""
    from . import olay

    metin = " ".join(metin.split())
    test = " ".join(test.split())
    if not metin:
        raise VarsayimHatasi("varsayım metni boş")
    if not test:
        raise VarsayimHatasi("en ucuz test gerekir (--test)")
    dayananlar: list[str] = []
    for d in dayanan or []:
        for parca in d.replace(",", " ").split():
            if not _DAYANAN.match(parca):
                raise VarsayimHatasi(f"dayanan karar ya da madde kimliği olmalı (K-NNNN | <ID>): {parca!r}")
            if parca not in dayananlar:
                dayananlar.append(parca)
    with olay.Kilit(ayar.durum_dizini, ad=KILIT):
        kayit = liste(ayar)
        for v in kayit:
            if v.durum == "acik" and _sade(v.metin) == _sade(metin):
                yeni_d = [d for d in dayananlar if d not in v.dayanan]
                if yeni_d:
                    v.dayanan.extend(yeni_d)
                    _yaz(ayar, kayit)
                return v, False
        v = Varsayim(_sonraki_kimlik(kayit), metin, test, "acik", dayananlar, zaman=olay.simdi())
        kayit.append(v)
        _yaz(ayar, kayit)
    olay.yaz(ayar.durum_dizini, "varsayim_ekle", id=v.id, dayanan=dayananlar)
    return v, True


def sonuc(ayar: Ayar, kimlik: str, durum: str, kanit: str) -> Varsayim:
    """Sınama sonucunu yazar. Kanıtsız sonuç yok: kanıt geçersizse kayıt değişmez. Aynı sonuç yeniden yazılmaz;
    doğrulanmış varsayım sonradan çürüyebilir (önceki sonuç `gecmis`e geçer)."""
    from . import olay

    durum = durum.strip().casefold().replace("ğ", "g").replace("ü", "u").replace("ç", "c").replace("ı", "i")
    if durum not in SONUCLAR:
        raise VarsayimHatasi(f"sonuç dogrulandi ya da curudu olmalı: {durum!r}")
    if not kanit_gecerli(kanit):
        raise VarsayimHatasi("kanıtsız sonuç yazılmaz (--kanit: test çıktısı, ölçüm ya da dosya:satır)")
    kimlik = kimlik.strip().upper()
    with olay.Kilit(ayar.durum_dizini, ad=KILIT):
        kayit = liste(ayar)
        for v in kayit:
            if v.id != kimlik:
                continue
            if v.durum == durum:
                raise VarsayimHatasi(f"{v.id} zaten {AD[durum]}")
            if v.durum != "acik":
                v.gecmis.append({"durum": v.durum, "kanit": v.kanit, "zaman": v.sonuc_zaman})
            v.durum = durum
            v.kanit = kanit.strip()
            v.sonuc_zaman = olay.simdi()
            _yaz(ayar, kayit)
            break
        else:
            raise VarsayimHatasi(f"varsayım yok: {kimlik}")
    olay.yaz(ayar.durum_dizini, "varsayim_sonuc", id=v.id, durum=durum, dayanan=v.dayanan)
    return v


MERCEK = "varsayim"
_KARAR_ID = re.compile(r"\bK-\d{3,}\b")
_MADDE_ID = re.compile(r"\b[A-Z]{2,5}-[A-Z]{2,5}-\d+[a-z]?\b")
TEST_YOK = "en ucuz test yazılmadı: belirle, sonra yh varsayim sonuc"


def dayanan_bul(*metinler: str) -> list[str]:
    """Metinlerde anılan karar (K-NNNN) ve madde (ABC-DEF-12a) kimlikleri, sırayla, tekil."""
    sonuc: list[str] = []
    for t in metinler:
        for x in _KARAR_ID.findall(t) + _MADDE_ID.findall(t):
            if x not in sonuc:
                sonuc.append(x)
    return sonuc


def mercekten(ayar: Ayar, bulgular: list[dict[str, Any]]) -> tuple[list[Varsayim], list[Varsayim]]:
    """Sorgula varsayım merceği bulgularını kayda düşürür (MOT-SRG-11b). Aynı bulgu (no) ya da aynı metin hangi durumda
    olursa olsun ikinci varsayım açmaz; yalnız yeni dayananları birleşir (çürümüş varsayıma yeni dayanan karar da sorgulanır).
    Test bulgunun önerisinden gelir, yoksa yer tutucu. (yeni, zaten kayıtlı)."""
    from . import olay
    from .sorgu_uygula import bulgu_no

    secilen = [b for b in bulgular if str(b.get("mercek")) == MERCEK and " ".join(str(b.get("ozet", "")).split())]
    if not secilen:
        return [], []
    yeni: list[Varsayim] = []
    zaten: list[Varsayim] = []
    with olay.Kilit(ayar.durum_dizini, ad=KILIT):
        kayit = liste(ayar)
        degisti = False
        for b in secilen:
            metin = " ".join(str(b.get("ozet", "")).split())
            oneri = " ".join(str(b.get("oneri", "")).split())
            yer = str(b.get("kanit", "")).strip()
            no = bulgu_no(b)
            dayanan = dayanan_bul(metin, oneri, yer)
            var = next((v for v in kayit if (v.kaynak and v.kaynak == no) or _sade(v.metin) == _sade(metin)), None)
            if var is not None:
                ek = [d for d in dayanan if d not in var.dayanan]
                if ek:
                    var.dayanan.extend(ek)
                    degisti = True
                if var not in zaten and var not in yeni:
                    zaten.append(var)
                continue
            v = Varsayim(_sonraki_kimlik(kayit), metin, oneri or TEST_YOK, "acik", dayanan, zaman=olay.simdi(),
                         kaynak=no, yer=yer)
            kayit.append(v)
            yeni.append(v)
            degisti = True
        if degisti:
            _yaz(ayar, kayit)
    for v in yeni:
        olay.yaz(ayar.durum_dizini, "varsayim_ekle", id=v.id, dayanan=v.dayanan, kaynak=v.kaynak)
    return yeni, zaten


def curuyen_dayananlar(ayar: Ayar) -> list[tuple[Varsayim, str]]:
    """Çürümüş her varsayımın her dayananı: (varsayım, K-NNNN | madde kimliği). Kayıt okunamazsa boş (tarama düşmez)."""
    try:
        kayit = liste(ayar)
    except VarsayimHatasi:
        return []
    return [(v, d) for v in kayit if v.durum == "curudu" for d in v.dayanan]


def satir(v: Varsayim) -> str:
    ek = f" · dayanan {', '.join(v.dayanan)}" if v.dayanan else ""
    ek += f" · kanıt: {v.kanit}" if v.kanit else ""
    return f"{v.id} [{AD.get(v.durum, v.durum)}] {v.metin} · test: {v.test}{ek}"



def _kirp(s: str, n: int) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def ozet(ayar: Ayar, sinir: int = 1024) -> str:
    """`yh sor varsayimlar` (MOT-SRG-11c): açık varsayımlar en eski önce, kısa satırla; çıktı `sinir` baytı aşmaz.
    Sığmayan satırlar sayıyla anılır (`yh varsayim liste` tamamını verir)."""
    try:
        kayit = liste(ayar)
    except VarsayimHatasi as e:
        return f"Varsayım kaydı okunamadı: {e}"[:sinir]
    acik = sorted((v for v in kayit if v.durum == "acik"), key=lambda v: (v.zaman or "~", v.id))
    sayi = {d: sum(1 for v in kayit if v.durum == d) for d in SONUCLAR}
    ek = f" · doğrulandı {sayi['dogrulandi']} · çürüdü {sayi['curudu']}" if kayit else ""
    if not acik:
        return f"Açık varsayım yok{ek}." if kayit else "Varsayım kaydı boş. Ekle: yh varsayim ekle \"<metin>\" --test \"…\""
    satirlar = [f"Açık varsayım {len(acik)}{ek} (en eski önce):"]
    kalan = len(acik)
    for v in acik:
        gun = f" ({v.zaman[:10]})" if v.zaman else ""
        dayanan = f" · dayanan {', '.join(v.dayanan[:3])}" if v.dayanan else ""
        s = f"- {v.id}{gun} {_kirp(v.metin, 90)} · test: {_kirp(v.test, 60)}{dayanan}"
        kuyruk = f"… +{kalan - 1} daha: yh varsayim liste"
        olcu = "\n".join([*satirlar, s] + ([kuyruk] if kalan > 1 else []))
        if len(olcu.encode("utf-8")) > sinir:
            break
        satirlar.append(s)
        kalan -= 1
    if kalan:
        satirlar.append(f"… +{kalan} daha: yh varsayim liste")
    return "\n".join(satirlar)

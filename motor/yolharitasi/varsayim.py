"""Varsayım kaydı (MOT-SRG-11a, F-0047): kararların dayandığı varsayımlar, en ucuz testleriyle `_durum/varsayimlar.json`
dosyasında tutulur. Kimlik `V-NNNN`; durum açık → doğrulandı | çürüdü. Sonuç kanıtsız yazılmaz: kanıt yoksa durum
değişmez. Ağaca yazılmaz; ayrı kilitle doğrudan yazılır. Sorgula bağlantısı 11b, sor niyeti 11c."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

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


def satir(v: Varsayim) -> str:
    ek = f" · dayanan {', '.join(v.dayanan)}" if v.dayanan else ""
    ek += f" · kanıt: {v.kanit}" if v.kanit else ""
    return f"{v.id} [{AD.get(v.durum, v.durum)}] {v.metin} · test: {v.test}{ek}"


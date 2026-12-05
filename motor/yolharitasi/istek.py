"""İstek kaydı (MOT-KOS-37a, F-0018): panel düğmesi `yh iste sorun|soru|hata <hedef>` çağırır; istek
`_durum/istekler/I-NNNN.json` olur. Ağaca yazılmaz, bu yüzden sürücü canlıyken de doğrudan yazılır (kuyruğa girmez).
Durum: kuyrukta → yapılıyor → çözüldü."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .ayar import Ayar

if TYPE_CHECKING:
    from .bicim import Madde
    from .harita import Harita, Sorun

DIZIN = "istekler"
TURLER = ("sorun", "soru", "hata")
DURUMLAR = ("kuyrukta", "yapılıyor", "çözüldü")
_KIMLIK = re.compile(r"^I-(\d{4,})$")


class IstekHatasi(ValueError):
    pass


@dataclass
class Istek:
    id: str
    tur: str
    hedef: str
    durum: str
    metin: str
    zaman: str
    madde: str = ""  # istekten üretilen madde (37b)
    kanit: str = ""


def dizin(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DIZIN


def _yaz(ayar: Ayar, i: Istek) -> None:
    d = dizin(ayar)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{i.id}.json").write_text(json.dumps(asdict(i), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def liste(ayar: Ayar) -> list[Istek]:
    d = dizin(ayar)
    sonuc: list[Istek] = []
    for p in sorted(d.glob("I-*.json")) if d.is_dir() else []:
        try:
            ham = json.loads(p.read_text(encoding="utf-8"))
            sonuc.append(Istek(**ham))
        except (OSError, ValueError, TypeError):
            continue  # bozuk kayıt listeyi düşürmez
    return sonuc


def _sonraki_kimlik(ayar: Ayar) -> str:
    en = 0
    d = dizin(ayar)
    for p in d.glob("I-*.json") if d.is_dir() else []:
        m = _KIMLIK.match(p.stem)
        if m:
            en = max(en, int(m.group(1)))
    return f"I-{en + 1:04d}"


def ekle(ayar: Ayar, tur: str, hedef: str, metin: str = "") -> tuple[Istek, bool]:
    """İstek kaydeder. Aynı tür + hedef için bitmemiş istek varsa onu döndürür (ikinci tıklama çoğaltmaz)."""
    from . import olay

    if tur not in TURLER:
        raise IstekHatasi(f"tür sorun, soru ya da hata olmalı: {tur!r}")
    hedef = hedef.strip()
    if not hedef:
        raise IstekHatasi("hedef boş")
    for i in liste(ayar):
        if i.tur == tur and i.hedef == hedef and i.durum != "çözüldü":
            return i, False
    i = Istek(_sonraki_kimlik(ayar), tur, hedef, "kuyrukta", metin.strip(), olay.simdi())
    _yaz(ayar, i)
    olay.yaz(ayar.durum_dizini, "istek_ekle", id=i.id, tur=tur, hedef=hedef)
    return i, True


def durum_ata(ayar: Ayar, kimlik: str, durum: str, kanit: str = "", madde: str = "") -> Istek:
    from . import olay

    if durum not in DURUMLAR:
        raise IstekHatasi(f"durum {', '.join(DURUMLAR)} olmalı: {durum!r}")
    for i in liste(ayar):
        if i.id != kimlik:
            continue
        if durum == "çözüldü" and not (kanit or i.kanit).strip():
            raise IstekHatasi("çözüldü için kanıt gerekir (--kanit)")
        i.durum = durum
        i.kanit = kanit or i.kanit
        i.madde = madde or i.madde
        _yaz(ayar, i)
        olay.yaz(ayar.durum_dizini, "istek_durum", id=i.id, durum=durum)
        return i
    raise IstekHatasi(f"istek yok: {kimlik}")


def satir(i: Istek) -> str:
    ek = f" · madde {i.madde}" if i.madde else ""
    ek += f" · kanıt: {i.kanit}" if i.kanit else ""
    return f"{i.id} [{i.durum}] {i.tur} {i.hedef}{ek}"


def uygula(ayar: Ayar) -> list[str]:
    """Madde arası (MOT-KOS-37b): kuyruktaki her istek ilgili alanda P0 madde olur, kaynağı istek, sıranın önüne girer;
    istek `yapılıyor` olur. Sorunun açık çözüm maddesi varsa yenisi açılmaz, istek ona bağlanır ve madde P0 olur
    (MOT-KOS-115). Hedef madde ya da alan olmalı; çözülemeyen istek kuyrukta kalır. Dönüş: açılan madde kodları."""
    from . import islem, olay
    from .harita import Harita
    from .hata import YhHata

    acilan: list[str] = []
    for i in liste(ayar):
        if i.durum != "kuyrukta":
            continue
        h = Harita.yukle(ayar)
        hedef_sorun = h.sorunlar.get(i.hedef.strip().upper())
        hedef_madde = h.maddeler.get(i.hedef.strip().lower())
        if hedef_sorun is not None and hedef_sorun.tur == "dis":
            # MOT-BAS-50: dış engeli (kurulum, hesap, kişinin işi) ajan çözemez; madde açılmaz, döngü olmaz.
            # Sorun açıkken istek kuyrukta bekler; kişi engeli kaldırıp sorunu kapatınca istek çözüldü olur.
            if hedef_sorun.durum != "acik":
                durum_ata(ayar, i.id, "çözüldü", kanit=f"dış engel kalktı: {hedef_sorun.id} kapandı")
            continue
        if i.tur != "soru" and hedef_sorun is not None and hedef_sorun.durum == "acik":
            cm = h.maddeler.get(hedef_sorun.cozum)
            if cm is not None and not h.bitmis(cm.id):
                _bagla(ayar, i, cm.id)
                continue
        if hedef_madde is None and hedef_sorun is not None:
            hedef_madde = h.maddeler.get(hedef_sorun.madde)  # sorunun bağlı olduğu madde
        try:
            alan = hedef_madde.alan.kod if hedef_madde is not None else h.alan_bul(i.hedef).kod
        except YhHata:
            olay.yaz(ayar.durum_dizini, "istek_atla", id=i.id, neden="hedef madde, sorun ya da alan değil")
            continue
        if i.tur == "soru":
            baslik = f"İstek {i.id}: soru {i.hedef} için öneri seçeneklerini zenginleştir (cevabı kişi verir)"
            sade = "Soru için Claude öneri hazırlar, karar kişide kalır."
        else:
            baslik = f"İstek {i.id}: {i.tur} {i.hedef} için çözüm üret"
            sade = f"Panelden gelen {i.tur} isteği çözülür."
        alanlar = {"oncelik": "P0", "kaynak": f"istek {i.id}", "sade": sade}
        kimlik = islem.ekle(ayar, alan, baslik, bulundu=hedef_madde.id if hedef_madde is not None else None, alanlar=alanlar)
        if hedef_sorun is not None and hedef_sorun.durum == "acik" and not hedef_sorun.cozum:
            islem._on_ayarla(hedef_sorun.yol, "cozum", kimlik)  # madde bitince sorun kendiliğinden kapanır
        durum_ata(ayar, i.id, "yapılıyor", madde=kimlik)
        olay.yaz(ayar.durum_dizini, "istek_madde", id=i.id, madde=kimlik)
        acilan.append(kimlik)
    return acilan


def _bagla(ayar: Ayar, i: Istek, kimlik: str) -> None:
    """İsteği var olan çözüm maddesine bağlar; panel isteği sıranın önüne girsin diye madde P0 olur."""
    from . import islem, olay

    with olay.Kilit(ayar.durum_dizini):
        islem._alan(ayar, kimlik, "oncelik", "P0")
    durum_ata(ayar, i.id, "yapılıyor", madde=kimlik)
    olay.yaz(ayar.durum_dizini, "istek_bagla", id=i.id, madde=kimlik)


def _istek_maddeleri(ayar: Ayar, m_kod: str) -> list[Istek]:
    kod = m_kod.strip().lower()
    return [i for i in liste(ayar) if i.madde.strip().lower() == kod and i.durum != "çözüldü"]


def _soru_baglami(h: Harita, hedef: str) -> list[str]:
    """Soru isteği (MOT-KOS-37d): soru, mevcut seçenekler ve öneri pakette; iş seçenekleri zenginleştirmek.
    Cevap kişide kalır: soru kapatılmaz, `yh cevap` yazılmaz."""
    q = h.maddeler.get(hedef)
    if q is None:
        return []
    sonuc = [f"istek soru {q.kod} [{q.kutu}]: {q.baslik[:200]}"]
    for ad in ("secenek", "oneri"):
        for v in q.alanlar.get(ad, []):
            sonuc.append(f"istek soru {ad}: {v[:200]}")
    sonuc.append(
        f"istek soru kuralı: seçenekleri gerekçe + sonuçla zenginleştir (2-3 seçenek, öneri ilkte): "
        f'`yh ayarla {q.kod} secenek "önerilen — gerekçe; sonuç | diğer — … | …" --neden "istek"` (hepsini değiştirir, '
        f"öneri ilk seçenek olur); soruyu kapatma, cevabı kişi verir"
    )
    return sonuc


def cozumsuz(h: Harita) -> list[Sorun]:
    """MOT-KOS-44: açık ve çözüm maddesi olmayan sorunlar (kimlik sırasıyla)."""
    return [s for _, s in sorted(h.sorunlar.items()) if s.durum == "acik" and not s.cozum]


def cozumsuz_satiri(h: Harita) -> str:
    """Durum ve devir kartı için tek satır; çözümsüz sorun yoksa boş."""
    c = cozumsuz(h)
    if not c:
        return ""
    ilk = ", ".join(s.id for s in c[:3]) + (f" (+{len(c) - 3})" if len(c) > 3 else "")
    return f"{len(c)} çözümsüz sorun: {ilk} · çözüm üret: yh iste sorun {c[0].id}"


def _kelimeler(metin: str) -> set[str]:
    return {k for k in re.findall(r"\w+", metin.casefold()) if len(k) > 3}


def _sorun_zengin(ayar: Ayar, h: Harita, sorun: Sorun) -> list[str]:
    """MOT-KOS-44: çözüm üret paketine sorunun engellediği maddenin deneme özetleri, değişen dosyaları, test satırı ve
    benzer kapalı sorunların dersleri. Alt ajan keşif okuması yapmasın."""
    from . import kos
    from .katman import dersler
    from .sira import dosyalar

    sonuc: list[str] = []
    mad = h.maddeler.get(sorun.madde)
    if mad is not None:
        for n, o in enumerate(kos._deneme_ozetleri(ayar, mad.id)[-3:], 1):
            sonuc.append(f"istek deneme {n}: {o[:200]}")
        degisen = kos.madde_degisenleri(ayar, mad.id)
        if degisen:
            fazla = f" (+{len(degisen) - 8})" if len(degisen) > 8 else ""
            sonuc.append("istek değişen dosyalar: " + ", ".join(degisen[:8]) + fazla)
        sonuc += [f"istek ders: {d}" for d in dersler(ayar, dosyalar(mad))]
    test = ayar.ham.get("tarif", {}).get("test")
    if test:
        sonuc.append(f"istek test satırı: {test}")
    anahtar = _kelimeler(sorun.baslik)
    benzer = [
        s
        for s in h.sorunlar.values()
        if s.id != sorun.id and s.durum != "acik" and (s.tur == sorun.tur or anahtar & _kelimeler(s.baslik))
    ]
    benzer.sort(key=lambda s: (-len(anahtar & _kelimeler(s.baslik)), s.id))
    for s in benzer[:3]:
        govde = " ".join(
            x.strip() for x in s.yol.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith(("---", "#"))
        )
        sonuc.append(f"istek benzer kapalı sorun {s.id}: {s.baslik[:100]} — {govde[:200]}")
    return sonuc


def baglam(ayar: Ayar, h: Harita, m: Madde) -> list[str]:
    """Paket bağlamı (MOT-KOS-37c): madde bir istekten doğduysa isteğin türü, hedefi, metni; hedef sorunsa sorun metni;
    hedef maddeyse son ret nedeni ve taslak ders. Alt ajan keşif okuması yapmasın."""
    from . import olay

    acik = _istek_maddeleri(ayar, m.id)
    if not acik:
        return []
    i = acik[0]
    sonuc = [f"istek {i.id}: {i.tur} {i.hedef}" + (f" — {i.metin[:200]}" if i.metin else "")]
    sorun = h.sorunlar.get(i.hedef.strip().upper())
    hedef_id = sorun.madde if sorun is not None else i.hedef.strip().lower()
    if sorun is not None:
        sonuc.append(f"istek sorun {sorun.id} [{sorun.tur}]: {sorun.baslik[:200]}")
        satirlar = sorun.yol.read_text(encoding="utf-8").splitlines()
        govde = [x.strip() for x in satirlar if x.strip() and not x.startswith(("---", "#"))]
        ozet = " ".join(x for x in govde if ":" not in x.split(" ", 1)[0])[:300]
        if ozet:
            sonuc.append(f"istek sorun metni: {ozet}")
        sonuc += _sorun_zengin(ayar, h, sorun)
    if i.tur == "soru":
        sonuc += _soru_baglami(h, i.hedef.strip().lower())
    if hedef_id in h.maddeler:
        for o in reversed(olay.oku(ayar.durum_dizini)):
            if o.get("olay") == "bitti_reddi" and str(o.get("id", "")).lower() == hedef_id:
                sonuc.append(f"istek ret nedeni ({hedef_id}): {str(o.get('neden', ''))[:200]}")
                break
    return sonuc


def madde_bitti(ayar: Ayar, m_kod: str, kanit: str) -> list[str]:
    """`yh bitti` sonrası (MOT-KOS-37c): maddeden doğan ya da ona bağlanan açık istekler çözüldü olur, kanıt maddenin
    kanıtıdır."""
    acik = _istek_maddeleri(ayar, m_kod)
    for i in acik:
        durum_ata(ayar, i.id, "çözüldü", kanit=kanit.strip() or f"madde {m_kod} bitti")
    return [i.id for i in acik]

"""Sorgu düzeltmesi (MOT-SRG-1e, F-0009, TASARIM §27): mekanik yama + anlam için en çok 5 soru.

Mekanik: yalnız G geçişi (kendine / olmayan maddeye bağ) → `dependsOn` değeri silinir; kişi gerekmez.
Anlam: kalan açık bulgular Etki × Belirsizlik puanıyla sıralanır, ilk 5'i soru olur (önerili seçenek).
Kişi cevabı `kisi` kaynaklı karar olur (`yerine` ile eskiyi anar); düzeltme gerekiyorsa `bulundu::` bağlı madde açılır.
`fikir` cevabı (F-0055, MOT-SRG-14a) karar yazar, düzeltme maddesi yerine fikir kartı açar: amaç öneri, iç tarama bulgu kanıtı.
Cevap yoksa karar yazılmaz: karar kişinindir.
Düzen bulguları (L / M / N, MOT-DZN-3d): `tasi` / `sirala` / `havuz` cevabı mekanik uygulanır, düzeltme maddesi açılmaz.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from . import bilgi, fikir, islem, olay, sorgu, tasi
from .ayar import Ayar
from .bicim import BAGIMLI_RE, BITMIS, Madde, not_ayristir, not_yaz
from .harita import Harita
from .hata import YhHata
from .sira import evre_degeri

EN_COK_SORU = 5
ETKI = {"KRİTİK": 4, "YÜKSEK": 3, "ORTA": 2, "DÜŞÜK": 1}
BELIRSIZLIK = {"motor": 1, "yarim": 2}  # ajan mercekleri (amac, on-olum, varsayim) varsayılan 3
KORU = ("koru", "gerek yok", "yok")  # karar yazılır, düzeltme maddesi açılmaz
ATLA = ("atla",)
FIKIR = ("fikir",)  # karar + fikir kartı; çözüm tek iş değil, planlanır (MOT-SRG-14a)
DUZEN = {"L": "tasi", "M": "sirala", "N": "havuz"}  # geçişin mekanik cevabı (MOT-DZN-3d); `öneri` de bunu uygular
_DUZEN_CEVAP = re.compile(r"^(tasi|taşı|sirala|sırala|havuz)(?:(?:\s*:\s*|\s+)([^\s]+))?$", re.IGNORECASE)
_ADAY_ALAN = re.compile(r"aday alan (\S+) \(puan")
_ADAY_MOTOR = re.compile(r"aday motor (.+?) \(adı metinde")
_IPTAL_BAG = re.compile(r"^(\S+) iptal edilmiş (\S+) maddesine bağlı")
_TERS_BAG = re.compile(r"^(\S+) numara sırasına ters bağlı: sonraki numaralı (\S+) maddesini")
_ORTAK_DOSYA = re.compile(r"^(\S+) sırasız olabilir: (\S+) ile aynı dosya")
ONERI = {
    "A": "Birini seç, öteki kararı yerine geçen kararla kapat",
    "B": "Kararı gerçek yola göre güncelle",
    "C": "CLAUDE.md'yi haritaya göre düzelt",
    "D": "Amaçtaki ilgili cümleyi kaynak:: olarak yaz ya da iptal et",
    "E": "Kabulü ölçülebilir yaz: sayı ya da (test)",
    "F": "Yinelenen maddeyi birleştir",
    "H": "Bağı kaldır ya da kilometreyi düzelt",
    "I": "Kararı küçük bir denemeyle sına",
    "J": "TASARIM ağacını / Durum satırını gerçek dizine göre düzelt",
    "K": "Kararı çürüyen varsayım olmadan yeniden değerlendir: yerine yeni karar yaz ya da koru",
    **DUZEN,
}
_MADDE = re.compile(r"\b([A-Z]{2,5}-[A-Z]{2,5}-\d+[a-z]?)\b")
_KARAR = re.compile(r"\b(K-\d+)\b")
_KENDINE = re.compile(r"^(\S+) kendine bağımlı$")
_OLMAYAN = re.compile(r"^(\S+) olmayan maddeye bağlı: (\S+)$")


_SAYI = re.compile(r"(?<![\w-])\d+(?:[.,]\d+)?")  # kimlikteki sayı (MOT-BAS-52, K-0071) değil, ölçüm sayısı


def bulgu_no(b: dict[str, Any]) -> str:
    """Kararlı kısa kimlik: aynı bulgu yeniden taramada aynı no'yu alır. Özetteki ölçüm sayısı (%74 → %75) ve kanıtın
    satır numarası kimliğe girmez (MOT-SRG-5): yoksa cevaplanmış bulgu her taramada yeni kimlikle yeniden sorulurdu."""
    ozet = _SAYI.sub("#", str(b.get("ozet", "")))
    kanit = re.sub(r":\d+$", "", str(b.get("kanit", "")))
    ham = f"{b.get('gecis', '')}|{ozet}|{kanit}"
    return "S-" + hashlib.sha1(ham.encode("utf-8")).hexdigest()[:6]


def eski_no(b: dict[str, Any]) -> str:
    """MOT-SRG-5 öncesi kimlik (ham özet + kanıt): onay turunda bekleyen eski kayıtlar bununla da bulunur."""
    ham = f"{b.get('gecis', '')}|{b.get('ozet', '')}|{b.get('kanit', '')}"
    return "S-" + hashlib.sha1(ham.encode("utf-8")).hexdigest()[:6]


def no_esit(b: dict[str, Any], no: str) -> bool:
    return no in (bulgu_no(b), eski_no(b))


CEVAP_ALANLARI = ("durum", "karar", "madde", "fikir")


def durumu_tasi(eski: list[dict[str, Any]], yeni: list[dict[str, Any]]) -> int:
    """Yeniden taramada aynı bulgu (aynı no) cevabını korur: kişi bir kez cevapladıysa yeniden sorulmaz. Taşınan sayı."""
    cevapli = {bulgu_no(b): b for b in eski if b.get("durum") is not None}
    n = 0
    for b in yeni:
        e = cevapli.get(bulgu_no(b))
        if e is not None and b.get("durum") is None:
            b.update({k: e[k] for k in CEVAP_ALANLARI if k in e})
            n += 1
    return n


def puan(b: dict[str, Any]) -> int:
    bel = b.get("belirsizlik")
    if not isinstance(bel, int) or not 1 <= bel <= 3:
        bel = BELIRSIZLIK.get(str(b.get("mercek")), 3)
    return ETKI.get(str(b.get("onem")), 1) * bel


def mekanik_mi(b: dict[str, Any]) -> bool:
    return b.get("gecis") == "G" and b.get("durum") is None


def _bagi_sil(satir: str, hedef: str) -> str:
    mb = BAGIMLI_RE.search(satir)
    if mb is None:
        return satir
    kalan = [x.strip() for x in mb["deger"].split(",") if x.strip() and x.strip().lower() != hedef.lower()]
    if kalan:
        return satir[: mb.start("deger")] + ", ".join(kalan) + satir[mb.end("deger") :]
    return (satir[: mb.start()].rstrip() + " " + satir[mb.end() :].lstrip()).rstrip()


def yamala(ayar: Ayar, h: Harita, b: dict[str, Any]) -> bool:
    """G bulgusunu yamala: kendine / olmayan madde bağı silinir. Başarıyla yamalandıysa True."""
    ozet = str(b.get("ozet", ""))
    e = _KENDINE.match(ozet)
    o = _OLMAYAN.match(ozet)
    kod, hedef = (e[1], e[1]) if e else ((o[1], o[2]) if o else ("", ""))
    if not kod:
        return False
    m = next((x for x in h.maddeler.values() if x.kod == kod), None)
    if m is None or hedef.lower() not in m.bagimli:
        return False
    yeni = _bagi_sil(m.alan.satirlar[m.satir], hedef)
    if yeni == m.alan.satirlar[m.satir]:
        return False
    m.alan.satirlar[m.satir] = yeni
    not_yaz(m.alan.yol, m.alan.satirlar)
    return True


_SATIRLI = re.compile(r":\d+$")
_KELIME = re.compile(r"\w+", re.UNICODE)
KONU_ESIK = 0.5  # özet kelime örtüşmesi (Jaccard): ajan ile motor aynı yeri farklı cümleyle yazar


def _kelimeler(ozet: str) -> set[str]:
    return {k for k in _KELIME.findall(ozet.lower()) if k}


def ayni_konu(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Aynı dosya:satır + aynı anılan kimlikler + özet kelimeleri büyük ölçüde örtüşüyorsa aynı konu (MOT-BAS-70):
    ajan ile motor aynı yeri bulduysa kişiye tek soru. Satırsız kanıt (genel dosya / karar) birleşmez."""
    ka = str(a.get("kanit", "")).replace("\\", "/").strip()
    kb = str(b.get("kanit", "")).replace("\\", "/").strip()
    if ka != kb or not _SATIRLI.search(ka):
        return False
    oa, ob = str(a.get("ozet", "")), str(b.get("ozet", ""))
    if set(_MADDE.findall(oa)) | set(_KARAR.findall(oa)) != set(_MADDE.findall(ob)) | set(_KARAR.findall(ob)):
        return False
    wa, wb = _kelimeler(oa), _kelimeler(ob)
    return bool(wa | wb) and len(wa & wb) / len(wa | wb) >= KONU_ESIK


def _ayni_konu(bulgular: list[dict[str, Any]], b: dict[str, Any]) -> list[dict[str, Any]]:
    return [x for x in bulgular if x is not b and ayni_konu(x, b)]


def sorular(bulgular: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Açık anlam bulgularından en çok 5 soru: puan (Etki × Belirsizlik) azalan, sonra no. Aynı konu tek soru."""
    adaylar = [b for b in bulgular if b.get("durum") is None and not mekanik_mi(b)]
    adaylar.sort(key=lambda b: (-puan(b), bulgu_no(b)))
    tekil: list[dict[str, Any]] = []
    for b in adaylar:
        if not any(ayni_konu(b, t) for t in tekil):
            tekil.append(b)
    adaylar = tekil
    sonuc = []
    for b in adaylar[:EN_COK_SORU]:
        oneri = str(b.get("oneri") or ONERI.get(str(b.get("gecis")), "Düzelt, sonra yeniden tara"))
        sonuc.append({"no": bulgu_no(b), "soru": f"{b.get('ozet', '')} — ne yapılsın?", "oneri": oneri, "puan": puan(b)})
    return sonuc


def _dugum(ozet: str, h: Harita) -> str:
    for kod in _MADDE.findall(ozet):
        if any(m.kod == kod for m in h.maddeler.values()):
            return str(kod)
    return ""


# kimlik + kesme ekli ("K-0071'in", "MOT-SRG-2'ye") ya da çıplak; ad üretici kimliği siler, ek ortada kalırdı (MOT-SRG-3)
_KIMLIK_EK = re.compile(r"\b(K-\d+|[A-Za-z]{2,5}-[A-Za-z]{2,5}-\d+[a-z]?)(?:['’]([a-zçğıöşü]+))?(?![\w-])(?=(\s+\w+)?)")
_EK = (
    (("in", "ın", "un", "ün", "nin", "nın", "nun", "nün"), "nın", "nin"),
    (("den", "dan", "ten", "tan"), "ndan", "nden"),
    (("de", "da", "te", "ta"), "nda", "nde"),
    (("e", "a", "ye", "ya"), "na", "ne"),
    (("i", "ı", "u", "ü", "yi", "yı", "yu", "yü"), "nı", "ni"),
    (("le", "la", "yle", "yla"), "yla", "yle"),
)


def _kimlik_cumlesi(m: re.Match[str]) -> str:
    kod, ek, sonraki = m[1], m[2], m[3] or ""
    karar = kod.upper().startswith("K-")
    if not ek and sonraki.strip().lower().startswith(("karar", "madde")):
        return m[0]  # "K-0071 kararındaki": zaten düzgün
    ad = "kararı" if karar else "maddesi"
    if ek:
        for ekler, kalin, ince in _EK:
            if ek in ekler:
                ad += kalin if karar else ince
                break
    return f"{kod} {ad}"


def karar_sorusu(ozet: str) -> str:
    """Karar sorusu: kimliğe ek kelime koy ("K-0071'in" -> "K-0071 kararının"); ad kimliği silince cümle düzgün kalır."""
    return _KIMLIK_EK.sub(_kimlik_cumlesi, ozet)


def duzen_uygula(ayar: Ayar, b: dict[str, Any], no: str, eylem: str, hedef: str) -> str:
    """Düzen bulgusuna `tasi` / `sirala` / `havuz` (MOT-DZN-3d): önce iş yapılır, sonra `kisi` kaynaklı karar yazılır.
    İş yapılamazsa karar yazılmaz, bulgu açık kalır. Yalnız bu bulgu kapanır: aynı maddenin öteki sorunu düzelmedi."""
    gecis, ozet = str(b.get("gecis")), str(b.get("ozet", ""))
    if eylem != DUZEN[gecis]:
        raise YhHata(f"{no}: {gecis} bulgusuna `{eylem}` uygulanmaz; cevap `{DUZEN[gecis]}`, koru, atla ya da metin")
    if hedef and eylem != "tasi":
        raise YhHata(f"{no}: `{eylem}` hedef almaz: {hedef}")
    h = Harita.yukle(ayar)
    kod = _dugum(ozet, h) if gecis != "L" else ozet.split(" ", 1)[0]
    if not kod:
        raise YhHata(f"{no}: bulgudaki madde haritada yok (yeniden tara: yh sorgula tara)")
    m = h.madde(kod)
    if eylem == "tasi":
        kod, sonuc = _tasi_uygula(ayar, m, ozet, no, hedef)
    elif eylem == "sirala":
        sonuc = _sirala_uygula(ayar, m, ozet, no)
    else:
        with olay.Kilit(ayar.durum_dizini):
            islem._alan(ayar, m.id, "onay", "havuz")
        sonuc = f"{m.kod} havuzda (onay:: havuz)"
    k = bilgi.karar_yaz(
        ayar, f"{karar_sorusu(ozet).rstrip('?')}?", f"{eylem}: {sonuc}", dugum=kod, konu="sorgu", kaynak="sorgu"
    )
    b["durum"] = "karar"
    b["karar"] = k.id
    olay.yaz(ayar.durum_dizini, "sorgu", eylem=eylem, bulgu=no, karar=k.id, id=kod.lower())
    return f"{no}: {k.id} · {sonuc}"


def _tasi_uygula(ayar: Ayar, m: Madde, ozet: str, no: str, hedef: str) -> tuple[str, str]:
    """(kararın bağlanacağı madde kodu, sonuç). Hedef verilmezse bulgudaki aday alan; aday motorsa alan kişiden."""
    if not hedef:
        aday = _ADAY_ALAN.search(ozet)
        if aday is None:
            motor = _ADAY_MOTOR.search(ozet)
            ad = motor[1] if motor else "<proje>"
            raise YhHata(f'{no}: hedef alan belli değil; --cevap "{no}=tasi:{ad}:<ALAN>"')
        hedef = aday[1]
    yeni = tasi.tasi(ayar, m.id, hedef).eslesme[m.id]
    # kaynakta kalan yönlendirme satırı `tasindi:: <proje>:<yeni kod>` taşır
    proje, _, yeni_kod = str(Harita.yukle(ayar).madde(m.id).deger("tasindi")).rpartition(":")
    if proje != ayar.ad:  # başka projeye: yeni kimlik burada yok, karar kaynaktaki yönlendirmeye bağlanır
        return m.kod, f"{m.kod} taşındı: {proje}:{yeni_kod}"
    return yeni, f"{m.kod} taşındı: {yeni_kod}"


def _sirala_uygula(ayar: Ayar, m: Madde, ozet: str, no: str) -> str:
    """M bulgusu: iptal maddeye bağ silinir; ortak dosyada eksik bağlar eklenir; numaraya ters bağda beklenen madde
    dosyada öne alınır (kimlik ve bağ değişmez)."""
    if e := _IPTAL_BAG.match(ozet):
        with olay.Kilit(ayar.durum_dizini):
            yamala(ayar, Harita.yukle(ayar), {"ozet": f"{m.kod} olmayan maddeye bağlı: {e[2].lower()}"})
        return f"{m.kod}: iptal edilmiş {e[2]} bağı silindi"
    if e := _TERS_BAG.match(ozet):
        with olay.Kilit(ayar.durum_dizini):
            tasindi = _one_al(Harita.yukle(ayar), m.kod, e[2])
        return f"{e[2]} dosyada {m.kod} önüne alındı" if tasindi else f"{e[2]} dosyada zaten {m.kod} önünde"
    if _ORTAK_DOSYA.match(ozet):
        eklenen = _ortak_bagla(ayar, m.kod)
        return f"{m.kod} bekliyor: {', '.join(eklenen)}" if eklenen else f"{m.kod}: eksik bağ kalmamış"
    raise YhHata(f"{no}: bu sıra bulgusu mekanik uygulanamıyor; metinle cevapla")


def _ortak_bagla(ayar: Ayar, kod: str) -> list[str]:
    """`kod` için ortak dosyalı, bağsız her önceki maddeye bağ ekle (bulgu yalnız ilkini adıyla verir)."""
    from . import sorgu_tara

    eklenen: list[str] = []
    with olay.Kilit(ayar.durum_dizini):
        while True:
            h = Harita.yukle(ayar)
            bul = (_ORTAK_DOSYA.match(x["ozet"]) for x in sorgu_tara._bagsiz_ortak_dosya(ayar, h))
            e = next((x for x in bul if x and x[1] == kod), None)
            if e is None or e[2] in eklenen:
                return eklenen
            islem._bagimli(ayar, kod, h.madde(e[2]).id)
            eklenen.append(e[2])


def _blok_sonu(satirlar: list[str], m: Madde) -> int:
    """Maddenin (alanları ve alt maddeleriyle) bloğundan sonraki ilk satır; sondaki boş satırlar bloğa girmez."""
    son = m.satir + 1
    for i in range(m.satir + 1, len(satirlar)):
        s = satirlar[i]
        if not s.strip():
            continue
        if len(s) - len(s.lstrip()) <= len(m.girinti_ham):
            break
        son = i + 1
    return son


def _one_al(h: Harita, kod: str, beklenen: str) -> bool:
    """`beklenen` maddenin bloğunu aynı nottaki `kod` maddesinin önüne alır. Zaten öndeyse False."""
    m, o = h.madde(kod), h.madde(beklenen)
    if o.alan is not m.alan or o.ust is not m.ust:
        raise YhHata(f"{o.kod} ile {m.kod} aynı üst altında değil (yeniden tara: yh sorgula tara)")
    if o.satir < m.satir:
        return False
    satirlar = m.alan.satirlar
    son = _blok_sonu(satirlar, o)
    blok = satirlar[o.satir : son]
    del satirlar[o.satir : son]
    satirlar[m.satir : m.satir] = blok
    not_yaz(m.alan.yol, satirlar)
    return True


def baslik_kes(ozet: str, sinir: int = 80) -> str:
    """Başlık için özet (K-0769): `sinir` aşılırsa kelime sınırında kesilir; kesikte açık kalan ters tırnak, köşeli ya
    da normal parantez varsa onun öncesine dönülür. Ters tırnak içindeki parantez sayılmaz."""
    if len(ozet) <= sinir:
        return ozet
    bosluk = max((i for i, c in enumerate(ozet[: sinir + 1]) if c.isspace()), default=0)
    kes = ozet[: bosluk or sinir].rstrip()
    acik: list[tuple[str, int]] = []
    for i, c in enumerate(kes):
        if acik and acik[-1][0] == "`":
            if c == "`":
                acik.pop()
        elif c in "`([":
            acik.append((c, i))
        elif acik and c == {"(": ")", "[": "]"}[acik[-1][0]]:
            acik.pop()
    if acik:
        # ilk açık işaretin öncesi; işaret kelimeye bitişikse (`f(x`) o kelime de atılır
        bas = kes[: acik[0][1]]
        if bas and not bas[-1].isspace():
            parca = bas.rsplit(None, 1)
            bas = parca[0] if len(parca) == 2 else ""
        kes = bas.rstrip(" ,;:—-") or re.sub(r"[`(\[]", "", kes)
    return kes


def cevapla(ayar: Ayar, h: Harita, bulgular: list[dict[str, Any]], no: str, cevap: str) -> str:
    """Kişi cevabı: karar yaz (kaynak kisi), gerekirse `bulundu::` bağlı madde aç; bulguyu kapat. Tek satır sonuç."""
    b = next((x for x in bulgular if no_esit(x, no) and x.get("durum") is None), None)
    if b is None:
        raise YhHata(f"açık bulgu yok: {no}")
    cevap = " ".join(cevap.split())
    if not cevap:
        raise YhHata(f"{no}: cevap boş")
    if cevap.lower() in ATLA:
        b["durum"] = "atlandi"
        for x in _ayni_konu(bulgular, b):
            if x.get("durum") is None:
                x["durum"] = "atlandi"
        return f"{no}: atlandı"
    ozet = str(b.get("ozet", ""))
    if cevap.lower() == "öneri":
        cevap = str(b.get("oneri") or ONERI.get(str(b.get("gecis")), "Düzelt, sonra yeniden tara"))
    if str(b.get("gecis")) in DUZEN and (d := _DUZEN_CEVAP.match(cevap)):
        eylem = d[1].lower().replace("ş", "s").replace("ı", "i")
        return duzen_uygula(ayar, b, no, eylem, d[2] or "")
    dugum = _dugum(ozet, h)
    if cevap.lower() in FIKIR:
        return fikre(ayar, bulgular, b, no, dugum)
    koru = cevap.lower() in KORU
    # yalnız özet kararla başlıyorsa (B, I, A geçişi) o karar eskir; ortada bağlam olarak anılan karar eskimez
    eski = None if koru else _KARAR.match(ozet)
    metin = f"{cevap} (yerine {eski[1]})" if eski else cevap
    kapsam = "madde" if dugum else "proje"
    k = bilgi.karar_yaz(ayar, f"{karar_sorusu(ozet)}?", metin, kapsam=kapsam, dugum=dugum, konu="sorgu", kaynak="kisi")
    b["durum"] = "karar"
    b["karar"] = k.id
    for x in _ayni_konu(bulgular, b):  # aynı konunun öteki bulgusu aynı kararla kapanır, yeniden sorulmaz
        if x.get("durum") is None:
            x["durum"] = "karar"
            x["karar"] = k.id
    satir = f"{no}: {k.id}"
    if koru:
        return satir
    alinti = alinti_izi(ayar, str(b.get("kanit", "")))
    onceki = onceki_duzeltme(ayar, ozet, alinti, dugum)
    if onceki:  # K-0202: aynı alıntılı bulgu yeni madde açmaz, önceki düzeltmeye birleşir (kapalıysa yeniden açılır)
        b["madde"] = onceki
        return satir + f" · madde {onceki} ({birlestir(ayar, onceki, alinti, no)})"
    if dugum:
        m = next(x for x in h.maddeler.values() if x.kod == dugum)
        yeni = islem.ekle(ayar, m.alan.kod, f"{ONEK}{baslik_kes(ozet)}", bulundu=m.id)
    else:
        # MOT-SRG-7: özette madde kodu yok (karar ya da dosya bulgusu): düzeltme yine maddesiz kalmaz; alan kanıttan
        # (dosyaya bağlı madde, alan notu, kararın düğümü) bulunur, bulunamazsa sorgu aşamasının alanına
        alan = yedek_alan(ayar, h, b)
        if not alan:
            return satir + " · madde açılmadı: alan bulunamadı (yh ekle <alan> … --kaynak " + k.id + ")"
        yeni = islem.ekle(ayar, alan, f"{ONEK}{baslik_kes(ozet)}", alanlar={"kaynak": k.id})
    if alinti:
        with olay.Kilit(ayar.durum_dizini):
            islem._alan(ayar, yeni, "alinti", alinti)
    b["madde"] = yeni
    return satir + f" · madde {yeni}"


def fikre(ayar: Ayar, bulgular: list[dict[str, Any]], b: dict[str, Any], no: str, dugum: str) -> str:
    """`fikir` cevabı (MOT-SRG-14a): karar yazılır, düzeltme maddesi yerine fikir kartı açılır. Kartın amacı öneri,
    iç taramaya bulgunun kanıtı yazılır; aynı konunun öteki bulgusu aynı karar ve kartla kapanır."""
    ozet = str(b.get("ozet", ""))
    oneri = str(b.get("oneri") or ONERI.get(str(b.get("gecis")), "Düzelt, sonra yeniden tara"))
    k = bilgi.karar_yaz(
        ayar,
        f"{karar_sorusu(ozet)}?",
        f"Fikir kartıyla planla: {oneri}",
        kapsam="madde" if dugum else "proje",
        dugum=dugum,
        konu="sorgu",
        kaynak="kisi",
    )
    kart = fikir.ac(ayar, ozet[:80] or f"Sorgu bulgusu {no}", amac=oneri, kaynak="kisi")
    kanit = str(b.get("kanit", ""))
    ic = [
        f"Sorgu bulgusu {no} (geçiş {b.get('gecis', '?')}, önem {b.get('onem', '?')}, karar {k.id}):",
        f"- özet: {ozet}",
        f"- kanıt: {kanit or '—'}",
    ]
    if b.get("mercek"):
        ic.append(f"- mercek: {b['mercek']}")
    nt = not_ayristir(kart.yol)
    i = nt.satirlar.index("## İç tarama") + 1
    nt.satirlar[i:i] = ["", *ic]
    not_yaz(kart.yol, nt.satirlar)
    for x in [b, *_ayni_konu(bulgular, b)]:
        if x is b or x.get("durum") is None:
            x["durum"] = "karar"
            x["karar"] = k.id
            x["fikir"] = kart.id
    olay.yaz(ayar.durum_dizini, "sorgu", eylem="fikir", bulgu=no, karar=k.id, fikir=kart.id)
    return f"{no}: {k.id} · fikir {kart.id} (sıradaki: /yh-fikir {kart.id})"


ONEK = "Sorgu düzeltmesi: "
_ALINTI = re.compile(r"^(.+):(\d+)#([0-9a-f]{8})$")


def _satir_izi(satir: str) -> str:
    return hashlib.sha1(" ".join(satir.split()).encode("utf-8")).hexdigest()[:8]


def _satirlar(ayar: Ayar, yol: str) -> list[str] | None:
    for kok in (ayar.kod_kok, ayar.kok):
        try:
            return (kok / yol).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
    return None


def alinti_izi(ayar: Ayar, kanit: str) -> str:
    """Bulgunun alıntıladığı kaynak satırın izi `yol:satır#sha8` (MOT-BAS-74, K-0202); satırsız ya da okunmayan kanıtta boş.
    İz boşluk farkını saymaz: yalnız içerik değişince değişir."""
    m = re.match(r"^(.+):(\d+)$", kanit.replace("\\", "/").strip())
    if not m:
        return ""
    satirlar = _satirlar(ayar, m[1])
    n = int(m[2])
    if satirlar is None or not 1 <= n <= len(satirlar):
        return ""
    return f"{m[1]}:{n}#{_satir_izi(satirlar[n - 1])}"


def alinti_duruyor(ayar: Ayar, alinti: str) -> bool:
    """Alıntılanan satır dosyada hâlâ aynen var mı (satır kaymış olabilir). Dosya yoksa ya da iz bozuksa değişmiş sayılır."""
    m = _ALINTI.match(alinti)
    if not m:
        return False
    satirlar = _satirlar(ayar, m[1])
    return satirlar is not None and any(_satir_izi(x) == m[3] for x in satirlar)


def onceki_duzeltme(ayar: Ayar, ozet: str, alinti: str, dugum: str) -> str:
    """Aynı bulgu için önceden açılmış düzeltme maddesi (K-0202): aynı alıntı (aynı dosya ve aynı satır içeriği ya da aynı
    satır) ya da alıntısız eski maddede aynı düğüm + başlık kelimeleri örtüşüyor. Açık olan öne; yoksa son kapanan. Boş: yok."""
    from .harita import Harita as _H

    h = _H.yukle(ayar)
    hedef = h.maddeler.get(dugum.lower()) if dugum else None
    am = _ALINTI.match(alinti) if alinti else None
    baslik = _kelimeler(ONEK + baslik_kes(ozet))
    acik: list[str] = []
    kapali: list[str] = []
    for m in h.maddeler.values():
        if not m.baslik.startswith(ONEK) or m.kutu == "-":
            continue
        if hedef is not None and str(m.deger("bulundu") or "").lower() != hedef.id:
            continue
        onceki = _ALINTI.match(str(m.deger("alinti") or ""))
        if onceki and am:
            ayni = onceki[1] == am[1] and (onceki[3] == am[3] or onceki[2] == am[2])
        elif onceki is None and hedef is not None:
            w = _kelimeler(m.baslik)
            ayni = bool(w | baslik) and len(w & baslik) / len(w | baslik) >= KONU_ESIK
        else:
            ayni = False
        if ayni:
            (kapali if m.kutu == "x" else acik).append(m.id)
    return acik[0] if acik else (kapali[-1] if kapali else "")


def birlestir(ayar: Ayar, kimlik: str, alinti: str, no: str) -> str:
    """Bulguyu önceki düzeltmeye bağla: alıntı izi tazelenir; kapalıysa yeniden açılır (kaynak düzelmeden kapanmıştı)."""
    from .harita import Harita as _H

    with olay.Kilit(ayar.durum_dizini):
        m = _H.yukle(ayar).madde(kimlik)
        if alinti:
            islem._alan(ayar, kimlik, "alinti", alinti)
        if m.kutu != "x":
            return "birleşti"
        islem._kutu(ayar, kimlik, " ")
        islem._alan(ayar, kimlik, "yeniden", f"bulgu {no} yeniden çıktı; kaynak düzelmeden kapanmıştı (K-0202)")
    olay.yaz(ayar.durum_dizini, "sorgu", eylem="yeniden_ac", id=kimlik, bulgu=no)
    return "birleşti, yeniden açıldı"


def _testli_kanit(ayar: Ayar, kanit: str) -> tuple[list[str], list[str]] | None:
    """Kanıt tam geçen `test n/n` taşıyorsa `dosya:` ile gösterilen var olan (öteki, test) dosyaları; yoksa None."""
    sayilar = re.findall(r"\btest\s+(\d+)\s*/\s*(\d+)", kanit, re.IGNORECASE)
    if not sayilar or any(a != b or int(b) == 0 for a, b in sayilar):
        return None
    yollar = [y.replace("\\", "/").rstrip(".,;)") for y in re.findall(r"dosya:\s*([^\s,;]+)", kanit)]
    var = [y for y in yollar if _satirlar(ayar, y) is not None]
    testler = [y for y in var if y.rsplit("/", 1)[-1].startswith("test_")]
    return [y for y in var if y not in testler], testler


def yanlis_bulgu_kaniti(ayar: Ayar, kanit: str, alinti: str) -> bool:
    """K-0425: bulgu yanlışsa gösterdiği doğru satır değişmez. Kanıt bunu açıkça söyler (`bulgu yanlış`), tam geçen
    `test n/n` verir ve var olan iki dosya gösterir: alıntılanandan başka bir düzeltme dosyası ile onun testi."""
    dosyalar = _testli_kanit(ayar, kanit)
    if dosyalar is None or not re.search(r"bulgu yanlış", kanit, re.IGNORECASE):
        return False
    alintilanan = alinti.rsplit("#", 1)[0].rsplit(":", 1)[0]
    return bool(dosyalar[1]) and any(y != alintilanan for y in dosyalar[0])


def baska_satir_kaniti(ayar: Ayar, kanit: str, alinti: str) -> bool:
    """MOT-SRG-26: hata alıntılanan dosyanın başka satırında düzeltildi. Kanıt o satırı `düzeltme: <yol>:<satır>` diye
    gösterir (alıntılanan dosyada, dolu, alıntıdan farklı), tam geçen `test n/n` ve `dosya: <testi>` verir."""
    dosyalar = _testli_kanit(ayar, kanit)
    am = _ALINTI.match(alinti)
    if dosyalar is None or not dosyalar[1] or am is None:
        return False
    satirlar = _satirlar(ayar, am[1]) or []
    # not adı boşluk içerebilir: yol serbest desenle ayrıştırılmaz, alıntılanan yol aynen aranır; `\` da kabul (MOT-SRG-27)
    desen = rf"(?i:düzeltme):\s*{re.escape(am[1])}:(\d+)"
    for no in re.findall(desen, kanit.replace("\\", "/")):
        n = int(no)
        if not 1 <= n <= len(satirlar):
            continue
        if satirlar[n - 1].strip() and _satir_izi(satirlar[n - 1]) != am[3]:
            return True
    return False


def kapanis_engeli(ayar: Ayar, kimlik: str, alinti: str, kanit: str = "") -> str:
    """Düzeltme maddesi kapanabilir mi (K-0202): alıntılanan satır aynen duruyor VE bulgu son taramada hâlâ bu maddeye
    bağlıysa hayır. Engel yoksa boş. `.jsonl` olay günlüğü alıntısı muaf (K-0246): günlük yalnız eklenir, eski satır
    hiç değişmez; kaynak düzelse de alıntı durur ve madde sonsuza dek kapanamazdı. Yanlış bulgu da muaf (K-0425);
    aynı dosyanın başka satırındaki düzeltme de (MOT-SRG-26)."""
    if not alinti or alinti.rsplit("#", 1)[0].rsplit(":", 1)[0].lower().endswith(".jsonl"):
        return ""
    if not alinti_duruyor(ayar, alinti):
        return ""
    if not any(str(b.get("madde", "")).lower() == kimlik.lower() for b in sorgu.oku(ayar).get("bulgular", [])):
        return ""
    if yanlis_bulgu_kaniti(ayar, kanit, alinti) or baska_satir_kaniti(ayar, kanit, alinti):
        return ""
    yer = alinti.rsplit("#", 1)[0]
    return (
        f"alıntılanan kaynak satır değişmedi ({yer}) ve bulgu son taramada duruyor; "
        "kaynağı düzelt ya da yeniden tara (yh sorgula), sonra kapat (K-0202); "
        "bulgu yanlışsa kanıta `bulgu yanlış`, `test n/n`, `dosya: <düzeltme>`, `dosya: <testi>` yaz (K-0425); "
        "düzeltme aynı dosyanın başka satırındaysa `düzeltme: <yol>:<satır>`, `test n/n`, `dosya: <testi>` yaz"
    )


def yedek_alan(ayar: Ayar, h: Harita, b: dict[str, Any]) -> str:
    """Madde kodu taşımayan bulgunun düzeltme alanı: kanıt dosyasına bağlı açık, son evre dışı madde, alan notu, anılan
    kararın düğümü, sorgu aşaması maddesi, (kanıt yalnız kapalı maddedeyse) ilk kategorinin açık alanı;
    yoksa boş. Bitmiş ya da son evre maddesi alan vermez (MOT-SRG-12)."""
    kanit = re.sub(r":\d+$", "", str(b.get("kanit", ""))).replace("\\", "/")
    kapali_bagli = False  # kanıt yalnız bitmiş / son evre maddesine bağlı (MOT-SRG-12)
    if kanit:
        for m in h.maddeler.values():
            if kanit not in [g.strip() for g in str(m.deger("dosyalar") or "").split(",")]:
                continue
            if m.kutu in BITMIS or evre_degeri(h, m) == "son":
                kapali_bagli = True  # bitmiş ya da son evre maddesinin alanı düzeltmeyi gömer
                continue
            return m.alan.kod
        for n in h.notlar:
            try:
                if n.yol.resolve().relative_to(ayar.kok.resolve()).as_posix() == kanit:
                    return n.kod
            except ValueError:
                continue
    for kid in re.findall(r"\bK-\d{4}\b", f"{b.get('ozet', '')} {kanit}"):
        try:
            d = bilgi.kararlar_bul(ayar, kid).dugum
        except YhHata:
            continue
        dm = h.maddeler.get(str(d).lower()) if d else None
        if dm is not None and dm.kutu not in BITMIS and evre_degeri(h, dm) != "son":
            return dm.alan.kod
    acik = [m for m in h.maddeler.values() if m.kutu not in BITMIS and evre_degeri(h, m) != "son"]
    asama = next((m for m in acik if m.deger("asama") == "sorgu"), None)
    if asama is not None:
        return asama.alan.kod
    # son yedek (MOT-SRG-12): kanıt yalnız bitmiş / son evre maddesine bağlıysa düzeltme ilk kategorinin açık alanına
    for k in h.ayar.kategoriler if kapali_bagli else []:
        km = next((x for x in acik if h.not_kategori_kodu(x.alan) == k.kod), None)
        if km is not None:
            return km.alan.kod
    return ""


def ertele(ayar: Ayar, soru_listesi: list[dict[str, Any]], dugum: str) -> int:
    """Yarım hat (MOT-BAS-26d): anlam soruları kişiye ayrı ayrı değil, tek onay turuna yazılır. Ertelenen sayı."""
    from . import onaytur

    for s in soru_listesi:
        onaytur.ertele(ayar, "sorgu", f"{s['no']} {s['soru']}", ["öneri", "koru", "atla"], s["oneri"], s["no"], dugum=dugum)
    return len(soru_listesi)


def calistir(ayar: Ayar, h: Harita, cevaplar: list[str] | None = None, tur: str | None = None) -> str:
    """`tur` (kurulum düğümü) verilirse anlam soruları tek onay turuna ertelenir (MOT-BAS-26d)."""
    veri = sorgu.oku(ayar)
    bul: list[dict[str, Any]] = veri.setdefault("bulgular", [])
    satir: list[str] = []
    if not bul:
        return "sorgula uygula: kayıtlı bulgu yok (önce yh sorgula tara)"
    # 1) kişi cevapları (varsa) önce
    for c in cevaplar or []:
        no, _, metin = c.partition("=")
        satir.append(cevapla(ayar, h, bul, no.strip(), metin))
    # 2) mekanik yama
    yamali = 0
    if not cevaplar:
        with olay.Kilit(ayar.durum_dizini):
            for b in bul:
                if mekanik_mi(b) and yamala(ayar, h, b):
                    b["durum"] = "yamalandi"
                    yamali += 1
        satir.insert(0, f"mekanik yama: {yamali}")
    veri["sorular"] = sorular(bul)
    sorgu.yaz(ayar, veri)
    olay.yaz(ayar.durum_dizini, "sorgu", eylem="uygula", yama=yamali, cevap=len(cevaplar or []), soru=len(veri["sorular"]))
    if veri["sorular"] and tur:
        n = ertele(ayar, veri["sorular"], tur)
        satir.append(f"anlam soruları: {n} soru tek onay turuna ertelendi (yh yarim tur); kod kapısı tur bitene kadar kapalı")
        satir += [f"  {s['no']} [{s['puan']}] {s['soru']} · önerili: {s['oneri']}" for s in veri["sorular"]]
    elif veri["sorular"]:
        satir.append(f"anlam soruları (en çok {EN_COK_SORU}, Etki × Belirsizlik):")
        for s in veri["sorular"]:
            satir.append(f"  {s['no']} [{s['puan']}] {s['soru']}\n    önerili: {s['oneri']}")
        satir.append('cevap: yh sorgula uygula --cevap "S-xxxxxx=öneri|koru|atla|fikir|<metin>" (kişi karar verir)')
        satir.append("düzen bulgusu (L / M / N): tasi[:[proje:]ALAN] | sirala | havuz mekanik uygulanır")
    elif not cevaplar:
        satir.append("anlam sorusu yok")
    kalan = sum(1 for b in bul if b.get("durum") is None) - len(veri["sorular"])
    if kalan > 0:
        satir.append(f"  … {kalan} bulgu daha sırada (yh sorgula durum)")
    return "\n".join(satir)

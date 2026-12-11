"""Hatadan derse (F-0013, MOT-BEY-6a): ret ve sorun nedenleri kalıba indirgenir, tekrar sayılır.

Kalıp: sayı, kimlik, SHA ve yol atılmış kısa metin. Aynı kalıp ESIK. kez görülünce `hafiza/` altında
`taslak` işaretli ders açılır (belirti, sayı, örnek maddeler; sebep ve çözüm boş) ve `kalip_taslak` olayı yazılır.
Sayaç olay günlüğünden türer (ayrı durum dosyası yok), bu yüzden geçmiş günlük de aynı işlevle sayılır.
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import not_yaz
from .hata import YhHata
from .metin import kisa_ad

ESIK = 3
TASLAK_OLAY = "kalip_taslak"
KALIP_UZUNLUK = 100
KAYNAK_OLAYLAR = ("bitti_reddi", "sorun")

_KIMLIK = re.compile(r"\b(?:[a-zçğıöşü]{2,4}-)+\d+[a-z]?\b|\b[sfk]-\d+\b", re.IGNORECASE)
_SHA = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", re.IGNORECASE)
_YOL = re.compile(r"(?:[\w.~-]{2,}[\\/])+[\w.{},*~-]*|\b[\w-]+\.(?:py|md|js|json|toml|html|jsonl|yaml|txt)\b", re.IGNORECASE)
_SAYI = re.compile(r"\d+(?:[/.:]\d+)*")
_BOSLUK = re.compile(r"\s+")


def indirge(metin: str) -> str:
    """Nedeni kalıba indirger: kimlik, SHA, yol ve sayı atılır; küçük harf, tek boşluk, en çok KALIP_UZUNLUK."""
    s = metin.strip().splitlines()[0] if metin.strip() else ""
    for re_ in (_KIMLIK, _SHA, _YOL, _SAYI):
        s = re_.sub(" ", s)
    s = _BOSLUK.sub(" ", s.lower()).strip(" :;,.-")
    return s[:KALIP_UZUNLUK].rstrip()


def anahtar(olay_ad: str, kayit: dict[str, Any]) -> str | None:
    """Kayıttan kalıp anahtarı: `ret|<kalıp>` ya da `sorun-<tür>[-<sınıf>]|<kalıp>`. Nedeni olmayan kayıt None."""
    neden = str(kayit.get("neden") or "")
    if not neden.strip():
        return None
    kalip = indirge(neden)
    if not kalip:
        return None
    if olay_ad == "bitti_reddi":
        return f"ret|{kalip}"
    if olay_ad == "sorun":
        sinif = str(kayit.get("sinif") or "")
        if sinif == "kapi":
            return None  # kapı onay sorusu hata değil, kişiye soru: tekrar sayacına girmez (MOT-KOS-45)
        return f"sorun-{kayit.get('tur') or 'genel'}{'-' + sinif if sinif else ''}|{kalip}"
    return None


def say(kayitlar: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Günlükten kalıp sayacı: anahtar → {sayi, ilk, son, maddeler (en çok 5, sırayla benzersiz)}."""
    sonuc: dict[str, dict[str, Any]] = defaultdict(lambda: {"sayi": 0, "ilk": None, "son": None, "maddeler": []})
    for k in kayitlar:
        a = anahtar(str(k.get("olay")), k)
        if a is None:
            continue
        s = sonuc[a]
        s["sayi"] += 1
        zaman = str(k.get("zaman") or "")[:10]
        s["ilk"] = s["ilk"] or zaman
        s["son"] = zaman or s["son"]
        kimlik = k.get("id")
        if kimlik and kimlik not in s["maddeler"] and len(s["maddeler"]) < 5:
            s["maddeler"].append(str(kimlik))
    return dict(sonuc)


def _taslak_yaz(ayar: Ayar, a: str, bilgi: dict[str, Any]) -> str | None:
    """`taslak` ders dosyasını ve indeks satırını yazar; hafiza bağlayıcısı yoksa ya da dosya varsa None."""
    kok = ayar.baglayici("hafiza")
    if kok is None:
        return None
    tur, kalip = a.split("|", 1)
    baslik = f"Tekrar eden {'ret' if tur == 'ret' else 'sorun'}: {kalip[:50]}".rstrip()
    ad = kisa_ad(baslik, 60)
    if not ad:
        return None
    yol = kok / f"{ad}.md"
    if yol.exists():
        return ad
    maddeler = ", ".join(bilgi["maddeler"])
    belirti = f"{bilgi['sayi']} kez: {kalip} (ilk {bilgi['ilk']}, son {bilgi['son']}). Örnek maddeler: {maddeler}"
    st = [
        "---",
        "taslak: evet",
        "etiket: surec",
        "kapsam: süreç",
        f"kalip: {a}",
        "---",
        f"# {baslik}",
        "",
        f"- Tarih: {date.today().isoformat()}",
        "- Durum: TASLAK (otomatik açıldı; sebep ve çözüm yazılınca `taslak` işareti kalkar)",
        "",
        "## Belirti",
        belirti,
        "",
        "## Sebep",
        "",
        "",
        "## Çözüm",
        "",
    ]
    not_yaz(yol, st)
    indeks = kok / "00_INDEX.md"
    satir = f"- [[{ad}]] — TASLAK: {belirti[:80]}"
    onceki = indeks.read_text(encoding="utf-8").splitlines() if indeks.is_file() else ["# Hafıza dersleri", ""]
    from .bilgi import indeks_yaz

    indeks_yaz(indeks, onceki + [satir])  # açılış bütçesi: sınırı aşınca en eskiler arşive
    return ad


def isle(ayar: Ayar, olay_ad: str, kayit: dict[str, Any]) -> str | None:
    """Yeni yazılan ret/sorun olayından sonra çağrılır: kalıp ESIK'e ulaştıysa taslak ders açar (bir kez).

    Hata verirse sessizce geçer: ders açma işi asıl işlemi (ret, sorun) bozmamalı.
    """
    try:
        a = anahtar(olay_ad, kayit)
        if a is None:
            return None
        kayitlar = olay.oku(ayar.durum_dizini)
        bilgi = say(kayitlar).get(a)
        if bilgi is None or bilgi["sayi"] < ESIK:
            return None
        if any(k.get("olay") == TASLAK_OLAY and k.get("kalip") == a for k in kayitlar):
            return None
        ders = _taslak_yaz(ayar, a, bilgi)
        if ders is None:
            return None
        olay.yaz(ayar.durum_dizini, TASLAK_OLAY, kalip=a, sayi=bilgi["sayi"], ders=ders, maddeler=bilgi["maddeler"])
        return ders
    except Exception:  # noqa: BLE001 — ders açma işlemi bozmaz
        return None


def tekrarlar(olaylar: list[dict[str, Any]], en_az: int = 2) -> list[dict[str, Any]]:
    """Harita verisi için tekrar eden kalıplar (MOT-BEY-6e): sayısı `en_az` ve üstü, çoktan aza. Yan etkisiz.

    Her kayıt: tur (ret | sorun-…), kalip (kısa metin), sayi, ilk, son, maddeler, ders (açılmış taslak/ders adı ya da None).
    """
    acilan = {str(k.get("kalip")): k.get("ders") for k in olaylar if k.get("olay") == TASLAK_OLAY}
    sonuc: list[dict[str, Any]] = []
    for a, b in say(olaylar).items():
        if b["sayi"] < en_az:
            continue
        tur, kalip = a.split("|", 1)
        sonuc.append(
            {
                "tur": tur,
                "kalip": kalip,
                "sayi": b["sayi"],
                "ilk": b["ilk"],
                "son": b["son"],
                "maddeler": list(b["maddeler"]),
                "ders": acilan.get(a),
            }
        )
    sonuc.sort(key=lambda x: (-x["sayi"], x["tur"], x["kalip"]))
    return sonuc


def gecmis_tara(ayar: Ayar, yaz: bool = False) -> list[dict[str, Any]]:
    """Günlükteki eski ret/sorunları bir kez tarar: ESIK'e ulaşmış ama taslağı açılmamış kalıpları bulur.

    Varsayılan kuru koşu (`yaz=False`): hiçbir şey yazmaz, yalnız ne açılacağını döner. `yaz=True` taslakları açar
    (kişi kuru koşuyu gördükten sonra). Kayıt: kalip anahtarı, sayi, ilk, son, maddeler, ders (yazıldıysa ad, yoksa None).
    """
    kayitlar = olay.oku(ayar.durum_dizini)
    acilan = {k.get("kalip") for k in kayitlar if k.get("olay") == TASLAK_OLAY}
    bulunan: list[dict[str, Any]] = []
    for a, b in sorted(say(kayitlar).items(), key=lambda x: (-x[1]["sayi"], x[0])):
        if b["sayi"] < ESIK or a in acilan:
            continue
        ders = None
        if yaz:
            ders = _taslak_yaz(ayar, a, b)
            if ders is not None:
                olay.yaz(ayar.durum_dizini, TASLAK_OLAY, kalip=a, sayi=b["sayi"], ders=ders, maddeler=b["maddeler"])
        bulunan.append({"kalip": a, "sayi": b["sayi"], "ilk": b["ilk"], "son": b["son"], "maddeler": b["maddeler"], "ders": ders})
    return bulunan


def bekleyenler(ayar: Ayar) -> list[tuple[str, str]]:
    """`taslak: evet` işaretli dersler: [(ad, belirti ilk satırı)], ada göre sıralı. Hafıza bağlayıcısı yoksa boş."""
    kok = ayar.baglayici("hafiza")
    if kok is None or not kok.is_dir():
        return []
    sonuc: list[tuple[str, str]] = []
    for yol in sorted(kok.glob("*.md")):
        satirlar = yol.read_text(encoding="utf-8").splitlines()
        if not satirlar or satirlar[0].strip() != "---" or "---" not in satirlar[1:]:
            continue
        if "taslak: evet" not in satirlar[1 : satirlar.index("---", 1)]:
            continue
        belirti = ""
        if "## Belirti" in satirlar:
            i = satirlar.index("## Belirti") + 1
            belirti = satirlar[i] if i < len(satirlar) else ""
        sonuc.append((yol.stem, belirti))
    return sonuc


def surec_dersleri(ayar: Ayar, sinir: int = 2) -> list[str]:
    """Dosyaya bağlı olmayan süreç dersleri (kapsam `süreç` ya da eski `etiket: surec`, taslak değil): en yeni `sinir` ad.

    Her kos paketine girer.
    """
    kok = ayar.baglayici("hafiza")
    if kok is None or not kok.is_dir():
        return []
    bulunan: list[tuple[float, str]] = []
    for yol in kok.glob("*.md"):
        ust = ust_bilgi(yol.read_text(encoding="utf-8"))
        if kapsam_ust(ust) == "süreç" and ust.get("taslak") != "evet":
            bulunan.append((yol.stat().st_mtime, yol.stem))
    return [ad for _, ad in sorted(bulunan, key=lambda x: (-x[0], x[1]))[:sinir]]


def doldur(ayar: Ayar, ad: str, sebep: str, cozum: str) -> str:
    """Taslak dersin sebep ve çözümünü yazar, `taslak` işaretini ve indeksteki TASLAK ibaresini kaldırır.

    Sebep ya da çözüm boşsa YhHata: taslak olduğu gibi (işaretli) kalır.
    """
    if not sebep.strip() or not cozum.strip():
        raise YhHata("taslak ders için sebep ve çözüm ikisi de gerekli; dolmayan taslak işaretli kalır")
    kok = ayar.baglayici("hafiza")
    yol = None if kok is None else kok / f"{ad}.md"
    if yol is None or ad not in dict(bekleyenler(ayar)):
        raise YhHata(f"taslak ders yok: {ad}")
    st = yol.read_text(encoding="utf-8").splitlines()
    son = st.index("---", 1)
    ust = [s for s in st[1:son] if s.strip() != "taslak: evet"]
    gov = [s for s in st[son + 1 :] if not s.startswith("- Durum: TASLAK")]
    cikti: list[str] = []
    atla = False
    for s in gov:
        if s.startswith("## "):
            atla = s in ("## Sebep", "## Çözüm")
            cikti.append(s)
            if s == "## Sebep":
                cikti.append(sebep.strip())
            elif s == "## Çözüm":
                cikti.append(cozum.strip())
            continue
        if not atla or not s.strip():
            cikti.append(s)
    # boş satır birikmesini toparla
    temiz: list[str] = []
    for s in cikti:
        if not s.strip() and temiz and not temiz[-1].strip():
            continue
        temiz.append(s)
    not_yaz(yol, (["---", *ust, "---"] if ust else []) + temiz)
    indeks = kok / "00_INDEX.md" if kok else None
    if indeks is not None and indeks.is_file():
        on = f"- [[{ad}]]"
        satirlar = indeks.read_text(encoding="utf-8").splitlines()
        yeni = [s.replace(" — TASLAK: ", " — ") if s.startswith(on) else s for s in satirlar]
        not_yaz(indeks, yeni)
    olay.yaz(ayar.durum_dizini, "ders_doldu", ders=ad)
    return ad


def sorun_dersi(ayar: Ayar, tur: str, baslik: str, sinif: str = "") -> tuple[str | None, bool]:
    """Sorunun kalıbına açılmış ders: (ders adı ya da None, hâlâ taslak mı). Hafıza ya da taslak yoksa (None, False)."""
    a = anahtar("sorun", {"neden": baslik, "tur": tur, "sinif": sinif})
    if a is None:
        return None, False
    ad = next(
        (k.get("ders") for k in olay.oku(ayar.durum_dizini) if k.get("olay") == TASLAK_OLAY and k.get("kalip") == a), None
    )
    if not ad:
        return None, False
    return str(ad), str(ad) in dict(bekleyenler(ayar))


def tekrar_onerisi(ayar: Ayar, tur: str, baslik: str, sinif: str = "") -> str | None:
    """Kalıp ESIK'e ulaştıysa dersin ötesinde kalıcı çözüm önerisi: kapı sınıfı kapı önerisine, gerisi paket kuralına döner."""
    a = anahtar("sorun", {"neden": baslik, "tur": tur, "sinif": sinif})
    bilgi = None if a is None else say(olay.oku(ayar.durum_dizini)).get(a)
    if bilgi is None or bilgi["sayi"] < ESIK:
        return None
    sade = a.split("|", 1)[1] if a else ""
    return (
        f"'{sade}' {bilgi['sayi']} kez tekrarladı: ders yetmiyor; "
        + (
            "kapı önerisi olarak ekle (kişiye sorulacak onay turu)"
            if sinif == "kapi"
            else "paket kuralına ekle (skills/yh/reference/kos.md) ya da kapı öner"
        )
    )


# --- ders kapsamı (MOT-VRM-7a, K-0178, R-15) ---
#
# Ders notunun ön bilgisinde `kapsam:` alanı: proje | süreç | ekosistem | makine | genel-aday
# (| genel, yalnız kişi kararıyla).
# Etiketsiz eski ders `belirsiz` sayılır: kaybolmaz, yeniden sınıflanmaz, raporda ayrı durur. Otomatik terfi yok:
# genel-aday ancak kişinin K- kararıyla (`kaynak: kisi`) `genel` olur. BEYİN'e hiçbir şey yazılmaz (K-0012).

KAPSAMLAR = ("proje", "süreç", "ekosistem", "makine", "genel-aday")
GENEL = "genel"
BELIRSIZ = "belirsiz"
ESKIME_GUN = 180
KAPSAM_OLAY = "ders_kapsam"
_KAPSAM_ES = {
    "proje": "proje",
    "süreç": "süreç",
    "surec": "süreç",
    "ekosistem": "ekosistem",
    "makine": "makine",
    "genel-aday": "genel-aday",
    "genel aday": "genel-aday",
    "genel_aday": "genel-aday",
    GENEL: GENEL,
}
_TARIH = re.compile(r"^- Tarih:\s*(\d{4}-\d{2}-\d{2})", re.MULTILINE)


def ust_bilgi(metin: str) -> dict[str, str]:
    """Notun `---` ön bilgisi: anahtar → değer. Ön bilgi yoksa ya da kapanmıyorsa boş."""
    satirlar = metin.splitlines()
    if not satirlar or satirlar[0].strip() != "---":
        return {}
    ust: dict[str, str] = {}
    for s in satirlar[1:]:
        if s.strip() == "---":
            return ust
        if ":" in s:
            a, v = s.split(":", 1)
            ust[a.strip()] = v.strip()
    return {}


def kapsam_ust(ust: dict[str, str]) -> str:
    """Ön bilgiden kapsam. `kapsam:` yoksa eski `etiket: surec` süreç sayılır (var olan işaret); öteki her şey belirsiz.

    Onaysız `kapsam: genel` genel geçmez, genel-aday sayılır (otomatik terfi yok).
    """
    ham = ust.get("kapsam", "").strip().lower()
    if ham:
        k = _KAPSAM_ES.get(ham, BELIRSIZ)
        if k == GENEL and not ust.get("onay", "").strip():
            return "genel-aday"
        return k
    if ust.get("etiket", "").strip().lower() in ("surec", "süreç"):
        return "süreç"
    return BELIRSIZ


def _ders_yollari(ayar: Ayar) -> list[Path]:
    kok = ayar.baglayici("hafiza")
    if kok is None or not kok.is_dir():
        return []
    return sorted(p for p in kok.glob("*.md") if p.name != "00_INDEX.md")


def _onay_gecerli(ayar: Ayar, karar: str) -> bool:
    from .bilgi import kararlar  # geç içe aktarma: bilgi → harita zinciri kalip'i ağırlaştırmasın

    return bool(karar.strip()) and any(k.id == karar.strip().upper() and k.kaynak == "kisi" for k in kararlar(ayar))


def kapsam_raporu(ayar: Ayar) -> dict[str, Any]:
    """Hafızadaki derslerin kapsam dökümü. Yan etkisiz.

    dersler: kapsam → [ad] (KAPSAMLAR, genel, belirsiz; hepsi her zaman var);
    belirsiz: etiketsiz eski dersler (ayrı rapor); onay_bekleyen: genel-aday (kişi kararı bekler);
    uyarilar: kişi kararına dayanmayan `genel` (genel-aday sayıldı).
    """
    dersler: dict[str, list[str]] = {k: [] for k in (*KAPSAMLAR, GENEL, BELIRSIZ)}
    uyarilar: list[str] = []
    for yol in _ders_yollari(ayar):
        ust = ust_bilgi(yol.read_text(encoding="utf-8"))
        k = kapsam_ust(ust)
        if k == GENEL and not _onay_gecerli(ayar, ust.get("onay", "")):
            uyarilar.append(f"{yol.stem}: genel onayı ({ust.get('onay')}) kişi kararı değil; genel-aday sayıldı")
            k = "genel-aday"
        dersler[k].append(yol.stem)
    return {
        "dersler": dersler,
        "sayilar": {k: len(v) for k, v in dersler.items()},
        "belirsiz": list(dersler[BELIRSIZ]),
        "onay_bekleyen": list(dersler["genel-aday"]),
        "uyarilar": uyarilar,
    }


def onay_sorusu(ad: str) -> str:
    """Genel-aday ders için kişiye sorulacak karar komutu (onay karar sistemine bağlı; kendiliğinden terfi yok)."""
    return (
        f"yh sor --kisiye \"'{ad}' dersi genel kurala dönsün mü?\" "
        '--secenek "Evet, genel kural olsun" --secenek "Hayır, bu projenin dersi kalsın" '
        '--oneri "Hayır, bu projenin dersi kalsın"'
    )


def kapsam_metni(rapor: dict[str, Any]) -> list[str]:
    """Rapor için kısa düz satırlar: sayılar, belirsizler ayrı, onay bekleyenler (soru komutuyla), uyarılar."""
    s = rapor["sayilar"]
    st = [" · ".join(f"{k} {s[k]}" for k in (*KAPSAMLAR, GENEL)) + f" · belirsiz {s[BELIRSIZ]}"]
    if rapor["belirsiz"]:
        st.append(f"belirsiz (etiketsiz eski ders; kaybolmaz, kanıtsız sınıflanmaz): {', '.join(rapor['belirsiz'])}")
    st += [f"onay bekliyor: {ad} → {onay_sorusu(ad)}" for ad in rapor["onay_bekleyen"]]
    st += [f"uyarı: {u}" for u in rapor["uyarilar"]]
    return st


def kapsam_ata(ayar: Ayar, ad: str, kapsam: str, gerekce: str, karar: str = "") -> str:
    """Dersin kapsamını açıkça değiştirir; yalnız ön bilgiye dokunur (dosya adı, başlık, gövde korunur).

    Gerekçe zorunlu (kanıtsız yeniden sınıflama yok). `genel` yalnız genel-aday dersten ve kişinin K- kararıyla
    (`kaynak: kisi`). Eski değer `kapsam_gecmisi` alanına eklenir, `ders_kapsam` olayı yazılır. BEYİN'e yazmaz.
    Dönüş: yeni kapsam.
    """
    yeni = _KAPSAM_ES.get(kapsam.strip().lower())
    if yeni is None:
        raise YhHata(f"kapsam: {' | '.join((*KAPSAMLAR, GENEL))} (verilen: {kapsam})")
    if not gerekce.strip():
        raise YhHata("kapsam değişikliği için gerekçe gerekli (kanıtsız yeniden sınıflama yok)")
    kok = ayar.baglayici("hafiza")
    yol = None if kok is None else kok / f"{ad}.md"
    if yol is None or not yol.is_file() or yol.name == "00_INDEX.md":
        raise YhHata(f"ders yok: {ad}")
    metin = yol.read_text(encoding="utf-8")
    ust = ust_bilgi(metin)
    eski = kapsam_ust(ust)
    if eski == GENEL and not _onay_gecerli(ayar, ust.get("onay", "")):
        eski = "genel-aday"
    if yeni == GENEL:
        if eski != "genel-aday":
            raise YhHata(f"genel kurala yalnız genel-aday ders döner (şu an: {eski}); önce genel-aday yap")
        if not _onay_gecerli(ayar, karar):
            raise YhHata("genel kurala dönüş kişinin kararını ister: `yh sor --kisiye …` ile sor, K- kimliğini ver")
    if yeni == eski:
        return eski
    satirlar = metin.splitlines()
    if ust:
        son = next(i for i, s in enumerate(satirlar[1:], 1) if s.strip() == "---")
        ust_satir, govde = satirlar[1:son], satirlar[son + 1 :]
    else:
        ust_satir, govde = [], satirlar
    kayit = f"{date.today().isoformat()} {eski}>{yeni} ({gerekce.strip()[:80]})"
    gecmis = ust.get("kapsam_gecmisi", "")
    alanlar = {"kapsam": yeni, "kapsam_gecmisi": f"{gecmis}; {kayit}" if gecmis else kayit}
    if yeni == GENEL:
        alanlar["onay"] = karar.strip().upper()
    yeni_ust: list[str] = []
    for s in ust_satir:
        a = s.split(":", 1)[0].strip() if ":" in s else ""
        yeni_ust.append(f"{a}: {alanlar.pop(a)}" if a in alanlar else s)
    yeni_ust += [f"{a}: {v}" for a, v in alanlar.items()]
    not_yaz(yol, ["---", *yeni_ust, "---", *govde])
    olay.yaz(
        ayar.durum_dizini, KAPSAM_OLAY, ders=ad, eski=eski, yeni=yeni, karar=karar.strip().upper(), gerekce=gerekce.strip()
    )
    return yeni


def eskime_onerileri(ayar: Ayar, bugun: date | None = None, gun: int = ESKIME_GUN) -> list[tuple[str, str]]:
    """Basit eskime önerisi: tarihi de son anılması da (olay günlüğünde `ders` alanı) `gun` günden eski, taslak olmayan ders.

    Yalnız öneri döner, hiçbir şey değiştirmez. Tarihi okunamayan ders atlanır. [(ad, öneri)], ada göre.
    """
    bugun = bugun or date.today()
    anilma: dict[str, str] = {}
    for k in olay.oku(ayar.durum_dizini):
        d = str(k.get("ders") or "")
        z = str(k.get("zaman") or "")[:10]
        if d and z > anilma.get(d, ""):
            anilma[d] = z
    sonuc: list[tuple[str, str]] = []
    for yol in _ders_yollari(ayar):
        metin = yol.read_text(encoding="utf-8")
        ust = ust_bilgi(metin)
        if ust.get("taslak") == "evet":
            continue
        m = _TARIH.search(metin)
        tarih = ust.get("tarih", "")[:10] or (m.group(1) if m else "")
        son = max(tarih, anilma.get(yol.stem, ""))
        try:
            yas = (bugun - date.fromisoformat(son)).days
        except ValueError:
            continue
        if yas >= gun:
            sonuc.append((yol.stem, f"{yas} gündür anılmadı: hâlâ geçerli mi bak; değilse kapsamını daralt ya da kaldır"))
    return sonuc

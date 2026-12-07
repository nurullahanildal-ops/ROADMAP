"""`yh sorgula` komut yüzeyi (MOT-SRG-1a, F-0009, TASARIM §27).

Eylemler: tara (motor taraması, MOT-SRG-1b), yarim (yarım proje modu, MOT-SRG-1d),
paket (≤ 4 KB anlam paketi + ajan istemi), bulgu (ajan çıktısını süz ve kaydet),
uygula (düzeltme, MOT-SRG-1e), duzen (L / M / N turu, bu proje ve motorlar, MOT-DZN-5a), durum (kayıt özeti).
Kayıt: `_durum/sorgu.json`.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any

from . import sorgu_paket
from .ayar import AYAR_ADI, Ayar, motorlar, yukle
from .harita import Harita
from .hata import YhHata

EYLEMLER = ("tara", "yarim", "paket", "bulgu", "uygula", "durum")
ENGELLI: dict[str, str] = {}  # henüz yazılmamış eylemler → hangi madde


def _dosya(ayar: Ayar):  # type: ignore[no-untyped-def]
    return ayar.durum_dizini / "sorgu.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    try:
        veri = json.loads(_dosya(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"bulgular": []}
    return veri if isinstance(veri, dict) else {"bulgular": []}


def yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    _dosya(ayar).write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


ESIK = 25  # son taramadan beri bu kadar yaprak bitince yeniden tarama önerilir (MOT-SRG-1f)


def kritik_acik(ayar: Ayar) -> list[dict[str, Any]]:
    """Cevaplanmamış (durum yok) KRİTİK bulgular: kos DUR, plan kapanışı engeli."""
    return [b for b in oku(ayar).get("bulgular", []) if b.get("onem") == "KRİTİK" and b.get("durum") is None]


def kritik_metni(ayar: Ayar) -> str:
    k = kritik_acik(ayar)
    if not k:
        return ""
    from .sorgu_uygula import bulgu_no

    no = ", ".join(bulgu_no(b) for b in k[:3])
    return f"{len(k)} KRİTİK sorgu bulgusu açık ({no}): yh sorgula uygula"


def _bitmis_yaprak(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.yaprak and m.kutu == "x")


def _tam_kilometreler(ayar: Ayar, h: Harita) -> list[str]:
    from .cizim import kilometreler

    return [ad for ad, b, t in kilometreler(ayar, h) if t and b == t]


def taban_yaz(ayar: Ayar, h: Harita, veri: dict[str, Any]) -> None:
    """Tarama anındaki ilerleme: eşik / kilometre önerisi bundan sonrasını sayar."""
    veri["taban"] = {"bitmis": _bitmis_yaprak(h), "kilometre": _tam_kilometreler(ayar, h)}


def oneri(ayar: Ayar, h: Harita) -> str:
    """Yeni tarama gerekiyorsa tek satır öneri (kanca), yoksa boş. Eşik: `ESIK` yaprak ya da yeni tamamlanan kilometre taşı."""
    taban = oku(ayar).get("taban") or {}
    yeni_km = [k for k in _tam_kilometreler(ayar, h) if k not in taban.get("kilometre", [])]
    fark = _bitmis_yaprak(h) - int(taban.get("bitmis", 0))
    if yeni_km:
        return f"kilometre taşı tamam ({', '.join(yeni_km[:2])}): `yh sorgula tara` önerilir"
    if fark >= ESIK:
        return f"son taramadan beri {fark} madde bitti (eşik {ESIK}): `yh sorgula tara` önerilir"
    from .sorgu_kayma import donem_oneri

    return donem_oneri(ayar)  # MOT-SRG-10c: dönemsel kayma raporu


def durum(ayar: Ayar) -> str:
    veri = oku(ayar)
    bul = veri.get("bulgular", [])
    n_bel = len(veri.get("belirsiz", []))  # MOT-DVR-20: güven eşiği altında kalanlar sessizce kaybolmasın
    ek = f" · belirsiz {n_bel} (güven < {sorgu_paket.GUVEN_ESIGI})" if n_bel else ""
    if not bul:
        return "sorgu: kayıtlı bulgu yok" + ek
    sayi = {o: sum(1 for b in bul if b.get("onem") == o) for o in sorgu_paket.ONEMLER}
    ozet = " · ".join(f"{o} {n}" for o, n in sayi.items() if n)
    return f"sorgu: {len(bul)} bulgu · {ozet}{ek}"


def paket_metni(ayar: Ayar, h: Harita, ajan: bool = False) -> str:
    metin = sorgu_paket.paket(ayar, h, oku(ayar).get("bulgular") or None)
    return sorgu_paket.ajan_istemi(metin) if ajan else metin


def bulgu_kaydet(ayar: Ayar, ajan_ciktisi: str, ikinci_tur: str | None = None) -> str:
    """Ajan çıktısını süz; kabul edilenleri kayda ekle. Sıfır bulguda `yeniden bak` uyarısı (bir kez)."""
    ham = sorgu_paket.bulgulari_oku(ajan_ciktisi)
    ikinci = sorgu_paket.bulgulari_oku(ikinci_tur) if ikinci_tur is not None else None
    s = sorgu_paket.incele(ayar, ham, ikinci)
    from .sorgu_uygula import bulgu_no

    veri = oku(ayar)
    var = {bulgu_no(b) for b in veri.setdefault("bulgular", [])}
    yeni = [b for b in s["bulgular"] if bulgu_no(b) not in var]  # MOT-SRG-5: aynı bulgu ikinci kez kayda girmez
    veri["bulgular"].extend(yeni)
    if yeni:
        yaz(ayar, veri)
    zaten = len(s["bulgular"]) - len(yeni)
    satir = [f"kabul {len(s['bulgular'])} · düşen {len(s['dusen'])}" + (f" · zaten kayıtlı {zaten}" if zaten else "")]
    satir += [f"- düştü: {d['ozet'][:60]} ({d['neden']})" for d in s["dusen"]]
    from . import varsayim

    try:  # MOT-SRG-11b: varsayım merceği bulgusu varsayım kaydına düşer (tekil)
        v_yeni, v_zaten = varsayim.mercekten(ayar, s["bulgular"])
    except varsayim.VarsayimHatasi as e:
        satir.append(f"varsayım kaydı yazılamadı: {e}")
    else:
        if v_yeni or v_zaten:
            satir.append(
                f"varsayım kaydı: yeni {len(v_yeni)}" + (f" ({', '.join(v.id for v in v_yeni)})" if v_yeni else "")
                + (f" · zaten kayıtlı {len(v_zaten)}" if v_zaten else "") + " · sına: yh varsayim sonuc V-NNNN …"
            )
    if s["yeniden_bak"]:
        satir.append("YENİDEN BAK: sıfır bulgu; bir kez daha incele, çıktıyı `--ikinci` ile ver")
    return "\n".join(satir)


PAKET_DOSYA = "sorgu_paket.md"  # zincirde paket adımının istemi (MOT-BAS-26d)
AJAN_DOSYA = "sorgu_ajan.md"  # zincirde bulgu adımının okuduğu ajan çıktısı


def _durum_yolu(ayar: Ayar, ad: str) -> str:
    return (ayar.durum_dizini / ad).relative_to(ayar.kok).as_posix()


def zincir_paketi(ayar: Ayar, h: Harita) -> str:
    """Zincirde paket adımı: ajan istemi `_durum/sorgu_paket.md`; bulgu adımı çıktıyı `_durum/sorgu_ajan.md`den okur."""
    metin = paket_metni(ayar, h, True)
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    (ayar.durum_dizini / PAKET_DOSYA).write_text(metin + "\n", encoding="utf-8", newline="\n")
    yol, cikti = _durum_yolu(ayar, PAKET_DOSYA), _durum_yolu(ayar, AJAN_DOSYA)
    return f"sorgu paketi: {yol} · istemi yanıtla, JSON çıktıyı {cikti} dosyasına yaz, sonra: yh sorgula bulgu --tur\n\n{metin}"


def zincir_bulgusu(ayar: Ayar, ikinci: str | None = None) -> str:
    """Zincirde bulgu adımı: `_durum/sorgu_ajan.md` ajan çıktısını süzüp kaydeder."""
    dosya = ayar.durum_dizini / AJAN_DOSYA
    if not dosya.is_file():
        raise YhHata(
            f"sorgula bulgu --tur: {_durum_yolu(ayar, AJAN_DOSYA)} yok; önce {_durum_yolu(ayar, PAKET_DOSYA)} istemini yanıtla,"
            " JSON çıktıyı oraya yaz (bulgu yoksa [])"
        )
    return bulgu_kaydet(ayar, dosya.read_text(encoding="utf-8"), ikinci)


def _duzen_kaydi(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Projenin sorgu kaydı, düzen (L / M / N) bulguları taze taranmış; cevaplılar cevabını korur. Diske yazmaz."""
    from . import bilgi, sorgu_tara, sorgu_uygula

    kararlar = bilgi.kararlar(ayar)
    yeni = [
        {**b, "mercek": "motor"}
        for f in sorgu_tara.DUZEN_FONKSIYONLARI
        for b in f(ayar, h, kararlar)
        if sorgu_paket.kanit_gecerli(ayar, b["kanit"])
    ]
    veri = oku(ayar)
    eski = veri.get("bulgular", [])
    sorgu_uygula.durumu_tasi(eski, yeni)
    veri["bulgular"] = [b for b in eski if b.get("mercek") != "motor" or b.get("gecis") not in sorgu_uygula.DUZEN] + yeni
    return veri


def _duzen_projeleri(ayar: Ayar) -> tuple[list[tuple[str, Ayar]], list[str]]:
    """[(önek, ayar)]: bu proje (önek boş) ve yh kurulu motorlar; ikinci değer atlananların satırları."""
    projeler: list[tuple[str, Ayar]] = [("", ayar)]
    atlanan: list[str] = []
    gorulen = {ayar.kok.resolve()}
    for m in motorlar(ayar):
        if m.kok.resolve() in gorulen:
            continue
        gorulen.add(m.kok.resolve())
        if not (m.kok / AYAR_ADI).is_file():
            atlanan.append(f"  atlandı {m.ad}: " + ("yh kurulu değil (/yh-kur)" if m.kok.is_dir() else "klasör yok"))
            continue
        try:
            projeler.append((m.ad, yukle(m.kok)))
        except (OSError, YhHata, ValueError) as e:
            atlanan.append(f"  atlandı {m.ad}: ayar okunamadı: {e}")
    return projeler, atlanan


def _duzen_cevapla(ayar: Ayar, cevaplar: list[str]) -> list[str]:
    """`[proje:]S-xxxxxx=cevap`: cevap, bulgunun ait olduğu projede uygulanır (motor listesi dışına yazılmaz, K-0283)."""
    from . import sorgu_uygula
    from .proje import hedef_motor

    kayitlar: dict[str, tuple[Ayar, dict[str, Any]]] = {}
    satir: list[str] = []
    for c in cevaplar:
        hedef, _, metin = c.partition("=")
        ad, _, no = hedef.strip().rpartition(":")
        m = hedef_motor(ayar, ad) if ad else None
        onek = m.ad if m else ""
        if onek not in kayitlar:
            oa = yukle(m.kok) if m else ayar
            kayitlar[onek] = (oa, _duzen_kaydi(oa, Harita.yukle(oa)))
        oa, veri = kayitlar[onek]
        sonuc = sorgu_uygula.cevapla(oa, Harita.yukle(oa), veri["bulgular"], no, metin)
        yaz(oa, veri)  # her cevaptan sonra: sonraki cevap hata verirse uygulanan kaybolmasın
        satir.append(f"{onek}:{sonuc}" if onek else sonuc)
    return satir


def duzen(ayar: Ayar, tum: bool = False, cevaplar: list[str] | None = None) -> str:
    """Düzen turu (MOT-DZN-5a): L / M / N taraması, tek soru listesi; `tum` ile motorlar da taranır.

    Tarama hiçbir projeye yazmaz; kayıt yalnız cevap uygulanan projede güncellenir.
    """
    from . import sorgu_uygula

    satir = _duzen_cevapla(ayar, cevaplar) if cevaplar else []
    projeler, atlanan = _duzen_projeleri(ayar) if tum else ([("", ayar)], [])
    sorular: list[dict[str, Any]] = []
    sayim: list[str] = []
    acik_toplam = 0
    for onek, oa in projeler:
        oa = dataclasses.replace(oa, salt_okuma=True)
        try:
            veri = _duzen_kaydi(oa, Harita.yukle(oa))
        except (OSError, YhHata, ValueError) as e:
            if not onek:
                raise
            atlanan.append(f"  atlandı {onek}: harita okunamadı: {e}")
            continue
        acik = [b for b in veri["bulgular"] if b.get("gecis") in sorgu_uygula.DUZEN and b.get("durum") is None]
        acik_toplam += len(acik)
        sayim.append(f"{onek or ayar.ad} {len(acik)}")
        for s in sorgu_uygula.sorular(acik):
            sorular.append({**s, "no": f"{onek}:{s['no']}" if onek else s["no"]})
    sorular.sort(key=lambda s: -s["puan"])  # kararlı: eşit puanda bu proje önde
    secilen = sorular[: sorgu_uygula.EN_COK_SORU]
    satir.append(f"düzen turu: {acik_toplam} açık bulgu ({' · '.join(sayim)})")
    satir += atlanan
    if not secilen:
        return "\n".join(satir)
    for s in secilen:
        satir.append(f"  {s['no']} [{s['puan']}] {s['soru']}\n    önerili: {s['oneri']}")
    if acik_toplam > len(secilen):
        satir.append(f"  … {acik_toplam - len(secilen)} bulgu daha sırada (cevaplayınca gelir)")
    bayrak = " --tum" if tum else ""
    satir.append(
        f'cevap: yh sorgula duzen{bayrak} --cevap "[proje:]S-xxxxxx=tasi[:[proje:]ALAN]|sirala|havuz|öneri|koru|atla"'
        " (kişi karar verir)"
    )
    return "\n".join(satir)


def calistir(
    ayar: Ayar,
    h: Harita,
    eylem: str,
    *,
    ajan: bool = False,
    girdi: str = "",
    ikinci: str | None = None,
    cevaplar: list[str] | None = None,
    tur: str | None = None,
    tum: bool = False,
) -> str:
    """`tur` (yarım hat kurulum düğümü, MOT-BAS-26d): zincir kipi. tara yarım modunu da çalıştırır, paket istemi dosyaya
    yazar, bulgu dosyadan okur, uygula anlam sorularını tek onay turuna erteler."""
    if eylem in ENGELLI:
        return f"sorgula {eylem}: henüz yok ({ENGELLI[eylem]})"
    if eylem == "tara":
        from . import sorgu_tara, sorgu_yarim

        metin = sorgu_tara.calistir(ayar, h)[1]
        if tur and sorgu_yarim.agac_var(ayar):
            metin += "\n" + sorgu_yarim.calistir(ayar)
        return metin
    if eylem == "yarim":
        from . import sorgu_yarim

        # K-0168: tek giriş `yh yarim mimari / backend / yapi` (yarım hat sırası); bu komut takma ad, sonuç sorgu kaydına
        return sorgu_yarim.calistir(ayar) + (
            "\nNot: aynı denetimin ana girişi `yh yarim mimari` → `backend` → `yapi` (yarım hat); bu komut takma addır, "
            "bulguları sorgu kaydına yazar. Zincirde `yh sorgula tara --tur` bunu kendiliğinden çalıştırır."
        )
    if eylem == "uygula":
        from . import sorgu_uygula

        return sorgu_uygula.calistir(ayar, h, cevaplar, tur)
    if eylem == "duzen":
        return duzen(ayar, tum, cevaplar)
    if eylem == "paket":
        return zincir_paketi(ayar, h) if tur else paket_metni(ayar, h, ajan)
    if eylem == "bulgu":
        return zincir_bulgusu(ayar, ikinci) if tur and not girdi else bulgu_kaydet(ayar, girdi, ikinci)
    return durum(ayar)

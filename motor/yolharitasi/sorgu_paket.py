"""Sorgu anlam paketi ve mercekler (MOT-SRG-1c, F-0009): motor ≤ 4 KB paket verir, alt ajan üç mercekle bakar.

Kanıtsız bulgu düşer; sıfır bulguda bir kez yeniden bakılır. Bu modül yalnız paket kurar ve ajan çıktısını süzer;
tarama (A–I geçişleri) MOT-SRG-1b'nin işidir, buraya `bulgular` listesi olarak girer.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import bilgi
from .ayar import Ayar
from .bicim import BITMIS
from .harita import Harita

SINIR = 4096  # bayt (UTF-8)
YUK_SAYISI = 8
ONEMLER = ("KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK")
GUVEN_ESIGI = 80  # MOT-DVR-14a: altındaki ajan bulgusu sorun açmaz, belirsiz listesine gider
MERCEKLER = {
    "amac": "Amaç ↔ karar: karar ya da madde proje amacına hizmet ediyor mu? Amaçla çelişen ya da amaca bağlanmayan var mı?",
    "on-olum": "Ön-ölüm: proje 6 ay sonra battı. Bu kararlardan hangisi en olası sebep? Neden?",
    "varsayim": "Varsayım saldırısı: yük taşıyan kararın dayandığı doğrulanmamış varsayım hangisi? En ucuz test nedir?",
}
# süzgeçten geçen mercekler: ajan merceklerine ek olarak `/yh-soru` teşhis bulgusu (MOT-SRG-20; kanıt olaylar.jsonl satırı)
SUZGEC_MERCEKLERI = (*MERCEKLER, "teshis")
GUNLUK = "olaylar.jsonl"  # çıplak `olaylar.jsonl:<satır>` kanıtı durum dizinindeki canlı günlüğe çözülür
_KANIT = re.compile(r"^(?P<yol>[^:\n]+?):(?P<satir>\d+)$")
_KARAR_ID = re.compile(r"\bK-\d+\b")
_YAN_CUMLE = re.compile(r"[.;()\n]")


def yerine_gecilen(kararlar: list[bilgi.Karar]) -> set[str]:
    """Başka bir kararın cevabında 'yerine' ile anılan kararlar ("K-0067'nin yerine", "(yerine K-0001)"): artık yük taşımaz."""
    eski: set[str] = set()
    for k in kararlar:
        for parca in _YAN_CUMLE.split(k.cevap):
            if "yerine" in parca:
                eski.update(x for x in _KARAR_ID.findall(parca) if x != k.id)
    return eski


def _ardillar(ters: dict[str, list[str]], kimlik: str) -> int:
    gorulen: set[str] = set()
    yigin = list(ters.get(kimlik, []))
    while yigin:
        x = yigin.pop()
        if x not in gorulen:
            gorulen.add(x)
            yigin.extend(ters.get(x, []))
    return len(gorulen)


def yuk_tasiyan(ayar: Ayar, h: Harita, sayi: int = YUK_SAYISI) -> list[dict[str, Any]]:
    """Yük taşıyan seçim: kendisine en çok iş bağlı açık maddeler + en çok anılan kararlar. Her biri {tur, id, metin, puan}."""
    from . import sorgu_tara  # tembel: sorgu_tara bu modülü içe alır

    ters = h.ters_bagimli()
    adaylar: list[dict[str, Any]] = []
    for m in h.maddeler.values():
        if h.etkin(m) in BITMIS or not m.yaprak or sorgu_tara.hat_yarim(m, h):
            continue
        puan = _ardillar(ters, m.id)
        if puan:
            adaylar.append({"tur": "madde", "id": m.kod, "metin": m.baslik, "puan": puan})
    tum_metin = "\n".join("\n".join(n.satirlar) for n in h.notlar)
    kararlar = bilgi.kararlar(ayar)
    eski = yerine_gecilen(kararlar)
    for k in kararlar:
        if k.id in eski:
            continue
        puan = tum_metin.count(k.id) + (2 if k.kapsam in ("proje", "hepsi") else 0)
        adaylar.append({"tur": "karar", "id": k.id, "metin": f"{k.soru} → {k.cevap}", "puan": puan})
    adaylar.extend(sorgu_tara.proje_kararlari(ayar))
    adaylar.sort(key=lambda a: (-a["puan"], a["id"]))
    return adaylar[:sayi]


def _kes(metin: str, sinir: int) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= sinir else metin[: sinir - 1].rstrip() + "…"


def _bayt(metin: str) -> int:
    return len(metin.encode("utf-8"))


def _acik_bulgu(h: Harita, b: dict[str, Any]) -> bool:
    """Bulgu pakete girer mi (MOT-BAS-165, K-0399): cevapsızsa ya da düzeltme maddesi hâlâ açıksa. Cevaplanmış, işi
    bitmiş bulgu bayattır; pakete girerse ajana eski KRİTİK'i güncel diye gösterir."""
    if b.get("durum") is None:
        return True
    m = h.maddeler.get(str(b.get("madde", "")).lower())
    return m is not None and h.etkin(m) not in BITMIS


def paket(ayar: Ayar, h: Harita, bulgular: list[dict[str, Any]] | None = None) -> str:
    """≤ 4 KB anlam paketi: amaç, yük taşıyan seçim, motor bulguları (önemli önce), mercekler. Sığmazsa düşük öncelik atılır."""
    ham_amac = str(ayar.ham.get("proje", {}).get("amac", "") or "(amaç yazılmamış)")
    amac = _kes(ham_amac, 700)
    yuk = yuk_tasiyan(ayar, h)
    sira = {o: i for i, o in enumerate(ONEMLER)}
    guncel = [b for b in bulgular or [] if kanit_dosyasi_var(ayar, str(b.get("kanit", ""))) and _acik_bulgu(h, b)]
    bul = sorted(guncel, key=lambda b: sira.get(str(b.get("onem")), 9))
    merceker = "\n".join(f"- {ad}: {m}" for ad, m in MERCEKLER.items())

    def kur(n_yuk: int, n_bul: int, kesim: int) -> str:
        parcalar = [f"## Amaç\n{amac}"]
        if ayar.kod_kok.resolve() != ayar.kok.resolve():
            parcalar.append(f"## Kod kökü\n{ayar.kod_kok.as_posix()}\nKod burada; kanıt yolu bu köke göreli yazılır.")
        parcalar.append(
            "## Yük taşıyan seçim\n" + "\n".join(f"- {a['id']} ({a['tur']}): {_kes(a['metin'], kesim)}" for a in yuk[:n_yuk])
        )
        parcalar.append(
            "## Motor bulguları\n"
            + (
                "\n".join(
                    f"- [{b.get('onem', '?')}] {b.get('id', '')} {_kes(str(b.get('ozet', '')), kesim)} ({b.get('kanit', '')})"
                    for b in bul[:n_bul]
                )
                or "(yok)"
            )
        )
        parcalar.append(f"## Mercekler\n{merceker}")
        return "\n\n".join(parcalar) + "\n"

    for kesim in (160, 100, 60):
        n_yuk, n_bul = len(yuk), len(bul)
        while True:
            metin = kur(n_yuk, n_bul, kesim)
            if _bayt(metin) <= SINIR or (n_yuk == 0 and n_bul == 0):
                break
            if n_bul >= n_yuk and n_bul > 0:
                n_bul -= 1
            elif n_yuk > 0:
                n_yuk -= 1
            else:
                n_bul -= 1
        if _bayt(metin) <= SINIR:
            return metin
    return metin.encode("utf-8")[:SINIR].decode("utf-8", errors="ignore")


def ajan_istemi(paket_metni: str) -> str:
    """Alt ajana verilen istem: salt okuma, paketle sınırlı bilgi (bilgi asimetrisi), JSON liste çıktısı."""
    return (
        "Sen bağımsız bir denetçisin. Yalnız aşağıdaki paketi bil; projeyi sana savunan yok.\n"
        "Üç mercekle (amac, on-olum, varsayim) yanlış kararı ve yanıltıcı belgeyi ara. Dosya yazma, soru sorma.\n"
        'Çıktı yalnız JSON liste: [{"mercek": "...", "onem": "KRİTİK|YÜKSEK|ORTA|DÜŞÜK", "ozet": "...", '
        '"kanit": "dosya:satır", "oneri": "...", "guven": 0}]. Kanıtı (dosya:satır) olmayan bulgu atılır. Bulgu yoksa [].\n'
        f"guven: bulgunun gerçek olduğuna güvenin, 0–100 sayı; {GUVEN_ESIGI} altı sorun açmaz, belirsiz listesine gider.\n\n"
        + paket_metni
    )


def bulgulari_oku(cikti: str) -> list[dict[str, Any]]:
    """Ajan çıktısından JSON listeyi ayıkla (çit ya da önsöz olabilir). Okunamazsa boş liste."""
    bas, son = cikti.find("["), cikti.rfind("]")
    if bas < 0 or son < bas:
        return []
    try:
        veri = json.loads(cikti[bas : son + 1])
    except ValueError:
        return []
    return [b for b in veri if isinstance(b, dict)] if isinstance(veri, list) else []


def _kanit_yollari(ayar: Ayar, yol_yazi: str) -> list[Path]:
    """Kanıt yolunun kasa ve kod kökündeki var olan karşılıkları (EKO-CKR-19); köklerin dışına çıkan yol sayılmaz.

    Hiçbirinde olmayan çıplak `olaylar.jsonl` durum dizinindeki günlüktür (teşhis özeti kısa yazar)."""
    kokler = list(dict.fromkeys((ayar.kok.resolve(), ayar.kod_kok.resolve())))
    adaylar = [(kok / yol_yazi).resolve() for kok in kokler]
    if yol_yazi == GUNLUK and not any(y.is_file() for y in adaylar):
        adaylar = [(ayar.durum_dizini / GUNLUK).resolve()]
    return [y for y in dict.fromkeys(adaylar) if y.is_file() and any(y.is_relative_to(k) for k in kokler)]


def kanit_gecerli(ayar: Ayar, kanit: str) -> bool:
    """`dosya:satır`: dosya kasada ya da kod kökünde var ve satır dosyada var."""
    e = _KANIT.match(kanit.strip())
    if e is None:
        return False
    satir = int(e["satir"])
    for yol in _kanit_yollari(ayar, e["yol"].strip()):
        try:
            n = len(yol.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeDecodeError):
            continue
        if 1 <= satir <= n:
            return True
    return False


def kanit_dosyasi_var(ayar: Ayar, kanit: str) -> bool:
    """Bayat bulgu süzgeci (MOT-SRG-2): kanıt `dosya[:satır]` kasada ya da kod kökünde hâlâ var mı? Silinmiş / taşınmışsa yok."""
    yazi = kanit.strip()
    e = _KANIT.match(yazi)
    yol_yazi = (e["yol"] if e else yazi).strip()
    return bool(yol_yazi) and bool(_kanit_yollari(ayar, yol_yazi))


def suz(ayar: Ayar, ham: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], str]]]:
    """Kanıtsız / geçersiz bulgu düşer. (kabul, [(düşen, neden)])."""
    kabul: list[dict[str, Any]] = []
    dusen: list[tuple[dict[str, Any], str]] = []
    for b in ham:
        if str(b.get("mercek")) not in SUZGEC_MERCEKLERI:
            dusen.append((b, "mercek geçersiz"))
        elif str(b.get("onem")) not in ONEMLER:
            dusen.append((b, "önem geçersiz"))
        elif not str(b.get("ozet", "")).strip():
            dusen.append((b, "özet boş"))
        elif not kanit_gecerli(ayar, str(b.get("kanit", ""))):
            dusen.append((b, "kanıt yok ya da dosya:satır bulunamadı"))
        else:
            kabul.append(b)
    return kabul, dusen


def guvenli_mi(b: dict[str, Any]) -> bool:
    """`guven` 0–100 ve eşik üstü. Alan hiç yoksa geçer (eski çıktı, teşhis bulgusu); okunamayan değer geçmez."""
    if "guven" not in b:
        return True
    g = b["guven"]
    return isinstance(g, int | float) and not isinstance(g, bool) and GUVEN_ESIGI <= g <= 100


def _belirsiz_yaz(ayar: Ayar, kabul: list[dict[str, Any]], belirsiz: list[dict[str, Any]]) -> None:
    """`_durum/sorgu.json` `belirsiz` listesi: tekil ekle; sonradan güvenle kabul edilen listeden çıkar."""
    from . import sorgu  # tembel: sorgu bu modülü içe alır
    from .sorgu_uygula import bulgu_no

    veri = sorgu.oku(ayar)
    eski = veri.get("belirsiz", [])
    atla = {bulgu_no(b) for b in kabul}
    liste = [b for no, b in {bulgu_no(b): b for b in [*eski, *belirsiz]}.items() if no not in atla]
    if liste != eski:
        veri["belirsiz"] = liste
        sorgu.yaz(ayar, veri)


def incele(ayar: Ayar, ham: list[dict[str, Any]], ikinci_tur: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Ajan bulgularını süz. Güveni eşik altı olan kabul edilmez, `belirsiz` listesine yazılır. Süzülmüş sıfır bulgu
    (belirsiz de yok) ve ikinci tur verilmemişse `yeniden_bak` işareti döner (bir kez)."""

    def ayir(liste: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[tuple[dict[str, Any], str]]]:
        gecen, d = suz(ayar, liste)
        return [b for b in gecen if guvenli_mi(b)], [b for b in gecen if not guvenli_mi(b)], d

    kabul, belirsiz, dusen = ayir(ham)
    yeniden = False
    if not kabul:
        if ikinci_tur is None:
            yeniden = not belirsiz
        else:
            kabul, b2, d2 = ayir(ikinci_tur)
            belirsiz += b2
            dusen += d2
    _belirsiz_yaz(ayar, kabul, belirsiz)
    dusen += [(b, f"güven {b.get('guven')} (eşik {GUVEN_ESIGI}): belirsiz listesine") for b in belirsiz]
    return {
        "bulgular": kabul,
        "belirsiz": belirsiz,
        "dusen": [{"ozet": b.get("ozet", ""), "neden": n} for b, n in dusen],
        "yeniden_bak": yeniden,
    }

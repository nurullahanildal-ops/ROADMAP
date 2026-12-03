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


def paket(ayar: Ayar, h: Harita, bulgular: list[dict[str, Any]] | None = None) -> str:
    """≤ 4 KB anlam paketi: amaç, yük taşıyan seçim, motor bulguları (önemli önce), mercekler. Sığmazsa düşük öncelik atılır."""
    ham_amac = str(ayar.ham.get("proje", {}).get("amac", "") or "(amaç yazılmamış)")
    amac = _kes(ham_amac, 700)
    yuk = yuk_tasiyan(ayar, h)
    sira = {o: i for i, o in enumerate(ONEMLER)}
    guncel = [b for b in bulgular or [] if kanit_dosyasi_var(ayar, str(b.get("kanit", "")))]  # bayat bulgu düşer
    bul = sorted(guncel, key=lambda b: sira.get(str(b.get("onem")), 9))
    merceker = "\n".join(f"- {ad}: {m}" for ad, m in MERCEKLER.items())

    def kur(n_yuk: int, n_bul: int, kesim: int) -> str:
        parcalar = [f"## Amaç\n{amac}"]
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
        '"kanit": "dosya:satır", "oneri": "..."}]. Kanıtı (dosya:satır) olmayan bulgu atılır. Bulgu yoksa [].\n\n' + paket_metni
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


def _kanit_yolu(ayar: Ayar, yol_yazi: str) -> Path:
    """Kanıt yolu kasa kökünden; kökte olmayan çıplak `olaylar.jsonl` durum dizinindeki günlüktür (teşhis özeti kısa yazar)."""
    yol = (ayar.kok / yol_yazi).resolve()
    if yol_yazi == GUNLUK and not yol.is_file():
        return (ayar.durum_dizini / GUNLUK).resolve()
    return yol


def kanit_gecerli(ayar: Ayar, kanit: str) -> bool:
    """`dosya:satır`: dosya kasa içinde var ve satır dosyada var."""
    e = _KANIT.match(kanit.strip())
    if e is None:
        return False
    yol = _kanit_yolu(ayar, e["yol"].strip())
    try:
        yol.relative_to(ayar.kok.resolve())
    except ValueError:
        return False
    if not yol.is_file():
        return False
    satir = int(e["satir"])
    try:
        n = len(yol.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeDecodeError):
        return False
    return 1 <= satir <= n


def kanit_dosyasi_var(ayar: Ayar, kanit: str) -> bool:
    """Bayat bulgu süzgeci (MOT-SRG-2): kanıt `dosya[:satır]` kasa içinde hâlâ var mı? Dosya silinmiş / taşınmışsa False."""
    yazi = kanit.strip()
    e = _KANIT.match(yazi)
    yol_yazi = (e["yol"] if e else yazi).strip()
    if not yol_yazi:
        return False
    yol = _kanit_yolu(ayar, yol_yazi)
    try:
        yol.relative_to(ayar.kok.resolve())
    except ValueError:
        return False
    return yol.is_file()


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


def incele(ayar: Ayar, ham: list[dict[str, Any]], ikinci_tur: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Ajan bulgularını süz. Süzülmüş sıfır bulgu ve ikinci tur verilmemişse `yeniden_bak` işareti döner (bir kez)."""
    kabul, dusen = suz(ayar, ham)
    yeniden = False
    if not kabul:
        if ikinci_tur is None:
            yeniden = True
        else:
            kabul, d2 = suz(ayar, ikinci_tur)
            dusen += d2
    return {"bulgular": kabul, "dusen": [{"ozet": b.get("ozet", ""), "neden": n} for b, n in dusen], "yeniden_bak": yeniden}

"""Çok proje (F-0062, MOT-PRJ-1a): sürücü ayarındaki `[[motor]]` listesi ve `yh proje liste`.

Her motor için: yh kurulu mu, ilerleme yüzdesi, imleç, yarım iş, açık soru. Motorun haritası salt okunur yüklenir;
bu komut hiçbir motora yazmaz.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any

from .ayar import AYAR_ADI, Ayar, Motor, motorlar, yukle
from .hata import YhHata


def durum(m: Motor) -> dict[str, Any]:
    """Tek motorun özeti. Kök yoksa ya da yh kurulu değilse yalnız o bilgi döner."""
    d: dict[str, Any] = {"ad": m.ad, "kok": str(m.kok), "takma": list(m.takma), "kurulu": False}
    if not m.kok.is_dir():
        d["hata"] = "klasör yok"
        return d
    if not (m.kok / AYAR_ADI).is_file():
        d["hata"] = "yh kurulu değil (/yh-kur)"
        return d
    from .gorunum import sayilar
    from .harita import Harita
    from .sira import imlec

    try:
        oa = dataclasses.replace(yukle(m.kok), salt_okuma=True)
        h = Harita.yukle(oa)
    except (OSError, YhHata, ValueError) as e:
        d["hata"] = f"harita okunamadı: {e}"
        return d
    s = sayilar(h)
    yarim = [x for x in h.maddeler.values() if x.kutu == "/" and x.yaprak]
    im = imlec(h)
    d.update(
        kurulu=True,
        yuzde=100 * s["biten"] // s["toplam"] if s["toplam"] else 0,
        biten=s["biten"],
        toplam=s["toplam"],
        imlec=im.kod if im else None,
        imlec_baslik=im.baslik[:60] if im else "",
        yarim=[x.kod for x in yarim],
        soru=s["soru"],
    )
    return d


def liste(ayar: Ayar) -> list[dict[str, Any]]:
    return [durum(m) for m in motorlar(ayar)]


def satir(d: dict[str, Any]) -> str:
    ad = d["ad"] + (f" ({', '.join(d['takma'])})" if d.get("takma") else "")
    if not d["kurulu"]:
        return f"{ad} · {d.get('hata', 'yh kurulu değil')} · {d['kok']}"
    parca = [f"%{d['yuzde']} ({d['biten']} / {d['toplam']})"]
    parca.append(f"imleç {d['imlec']} {d['imlec_baslik']}".rstrip() if d["imlec"] else "imleç yok")
    parca.append(f"yarım {', '.join(d['yarim'])}" if d["yarim"] else "yarım yok")
    parca.append(f"{d['soru']} açık soru")
    return f"{ad} · {' · '.join(parca)}"


def metin(ayar: Ayar) -> str:
    ds = liste(ayar)
    if not ds:
        return 'motor yok: sürücü ayarına [[motor]] ad = "…" kok = "…" ekle'
    return "\n".join(satir(d) for d in ds)


def json_metin(ayar: Ayar) -> str:
    return json.dumps(liste(ayar), ensure_ascii=False, indent=2)


# --- MOT-PRJ-2a: metinden hedef motoru bulma -------------------------------------------------------------------

# Ad ya da takmaya eklenebilecek Türkçe ekler (kaynaştırma harfi dahil). Kök + en çok üç ek kabul edilir; böylece
# "Modelleyiciye", "Modelleyici'nin", "modeldeki" eşleşir, "modelleme" (ek değil) eşleşmez.
_EK_METNI = (
    "y n s a e ı i u ü ya ye na ne da de ta te nda nde dan den tan ten ndan nden"
    " ın in un ün nın nin nun nün la le yla yle ki ca ce lar ler"
)
_EKLER = tuple(sorted(set(_EK_METNI.split()), key=len, reverse=True))


def _kucuk(s: str) -> str:
    """Türkçe küçük harf: İ → i, I → ı, sonra casefold."""
    return s.replace("İ", "i").replace("I", "ı").casefold()


def _sozcukler(s: str) -> list[str]:
    import re

    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", _kucuk(s))


def _ek_mi(kalan: str, derinlik: int = 3) -> bool:
    if not kalan:
        return True
    if derinlik == 0:
        return False
    return any(kalan.startswith(e) and _ek_mi(kalan[len(e) :], derinlik - 1) for e in _EKLER)


def _sozcuk_uyar(sozcuk: str, ad: str, son: bool) -> bool:
    """Sözcük adı karşılıyor mu: tam eşit ya da (son sözcükse) ad + kesme işareti / Türkçe ek."""
    if sozcuk == ad:
        return True
    if not son or not sozcuk.startswith(ad):
        return False
    kalan = sozcuk[len(ad) :]
    if kalan[:1] in ("'", "’"):
        return True
    return _ek_mi(kalan)


def _gecer_mi(sozcukler: list[str], ad: str) -> bool:
    parca = _sozcukler(ad)
    if not parca:
        return False
    n = len(parca)
    return any(all(_sozcuk_uyar(sozcukler[i + j], parca[j], j == n - 1) for j in range(n)) for i in range(len(sozcukler) - n + 1))


def coz(ayar: Ayar, metin_: str) -> dict[str, Any]:
    """Metinde geçen motoru bul (ad ya da takma, Türkçe ekli olabilir). Hiçbir motora yazmaz.

    Dönen `durum`: `bulundu` (tek motor, yh kurulu) · `kurulu-degil` (tek motor ama yazılamaz: /yh-kur önerisi) ·
    `belirsiz` (birden çok motor geçiyor: `secenek`) · `yok` (hiçbiri geçmiyor: `secenek` bütün motorlar).
    """
    ms = motorlar(ayar)
    sozcukler = _sozcukler(metin_)
    eslesen = [m for m in ms if any(_gecer_mi(sozcukler, a) for a in (m.ad, *m.takma))]
    if not eslesen:
        return {"durum": "yok", "secenek": [m.ad for m in ms]}
    if len(eslesen) > 1:
        return {"durum": "belirsiz", "secenek": [m.ad for m in eslesen]}
    m = eslesen[0]
    d: dict[str, Any] = {"durum": "bulundu", "motor": m.ad, "kok": str(m.kok)}
    if not m.kok.is_dir():
        d.update(durum="kurulu-degil", hata="klasör yok", oneri=f"[[motor]] {m.ad} kökünü düzelt: {m.kok}")
    elif not (m.kok / AYAR_ADI).is_file():
        d.update(durum="kurulu-degil", hata="yh kurulu değil", oneri=f"önce /yh-kur ile kur (kişi onayı): {m.kok}")
    return d


def coz_satir(d: dict[str, Any]) -> str:
    if d["durum"] == "bulundu":
        return f"hedef: {d['motor']} · {d['kok']}"
    if d["durum"] == "kurulu-degil":
        return f"hedef: {d['motor']} · {d['hata']}, yazılmaz · {d['oneri']}"
    if d["durum"] == "belirsiz":
        return "belirsiz: birden çok motor geçiyor, seç: " + " | ".join(d["secenek"])
    if d["secenek"]:
        return "motor bulunamadı; seçenekler: " + " | ".join(d["secenek"])
    return 'motor yok: sürücü ayarına [[motor]] ad = "…" kok = "…" ekle'

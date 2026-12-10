"""Ekip kipinde başka makinenin sorusuna cevap (kişi isteği 2026-12-08): kişi hangi makinedeyse oradan cevaplar.

Kararı yine yalnız sorunun sahibi (`soru_makine::`, MOT-EKP-16) yazar: iki makine aynı kararı ayrı numarayla yazarsa alan
notu çakışır. Öteki makine cevabı `refs/yh/cevap/<sahip>/<madde>` ref'iyle iletir (yalnız yoksa oluşur). Sahip makine
`ekip dinle` turunda okur, `suzgec.cevap` ile uygular, sonra ref'i siler. Ref cevap metni taşır, komut taşımaz.

- Uygulama ref silmeden önce: yarıda kalan tur cevabı kaybetmez. Uygulanan ref'in kimliği olay günlüğündedir, ikinci
  kez uygulanmaz ("Hayır" cevabında madde `[?]` kalır).
- Soru bu arada değiştiyse ya da kapandıysa cevap uygulanmaz, ref silinir.
- Gönderen makine cevabı `_durum/giden_cevap.json`'da tutar: panel aynı soruyu yeniden sormaz.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import ekip, ekip_uzak, olay
from .ayar import Ayar
from .harita import Harita
from .hata import YhHata
from .metin import sade

CEVAP = "refs/yh/cevap/"
GIDEN = "giden_cevap.json"
KAPSAMLAR = ("madde", "alan", "proje", "hepsi")


def giden(ayar: Ayar) -> dict[str, dict[str, str]]:
    """Bu makineden iletilen cevaplar: madde kimliği → {soru, cevap, makine, zaman}."""
    try:
        v = json.loads((ayar.durum_dizini / GIDEN).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: x for k, x in v.items() if isinstance(x, dict)} if isinstance(v, dict) else {}


def _giden_yaz(ayar: Ayar, veri: dict[str, dict[str, str]]) -> None:
    yol: Path = ayar.durum_dizini / GIDEN
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


def gonder(ayar: Ayar, kimlik: str, kod: str, soru: str, cevap: str, hedef: str, kapsam: str, konu: str) -> None:
    """Cevabı sorunun sahibi makineye iletir. İletilemezse `YhHata` (cevap kaybolmuş sayılmaz, kişi yeniden dener)."""
    hedef, kimlik = ekip_uzak._makine(hedef), ekip._kimlik(kimlik)
    onek = f"{CEVAP}{hedef}/"
    if kimlik in ekip_uzak._refler(ayar.kok, onek):
        raise YhHata(f"{kod}: önceki cevabın {hedef} makinesine iletildi, işlenmesi bekleniyor")
    zaman = ekip_uzak._zaman()
    sha = ekip_uzak._commit(ayar.kok, {"soru": soru, "cevap": cevap, "kapsam": kapsam, "konu": konu,
                                       "gonderen": ekip.makine_adi(ayar.kok), "zaman": zaman})
    ref = onek + kimlik
    kod_, cikti, e = ekip._git(ayar.kok, "push", "--quiet", f"--force-with-lease={ref}:", ekip.uzak_adi(ayar.kok), f"{sha}:{ref}")
    # origin iki adrese itiyorsa ayna hatası da sıfırdan farklı döner: okunan adrese ulaştıysa iletilmiştir
    if kod_ != 0 and ekip_uzak._refler(ayar.kok, onek).get(kimlik) != sha:
        raise YhHata(f"{kod}: cevap {hedef} makinesine iletilemedi: {(e or cikti)[:160]}")
    with olay.Kilit(ayar.durum_dizini):
        _giden_yaz(ayar, {**giden(ayar), kimlik: {"soru": soru, "cevap": cevap, "makine": hedef, "zaman": zaman}})
        olay.yaz(ayar.durum_dizini, "ekip_cevap_gonder", id=kimlik, makine=hedef)


def _uygula(ayar: Ayar, kimlik: str, o: dict[str, Any], biz: str) -> str:
    from . import suzgec

    m = Harita.yukle(ayar).maddeler.get(kimlik)
    cevap = str(o.get("cevap") or "").strip()
    if m is None or not cevap:
        return "geçersiz"
    if m.kutu != "?" or str(m.deger("soru_makine") or "") != biz or sade(str(o.get("soru"))) != sade(m.deger("soru") or m.baslik):
        return "soru değişmiş ya da kapanmış"
    kapsam = str(o.get("kapsam"))
    r = suzgec.cevap(ayar, kimlik, cevap, kapsam if kapsam in KAPSAMLAR else "madde", str(o.get("konu") or ""))
    return str(r["karar"])


def al(ayar: Ayar) -> list[str]:
    """`ekip dinle` adımı: bu makineye iletilen cevapları uygular. Döner: görev satırları. Uygulama hatasında (ör. kilit
    meşgul) ref kalır, sonraki tur yeniden dener."""
    biz = ekip.makine_adi(ayar.kok)
    onek = f"{CEVAP}{ekip_uzak._makine(biz)}/"
    satir: list[str] = []
    if refler := ekip_uzak._refler(ayar.kok, onek):
        islenen = {o.get("ref") for o in olay.oku(ayar.durum_dizini) if o.get("olay") == "ekip_cevap_al"}
        for kimlik, o in ekip_uzak._oku(ayar.kok, onek, refler).items():
            sha = refler[kimlik]
            if sha not in islenen:
                try:
                    sonuc = _uygula(ayar, kimlik, o, biz)
                except (YhHata, OSError) as e:
                    satir.append(f"cevap {kimlik} uygulanamadı: {e}"[:200])
                    continue
                olay.yaz(ayar.durum_dizini, "ekip_cevap_al", id=kimlik, ref=sha, gonderen=o.get("gonderen"), sonuc=sonuc)
                satir.append(f"cevap {kimlik} ({o.get('gonderen', '?')}): {sonuc}")
            ref = onek + kimlik
            ekip._git(ayar.kok, "push", "--quiet", f"--force-with-lease={ref}:{sha}", ekip.uzak_adi(ayar.kok), f":{ref}")
    if g := giden(ayar):  # sahibin kararı eşitlemeyle geldi: kayıt düşer (aynı soru ileride yeniden sorulabilir)
        h = Harita.yukle(ayar)
        kalan = {k: v for k, v in g.items() if k in h.maddeler and h.maddeler[k].kutu == "?"}
        if kalan != g:
            with olay.Kilit(ayar.durum_dizini):
                _giden_yaz(ayar, kalan)
    return satir

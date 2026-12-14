"""Ekip kipinde makineden makineye koşu başlatma (K-0323). Kanal GitHub: makineler aynı ağda olmasa da olur.

- `istek_gonder(kok, hedef, kip)`: `refs/yh/istek/<hedef>` ref'ine başlatma isteği iter (yalnız yoksa; atomik).
- `dinle(ayar)`: her makinede görev (dakikada bir) çağırır. Kendine gelen isteği siler (tüketir) ve koşuyu başlatır
  (`kos devret --kip`); koşu zaten sürüyorsa yalnız not düşer. Ardından nabzını (`refs/yh/nabiz/<makine>`: koşu
  çalışıyor mu, kip, zaman, CPU / GPU / RAM ölçümü) durum değişince ya da 10 dakikada bir iter,
  öteki makinelerin nabzını yerel önbelleğe
  (`_durum/ekip_esler.json`) yazar; `[ekip] oto_esitle` açıksa iki makineyi eşitler (`ekip_esit`).
  Öteki makineden iletilen kişi cevaplarını uygular (`ekip_cevap`).
  Panel düğmesi ("Laptopta başlat" / "Ana bilgisayarda başlat") bu önbellekten çizilir.
- `gorev_kur(ayar, onay)`: Windows görevi `yh-ekip-dinle` (dakikada bir, pencere açmadan:
  `conhost --headless python yh.py ekip dinle`).

İstek yalnız kip taşır (`gece` | `kos`); komut taşımaz: uzaktan keyfi komut çalışmaz. Ref biçimi `ekip.py` sahipliğiyle
aynı: boş ağaçlı commit, iletisi JSON.

Kontrol isteği (kokpit Canlı koşu paneli): `refs/yh/kontrol/<hedef>` yalnız `dur` | `duraklat` | `devam` taşır; hedef
`operasyon.uzak_uygula` ile var olan işlemi uygular (`kos dur --kisi`, `yh duraklat`, `yh devam`). Başlatma isteğinden ayrı
ref: eski motor bu ref'i okumaz, "dur" isteğini başlatma sanmaz. Nabız `op` bölümünü (`operasyon.nabiz_ozeti`) taşır.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from . import ekip
from .ayar import Ayar
from .hata import YhHata

ISTEK = "refs/yh/istek/"
KONTROL = "refs/yh/kontrol/"
NABIZ = "refs/yh/nabiz/"
KIPLER = ("gece", "kos")
NABIZ_SN = 600  # boşta: durum değişmese de bu sürede bir nabız itilir
# Aktif koşuda aralık kısa: panel eşin ilerleyişini (adım, ölçüm, ajan) taze görür. Ölçüm (2026-12-09, laptop): ayrıntı
# üretimi ~0,25 sn, yük ~3,5 KB, uzak ref sorgusu ~0,45 sn, sistem yükü ihmal edilir; `ekip dinle` zaten dakikada bir
# ağa çıkar. Tur 60 sn olduğundan 60 sn eşiği titreşimle her ikinci turu atlatırdı: 50 sn seçildi (her tur nabız).
NABIZ_AKTIF_SN = 50
CEVRIMICI_SN = NABIZ_SN + 180  # nabzı bundan yeni makine "açık" sayılır (durum değişmezse nabız NABIZ_SN'de bir gelir)
ESLER = "ekip_esler.json"
SON_NABIZ = "ekip_nabiz.json"
GOREV = "yh-ekip-dinle"


def _zaman() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _commit(kok: Path, veri: dict[str, Any]) -> str:
    ileti = json.dumps({**veri, "no": uuid.uuid4().hex}, ensure_ascii=False)
    return ekip._zorunlu(kok, "commit-tree", ekip._zorunlu(kok, "mktree"), "-m", ileti)


def _refler(kok: Path, onek: str) -> dict[str, str]:
    """Ad → uzaktaki commit (`onek` altındaki ref'ler)."""
    s: dict[str, str] = {}
    for satir in ekip._zorunlu(kok, "ls-remote", ekip.uzak_adi(kok), onek + "*").splitlines():
        sha, _, ref = satir.partition("\t")
        if ref.startswith(onek):
            s[ref[len(onek) :]] = sha
    return s


def _oku(kok: Path, onek: str, refler: dict[str, str]) -> dict[str, dict[str, Any]]:
    eksik = [onek + k for k, sha in refler.items() if ekip._git(kok, "cat-file", "-e", sha)[0] != 0]
    if eksik:
        ekip._zorunlu(kok, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", ekip.uzak_adi(kok), *eksik)
    s: dict[str, dict[str, Any]] = {}
    for ad, sha in refler.items():
        try:
            v = json.loads(ekip._zorunlu(kok, "cat-file", "commit", sha).partition("\n\n")[2])
        except ValueError:
            v = {}
        s[ad] = {**(v if isinstance(v, dict) else {}), "sha": sha}
    return s


def _makine(ad: str) -> str:
    k = ad.strip().lower()
    if not ekip._KIMLIK_RE.fullmatch(k.replace("_", "-")):
        raise YhHata(f"ekip: geçersiz makine adı: {ad!r}")
    return k


def istek_gonder(kok: Path, hedef: str, kip: str = "gece") -> tuple[bool, str]:
    """Hedef makineye başlatma isteği. Döner: (gönderildi mi, kişiye metin). Bekleyen istek varsa üstüne yazılmaz."""
    from . import ekip_kos

    if not ekip_kos.rol(kok):
        return False, "ekip kipi kapalı (yh ekip kip ana|uye)"
    if kip not in KIPLER:
        raise YhHata(f"ekip baslat: kip {kip!r} yok ({' | '.join(KIPLER)})")
    hedef, biz = _makine(hedef), ekip.makine_adi(kok)
    if hedef == biz:
        return False, f"{hedef} bu makine; koşuyu burada başlat (/yh-kos)"
    ref = ISTEK + hedef
    var = _refler(kok, ISTEK)
    if hedef in var:
        o = _oku(kok, ISTEK, {hedef: var[hedef]})[hedef]
        return False, f"{hedef}: bekleyen istek var ({o.get('isteyen', '?')}, {o.get('zaman', '?')}); makine açılınca başlar"
    sha = _commit(kok, {"isteyen": biz, "kip": kip, "zaman": _zaman()})
    kod, cikti, e = ekip._git(kok, "push", "--quiet", f"--force-with-lease={ref}:", ekip.uzak_adi(kok), f"{sha}:{ref}")
    if kod != 0:
        return False, f"{hedef}: istek gönderilemedi: {(e or cikti)[:200]}"
    es = esler(kok).get(hedef)
    ek = "" if es and es.get("acik") else " (makine şu an kapalı görünüyor; açılınca başlar)"
    return True, f"{hedef}: başlatma isteği gönderildi (kip {kip}); makine açıksa ~1 dakikada başlar{ek}"


def kontrol_gonder(kok: Path, hedef: str, eylem: str) -> tuple[bool, str]:
    """Hedef makineye kontrol isteği (`dur` | `duraklat` | `devam`). Bekleyen istek varsa üstüne yazılmaz (çift basış
    ikinci istek açmaz). Döner: (gönderildi mi, kişiye metin)."""
    from . import ekip_kos, operasyon

    if not ekip_kos.rol(kok):
        return False, "ekip kipi kapalı (yh ekip kip ana|uye)"
    if eylem not in operasyon.UZAK_EYLEMLER:
        raise YhHata(f"ekip kontrol: eylem {eylem!r} yok ({' | '.join(operasyon.UZAK_EYLEMLER)})")
    hedef, biz = _makine(hedef), ekip.makine_adi(kok)
    if hedef == biz:
        return False, f"{hedef} bu makine; kontrol burada uygulanır"
    ref = KONTROL + hedef
    var = _refler(kok, KONTROL)
    if hedef in var:
        o = _oku(kok, KONTROL, {hedef: var[hedef]})[hedef]
        return False, f"{hedef}: bekleyen kontrol isteği var ({o.get('eylem', '?')}, {o.get('zaman', '?')}); eş henüz almadı"
    sha = _commit(kok, {"isteyen": biz, "eylem": eylem, "zaman": _zaman()})
    kod, cikti, e = ekip._git(kok, "push", "--quiet", f"--force-with-lease={ref}:", ekip.uzak_adi(kok), f"{sha}:{ref}")
    if kod != 0:
        return False, f"{hedef}: istek gönderilemedi: {(e or cikti)[:200]}"
    return True, f"{hedef}: {eylem} isteği gönderildi; eş ~1 dakikada uygular, sonucu nabzıyla gelir"


def _tuket(kok: Path, ad: str, sha: str, onek: str = ISTEK) -> bool:
    """İsteği siler; yalnız okunan istekse (arada değiştiyse başkası tüketmiş / yenisi gelmiş sayılır)."""
    ref = onek + ad
    return ekip._git(kok, "push", "--quiet", f"--force-with-lease={ref}:{sha}", ekip.uzak_adi(kok), f":{ref}")[0] == 0


def _kosu(ayar: Ayar, canli: Callable[[int], bool]) -> tuple[bool, str]:
    """Bu makinede koşu sürücüsü yaşıyor mu, kipi."""
    from . import olay

    son = next(
        (o for o in reversed(olay.oku(ayar.durum_dizini)) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None
    )
    if son and son.get("olay") == "kos_devret" and canli(int(son.get("pid") or 0)):
        return True, str(son.get("kip") or "gece")
    return False, ""


def _yuruyen(ayar: Ayar, kosu: bool) -> tuple[str, int]:
    """Koşu sürüyorsa yürüyen madde kodu ve adım sayısı (`kos_canli.json`); panel hapı eşte de bunu gösterir."""
    from . import kos

    m = kos.canli_oku(ayar).get("madde") if kosu else None
    return (str(m.get("kod") or ""), int(m.get("adim") or 0)) if isinstance(m, dict) else ("", 0)


def _bekliyor(ayar: Ayar, kosu: bool) -> str:
    """Koşu açık ama iş yürütmüyorsa kısa neden ("limit", "soru", "iş yok"); yürüyorsa "". Öbür makinenin paneli
    boşta duran koşuyu "çalışıyor" göstermesin (2026-12-08)."""
    from . import kos

    c = kos.canli_oku(ayar) if kosu else {}
    asama = c.get("asama")
    if isinstance(asama, dict) and asama.get("ad") == "limit":
        return "limit"
    neden = str(c.get("bekliyor") or "")
    return "" if not neden else "soru" if "soru bekliyor" in neden else "iş yok"


def _nabiz(ayar: Ayar, kosu: bool, kip: str, saat: Callable[[], float]) -> str:
    """Nabzı gerekiyorsa iter: durum (koşu, kip, rol, yürüyen madde) değiştiyse ya da aralık geçtiyse
    (koşu varken `NABIZ_AKTIF_SN`, boşta `NABIZ_SN`).
    Adım sayısı ve ölçüm durum sayılmaz (her turda itilmesin); madde değişince ya da süre dolunca gider."""
    from . import ekip_kos, haritaveri, nabiz, operasyon
    from .eko import koordinator

    kok, biz = ayar.kok, ekip.makine_adi(ayar.kok)
    yol = ayar.durum_dizini / SON_NABIZ
    madde, adim = _yuruyen(ayar, kosu)
    try:
        op: dict[str, Any] | None = operasyon.nabiz_ozeti(ayar, saat)
    except Exception:  # noqa: BLE001  ayrıntı üretilemese de nabız gider (panel "ayrıntı yok" yazar)
        op = None
    durum = {"kosu": kosu, "kip": kip, "rol": ekip_kos.rol(kok), "madde": madde, "bekliyor": _bekliyor(ayar, kosu),
             **({"op": operasyon.nabiz_imzasi(op)} if op else {})}
    try:
        once = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        once = {}
    aralik = NABIZ_AKTIF_SN if kosu else NABIZ_SN
    if once.get("durum") == durum and saat() - float(once.get("saat") or 0) < aralik:
        return ""
    ref = NABIZ + biz
    veri = {k: v for k, v in durum.items() if k != "op"}
    kaynak = koordinator.nabiz_kaynagi(ayar)  # yalnız itilirken okunur; imzaya girmez
    olcum = haritaveri.olcum_al()
    dugum: dict[str, Any] | None = None
    try:  # P21: düğüm nabzı aynı ölçümle; eş makineler `yh dugum durum`da bu makineyi görür
        dugum = nabiz.yaz(ayar, olcum, saat)
    except Exception:  # noqa: BLE001  düğüm nabzı yazılamasa da ekip nabzı gider
        dugum = None
    sha = _commit(kok, {**veri, "adim": adim, "olcum": olcum, "makine": biz, "zaman": _zaman(),
                        **({"op": op} if op else {}), **({"kaynak": kaynak} if kaynak else {}),
                        **({"dugum": dugum} if dugum else {})})
    kod, _, e = ekip._git(kok, "push", "--quiet", "--force", ekip.uzak_adi(ayar.kok), f"{sha}:{ref}")  # yalnız kendi nabız ref'i
    if kod != 0:
        return f"nabız itilemedi: {e[:120]}"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"durum": durum, "saat": saat()}), encoding="utf-8")
    return "nabız"


def _esleri_yaz(ayar: Ayar, saat: Callable[[], float]) -> dict[str, dict[str, Any]]:
    biz = ekip.makine_adi(ayar.kok)
    s: dict[str, dict[str, Any]] = {}
    for ad, v in _oku(ayar.kok, NABIZ, _refler(ayar.kok, NABIZ)).items():
        if ad == biz:
            continue
        try:
            yas = saat() - datetime.fromisoformat(str(v.get("zaman"))).timestamp()
        except ValueError:
            yas = float("inf")
        s[ad] = {
            "makine": ad, "zaman": v.get("zaman"), "kosu": bool(v.get("kosu")), "kip": v.get("kip") or "",
            "rol": v.get("rol") or "", "madde": v.get("madde") or "", "adim": int(v.get("adim") or 0),
            "bekliyor": str(v.get("bekliyor") or ""),
            "olcum": v["olcum"] if isinstance(v.get("olcum"), dict) else None,  # eski motorun nabzında yok
            "op": v["op"] if isinstance(v.get("op"), dict) else None,  # ayrıntı (operasyon.nabiz_ozeti); eski motorda yok
            "acik": yas < CEVRIMICI_SN,
        }
        _dugum_yansit(ayar, ad, v.get("dugum"))
    yol = ayar.durum_dizini / ESLER
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"saat": saat(), "esler": s}, ensure_ascii=False), encoding="utf-8")
    return s


def _dugum_yansit(ayar: Ayar, ad: str, dugum: Any) -> None:
    """P21: eşin nabzındaki düğüm ölçümü `dugumler/<ad>.json`'a (zamanı eşin ölçüm zamanı; eskiyse çevrim dışı görünür).
    Eski motorun nabzında yoktur; ad tutmayan ya da bozuk kayıt yazılmaz."""
    from . import nabiz

    if isinstance(dugum, dict) and dugum.get("makine") == ad:
        with contextlib.suppress(OSError, ValueError):
            nabiz.kaydet(ayar, dugum)


def esler(kok: Path, harita: Path | None = None, saat: Callable[[], float] = time.time) -> dict[str, dict[str, Any]]:
    """Öteki makineler (önbellekten, ağa çıkmaz). `acik` önbellek yaşı da hesaba katılarak yeniden hesaplanır."""
    from .ayar import yukle

    try:
        dizin = (harita or yukle(kok).harita) / "_durum"
        v = json.loads((dizin / ESLER).read_text(encoding="utf-8"))
    except (OSError, ValueError, YhHata):
        return {}
    s: dict[str, dict[str, Any]] = {}
    for ad, e in (v.get("esler") or {}).items():
        try:
            yas = saat() - datetime.fromisoformat(str(e.get("zaman"))).timestamp()
        except ValueError:
            yas = float("inf")
        s[ad] = {**e, "acik": yas < CEVRIMICI_SN}
    return s


def _uzak_dallar(kok: Path) -> str:
    return ekip._git(kok, "for-each-ref", "--format=%(objectname) %(refname)", f"refs/remotes/{ekip.uzak_adi(kok)}/")[1]


def _getir(ayar: Ayar) -> bool:
    """Uzak dalları getirir (ana dal + ekip dalları; ağdaki tek iş budur, GitHub'da ücretsiz). Değişti mi?"""
    once = _uzak_dallar(ayar.kok)
    kod, _, e = ekip._git(ayar.kok, "fetch", "--quiet", "--prune", ekip.uzak_adi(ayar.kok))
    if kod != 0:
        raise YhHata(f"fetch: {e[:120]}")
    return _uzak_dallar(ayar.kok) != once


def _panel_tazele(ayar: Ayar) -> bool:
    """`_durum/harita.json`'u yeniler: panel öteki makinenin bitirdiğini ve koşusunu görür. Kilit meşgulse atlar."""
    from . import haritaveri, olay
    from .harita import Harita

    try:
        with olay.Kilit(ayar.durum_dizini, bekle=5.0):
            return haritaveri.yaz(ayar, Harita.yukle(ayar)) is not None
    except (YhHata, OSError, TimeoutError):
        return False


def _es_ozu(es: dict[str, dict[str, Any]]) -> list[tuple[Any, ...]]:
    return sorted((a, e.get("acik"), e.get("kosu"), e.get("madde"), e.get("adim"), e.get("bekliyor")) for a, e in es.items())


BEKCI_AZAMI = 10000  # `yh kos devret` varsayılanı: kişi durdurana kadar


def _devret(ayar: Ayar, kip: str) -> str:
    from . import kos

    return kos.devret(ayar, azami=BEKCI_AZAMI, kip=kip)


def bekci_acik(ayar: Ayar) -> bool:
    """`ekip dinle` turu bekçilik de yapar mı (`[kos] bekci`, varsayılan açık). Bekçi yalnız gece koşusunu, kişi kararı
    istemeyen çıkıştan sonra (çökme, limit, tur sınırı) ve hazır iş varken yeniden başlatır; kişinin durdurduğu koşu durur."""
    return ayar.ham.get("kos", {}).get("bekci", True) is not False


def dinle(
    ayar: Ayar,
    baslat: Callable[[Ayar, str], str] | None = None,
    canli: Callable[[int], bool] | None = None,
    saat: Callable[[], float] = time.time,
    esitle: Callable[[Ayar], str] | None = None,
    bekci: Callable[[Ayar], str] | None = None,
) -> str:
    """Görevin tek turu. Çıktı tek satır (görev günlüğü). `esitle`: eşitleme turu (varsayılan ayrı süreç). `bekci`:
    sürücü yoksa çağrılır (varsayılan `kos.bekci`; `[kos] bekci = false` kapatır)."""
    from . import ekip_cevap, ekip_esit, ekip_kos, kos, olay

    if not ekip_kos.rol(ayar.kok):
        return "ekip kipi kapalı"
    canli = canli or kos.yasiyor
    biz = ekip.makine_adi(ayar.kok)
    parca: list[str] = []
    try:
        var = _refler(ayar.kok, ISTEK)
        if biz in var:
            o = _oku(ayar.kok, ISTEK, {biz: var[biz]})[biz]
            if _tuket(ayar.kok, biz, var[biz]):
                kip = o.get("kip") if o.get("kip") in KIPLER else "gece"
                if _kosu(ayar, canli)[0]:
                    parca.append(f"istek ({o.get('isteyen', '?')}): koşu zaten sürüyor")
                else:
                    cikti = (baslat or (lambda a, k: kos.devret(a, kip=k)))(ayar, str(kip))
                    parca.append(f"istek ({o.get('isteyen', '?')}): {cikti.splitlines()[0][:160] if cikti else 'başlatıldı'}")
                olay.yaz(ayar.durum_dizini, "ekip_uzak_istek", isteyen=o.get("isteyen"), kip=kip, sonuc=parca[-1][:200])
        kvar = _refler(ayar.kok, KONTROL)
        if biz in kvar:  # panelden kontrol (dur / duraklat / devam): bekçiden önce, durdurulan koşu diriltilmesin
            from . import operasyon

            o = _oku(ayar.kok, KONTROL, {biz: kvar[biz]})[biz]
            if _tuket(ayar.kok, biz, kvar[biz], KONTROL):
                parca.append(operasyon.uzak_uygula(ayar, str(o.get("eylem") or ""), str(o.get("isteyen") or "?"),
                                                   saat, lambda a: (baslat or _devret)(a, "gece")))
        try:
            cevaplar = ekip_cevap.al(ayar)  # öteki makineden iletilen kişi cevapları (bekçiden önce: yeni iş açabilir)
        except Exception as e:  # noqa: BLE001  cevap hatası nabzı ve isteği bozmaz
            cevaplar = [f"cevap hatası: {type(e).__name__}: {e}"[:200]]
        parca += cevaplar
        kosu, kip_s = _kosu(ayar, canli)
        if not kosu and bekci_acik(ayar):  # 2026-12-08: ayrı bekçi görevi yoktu; ölü / limitte duran gece koşusu dirilir
            b = (bekci or (lambda a: kos.bekci(a, azami=BEKCI_AZAMI)))(ayar)
            if b.startswith("BAŞLATILDI"):
                parca.append(f"bekçi: {b.splitlines()[0][:160]}")
                kosu, kip_s = _kosu(ayar, canli)
        if n := _nabiz(ayar, kosu, kip_s, saat):
            parca.append(n)
        es_once = esler(ayar.kok, ayar.harita, saat)
        try:  # önbellekte yazıldığı andaki `acik` (esler() onu şimdiki saate göre yeniden hesaplar)
            ham_once = json.loads((ayar.durum_dizini / ESLER).read_text(encoding="utf-8")).get("esler") or {}
        except (OSError, ValueError, AttributeError):
            ham_once = {}
        es = _esleri_yaz(ayar, saat)
        for ad, es_v in es.items():  # eş bağlandı / bağlantısı kesildi (panel günlüğü)
            if isinstance(ham_once.get(ad), dict) and bool(ham_once[ad].get("acik")) != bool(es_v.get("acik")):
                olay.yaz(ayar.durum_dizini, "ekip_es_degisti", makine=ad, acik=bool(es_v.get("acik")))
        degisti = _getir(ayar) | (_es_ozu(es) != _es_ozu(es_once)) | bool(cevaplar)
        if not kosu and ekip_esit.acik(ayar):
            try:
                esit = (esitle or ekip_esit.arka_baslat)(ayar)
            except Exception as e:  # noqa: BLE001  eşitleme hatası dinleyi (istek, nabız) bozmaz
                esit = f"eşitleme hatası: {type(e).__name__}: {e}"[:200]
            if esit:
                parca.append(esit)
                degisti = True
        if degisti and _panel_tazele(ayar):
            parca.append("panel tazelendi")
        parca.append("eşler: " + (", ".join(f"{a} {'açık' if e['acik'] else 'kapalı'}" for a, e in es.items()) or "yok"))
    except YhHata as e:
        parca.append(f"ağ: {e}"[:200])
    return " · ".join(parca)


def gorev_komutu(kok: Path) -> list[str]:
    """Görevin çalıştıracağı komut. Windows: `conhost --headless python.exe yh.py`: süreç penceresiz (gizli) bir
    konsol alır, `git` / `gh` çocukları da onu paylaşır. `pythonw` konsolsuzdur: eski kodla her çocuk pencere açardı."""
    py = Path(sys.executable)
    if py.name.lower() == "pythonw.exe" and py.with_name("python.exe").is_file():
        py = py.with_name("python.exe")
    yh = Path(__file__).resolve().parents[2] / "yh.py"
    komut = [str(py), str(yh), "--kok", str(kok), "ekip", "dinle"]
    conhost = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "conhost.exe"
    return [str(conhost), "--headless", *komut] if os.name == "nt" and conhost.is_file() else komut


def gorev_kur(ayar: Ayar, onay: bool = False, calistir: Callable[[list[str]], int] | None = None) -> str:
    """Windows görevi `yh-ekip-dinle`: dakikada bir `ekip dinle`. `onay` yoksa yalnız ne yapılacağını gösterir."""
    if os.name != "nt":
        return "görev yalnız Windows'ta kurulur; başka sistemde cron: `* * * * * " + " ".join(gorev_komutu(ayar.kok)) + "`"
    komut = gorev_komutu(ayar.kok)
    tr = " ".join(f'"{p}"' if " " in p else p for p in komut)
    schtasks = ["schtasks", "/Create", "/F", "/TN", GOREV, "/SC", "MINUTE", "/MO", "1", "/TR", tr]
    if not onay:
        return f"kurulacak görev {GOREV} (dakikada bir): {tr}\nonaylamak için: yh ekip dinle --kur --onay"
    kod = (calistir or (lambda k: subprocess.run(k, capture_output=True, check=False).returncode))(schtasks)  # noqa: S603
    return f"görev {GOREV} kuruldu (dakikada bir)" if kod == 0 else f"görev kurulamadı (schtasks çıkış {kod})"

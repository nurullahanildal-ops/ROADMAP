"""Canlı operasyon modeli (kokpit "Canlı koşu" paneli): iki bilgisayarın koşu, ajan, test ve vekil durumu tek veride.

Yeni kayıt, kuyruk ya da sürücü açılmaz; var olan kayıtlar okunur:
- bu makine: `kos_canli.json` (sürücü, yuvalar / madde, aşama, tam test), `kos_dur_istegi`, `duraklat/`, olaylar,
  `kisi.toml` vekil, git (dal, sha). `yerel` her çağrıda yeniden okur.
- eş makine: nabız (`refs/yh/nabiz/<makine>`, `ekip dinle` dakikada bir getirir) → `_durum/ekip_esler.json`. Nabızdaki
  `op` bölümü `nabiz_ozeti`dir; eski motorun nabzında yoksa ayrıntı "bilinmiyor" kalır, eşin durumu bu makineden çıkarılmaz.
- kuyruk: harita (sıra, kapı, soru, engel) + bu makinenin olayları.

Kontrol (`kontrol`): yalnız var olan işlemler: `kos devret --kip gece`, `kos dur --kisi`, `yh duraklat` / `yh devam`;
`denetle` ("Kontrol et": sessiz ajan durmuş mu / takılmış mı, `ajan_denetle`);
eşe `ekip_uzak` istek ref'leri (başlat: `refs/yh/istek/`, dur / duraklat / devam: `refs/yh/kontrol/`). Aynı anda tek
kontrol (`op_kontrol.kilit`); kişinin gördüğü durum eskidiyse (`gordugu`) işlem yapılmaz.
"""

from __future__ import annotations

import contextlib
import json
import re
import subprocess
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

SURUM = 1
SESSIZ_SN = 600  # bu kadar araç / olay gelmeyen ajan "takılmış olabilir" (eklentinin eşiğiyle aynı)
GIT_SN = 10
OLAY_SAYI = 40  # modelde günlük satırı
NABIZ_OLAY = 12  # nabza giren son olay
KUYRUK_SAYI = 12
KONTROL_KILIT = "op_kontrol.kilit"
GIDEN = "op_giden.json"  # eşe gönderilen kontrol istekleri (panel "gönderildi, bekleniyor" yazar)
KONTROL_SON = "ekip_kontrol_son.json"  # bu makinenin uyguladığı son uzak kontrol (nabızla eşe gider)
EYLEMLER = ("baslat", "dur", "duraklat", "devam", "denetle")
UZAK_EYLEMLER = ("dur", "duraklat", "devam", "denetle")  # eşe `refs/yh/kontrol/` ile gider; başlat var olan istek ref'iyle

# Ajanın yürüttüğü aracın test mi, denetim mi olduğu (komut metninden). Eklentinin TEST_DESEN'iyle aynı kapsam.
TEST_RE = re.compile(r"unittest|pytest|\btests?[/\\._ ]|\btest_\w+|node --test|npm (?:run )?test", re.IGNORECASE)
DENETIM_RE = re.compile(r"\bruff\b|\bmypy\b|\btsc\b|\beslint\b|\blint\b", re.IGNORECASE)
_TEST_DOSYA_RE = re.compile(r"tests[/\\.](test_[A-Za-z0-9_]+)")


def _zaman_sn(z: Any) -> float:
    try:
        return datetime.fromisoformat(str(z)).timestamp()
    except ValueError:
        return 0.0


def _iso(sn: float) -> str:
    return datetime.fromtimestamp(sn).astimezone().isoformat(timespec="seconds") if sn else ""


def _git(dizin: Path, *argv: str) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(dizin), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=GIT_SN, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _kisa(s: Any, n: int = 160) -> str:
    t = " ".join(str(s or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


# --- ajan ve test ---------------------------------------------------------------------------------------------------


def test_adi(komut: str) -> str:
    """Komuttan kısa test adı: test dosyaları, yoksa takım türü."""
    dosyalar = sorted({m.group(1) for m in _TEST_DOSYA_RE.finditer(komut)})
    if dosyalar:
        return ", ".join(dosyalar[:3]) + (f" +{len(dosyalar) - 3}" if len(dosyalar) > 3 else "")
    if "discover" in komut:
        return "tam takım (discover)"
    return "test"


def test_durumu(arac: str, ayrinti: str, arac_zaman: float, arac_bitti: float, simdi: float) -> dict[str, Any]:
    """Ajanın şu an yürüyen aracı test / denetim mi. Araç bittiyse (`arac_bitti` ≥ başlangıç) çalışmıyor: ajanın aktif
    olması testin aktif olduğu anlamına gelmez. Sonucu `SESSIZ_SN`'den uzun gelmeyen test `uzun` işaretlenir."""
    suruyor = bool(arac_zaman) and not (arac_bitti and arac_bitti >= arac_zaman)
    metin = f"{arac} {ayrinti}"
    tur = "test" if TEST_RE.search(metin) else "denetim" if DENETIM_RE.search(metin) else ""
    if not suruyor or not tur or arac not in ("Bash", "PowerShell"):
        return {"calisiyor": False}
    return {
        "calisiyor": True, "tur": tur, "ad": test_adi(ayrinti) if tur == "test" else _kisa(ayrinti, 60),
        "komut": _kisa(ayrinti, 300), "baslangic": arac_zaman, "uzun": simdi - arac_zaman >= SESSIZ_SN,
    }


def _agac_bilgisi(ayar: Ayar, kod: str, yer: str, ana_dal: str) -> dict[str, str]:
    """Ajanın çalışma yeri: iş ağacı (`.yh-is/<kod>`) ya da ana kök; dal, güncel sha, ana dalla ayrıldığı taban."""
    from . import is_agaci

    dizin = ayar.kok
    agac = "ana kök"
    if yer == "iş ağacı":
        wt = is_agaci.yol(ayar.kok, kod)
        if not wt.exists():
            return {"agac": "iş ağacı (bulunamadı)", "dal": "", "sha": "", "taban": ""}
        dizin = wt
        try:
            agac = wt.relative_to(ayar.kok).as_posix()
        except ValueError:
            agac = f"…/{wt.parent.name}/{wt.name}"  # ayrı iş klasörü: tam ev yolu gösterilmez
    dal = _git(dizin, "rev-parse", "--abbrev-ref", "HEAD")
    sha = _git(dizin, "rev-parse", "--short", "HEAD")
    taban = _git(dizin, "merge-base", "--", "HEAD", ana_dal)[:8] if yer == "iş ağacı" and ana_dal else ""
    return {"agac": agac, "dal": dal, "sha": sha, "taban": taban}


CIKTI_SATIR = 20  # ajan özetinde son N dolu çıktı satırı


def cikti_satirlari(ham: Any, n: int = CIKTI_SATIR) -> list[str]:
    """Kayıttaki çıktı (liste ya da metin) → son `n` dolu satır, gizli değerler maskeli. Kayıt yoksa boş liste."""
    from .gizlilik import gizli_maskele

    if isinstance(ham, str):
        ham = ham.splitlines()
    if not isinstance(ham, list):
        return []
    satirlar = [gizli_maskele(str(x).rstrip()) for x in ham if str(x).strip()]
    return [_kisa(x, 300) for x in satirlar[-n:]] if n > 0 else []


def _ajan(y: dict[str, Any], s: dict[str, Any] | None, simdi: float, yasiyor: Callable[[int], bool],
          duraklatilan: set[str]) -> dict[str, Any]:
    """Yuva (ya da tek madde + sürücü aracı) kaydından ajan özeti."""
    arac = str(y.get("arac") or (s or {}).get("arac") or "")
    ayrinti = str(y.get("ayrinti") or (s or {}).get("ayrinti") or "")
    arac_zaman = float(y.get("arac_zaman") or (s or {}).get("arac_zaman") or 0)
    arac_bitti = float(y.get("arac_bitti") or (s or {}).get("arac_bitti") or 0)
    baslangic = float(y.get("baslangic") or 0)
    asama = y.get("asama") if isinstance(y.get("asama"), dict) else None
    pid = int(y.get("pid") or 0)
    pid_var = yasiyor(pid) if pid else None
    # Sürücünün işçi nabzı (30 sn, 2026-12-10): uzun test / komutta araç gelmese de ajan sessiz sayılmaz
    nabiz = float(y.get("nabiz") or (s or {}).get("nabiz") or 0)
    etkinlik = str(y.get("etkinlik") or (s or {}).get("etkinlik") or "")
    son = max(baslangic, arac_zaman, arac_bitti, nabiz)
    kod = str(y.get("kod") or y.get("id") or "")
    if kod.lower() in duraklatilan:
        durum = "duraklatiliyor"
    elif asama:
        durum = "asama"
    elif pid_var is False:
        durum = "surec_yok"
    elif son and simdi - son >= SESSIZ_SN:
        durum = "sessiz"
    else:
        durum = "calisiyor"
    adimlar = [a for a in (y.get("adimlar") or []) if isinstance(a, dict)]
    return {
        "yuva": int(y.get("yuva") or 0), "kod": kod, "id": str(y.get("id") or kod.lower()),
        "baslik": str(y.get("baslik") or ""), "model": str(y.get("model") or ""), "efor": str(y.get("efor") or ""),
        "hesap": str(y.get("hesap") or ""), "yer": str(y.get("yer") or ""), "makine": str(y.get("makine") or ""),
        "baslangic": baslangic, "adim": int(y.get("adim") or 0), "arac": arac, "ayrinti": _kisa(ayrinti),
        "arac_zaman": arac_zaman, "arac_bitti": arac_bitti, "nabiz": nabiz, "etkinlik": _kisa(etkinlik), "durum": durum,
        "sessiz_sn": int(simdi - son) if son else 0, "pid": pid, "pid_yasiyor": pid_var,
        "asama": {"ad": str(asama.get("ad") or ""), "metin": str(asama.get("metin") or "")} if asama else None,
        "test": test_durumu(arac, ayrinti, arac_zaman, arac_bitti, simdi),
        "cikti": cikti_satirlari(y.get("cikti") or (s or {}).get("cikti")),
        "adimlar": [{"saat": float(a.get("saat") or 0), "arac": str(a.get("arac") or ""),
                     "ayrinti": _kisa(a.get("ayrinti"), 200)} for a in adimlar[-8:]],
    }


# --- olaylar --------------------------------------------------------------------------------------------------------

# olay adı → (tür, metin). Tür: ajan | test | git | kontrol | hata | makine | vekil | onay
_OLAY: dict[str, tuple[str, str]] = {
    "kos_sur_basla": ("kontrol", "koşu başladı"), "kos_devret": ("kontrol", "sürücü başlatıldı"),
    "kos_sur_bitti": ("kontrol", "sürücü durdu"), "basla": ("ajan", "görev alındı"), "bitti": ("ajan", "görev tamamlandı"),
    "bitti_reddi": ("hata", "kapanış reddedildi"), "kos_deneme": ("hata", "deneme kapanmadı"),
    "kos_tam_takim_basla": ("test", "tam test başladı"), "kos_tam_takim": ("test", "tam test"),
    "kos_commit": ("git", "commit atıldı"), "kos_birlestir": ("git", "ana dala birleştirildi"),
    "ekip_oto_al": ("git", "eş dalı alındı"), "ekip_oto_al_red": ("test", "eş dalı sınaması geçmedi"),
    "duraklat": ("kontrol", "duraklatıldı"), "devam": ("kontrol", "devam ettirildi"),
    "kos_duraklat": ("kontrol", "sürücü duraklatılan işi bıraktı"), "vekil_karari": ("vekil", "vekil cevapladı"),
    "vekil_hata": ("hata", "vekil hatası"), "soru": ("onay", "kişiye soru soruldu"), "cevap": ("onay", "soru cevaplandı"),
    "sorun": ("hata", "sorun kaydedildi"), "ekip_uzak_istek": ("kontrol", "uzaktan başlatma isteği"),
    "ekip_kontrol": ("kontrol", "uzaktan kontrol uygulandı"), "op_kontrol": ("kontrol", "panelden kontrol"),
    "ekip_es_degisti": ("makine", "eş makine"), "kos_teshis": ("hata", "takılma teşhis edildi"),
    "op_denetle": ("kontrol", "Kontrol et"), "dal_acildi": ("git", "yeni dal açıldı"),
}


def olay_satiri(o: dict[str, Any], makine: str) -> dict[str, Any] | None:
    ad = str(o.get("olay") or "")
    if ad not in _OLAY:
        return None
    tur, metin = _OLAY[ad]
    ek = ""
    if ad == "kos_tam_takim":
        sonuc = str(o.get("sonuc") or "bitti")
        metin, tur = f"tam test: {sonuc}", "test" if sonuc == "geçti" else "hata"
        ek = f"{o.get('test', '?')} test, {o.get('basarisiz', 0)} başarısız" if "test" in o else _kisa(o.get("neden"), 120)
    elif ad == "kos_birlestir" and o.get("durum") != "birlesti":
        metin, tur = "birleştirilemedi", "hata"
    elif ad == "kos_sur_bitti":
        ek = _kisa(str(o.get("neden") or "").replace("DUR ", ""), 140)
    elif ad in ("bitti_reddi", "ekip_oto_al_red", "vekil_hata", "kos_teshis"):
        ek = _kisa(o.get("neden") or o.get("hata"), 140)
    elif ad in ("ekip_oto_al", "kos_commit"):
        ek = _kisa(o.get("dal") or o.get("sha"), 80)
    elif ad in ("ekip_kontrol", "op_kontrol"):
        ek = _kisa(f"{o.get('eylem', '')} {o.get('kapsam', '')}: {o.get('sonuc', '')}", 140)
    elif ad == "ekip_es_degisti":
        metin = f"eş makine {o.get('makine', '?')} {'bağlandı' if o.get('acik') else 'bağlantısı kesildi'}"
    elif ad == "op_denetle":
        karar = str(o.get("karar") or "")
        metin = {"takildi": "takılmıştı, işçi kapatıldı", "durmus": "durmuştu, yuva boşaltıldı"}.get(
            karar, f"kontrol edildi: {karar}")
        tur = "hata" if karar in ("takildi", "durmus") else "kontrol"
        ek = _kisa(o.get("neden"), 140)
    elif ad == "dal_acildi":
        ek = _kisa(o.get("dal"), 80)
    elif ad == "kos_deneme" and o.get("sonuc") not in (None, "kapanmadi"):
        return None
    kod = str(o.get("madde") or o.get("id") or "")  # kimlik küçük harf; model haritadan gerçek koda çevirir
    if ad == "dal_acildi":  # madde dalı (`yh/is/<KOD>`, `yh/<makine>/<kod>`) olayı maddesine bağlanır
        d = re.fullmatch(r"yh/(?!elle/)[^/]+/([A-Za-z]+(?:-[A-Za-z]+)*-\d+[a-z]?)", str(o.get("dal") or ""))
        kod = d[1] if d else ""
    zaman = str(o.get("acildi") or o.get("zaman") or "")
    return {"zaman": zaman, "tur": tur, "metin": metin, "ek": ek, "kod": kod, "makine": makine}


def _olaylar(ayar: Ayar) -> list[dict[str, Any]]:
    from . import olay

    try:
        return olay.oku(ayar.durum_dizini, arsiv=False)
    except (OSError, ValueError):
        return []


def _son(olaylar: list[dict[str, Any]], *adlar: str) -> dict[str, Any] | None:
    return next((o for o in reversed(olaylar) if o.get("olay") in adlar), None)


def _kosu_ozeti(olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Son `kos_sur_basla`dan bu yana: biten, reddedilen, soru; sürücü bittiyse neden."""
    bas = max((i for i, o in enumerate(olaylar) if o.get("olay") == "kos_sur_basla"), default=-1)
    if bas < 0:
        return {}
    kl = olaylar[bas:]
    son = _son(kl, "kos_sur_bitti")
    return {
        "baslangic": str(kl[0].get("zaman") or ""),
        "biten": [str(o.get("id") or "") for o in kl if o.get("olay") == "bitti" and o.get("id")][-30:],
        "reddedilen": sum(1 for o in kl if o.get("olay") == "bitti_reddi"),
        "soru": sum(1 for o in kl if o.get("olay") == "soru"),
        "bitis": str(son.get("zaman") or "") if son else "",
    }


def _son_testler(ayar: Ayar, olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Son tam test, son geçen tam testin sha'sı ve (ana makinede) son eş dalı sınaması. Sınama `etkilenen` kipteyse
    kısmi: yalnız dalın değiştirdiği yollara bağlı testler + `[ekip] her_zaman` bekçileri; panel onu tam takım gibi
    göstermez."""
    from . import ekip_kos

    tam = _son(olaylar, "kos_tam_takim")
    gecen = next((o for o in reversed(olaylar) if o.get("olay") == "kos_tam_takim" and o.get("sonuc") == "geçti"), None)
    dal = _son(olaylar, "ekip_oto_al", "ekip_oto_al_red")
    kip = ekip_kos.sina_kipi(ayar)
    bekci = len(ekip_kos.her_zaman(ayar))
    return {
        "tam": {
            "zaman": str(tam.get("zaman") or ""), "sonuc": str(tam.get("sonuc") or ""), "sha": str(tam.get("sha") or ""),
            "sure": int(tam.get("sure") or 0), "test": tam.get("test"), "basarisiz": tam.get("basarisiz"),
            "atlanan": tam.get("atlanan"), "dusen": [_kisa(d, 120) for d in (tam.get("dusen") or [])[:3]],
            "kapsam": "tam takım",
        } if tam else None,
        "gecen_sha": str(gecen.get("sha") or "") if gecen else "",
        "dal": {
            "zaman": str(dal.get("zaman") or ""), "dal": str(dal.get("dal") or ""),
            "sonuc": "geçti" if dal.get("olay") == "ekip_oto_al" else "geçmedi",
            "metin": _kisa(dal.get("neden"), 220),
            "kapsam": "kısmi: etkilenen testler" + (f" + {bekci} bekçi" if bekci else " (bekçi listesi boş)")
            if kip == "etkilenen" else "tam takım",
        } if dal else None,
    }


def _vekil(ayar: Ayar, olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Vekil (MOT-BEY-13): sürücü her madde seçiminde bekleyen kritik olmayan soruları cevaplar. `acik` kişi ayarı
    (bu makinenin `kisi.toml`), `etkin` proje de kapatmamış. Açık olması iş yürüttüğü anlamına gelmez."""
    from . import vekil
    from .ayar import kisi_vekil

    acik = kisi_vekil()
    neden = "" if ayar.vekil else "kişi ayarı kapalı (yh vekil ac)" if not acik else "proje ayarı kapatmış ([vekil])"
    son = _son(olaylar, "vekil_karari", "vekil_gecis")
    hata = _son(olaylar, "vekil_hata")
    try:
        model = vekil.model_adi(ayar)
    except Exception:  # noqa: BLE001  model ayarı okunamasa da durum gösterilir
        model = ""
    return {
        "acik": acik, "etkin": bool(ayar.vekil), "neden": neden, "model": model,
        "kapsam": "bu makinenin sürücüsü, her madde seçiminde; ekipte yalnız bu makinenin soruları",
        "son": {"zaman": str(son.get("zaman") or ""), "olay": str(son.get("olay")),
                "kod": str(son.get("id") or ""), "karar": str(son.get("karar") or "")} if son else None,
        "hata": {"zaman": str(hata.get("zaman") or ""), "metin": _kisa(hata.get("hata"), 200)}
        if hata and (not son or str(hata.get("zaman")) > str(son.get("zaman"))) else None,
    }


# --- bu makine ------------------------------------------------------------------------------------------------------


def yerel(ayar: Ayar, saat: Callable[[], float] = time.time, yasiyor: Callable[[int], bool] | None = None,
          olcum: bool = True, git: bool = True) -> dict[str, Any]:
    """Bu makinenin anlık durumu (dosyalardan, ağa çıkmaz)."""
    from . import duraklat, ekip, ekip_kos, haritaveri, kos

    simdi = saat()
    yasiyor = yasiyor or kos.yasiyor
    c: dict[str, Any] = dict(kos.canli_oku(ayar))
    s: dict[str, Any] | None = c.get("surucu") if isinstance(c.get("surucu"), dict) else None
    pid = int((s or {}).get("pid") or 0)
    surucu = bool(pid and yasiyor(pid))
    dur = kos.dur_isareti(ayar).is_file()
    dkl_kod: list[str] = []
    d = duraklat.isaret_dizini(ayar)
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        with contextlib.suppress(OSError, ValueError):
            v = json.loads(f.read_text(encoding="utf-8"))
            dkl_kod.append(str(v.get("kod") or v.get("id") or f.stem))
    dkl = {k.lower() for k in dkl_kod}
    ana = ekip_kos.ana_dal(ayar) if git else ""
    ajanlar: list[dict[str, Any]] = []
    yv = c.get("yuvalar")
    yuvalar: dict[str, Any] = yv if isinstance(yv, dict) else {}
    canli_kayit = surucu or not s  # sürücü öldüyse kayıttaki ajanlar canlı sayılmaz
    if canli_kayit:
        for y in sorted((y for y in yuvalar.values() if isinstance(y, dict) and (y.get("kod") or y.get("id"))),
                        key=lambda y: int(y.get("yuva") or 0)):
            ajanlar.append(_ajan(y, None, simdi, yasiyor, dkl))
        m = c.get("madde")
        taze = surucu or simdi - float(c.get("guncelleme") or 0) < SESSIZ_SN
        if not ajanlar and isinstance(m, dict) and not m.get("kapandi") and taze:
            ajanlar.append(_ajan(m, s, simdi, yasiyor, dkl))
    shalar = kos.sha_oku(ayar)
    for a in ajanlar:
        if git and not a["makine"]:
            a.update(_agac_bilgisi(ayar, a["kod"], a["yer"], ana))
        if not a["makine"]:  # EKO-KPT-18: kayıtlı başlangıç / bitiş sha; yoksa boş (tahmin edilmez)
            k = shalar.get(str(a.get("id") or a.get("kod") or "").lower(), {})
            a["sha_bas"], a["sha_son"] = k.get("bas", ""), k.get("son", "")
    olaylar = _olaylar(ayar)
    son_cikis = _son(olaylar, "kos_sur_bitti")
    asama = c.get("asama") if isinstance(c.get("asama"), dict) else None
    tt = c.get("tam_takim") if isinstance(c.get("tam_takim"), dict) else None
    bekliyor = str(c.get("bekliyor") or "") if surucu else ""
    yerel_ajan = [a for a in ajanlar if not a["makine"]]
    if not surucu:
        durum = "duraklatildi" if dkl_kod else "durdu"
    elif dur:
        durum = "durduruluyor"
    elif dkl_kod:
        durum = "duraklatiliyor"
    elif any(a["durum"] in ("surec_yok", "sessiz") for a in yerel_ajan):
        durum = "sorun"
    elif yerel_ajan:
        durum = "calisiyor"
    elif asama and asama.get("ad") in ("bosta", "limit"):
        durum = "bosta"
    else:
        durum = "calisiyor"  # ajan arası: sürücü seçiyor / birleştiriyor
    kontrol_son = None
    with contextlib.suppress(OSError, ValueError):
        kontrol_son = json.loads((ayar.durum_dizini / KONTROL_SON).read_text(encoding="utf-8"))
    return {
        "makine": ekip.makine_adi(ayar.kok), "rol": ekip_kos.rol(ayar.kok), "bu": True, "kaynak": "yerel",
        "zaman": _iso(simdi), "saat": simdi, "yas_sn": 0, "acik": True, "ayrinti": True,
        "durum": durum, "bekliyor": _kisa(bekliyor, 160),
        "surucu": {"var": surucu, "pid": pid if surucu else 0, "kip": str((s or {}).get("kip") or ""),
                   "baslangic": float((s or {}).get("baslangic") or 0) if surucu else 0,
                   "hesap": str((s or {}).get("hesap") or "")},
        "asama": {"ad": str(asama.get("ad") or ""), "metin": str(asama.get("metin") or ""),
                  "baslangic": float(asama.get("baslangic") or 0)} if asama and surucu else None,
        "dur_istegi": dur and surucu, "duraklatilan": dkl_kod,
        "ajanlar": ajanlar,
        "tam_test": {"calisiyor": True, "baslangic": float(tt.get("baslangic") or 0), "sha": str(tt.get("sha") or ""),
                     "kapsam": "tam takım (arka plan)"} if tt and surucu else {"calisiyor": False},
        "testler": _son_testler(ayar, olaylar),
        "vekil": _vekil(ayar, olaylar),
        "dal": _git(ayar.kok, "rev-parse", "--abbrev-ref", "HEAD") if git else "",
        "sha": _git(ayar.kok, "rev-parse", "--short", "HEAD") if git else "",
        "kosu": _kosu_ozeti(olaylar),
        "son_cikis": {"zaman": str(son_cikis.get("zaman") or ""),
                      "neden": _kisa(str(son_cikis.get("neden") or "").replace("DUR ", ""), 200)} if son_cikis else None,
        "kontrol_son": kontrol_son if isinstance(kontrol_son, dict) else None,
        "olcum": haritaveri.olcum_al() if olcum else None,
        "olaylar": [x for o in olaylar[-400:] if (x := olay_satiri(o, ""))][-OLAY_SAYI:],
    }


# Eşe giden ajan alanları. `_ajan`'a eklenen alan burada yoksa uzağa gitmez (öntanımlı boş, S-0190).
NABIZ_AJAN_ALANLARI = frozenset((
    "yuva", "kod", "id", "baslik", "model", "efor", "hesap", "yer", "makine", "baslangic", "adim", "arac", "ayrinti",
    "arac_zaman", "arac_bitti", "nabiz", "etkinlik", "durum", "sessiz_sn", "pid", "pid_yasiyor", "asama", "test",
))


def nabiz_ozeti(ayar: Ayar, saat: Callable[[], float] = time.time) -> dict[str, Any]:
    """Eşe nabızla giden ayrıntı (`op`): ajanlar (yalnız `NABIZ_AJAN_ALANLARI`), test, vekil, kontrol işaretleri, son
    olaylar. Ölçüm nabzın kendi alanında gider. Ajanın terminal çıktısı (`cikti`) öntanımlı boş gider (S-0190)."""
    y = yerel(ayar, saat, olcum=False)
    # `[ekip] nabiz_cikti = true`: çıktı da uzağa gider. Maske her sırrı tanımaz; açık depoda açma.
    cikti_tasi = ayar.ham.get("ekip", {}).get("nabiz_cikti") is True
    ajanlar = [{k: v for k, v in a.items() if k in NABIZ_AJAN_ALANLARI} | {"cikti": a["cikti"] if cikti_tasi else []}
               for a in y["ajanlar"]]
    return {k: y[k] for k in (
        "durum", "bekliyor", "surucu", "asama", "dur_istegi", "duraklatilan", "ajanlar", "tam_test", "testler", "vekil",
        "dal", "sha", "kosu", "son_cikis", "kontrol_son",
    )} | {"ajanlar": ajanlar, "surum": SURUM, "olaylar": y["olaylar"][-NABIZ_OLAY:]}


def nabiz_imzasi(op: dict[str, Any]) -> dict[str, Any]:
    """Nabzı hemen ittiren değişiklikler (adım sayısı, süre değil): ajan / test / kontrol / vekil durumu."""
    return {
        "durum": op.get("durum"), "dur": bool(op.get("dur_istegi")), "dkl": sorted(op.get("duraklatilan") or []),
        "ajan": sorted(f"{a.get('kod')}:{a.get('durum')}:{int(bool((a.get('test') or {}).get('calisiyor')))}"
                       for a in op.get("ajanlar") or []),
        "tam": bool((op.get("tam_test") or {}).get("calisiyor")), "vekil": bool((op.get("vekil") or {}).get("acik")),
        "kontrol": (op.get("kontrol_son") or {}).get("zaman", ""),
    }


# --- eş makineler ---------------------------------------------------------------------------------------------------


def es(e: dict[str, Any], simdi: float, onbellek_saat: float) -> dict[str, Any]:
    """Nabız önbelleğindeki eş → makine görünümü. Nabız eskiyse (`acik` değil) durum "cevrimdisi"; ajanlar "son bilinen"
    olarak kalır, aktif sayılmaz. `op` yoksa (eski motor) ayrıntı bilinmiyor: yalnız nabzın tek maddesi."""
    nz = _zaman_sn(e.get("zaman"))
    op = e.get("op") if isinstance(e.get("op"), dict) else None
    acik = bool(e.get("acik"))
    g: dict[str, Any] = {
        "makine": str(e.get("makine") or "?"), "rol": str(e.get("rol") or ""), "bu": False, "kaynak": "nabız",
        "zaman": str(e.get("zaman") or ""), "saat": nz, "yas_sn": int(simdi - nz) if nz else None,
        "onbellek_yas_sn": int(simdi - onbellek_saat) if onbellek_saat else None,
        "acik": acik, "ayrinti": op is not None, "olcum": e.get("olcum") if isinstance(e.get("olcum"), dict) else None,
    }
    if op:
        g.update({k: op.get(k) for k in (
            "durum", "bekliyor", "surucu", "asama", "dur_istegi", "duraklatilan", "ajanlar", "tam_test", "testler",
            "vekil", "dal", "sha", "kosu", "son_cikis", "kontrol_son",
        )})
        g["olaylar"] = [{**o, "makine": g["makine"]} for o in op.get("olaylar") or [] if isinstance(o, dict)]
    else:
        kosu = bool(e.get("kosu"))
        ajan = [{"kod": str(e.get("madde")), "id": str(e.get("madde")).lower(), "adim": int(e.get("adim") or 0),
                 "durum": "calisiyor", "baslik": "", "test": {"calisiyor": None}, "ayrinti": "", "dal": "",
                 "agac": "", "sha": ""}] if kosu and e.get("madde") else []
        g.update({
            "durum": "bosta" if kosu and e.get("bekliyor") else "calisiyor" if kosu else "durdu",
            "bekliyor": str(e.get("bekliyor") or ""), "surucu": {"var": kosu, "kip": str(e.get("kip") or "")},
            "ajanlar": ajan, "duraklatilan": [], "dur_istegi": None, "tam_test": {"calisiyor": None}, "testler": None,
            "vekil": None, "dal": "", "sha": "", "kosu": None, "son_cikis": None, "kontrol_son": None, "olaylar": [],
        })
    for a in g.get("ajanlar") or []:
        a.setdefault("makine", "")
        a["cikti"] = cikti_satirlari(a.get("cikti"))  # eşten gelen çıktı yeniden süzülür
    if not acik:
        g["son_bilinen_durum"] = g.get("durum")
        g["durum"] = "cevrimdisi"
    return g


def esler(ayar: Ayar, saat: Callable[[], float] = time.time) -> tuple[list[dict[str, Any]], float]:
    """Nabız önbelleğinden eşler ve önbelleğin yazıldığı an (bu makinenin `ekip dinle` turu). Ağa çıkmaz."""
    from . import ekip_uzak

    try:
        on = float(json.loads((ayar.durum_dizini / ekip_uzak.ESLER).read_text(encoding="utf-8")).get("saat") or 0)
    except (OSError, ValueError, AttributeError):
        on = 0.0
    simdi = saat()
    return [es(e, simdi, on) for _, e in sorted(ekip_uzak.esler(ayar.kok, ayar.harita, saat).items())], on


# --- kuyruk ---------------------------------------------------------------------------------------------------------


def _makine_kapsami(ayar: Ayar) -> dict[str, list[str]]:
    """`[kos.makine.<ad>] yalniz`: makine → alabildiği dal kodları (boş = hepsi).
    Tabloda `yalniz` yazılmamışsa `[kos] yalniz` geçerlidir (sira.kapsam)."""
    kos = ayar.ham.get("kos", {})
    t = kos.get("makine", {})
    s: dict[str, list[str]] = {}
    for ad, v in (t.items() if isinstance(t, dict) else []):
        y = v.get("yalniz", kos.get("yalniz", [])) if isinstance(v, dict) else kos.get("yalniz", [])
        y = [y] if isinstance(y, str) else y
        s[str(ad)] = [str(x).strip().upper() for x in y if str(x).strip()] if isinstance(y, list) else []
    return s


def _alabilir(kod: str, kapsam: dict[str, list[str]]) -> list[str]:
    k = kod.upper()
    return [ad for ad, dallar in kapsam.items() if not dallar or any(k == d or k.startswith(d + "-") for d in dallar)]


def kuyruk(ayar: Ayar, makineler: list[dict[str, Any]], saat: Callable[[], float] = time.time,
           h: Any = None) -> dict[str, Any]:
    """Çalışan, test aşamasında, sırada, kaynak / bağımlılık bekleyen, onay bekleyen, engelli, başarısız ve son biten
    işler. Çalışan işin makinesi gerçek kayıtlardan (yerel yuva, eşin nabzı) gelir; iki makinede görülen iş `cakisma`."""
    from .harita import Harita
    from .sira import bekleme_nedeni, sirala

    h = h or Harita.yukle(ayar)
    kapsam = _makine_kapsami(ayar)
    nerede: dict[str, list[tuple[str, dict[str, Any], bool]]] = {}
    for mk in makineler:
        for a in mk.get("ajanlar") or []:
            ad = a.get("makine") or mk["makine"]
            nerede.setdefault(str(a.get("kod") or "").upper(), []).append((ad, a, bool(mk.get("acik"))))

    def satir(m: Any, i: int = 0, neden: str = "") -> dict[str, Any]:
        return {"kod": m.kod, "baslik": m.baslik, "alan": m.alan.kod, "oncelik": i, "durum": m.kutu,
                "makine": _alabilir(m.kod, kapsam), "neden": neden}

    calisan, test = [], []
    for kod, yerler in nerede.items():
        m = h.maddeler.get(kod.lower())
        ad, a, taze = yerler[0]
        r = {"kod": kod, "baslik": (m.baslik if m else a.get("baslik")) or "", "makine": ad, "ajan": a.get("yuva") or "",
             "dal": a.get("dal") or "", "durum": a.get("durum") or "", "taze": taze,
             "cakisma": sorted({y[0] for y in yerler}) if len({y[0] for y in yerler}) > 1 else []}
        calisan.append(r)
        if (a.get("test") or {}).get("calisiyor"):
            test.append({**r, "test": a["test"]})
    for mk in makineler:
        if (mk.get("tam_test") or {}).get("calisiyor"):
            test.append({"kod": "", "baslik": "tam test (arka plan)", "makine": mk["makine"], "taze": bool(mk.get("acik")),
                         "test": mk["tam_test"]})
    sira_l = [m for m in sirala(h, True) if m.kutu != "/" and m.kod.upper() not in nerede]
    sirada = [satir(m, i + 1) for i, m in enumerate(sira_l[:KUYRUK_SAYI])]
    hazir = {m.id for m in sira_l}
    bagimli, kaynak, onay, engel, sahipsiz = [], [], [], [], []
    for m in h.maddeler.values():
        if m.cocuklar or m.kutu in ("x", "-"):
            continue
        if m.kutu == "?":
            onay.append(satir(m, neden="kişi cevabı bekliyor"))
        elif m.kutu == "!":
            engel.append(satir(m, neden=_kisa(m.deger("neden") or m.deger("engel") or "engelli", 140)))
        elif m.kutu == "/" and m.kod.upper() not in nerede:
            sahipsiz.append(satir(m, neden="[/] ama hiçbir makinede yürüyen ajan görünmüyor (duraklatılmış ya da sohbette)"))
        elif m.kutu == " " and m.id not in hazir:
            n = bekleme_nedeni(h, m, True) or ""
            if n.startswith("bekliyor: kapsam") or "makine" in n:
                kaynak.append(satir(m, neden=_kisa(n, 140)))
            elif n.startswith(("bekliyor:", "bilinmeyen bağımlılık", "üstü")):
                bagimli.append(satir(m, neden=_kisa(n, 140)))
            elif n and not n.startswith(("üst madde", "havuzda", "durum")):
                onay.append(satir(m, neden=_kisa(n, 140)))
    olaylar = _olaylar(ayar)
    sinir = saat() - 24 * 3600
    basarisiz: dict[str, dict[str, Any]] = {}
    for o in olaylar[-600:]:
        if o.get("olay") in ("bitti_reddi", "kos_deneme") and _zaman_sn(o.get("zaman")) >= sinir:
            if o.get("olay") == "kos_deneme" and o.get("sonuc") != "kapanmadi":
                continue
            m = h.maddeler.get(str(o.get("id") or "").lower())
            kod = m.kod if m else str(o.get("id") or "").upper()
            if m and m.kutu in ("x", "-"):
                basarisiz.pop(kod, None)  # sonradan kapandı
                continue
            basarisiz[kod] = {"kod": kod, "baslik": m.baslik if m else "", "zaman": str(o.get("zaman") or ""),
                              "neden": _kisa(o.get("neden") or o.get("ozet"), 160), "makine": makineler[0]["makine"]}
    def gercek(x: Any) -> str:
        m = h.maddeler.get(str(x).lower())
        return str(m.kod) if m else str(x).upper()

    biten = [{"kod": gercek(o.get("id")), "zaman": str(o.get("zaman") or ""), "makine": makineler[0]["makine"]}
             for o in olaylar if o.get("olay") == "bitti" and o.get("id")][-10:]
    for mk in makineler[1:]:
        for kod in ((mk.get("kosu") or {}).get("biten") or [])[-5:]:
            biten.append({"kod": gercek(kod), "zaman": "", "makine": mk["makine"]})
    return {
        "calisan": calisan, "test": test, "sirada": sirada, "sirada_toplam": len(sira_l),
        "bagimlilik": bagimli[:KUYRUK_SAYI], "bagimlilik_toplam": len(bagimli),
        "kaynak": kaynak[:KUYRUK_SAYI], "kaynak_toplam": len(kaynak),
        "onay": onay[:KUYRUK_SAYI], "onay_toplam": len(onay), "engelli": engel[:KUYRUK_SAYI], "engelli_toplam": len(engel),
        "sahipsiz": sahipsiz[:KUYRUK_SAYI], "basarisiz": list(basarisiz.values())[-KUYRUK_SAYI:],
        "biten": list(reversed(biten)),
    }


# --- model ----------------------------------------------------------------------------------------------------------


def genel(makineler: list[dict[str, Any]], ky: dict[str, Any]) -> dict[str, Any]:
    """Üst şerit: yalnız taze (çevrimiçi) makinelerin ajanları aktif sayılır."""
    taze = [m for m in makineler if m.get("acik")]
    durumlar = [m.get("durum") for m in taze]
    if "sorun" in durumlar:
        d = "sorun"
    elif "durduruluyor" in durumlar:
        d = "durduruluyor"
    elif any(x in ("calisiyor", "bosta", "duraklatiliyor") for x in durumlar):
        d = "calisiyor"
    elif "duraklatildi" in durumlar:
        d = "duraklatildi"
    else:
        d = "durdu"
    ajan = sum(len(m.get("ajanlar") or []) for m in taze)
    return {
        "durum": d, "cevrimici": len(taze), "makine": len(makineler),
        "eski": [m["makine"] for m in makineler if not m.get("acik")],
        "ayrintisiz": [m["makine"] for m in makineler if m.get("acik") and not m.get("ayrinti")],
        "ajan": ajan, "is": len([c for c in ky["calisan"] if c.get("taze")]),
        "test": len([t for t in ky["test"] if t.get("taze")]),
        "sirada": ky["sirada_toplam"], "biten": sum(len((m.get("kosu") or {}).get("biten") or []) for m in makineler),
        "basarisiz": len(ky["basarisiz"]),
    }


def _giden(ayar: Ayar) -> dict[str, Any]:
    try:
        v = json.loads((ayar.durum_dizini / GIDEN).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def model(ayar: Ayar, saat: Callable[[], float] = time.time, yasiyor: Callable[[int], bool] | None = None) -> dict[str, Any]:
    """Panelin bütün verisi. `bu` ilk makinedir; eşler nabız önbelleğinden. Ağa çıkmaz."""
    bu = yerel(ayar, saat, yasiyor)
    es_l, on = esler(ayar, saat)
    # ana makinenin sürücüsünün uzak yuvası (MOT-KOS-104a) o makinenin kartında görünür
    uzak = [a for a in bu["ajanlar"] if a.get("makine")]
    bu["ajanlar"] = [a for a in bu["ajanlar"] if not a.get("makine")]
    for a in uzak:
        hedef = next((e for e in es_l if e["makine"] == a["makine"]), None)
        a["kaynak"] = f"{bu['makine']} sürücüsünün uzak yuvası"
        if hedef is None:
            hedef = {"makine": a["makine"], "bu": False, "kaynak": "uzak yuva", "acik": True, "ayrinti": False,
                     "durum": "calisiyor", "ajanlar": [], "zaman": bu["zaman"], "saat": bu["saat"], "yas_sn": 0}
            es_l.append(hedef)
        if not any(str(x.get("kod")).upper() == str(a["kod"]).upper() for x in hedef.get("ajanlar") or []):
            hedef.setdefault("ajanlar", []).append(a)
    makineler = [bu, *es_l]
    from .harita import Harita

    h = Harita.yukle(ayar)

    def gercek(x: Any) -> str:  # olay / nabız kimliği küçük harf: haritadaki kod
        m = h.maddeler.get(str(x or "").lower())
        return str(m.kod) if m else str(x or "")

    for mk in makineler:
        for a in mk.get("ajanlar") or []:
            m = h.maddeler.get(str(a.get("kod") or "").lower())
            if m:
                a["kod"], a["baslik"] = m.kod, a.get("baslik") or m.baslik
        if isinstance(mk.get("kosu"), dict):
            mk["kosu"]["biten"] = [gercek(x) for x in mk["kosu"].get("biten") or []]
        if isinstance((mk.get("vekil") or {}).get("son"), dict):
            mk["vekil"]["son"]["kod"] = gercek(mk["vekil"]["son"].get("kod"))
    ky = kuyruk(ayar, makineler, saat, h)
    olaylar = sorted((o for m in makineler for o in m.get("olaylar") or []), key=lambda o: _zaman_sn(o.get("zaman")))
    for o in olaylar:
        o["makine"] = o.get("makine") or bu["makine"]
        o["kod"] = gercek(o.get("kod"))
    giden = _giden(ayar)
    for e in es_l:
        g = giden.get(e["makine"])
        ks = e.get("kontrol_son") or {}
        if isinstance(g, dict) and _zaman_sn(g.get("zaman")) > _zaman_sn(ks.get("zaman")) - 1:
            e["giden"] = g  # gönderildi, eş henüz uygulamadı (nabzında yok)
    return {
        "surum": SURUM, "uretildi": bu["zaman"], "saat": bu["saat"], "bu": bu["makine"],
        "makineler": makineler, "genel": genel(makineler, ky), "kuyruk": ky, "olaylar": olaylar[-OLAY_SAYI:],
        "onbellek": {"esler_saat": on, "esler_yas_sn": int(saat() - on) if on else None},
    }


# --- kontrol --------------------------------------------------------------------------------------------------------


Denetci = Callable[[Ayar, dict[str, Any]], list[dict[str, str]]]


def _yerel_uygula(ayar: Ayar, eylem: str, y: dict[str, Any], baslat: Callable[[Ayar], str] | None = None,
                  denetle: Denetci | None = None) -> tuple[bool, str]:
    """Bu makinede var olan işlemle uygular. Durum uymuyorsa hiçbir şey yazılmaz."""
    from . import ajan_denetle, duraklat, kos

    if eylem == "denetle":  # durumdan bağımsız: her zaman bakılır, aksiyon bulguya göre
        return True, ajan_denetle.ozet((denetle or ajan_denetle.denetle)(ayar, y))

    bas = baslat or (lambda a: kos.devret(a, azami=10000, kip="gece"))
    calisan = [a["kod"] for a in y["ajanlar"] if not a.get("makine") and a.get("durum") != "duraklatiliyor"]
    if eylem == "baslat":
        if y["surucu"]["var"]:
            return False, "koşu zaten çalışıyor"
        cikti = bas(ayar)
        return not cikti.startswith(("ZATEN", "BAŞLATMADI", "RED")), (cikti.splitlines() or ["başlatıldı"])[0][:200]
    if eylem == "dur":
        if not y["surucu"]["var"]:
            return False, "koşu zaten durmuş"
        if y["dur_istegi"]:
            return False, "durdurma isteği zaten var; eldeki iş bitince duracak"
        kos.dur_iste(ayar, kisi=True)
        return True, "durdurma isteği yazıldı: eldeki iş bitince durur (iş kesilmez)"
    if eylem == "duraklat":
        if not calisan:
            return False, "duraklatılacak çalışan iş yok"
        return True, "; ".join(duraklat.duraklat(ayar, k) for k in calisan)[:300]
    if eylem == "devam":
        if not y["duraklatilan"]:
            return False, "duraklatılmış iş yok"
        parca = [duraklat.devam(ayar, k) for k in y["duraklatilan"]]
        if not y["surucu"]["var"]:
            parca.append(bas(ayar).splitlines()[0][:160])
        return True, "; ".join(parca)[:300]
    raise YhHata(f"operasyon: bilinmeyen eylem {eylem!r}")


def _giden_yaz(ayar: Ayar, hedef: str, eylem: str, saat: Callable[[], float]) -> None:
    g = _giden(ayar)
    g[hedef] = {"eylem": eylem, "zaman": _iso(saat())}
    yol = ayar.durum_dizini / GIDEN
    with contextlib.suppress(OSError):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")


def _es_uygula(ayar: Ayar, e: dict[str, Any], eylem: str, gonder: Callable[[Path, str, str], tuple[bool, str]] | None,
               saat: Callable[[], float]) -> tuple[bool, str]:
    from . import ekip_uzak

    if eylem == "baslat":
        if e.get("acik") and (e.get("surucu") or {}).get("var"):
            return False, "koşu zaten çalışıyor"
        ok, metin = (gonder or (lambda k, h, ey: ekip_uzak.istek_gonder(k, h, "gece")))(ayar.kok, e["makine"], eylem)
    else:
        if not e.get("ayrinti"):
            return False, "eşin motoru uzaktan kontrolü tanımıyor (nabzında ayrıntı yok); önce eşitlensin"
        if not e.get("acik"):
            return False, "eş çevrimdışı; istek bekletilmez (açılınca eski durumla işlem yapmasın)"
        sv = (e.get("surucu") or {}).get("var")
        if eylem == "dur" and (not sv or e.get("dur_istegi")):
            return False, "koşu zaten durmuş" if not sv else "durdurma isteği zaten var"
        if eylem == "duraklat" and not [a for a in e.get("ajanlar") or [] if a.get("durum") != "duraklatiliyor"]:
            return False, "duraklatılacak çalışan iş yok"
        if eylem == "devam" and not e.get("duraklatilan"):
            return False, "duraklatılmış iş yok"
        if eylem == "denetle" and not (e.get("surucu") or {}).get("var"):
            return False, "eşte koşu çalışmıyor; denetlenecek ajan yok"
        ok, metin = (gonder or ekip_uzak.kontrol_gonder)(ayar.kok, e["makine"], eylem)
    if ok:
        _giden_yaz(ayar, e["makine"], eylem, saat)
    return ok, metin


def kontrol(
    ayar: Ayar, eylem: str, kapsam: str, gordugu: str = "", saat: Callable[[], float] = time.time,
    yasiyor: Callable[[int], bool] | None = None, baslat: Callable[[Ayar], str] | None = None,
    gonder: Callable[[Path, str, str], tuple[bool, str]] | None = None, denetle: Denetci | None = None,
) -> dict[str, Any]:
    """Panel kontrolü. `kapsam`: "hepsi" ya da makine adı. `gordugu`: kişinin karar verdiği durum (hedef makinenin;
    "hepsi"de genel durum); şimdiki durum farklıysa işlem yapılmaz (`denetle` hariç: bakış her durumda geçerli).
    Aynı anda tek kontrol."""
    from . import olay

    if eylem not in EYLEMLER:
        raise YhHata(f"operasyon kontrol: eylem {eylem!r} yok ({' | '.join(EYLEMLER)})")
    try:
        kilit = olay.Kilit(ayar.durum_dizini, bekle=0.5, bayat=120.0, ad=KONTROL_KILIT)
        kilit.__enter__()
    except (TimeoutError, YhHata):  # Kilit meşgulse YhHata verir
        return {"ok": False, "metin": "başka bir kontrol sürüyor; bitince yeniden dene", "sonuclar": []}
    try:
        bu = yerel(ayar, saat, yasiyor, olcum=False, git=False)
        es_l, _ = esler(ayar, saat)
        makineler = [bu, *es_l]
        if kapsam == "bu":  # canlı bant: makine adını bilmez
            kapsam = bu["makine"]
        if kapsam == "hepsi":
            hedefler = [m for m in makineler if m["bu"] or m.get("acik")]
            simdi_durum = genel(makineler, {"calisan": [], "test": [], "sirada_toplam": 0, "basarisiz": []})["durum"]
        else:
            hedefler = [m for m in makineler if m["makine"] == kapsam]
            if not hedefler:
                return {"ok": False, "metin": f"makine yok: {kapsam}", "sonuclar": []}
            simdi_durum = str(hedefler[0].get("durum"))
        if gordugu and gordugu != simdi_durum and eylem != "denetle":
            return {"ok": False, "eski": True, "durum": simdi_durum, "sonuclar": [],
                    "metin": f"durum değişti (gördüğün: {gordugu}, şimdi: {simdi_durum}); panel yenilendi, yeniden bak"}
        sonuclar = []
        for m in hedefler:
            try:
                ok, metin = (_yerel_uygula(ayar, eylem, bu, baslat, denetle) if m["bu"]
                             else _es_uygula(ayar, m, eylem, gonder, saat))
            except (YhHata, ValueError, OSError) as e:
                ok, metin = False, f"{type(e).__name__}: {e}"[:200]
            sonuclar.append({"makine": m["makine"], "ok": ok, "metin": metin})
        olay.yaz(ayar.durum_dizini, "op_kontrol", eylem=eylem, kapsam=kapsam,
                 sonuc="; ".join(f"{s['makine']}: {'tamam' if s['ok'] else 'yapılmadı'}" for s in sonuclar)[:200])
        ok = any(s["ok"] for s in sonuclar)
        return {"ok": ok, "sonuclar": sonuclar,
                "metin": " · ".join(f"{s['makine']}: {s['metin']}" for s in sonuclar) or "hedef makine yok"}
    finally:
        kilit.__exit__(None, None, None)


def uzak_uygula(ayar: Ayar, eylem: str, isteyen: str, saat: Callable[[], float] = time.time,
                baslat: Callable[[Ayar], str] | None = None, denetle: Denetci | None = None) -> str:
    """Eşten gelen kontrol isteği (`ekip dinle`): bu makinede uygulanır, sonucu nabızla geri gider."""
    from . import olay

    if eylem not in UZAK_EYLEMLER:
        return f"kontrol ({isteyen}): bilinmeyen eylem {eylem!r}, uygulanmadı"
    try:
        ok, metin = _yerel_uygula(ayar, eylem, yerel(ayar, saat, olcum=False, git=False), baslat, denetle)
    except (YhHata, ValueError, OSError) as e:
        ok, metin = False, f"{type(e).__name__}: {e}"[:200]
    kayit = {"eylem": eylem, "isteyen": isteyen, "zaman": _iso(saat()), "ok": ok, "sonuc": metin[:200]}
    with contextlib.suppress(OSError):
        (ayar.durum_dizini / KONTROL_SON).write_text(json.dumps(kayit, ensure_ascii=False), encoding="utf-8")
    olay.yaz(ayar.durum_dizini, "ekip_kontrol", eylem=eylem, kapsam=isteyen, sonuc=metin[:200], ok=ok)
    return f"kontrol ({isteyen}): {eylem}: {metin[:120]}"

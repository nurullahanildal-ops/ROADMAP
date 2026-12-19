"""Çok projeli bildirim gelen kutusu ve oturum devamlı (`--resume`) proje sohbeti.

Her projenin kendi `<harita>/_durum/sohbet.json` dosyası vardır. Kullanıcı bir projeden
diğerine geçtiğinde aktif sohbet ve koşu durumu korunur; başka projeden yeni yanıt / soru /
onay / hata geldiğinde `bildirim_kutusu` yalnız hafif JSON okuyarak (sıfır dosya taraması)
bildirimleri tek gelen kutusunda toplar.
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ayar import AYAR_ADI, Ayar, motorlar, yukle
from .hata import YhHata

SOHBET_DOSYASI = "sohbet.json"
MAX_MESAJ = 40
_KOMPAKT_SINIR = 1800


def _simdi_iso() -> str:
    return datetime.now(UTC).astimezone().isoformat(timespec="seconds")


def sohbet_yolu(ayar: Ayar) -> Path:
    return ayar.harita / "_durum" / SOHBET_DOSYASI


def _json_oku(yol: Path) -> dict[str, Any] | None:
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
        return veri if isinstance(veri, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _atomik_yaz(yol: Path, veri: dict[str, Any]) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(f"{yol.name}.{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    gecici.replace(yol)


def _bos_sohbet() -> dict[str, Any]:
    return {
        "oturum_id": "",
        "motor": "",
        "model": "",
        "guncelleme": 0.0,
        "okunmamis": 0,
        "durum": "hazir",
        "son_hata": "",
        "mesajlar": [],
    }


def _canli_oturum_id(ayar: Ayar) -> str:
    canli = _json_oku(ayar.harita / "_durum" / "kos_canli.json")
    if not canli:
        return ""
    for anahtar in ("oturum_kimligi", "session_id"):
        v = str(canli.get(anahtar) or "").strip()
        if v:
            return v
    madde = canli.get("madde")
    if isinstance(madde, dict):
        for anahtar in ("oturum_kimligi", "session_id"):
            v = str(madde.get(anahtar) or "").strip()
            if v:
                return v
    return ""


def sohbet_durum(ayar: Ayar) -> dict[str, Any]:
    """Projenin sohbet ve son oturum durumunu okur (yoksa güvenli boş sözlük)."""
    ham = _json_oku(sohbet_yolu(ayar))
    d = _bos_sohbet()
    if ham:
        d["oturum_id"] = str(ham.get("oturum_id") or "")
        d["motor"] = str(ham.get("motor") or "")
        d["model"] = str(ham.get("model") or "")
        d["guncelleme"] = float(ham.get("guncelleme") or 0.0)
        d["okunmamis"] = max(0, int(ham.get("okunmamis") or 0))
        d["durum"] = str(ham.get("durum") or "hazir")
        d["son_hata"] = str(ham.get("son_hata") or "")
        mesajlar = ham.get("mesajlar")
        if isinstance(mesajlar, list):
            d["mesajlar"] = [m for m in mesajlar if isinstance(m, dict)][-MAX_MESAJ:]
    if not d["oturum_id"]:
        sid = _canli_oturum_id(ayar)
        if sid:
            d["oturum_id"] = sid
    return d


def sohbet_okundu(ayar: Ayar) -> dict[str, Any]:
    """Projedeki okunmamış sohbet yanıt sayacını sıfırlar."""
    d = sohbet_durum(ayar)
    d["okunmamis"] = 0
    _atomik_yaz(sohbet_yolu(ayar), d)
    return d


def _dosya_ilk_satirlar(yol: Path, satir_sayisi: int) -> str:
    if not yol.is_file():
        return ""
    try:
        satirlar = yol.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(satirlar[:satir_sayisi]).strip()


def _kompakt_baglam(
    ayar: Ayar,
    mesaj: str,
    onceki_mesajlar: list[dict[str, Any]],
    madde: str = "",
) -> str:
    """Yeni oturum veya `--resume` yedeği için sıfır tam-tarama gerektiren kompakt brifing."""
    parca = [f"Proje: {ayar.ad} ({ayar.kok.as_posix()})"]
    if madde:
        parca.append(f"Aktif madde: {madde}")
    motor_ozet = _dosya_ilk_satirlar(ayar.kok / "MOTOR.md", 25)
    if motor_ozet:
        parca.append("MOTOR.md:\n" + motor_ozet)
    simdi_ozet = _dosya_ilk_satirlar(ayar.harita / "SIMDI.md", 20)
    if simdi_ozet:
        parca.append("SIMDI.md:\n" + simdi_ozet)
    son_oturum = _dosya_ilk_satirlar(ayar.kok / ".varez-beyin" / "Last-Session.md", 15)
    if son_oturum:
        parca.append("Last-Session.md:\n" + son_oturum)
    if onceki_mesajlar:
        ozet_satir = []
        for m in onceki_mesajlar[-4:]:
            rol = "Kullanıcı" if m.get("rol") == "kisi" else ("Ajan" if m.get("rol") == "ajan" else "Sistem")
            metin = str(m.get("metin") or "").replace("\n", " ").strip()[:160]
            if metin:
                ozet_satir.append(f"- {rol}: {metin}")
        if ozet_satir:
            parca.append("Son mesajlar:\n" + "\n".join(ozet_satir))
    brifing = "\n\n".join(parca)
    if len(brifing) > _KOMPAKT_SINIR:
        brifing = brifing[:_KOMPAKT_SINIR] + "\n…"
    kural = "Kural: Yalnız ilgili dosyalara bak, gereksiz tam tarama yapma; kısa ve net yanıt ver."
    return f"{brifing}\n\n{kural}\n\nKullanıcı mesajı:\n{mesaj}"


def _varsayilan_calistirici(ayar: Ayar) -> Callable[[Any], Any]:
    from . import ajan_motoru

    try:
        from varez_beyin.kota import KotaDefteri
        from varez_beyin.yonlendirici import calistir as _calistir
    except ImportError:
        from yh_ajan.kota import KotaDefteri
        from yh_ajan.yonlendirici import calistir as _calistir

    politika = ajan_motoru._politika(ayar)
    kota = KotaDefteri(ayar.harita / "_durum" / "kota.json")

    def _run(istek: Any) -> Any:
        return _calistir(istek, politika=politika, kota=kota)

    return _run


def _ajan_istegi_olustur(**kwargs: Any) -> Any:
    try:
        from varez_beyin.tipler import AjanIstegi
    except ImportError:
        from yh_ajan.tipler import AjanIstegi
    return AjanIstegi(**kwargs)


def _sonuc_metin(sonuc: Any) -> str:
    for alan in ("ozet", "metin", "ham_cikti"):
        v = getattr(sonuc, alan, None)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def _sonuc_ok(sonuc: Any) -> bool:
    return bool(getattr(sonuc, "ok", True))


def sohbet_gonder(
    ayar: Ayar,
    mesaj: str,
    *,
    motor: str = "oto",
    madde: str = "",
    yeni_oturum: bool = False,
    calistirici: Callable[[Any], Any] | None = None,
) -> dict[str, Any]:
    """Projenin ajanına mesaj gönderir; uygunsa aynı oturumu (`--resume`) devam ettirir."""
    temiz = str(mesaj or "").strip()
    if not temiz:
        raise YhHata("mesaj boş olamaz")
    motor_sec = str(motor or "oto").strip().lower() or "oto"
    if motor_sec not in ("oto", "claude", "gemini", "codex", "opencode", "direct_http"):
        raise YhHata(f"desteklenmeyen motor: {motor_sec}")

    d = sohbet_durum(ayar)
    onceki_sid = "" if yeni_oturum else d.get("oturum_id", "")
    onceki_motor = "" if yeni_oturum else d.get("motor", "")
    onceki_mesajlar = list(d.get("mesajlar", []))

    now_ms = int(time.time() * 1000)
    kisi_kayit = {
        "id": f"m-{now_ms}",
        "rol": "kisi",
        "metin": temiz,
        "zaman": _simdi_iso(),
        "madde": madde,
    }
    d["mesajlar"] = [*onceki_mesajlar, kisi_kayit][-MAX_MESAJ:]
    d["durum"] = "calisiyor"
    d["son_hata"] = ""
    d["okunmamis"] = 0
    d["guncelleme"] = time.time()
    _atomik_yaz(sohbet_yolu(ayar), d)

    run = calistirici or _varsayilan_calistirici(ayar)
    devam_edildi = False
    sonuc: Any = None
    hata_mesaj = ""
    denemeler: list[dict[str, Any]] = []  # hangi model ne yaptı / yapamadı (devir zinciri)

    # Yol 1: Var olan Claude oturumunu --resume ile sıfırdan okuma yapmadan uyandır
    resume_denenecek = bool(onceki_sid) and (
        motor_sec == "claude" or (motor_sec == "oto" and onceki_motor in ("claude", ""))
    )
    if resume_denenecek:
        try:
            istek_devam = _ajan_istegi_olustur(
                istem=temiz,
                calisma_dizini=ayar.kok,
                motor="claude",
                gorev_turu="sohbet",
                oturum_kimligi=onceki_sid,
                oturum_devam=True,
                hafif=True,
            )
            aday = run(istek_devam)
            denemeler += list(getattr(aday, "denemeler", ()) or ())
            if _sonuc_ok(aday):
                sonuc = aday
                devam_edildi = True
        except Exception:
            sonuc = None

    # Yol 2: Oturum yoksa veya --resume başarısız olduysa kompakt bağlamla güvenli devam
    if sonuc is None:
        try:
            istek_yeni = _ajan_istegi_olustur(
                istem=_kompakt_baglam(ayar, temiz, onceki_mesajlar, madde=madde),
                calisma_dizini=ayar.kok,
                motor=motor_sec,
                gorev_turu="sohbet",
                oturum_devam=False,
                hafif=True,
            )
            aday = run(istek_yeni)
            denemeler += list(getattr(aday, "denemeler", ()) or ())
            if _sonuc_ok(aday):
                sonuc = aday
            else:
                hata_mesaj = str(getattr(aday, "hata", "") or "ajan yanıt veremedi")[:300]
        except Exception as e:
            hata_mesaj = str(e)[:300]

    son_yanit = ""
    if sonuc is not None:
        yeni_sid = str(getattr(sonuc, "oturum_kimligi", "") or "").strip()
        d["oturum_id"] = yeni_sid or onceki_sid
        d["motor"] = str(getattr(sonuc, "motor", "") or ("claude" if devam_edildi else motor_sec))
        d["model"] = str(getattr(sonuc, "model", "") or d.get("model", ""))
        son_yanit = _sonuc_metin(sonuc) or "(boş yanıt)"
        ajan_kayit = {
            "id": f"a-{int(time.time() * 1000)}",
            "rol": "ajan",
            "metin": son_yanit,
            "zaman": _simdi_iso(),
            "motor": d["motor"],
            "model": d["model"],
            "devam_edildi": devam_edildi,
            "maliyet_usd": float(getattr(sonuc, "maliyet_usd", 0.0) or 0.0),
            "denemeler": denemeler,
        }
        d["mesajlar"] = [*d["mesajlar"], ajan_kayit][-MAX_MESAJ:]
        d["durum"] = "hazir"
        d["son_hata"] = ""
        d["okunmamis"] = int(d.get("okunmamis") or 0) + 1
    else:
        d["durum"] = "hata"
        d["son_hata"] = hata_mesaj or "bilinmeyen hata"
        d["okunmamis"] = int(d.get("okunmamis") or 0) + 1
        d["mesajlar"] = [
            *d["mesajlar"],
            {
                "id": f"s-{int(time.time() * 1000)}",
                "rol": "sistem",
                "metin": f"Hata: {d['son_hata']}",
                "zaman": _simdi_iso(),
                "denemeler": denemeler,
            },
        ][-MAX_MESAJ:]

    d["guncelleme"] = time.time()
    _atomik_yaz(sohbet_yolu(ayar), d)
    return {**d, "son_yanit": son_yanit, "devam_edildi": devam_edildi}


def _proje_bildirimleri(ad: str, kok: Path, grup: str, harita_yolu: Path) -> tuple[list[dict[str, Any]], bool]:
    bildirimler: list[dict[str, Any]] = []
    calisiyor = False

    harita_json = _json_oku(harita_yolu / "_durum" / "harita.json")
    if harita_json:
        kisiden = (harita_json.get("pano") or {}).get("kisiden") or {}
        for q in kisiden.get("sorular") or []:
            if not isinstance(q, dict):
                continue
            kod = str(q.get("kod") or "")
            metin = str(q.get("soru") or q.get("sade") or q.get("baslik") or "")
            bildirimler.append(
                {
                    "kimlik": f"soru:{ad}:{kod or metin[:30]}",
                    "proje": ad,
                    "kok": str(kok),
                    "grup": grup,
                    "tur": "soru",
                    "kod": kod,
                    "baslik": f"Soru bekliyor{(' · ' + kod) if kod else ''}",
                    "ozet": metin[:120],
                    "oncelik": 2,
                    "zaman": 0.0,
                }
            )
        for k in kisiden.get("kapilar") or []:
            if not isinstance(k, dict):
                continue
            kod = str(k.get("kod") or "")
            metin = str(k.get("sade") or k.get("baslik") or "")
            bildirimler.append(
                {
                    "kimlik": f"onay:{ad}:{kod or metin[:30]}",
                    "proje": ad,
                    "kok": str(kok),
                    "grup": grup,
                    "tur": "onay",
                    "kod": kod,
                    "baslik": f"Onay bekliyor{(' · ' + kod) if kod else ''}",
                    "ozet": metin[:120],
                    "oncelik": 3,
                    "zaman": 0.0,
                }
            )

    sohbet = _json_oku(harita_yolu / "_durum" / SOHBET_DOSYASI)
    if sohbet:
        durum = str(sohbet.get("durum") or "hazir")
        zaman = float(sohbet.get("guncelleme") or 0.0)
        if durum == "calisiyor" and time.time() - zaman < 1800:  # yarıda kalan süreç sayılmaz
            calisiyor = True
        okunmamis = int(sohbet.get("okunmamis") or 0)
        if okunmamis > 0:
            mesajlar = [m for m in (sohbet.get("mesajlar") or []) if isinstance(m, dict)]
            son_ajan = next((m for m in reversed(mesajlar) if m.get("rol") == "ajan"), None)
            if son_ajan:
                mid = str(son_ajan.get("id") or int(zaman))
                mtr = str(son_ajan.get("motor") or sohbet.get("motor") or "ajan")
                bildirimler.append(
                    {
                        "kimlik": f"sohbet:{ad}:{mid}",
                        "proje": ad,
                        "kok": str(kok),
                        "grup": grup,
                        "tur": "sohbet",
                        "kod": "",
                        "baslik": f"Yanıt geldi ({mtr})",
                        "ozet": str(son_ajan.get("metin") or "").replace("\n", " ")[:120],
                        "oncelik": 0,
                        "zaman": zaman,
                    }
                )
        if durum == "hata" and sohbet.get("son_hata"):
            bildirimler.append(
                {
                    "kimlik": f"hata:{ad}:{int(zaman)}",
                    "proje": ad,
                    "kok": str(kok),
                    "grup": grup,
                    "tur": "hata",
                    "kod": "",
                    "baslik": "Sohbet hatası",
                    "ozet": str(sohbet.get("son_hata") or "")[:120],
                    "oncelik": 1,
                    "zaman": zaman,
                }
            )
    return bildirimler, calisiyor


def bildirim_kutusu(ayar: Ayar) -> dict[str, Any]:
    """Sürücü + kayıtlı tüm `[[motor]]` projelerinden salt-okuma bildirim gelen kutusu."""
    tum_bildirim: list[dict[str, Any]] = []
    calisanlar: list[str] = []
    gorulen_kok: set[str] = set()

    adaylar: list[tuple[str, Path, str, Path]] = [(ayar.ad, ayar.kok.resolve(), "merkez", ayar.harita)]
    gorulen_kok.add(str(ayar.kok.resolve()).casefold())
    for m in motorlar(ayar):
        if not m.kok.is_dir():
            continue
        rkok = m.kok.resolve()
        if str(rkok).casefold() in gorulen_kok:
            continue
        gorulen_kok.add(str(rkok).casefold())
        harita_yolu = rkok / "yol-haritasi"
        if (rkok / AYAR_ADI).is_file():
            try:
                oa = dataclasses.replace(yukle(rkok), salt_okuma=True)
                harita_yolu = oa.harita
            except (OSError, YhHata, ValueError):
                pass
        adaylar.append((m.ad, rkok, m.grup or "diger", harita_yolu))

    for ad, rkok, grup, hy in adaylar:
        bs, cal = _proje_bildirimleri(ad, rkok, grup, hy)
        tum_bildirim.extend(bs)
        if cal:
            calisanlar.append(ad)

    tum_bildirim.sort(key=lambda b: (int(b.get("oncelik", 9)), -float(b.get("zaman", 0.0)), str(b.get("proje", ""))))
    return {
        "toplam": len(tum_bildirim),
        "calisanlar": calisanlar,
        "bildirimler": tum_bildirim,
    }


def bildirim_metni(veri: dict[str, Any]) -> str:
    cal = veri.get("calisanlar") or []
    bs = veri.get("bildirimler") or []
    satirlar = [f"bildirim gelen kutusu: {veri.get('toplam', len(bs))} kayıt"]
    if cal:
        satirlar.append("çalışanlar: " + ", ".join(cal))
    for b in bs:
        satirlar.append(f"- [{b['proje']}] {b['baslik']}: {b['ozet']}")
    return "\n".join(satirlar)


def model_gunlugu(adet: int = 8) -> list[dict[str, Any]]:
    """Ortak model iş günlüğünün son kayıtları (`varez_beyin` yoksa boş)."""
    try:
        from varez_beyin import gunluk
    except ImportError:
        return []
    return gunluk.son(adet)


def sohbet_metni(veri: dict[str, Any]) -> str:
    sid = veri.get("oturum_id") or "(yeni oturum)"
    satirlar = [f"sohbet · durum: {veri.get('durum', 'hazir')} · oturum: {sid} · motor: {veri.get('motor') or 'oto'}"]
    for m in (veri.get("mesajlar") or [])[-8:]:
        rol = m.get("rol", "?")
        metin = str(m.get("metin") or "").replace("\n", " ")[:180]
        satirlar.append(f"  {rol}: {metin}")
    return "\n".join(satirlar)

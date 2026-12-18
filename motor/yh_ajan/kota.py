"""Ortak kota, bütçe, kişi ayarı ve Windows kasa erişimi (`~/.yolharitasi/kota_durumu.json`).

Hem `00-YOL-HARITASI` (`yh-kos`) hem `01-VAREZ-MOTORU` (`varez`) aynı makine durumu dosyasını
atomik olarak okur/yazar. Bir tarafta dolan sağlayıcı kotası veya $18/$20 aylık bütçe freni
öteki tarafta anında görünür.
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import threading
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

KOTA_DOSYASI = "kota_durumu.json"
KISI_DOSYASI = "kisi.toml"
VARSAYILAN_SOGUMA_SN = 300.0  # 429 / geçici limit hatasında sıfırlanma saati yoksa 5 dk soğuma


def ev_dizini() -> Path:
    """`YH_EV` (testlerde yalıtım) yoksa `~/.yolharitasi`."""
    ev = os.environ.get("YH_EV")
    return Path(ev) if ev else Path.home() / ".yolharitasi"


def kisi_ayar_oku(ev: Path | None = None) -> dict[str, Any]:
    """`~/.yolharitasi/kisi.toml` içeriği; dosya yoksa veya sandbox izin vermezse `{}`."""
    yol = (ev or ev_dizini()) / KISI_DOSYASI
    try:
        veri = tomllib.loads(yol.read_text(encoding="utf-8-sig"))
        return veri if isinstance(veri, dict) else {}
    except (FileNotFoundError, PermissionError, OSError, ValueError):
        return {}


def _win_kasa_oku(hedef: str) -> str:
    """Windows Kimlik Bilgisi Yöneticisinden (advapi32.CredReadW) şifre okur; yoksa `""`."""
    if os.name != "nt" or not hedef:
        return ""
    try:
        class _Cred(ctypes.Structure):
            _fields_ = [
                ("Flags", ctypes.c_uint32),
                ("Type", ctypes.c_uint32),
                ("TargetName", ctypes.c_wchar_p),
                ("Comment", ctypes.c_wchar_p),
                ("LastWritten", ctypes.c_uint64),
                ("CredentialBlobSize", ctypes.c_uint32),
                ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                ("Persist", ctypes.c_uint32),
                ("AttributeCount", ctypes.c_uint32),
                ("Attributes", ctypes.c_void_p),
                ("TargetAlias", ctypes.c_wchar_p),
                ("UserName", ctypes.c_wchar_p),
            ]

        adv = ctypes.windll.advapi32
        adv.CredReadW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(_Cred))]
        adv.CredReadW.restype = ctypes.c_bool
        adv.CredFree.argtypes = [ctypes.c_void_p]
        ptr = ctypes.POINTER(_Cred)()
        if not adv.CredReadW(hedef, 1, 0, ctypes.byref(ptr)):  # CRED_TYPE_GENERIC = 1
            return ""
        try:
            c = ptr.contents
            if not c.CredentialBlob or c.CredentialBlobSize == 0:
                return ""
            raw = bytes(ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize))
            for enc in ("utf-16-le", "utf-8"):
                with contextlib.suppress(UnicodeDecodeError):
                    deger = raw.decode(enc).rstrip("\x00").strip()
                    if deger:
                        return deger
            return ""
        finally:
            adv.CredFree(ptr)
    except Exception:  # noqa: BLE001
        return ""


def kasa_anahtar_oku(saglayici: str) -> str:
    """Sağlayıcı API anahtarını kasa + ortamdan okur (`VAREZ/llm/<ad>` öncelikli, `OmniRoute/yh` uyumlu)."""
    ad = saglayici.strip().lower()
    hedefler = [f"VAREZ/llm/{ad}"]
    if ad == "omniroute":
        hedefler.append("OmniRoute/yh")
    for h in hedefler:
        if deger := _win_kasa_oku(h):
            return deger
    if ad == "omniroute":
        return os.environ.get("OMNIROUTE_API_KEY", "").strip()
    return ""


def _ay_anahtari(simdi: float | None = None) -> str:
    dt = datetime.fromtimestamp(simdi if simdi is not None else time.time(), tz=UTC)
    return dt.strftime("%Y-%m")


class KotaDefteri:
    """Sağlayıcı kota ve aylık bütçe durumunu atomik tutan ortak defter."""

    def __init__(self, yol: Path | None = None) -> None:
        self.yol = yol or (ev_dizini() / KOTA_DOSYASI)
        self._kilit = threading.Lock()
        self._bellek: dict[str, Any] = {"saglayicilar": {}, "harcama": {}}

    def _oku(self) -> dict[str, Any]:
        try:
            ham = json.loads(self.yol.read_text(encoding="utf-8"))
            if isinstance(ham, dict):
                ham.setdefault("saglayicilar", {})
                ham.setdefault("harcama", {})
                self._bellek = ham
                return ham
        except (FileNotFoundError, PermissionError, OSError, ValueError):
            pass
        return {
            "saglayicilar": dict(self._bellek.get("saglayicilar", {})),
            "harcama": dict(self._bellek.get("harcama", {})),
        }

    def _yaz(self, veri: dict[str, Any]) -> None:
        self._bellek = veri
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            gecici = self.yol.with_suffix(f".{os.getpid()}.tmp")
            gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            os.replace(gecici, self.yol)
        except (PermissionError, OSError):
            # Sandbox içinde ~/.yolharitasi salt-okuma olabilir: bellek durumu yine tutarlı kalır
            pass

    def durum_oku(self) -> dict[str, Any]:
        with self._kilit:
            return self._oku()

    def limit_kaydet(
        self,
        motor: str,
        limitler: dict[str, dict[str, float | None]],
        *,
        simdi: float | None = None,
    ) -> None:
        t = time.time() if simdi is None else simdi
        with self._kilit:
            veri = self._oku()
            s = veri["saglayicilar"].setdefault(motor, {})
            mevcut = s.get("limitler") if isinstance(s.get("limitler"), dict) else {}
            mevcut.update(limitler)
            s["limitler"] = mevcut
            s["guncelleme"] = t
            self._yaz(veri)

    def hata_kaydet(
        self,
        motor: str,
        sinif: str,
        mesaj: str,
        *,
        soguma_sn: float = VARSAYILAN_SOGUMA_SN,
        simdi: float | None = None,
    ) -> None:
        t = time.time() if simdi is None else simdi
        with self._kilit:
            veri = self._oku()
            s = veri["saglayicilar"].setdefault(motor, {})
            ardisik = int(s.get("ardisik_hata") or 0) + 1
            s["ardisik_hata"] = ardisik
            s["son_hata_sinifi"] = sinif
            s["son_hata"] = mesaj[:240]
            s["hata_zamani"] = t
            if sinif == "limit":
                carpan = min(2 ** max(ardisik - 1, 0), 8)
                s["limit_bitis"] = max(float(s.get("limit_bitis") or 0.0), t + soguma_sn * carpan)
            elif sinif == "erisim":
                # Erişim/giriş hatasında kısa soğuma: aynı oturumda bozuk sağlayıcıya tekrar takılma
                s["limit_bitis"] = max(float(s.get("limit_bitis") or 0.0), t + min(soguma_sn, 120.0))
            self._yaz(veri)

    def basari_kaydet(self, motor: str, maliyet_usd: float = 0.0, *, simdi: float | None = None) -> None:
        t = time.time() if simdi is None else simdi
        ay = _ay_anahtari(t)
        with self._kilit:
            veri = self._oku()
            s = veri["saglayicilar"].setdefault(motor, {})
            s["son_basari"] = t
            s["ardisik_hata"] = 0
            s.pop("son_hata_sinifi", None)
            s.pop("limit_bitis", None)
            if maliyet_usd > 0:
                h = veri["harcama"].setdefault(ay, {"toplam_usd": 0.0, "motorlar": {}})
                h["toplam_usd"] = round(float(h.get("toplam_usd") or 0.0) + maliyet_usd, 6)
                ms = h.setdefault("motorlar", {})
                ms[motor] = round(float(ms.get(motor) or 0.0) + maliyet_usd, 6)
            self._yaz(veri)

    def kota_bollugu(self, motor: str, *, esik: float = 95.0, simdi: float | None = None) -> float:
        """0.0..1.0 arası kota bolluğu puanı (yük dengeleme için: %70+ kullanımda kademeli düşer)."""
        t = time.time() if simdi is None else simdi
        with self._kilit:
            veri = self._oku()
        s = veri.get("saglayicilar", {}).get(motor)
        if not isinstance(s, dict):
            return 1.0
        bitis = float(s.get("limit_bitis") or 0.0)
        if bitis > t:
            return 0.0
        en_yuksek = 0.0
        limitler = s.get("limitler")
        if isinstance(limitler, dict):
            for v in limitler.values():
                if not isinstance(v, dict):
                    continue
                r = v.get("resetsAt")
                r_f = float(r) if isinstance(r, (int, float)) else None
                if r_f is not None and r_f <= t:
                    continue
                en_yuksek = max(en_yuksek, float(v.get("utilization") or 0.0))
        if en_yuksek >= esik:
            return 0.0
        ardisik = int(s.get("ardisik_hata") or 0)
        hata_ceza = min(ardisik * 0.15, 0.45)
        bolluk = 1.0 if en_yuksek <= 50.0 else max(0.15, 1.0 - ((en_yuksek - 50.0) / max(esik - 50.0, 1.0)) * 0.85)
        return round(max(0.05, bolluk - hata_ceza), 4)

    def uygun_mu(self, motor: str, *, esik: float = 95.0, simdi: float | None = None) -> tuple[bool, str]:
        """Sağlayıcı şu an kota/soğuma açısından kullanılabilir mi?"""
        t = time.time() if simdi is None else simdi
        with self._kilit:
            veri = self._oku()
        s = veri.get("saglayicilar", {}).get(motor)
        if not isinstance(s, dict):
            return True, ""
        bitis = float(s.get("limit_bitis") or 0.0)
        if bitis > t:
            return False, f"{motor} kota soğumasında ({int(bitis - t)} sn kaldı)"
        limitler = s.get("limitler")
        if isinstance(limitler, dict):
            for pencere, v in limitler.items():
                if not isinstance(v, dict):
                    continue
                u = float(v.get("utilization") or 0.0)
                r = v.get("resetsAt")
                r_f = float(r) if isinstance(r, (int, float)) else None
                if u >= esik and (r_f is None or r_f > t):
                    return False, f"{motor} {pencere} limiti %{u:.0f} ≥ %{esik:.0f}"
        return True, ""

    def butce_durumu(
        self,
        *,
        aylik_tavan_usd: float = 20.0,
        fren_usd: float = 18.0,
        simdi: float | None = None,
    ) -> dict[str, Any]:
        ay = _ay_anahtari(simdi)
        with self._kilit:
            veri = self._oku()
        h = veri.get("harcama", {}).get(ay, {})
        toplam = float(h.get("toplam_usd") or 0.0) if isinstance(h, dict) else 0.0
        return {
            "ay": ay,
            "harcanan_usd": round(toplam, 4),
            "fren_usd": fren_usd,
            "tavan_usd": aylik_tavan_usd,
            "fren_asildi": fren_usd > 0 and toplam >= fren_usd,
            "tavan_asildi": aylik_tavan_usd > 0 and toplam >= aylik_tavan_usd,
        }

"""YH ortak ajan yürütme profili ve geçmişli yetenek kayıtları.

Bu modül motor seçmez ve yönlendirme yapmaz. Mevcut çalıştırıcıları tanımlar,
test durumlarını kombinasyon kimliğiyle kaydeder ve izinleri kapalı varsayar.
Bir yeteneğin `passed` sayılması yalnız kanıt referanslı JSONL kaydından gelir
(`YetenekDefteri`); profil kurucusu `passed` kabul etmez.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from . import model_degerlendirme

DURUMLAR = frozenset({"unknown", "documented", "passed", "failed", "blocked"})
IZOLASYON_SINIFLARI = frozenset({"host_process", "restricted_wsl", "hypervisor_vm", "unknown"})
ROLLER = frozenset({"planlama", "arastirma", "yazilim", "test", "sistem_yonetimi"})
MOTORLAR = frozenset({"claude-code-cli", "opencode", "continue-cli", "yh-direct-api"})
YETENEKLER = (
    "filesystem_read", "filesystem_write", "filesystem_edit", "filesystem_delete", "bash", "git", "mcp",
    "skills", "hooks", "subagents", "parallel_tasks", "session_resume", "test_run",
)
IZINLER = ("read", "write", "edit", "delete", "bash", "git", "mcp", "paid_api")
_IZIN_YETENEGI = {
    "read": "filesystem_read", "write": "filesystem_write", "edit": "filesystem_edit",
    "delete": "filesystem_delete", "bash": "bash", "git": "git", "mcp": "mcp",
}
_KANIT_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_KATEGORI = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
_HATA_SINIFI = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
_WORKER_ID = re.compile(r"[a-f0-9]{32}")
_HASSAS = re.compile(
    r"(?i)(bearer\s+|authorization\s*[:=]|(?:api[_-]?key|access[_-]?token|token|password|passwd|pwd|secret)\s*[:=]"
    r"|sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9]{20,}|-----begin [a-z ]*private key)"
)


class _Ayar(Protocol):
    @property
    def durum_dizini(self) -> Path: ...


def hassas_mi(metin: str) -> bool:
    """Anahtar, token, parola ya da özel anahtar kalıbı içeriyorsa True."""
    return bool(_HASSAS.search(metin))


def zaman_dogrula(deger: object, ad: str) -> str:
    """Saat dilimli ISO-8601 zamanı UTC'ye çevirip döndürür; serbest metni reddeder."""
    if not isinstance(deger, str) or len(deger) > 40:
        raise ValueError(f"{ad} saat dilimli ISO-8601 zaman olmalı")
    try:
        zaman = datetime.fromisoformat(deger)
    except ValueError as e:
        raise ValueError(f"{ad} saat dilimli ISO-8601 zaman olmalı") from e
    if zaman.tzinfo is None or "T" not in deger:
        raise ValueError(f"{ad} saat dilimli ISO-8601 zaman olmalı")
    return zaman.astimezone(UTC).isoformat(timespec="seconds")


def _simdi() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _hassas_tara(deger: object) -> None:
    """Kayda gidecek her metni dolaşır; hassas kalıp varsa yazmayı durdurur."""
    if isinstance(deger, str):
        if hassas_mi(deger):
            raise ValueError("kayıt hassas bilgi kalıbı içeriyor; yazılmadı")
    elif isinstance(deger, Mapping):
        for k, v in deger.items():
            _hassas_tara(k)
            _hassas_tara(v)
    elif isinstance(deger, (list, tuple)):
        for v in deger:
            _hassas_tara(v)


@dataclass(frozen=True)
class YurutmeProfili:
    """Model + rol + motor ve bu kombinasyonda sınanacak araç/izin profili.

    `yetenekler` yalnız belgelenmiş/bilinen durumları taşır; `passed` yalnız `YetenekDefteri`nden gelir.
    """

    model: str
    rol: str
    motor: str
    motor_surumu: str
    saglayici_rotasi: str
    arac_protokolu: str
    adapter_surumu: str
    izin_profili: str
    yetenekler: dict[str, str] = field(default_factory=dict)
    izinler: dict[str, bool] = field(default_factory=dict)
    ucretli_api_onayi: bool = False
    alt_ajan_izin_profilleri: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model kimliği boş olamaz")
        if hassas_mi(self.model):
            raise ValueError("model kimliği hassas bilgi içeriyor")
        if self.rol not in ROLLER:
            raise ValueError(f"bilinmeyen ajan rolü: {self.rol}")
        if self.motor not in MOTORLAR:
            raise ValueError(f"bilinmeyen yürütme motoru: {self.motor}")
        for ad, deger in (("motor_surumu", self.motor_surumu), ("saglayici_rotasi", self.saglayici_rotasi),
                          ("arac_protokolu", self.arac_protokolu), ("adapter_surumu", self.adapter_surumu),
                          ("izin_profili", self.izin_profili)):
            if not isinstance(deger, str) or not deger.strip() or hassas_mi(deger):
                raise ValueError(f"{ad} boş veya hassas bilgi içeriyor")
        if any(ch in self.saglayici_rotasi for ch in "@?&="):
            raise ValueError("sağlayıcı rotası URL kimlik bilgisi veya sorgu parametresi içeremez")
        if set(self.yetenekler) - set(YETENEKLER):
            raise ValueError("bilinmeyen yetenek adı")
        if any(durum not in DURUMLAR for durum in self.yetenekler.values()):
            raise ValueError("yetenek durumu unknown|documented|passed|failed|blocked olmalı")
        if "passed" in self.yetenekler.values():
            raise ValueError("passed yalnız kanıtlı yetenek kaydından (YetenekDefteri) gelir; kurucuya verilemez")
        if set(self.izinler) - set(IZINLER) or any(type(v) is not bool for v in self.izinler.values()):
            raise ValueError("izinler yalnız bilinen adlar için boolean olabilir")
        if type(self.ucretli_api_onayi) is not bool:
            raise ValueError("ücretli API onayı boolean olmalı")
        if any(not isinstance(p, str) or not p.strip() for p in self.alt_ajan_izin_profilleri):
            raise ValueError("alt ajan izin profilleri adlandırılmış olmalı")
        object.__setattr__(self, "yetenekler", dict(self.yetenekler))
        object.__setattr__(self, "izinler", dict(self.izinler))
        object.__setattr__(self, "alt_ajan_izin_profilleri", tuple(self.alt_ajan_izin_profilleri))

    @property
    def kimlik(self) -> str:
        """Test edilen model/rol/motor/rota/protokol/adapter/izin bileşiminin sabit SHA-256 kimliği."""
        govde = {
            "model": self.model, "rol": self.rol, "motor": self.motor, "motor_surumu": self.motor_surumu,
            "saglayici_rotasi": self.saglayici_rotasi, "arac_protokolu": self.arac_protokolu,
            "adapter_surumu": self.adapter_surumu, "izin_profili": self.izin_profili,
            "izinler": self.izinler, "ucretli_api_onayi": self.ucretli_api_onayi,
            "alt_ajan_izin_profilleri": self.alt_ajan_izin_profilleri,
        }
        ham = json.dumps(govde, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(ham).hexdigest()

    def yetenek_durumu(self, ad: str, defter: YetenekDefteri | None = None) -> str:
        if ad not in YETENEKLER:
            raise ValueError(f"bilinmeyen yetenek: {ad}")
        if defter is not None:
            kayitli = defter.durum(self.kimlik, ad)
            if kayitli is not None:
                return kayitli
        return self.yetenekler.get(ad, "unknown")

    def yetenek_dogrulandi(self, ad: str, defter: YetenekDefteri | None = None) -> bool:
        return defter is not None and self.yetenek_durumu(ad, defter) == "passed"

    def izinli(self, ad: str, *, yetenek: str | None = None, defter: YetenekDefteri | None = None) -> bool:
        """Yalnız açık izin + varsa kanıtlı kayıttan `passed` yetenek izin verir; varsayılan kapalı."""
        if ad not in IZINLER or self.izinler.get(ad, False) is not True:
            return False
        if ad == "paid_api" and not self.ucretli_api_onayi:
            return False
        gerekli = yetenek or _IZIN_YETENEGI.get(ad)
        return gerekli is None or self.yetenek_dogrulandi(gerekli, defter)

    def alt_ajan_izinli(self, rol_ve_profil: str) -> bool:
        return rol_ve_profil in self.alt_ajan_izin_profilleri

    def sozluk(self) -> dict[str, Any]:
        return {
            "kimlik": self.kimlik, "model": self.model, "rol": self.rol, "motor": self.motor,
            "motor_surumu": self.motor_surumu, "saglayici_rotasi": self.saglayici_rotasi,
            "arac_protokolu": self.arac_protokolu, "adapter_surumu": self.adapter_surumu,
            "izin_profili": self.izin_profili, "izinler": dict(self.izinler),
            "ucretli_api_onayi": self.ucretli_api_onayi,
            "alt_ajan_izin_profilleri": list(self.alt_ajan_izin_profilleri),
        }

    @classmethod
    def sozlukten(cls, ham: Mapping[str, Any]) -> YurutmeProfili:
        """Kayıttaki profil sözlüğünden yalnız bilinen alanlarla profil kurar (`kimlik` yeniden hesaplanır)."""
        alanlar = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in ham.items() if k in alanlar})


@dataclass(frozen=True)
class WorkerProfili:
    """Bir test makinesinin ortam anlık görüntüsü; ajan yürütme kimliğinden ayrıdır.

    `worker_id` opak ve kalıcıdır (`kalici_worker_id`). Verilmezse `makine_id` etiketinden
    deterministik türetilir; böylece eski kayıtlar her okunuşta aynı kimliği alır.
    """

    makine_id: str
    isletim_sistemi: str
    yh_surumu: str
    cpu: str
    cpu_cekirdek: int
    ram_toplam_b: int
    gpu: str = "unknown"
    vram_toplam_b: int | None = None
    ajan_motorlari: dict[str, str] = field(default_factory=dict)
    yerel_model_servisleri: tuple[str, ...] = ()
    mcp_servisleri: tuple[str, ...] = ()
    ram_kullanilabilir_b: int | None = None
    vram_kullanilabilir_b: int | None = None
    snapshot_zamani: str = field(default_factory=_simdi)
    worker_id: str = ""
    makine_rolu: str = "worker"
    ajan_motor_surumleri: dict[str, str] = field(default_factory=dict)
    python_surumu: str = "unknown"
    python_yorumlayici: str = "unknown"
    sandbox_provider_id: str = "unknown"
    sandbox_provider_surumu: str = "unknown"
    izolasyon_sinifi: str = "unknown"
    guvenlik_profili: str = "unknown"
    test_edilmis_yetenekler: dict[str, str] = field(default_factory=dict)
    kaynak_durumu: dict[str, int | str | bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for ad, metin in (("makine_id", self.makine_id), ("isletim_sistemi", self.isletim_sistemi),
                          ("yh_surumu", self.yh_surumu), ("cpu", self.cpu), ("gpu", self.gpu)):
            if not isinstance(metin, str) or not metin.strip() or hassas_mi(metin):
                raise ValueError(f"{ad} boş, eksik veya hassas bilgi içeriyor")
        if type(self.cpu_cekirdek) is not int or type(self.ram_toplam_b) is not int:
            raise ValueError("CPU ve RAM bilgileri tam sayı olmalı")
        if self.cpu_cekirdek < 1 or self.ram_toplam_b < 1:
            raise ValueError("CPU ve RAM bilgileri pozitif olmalı")
        for miktar in (self.vram_toplam_b, self.ram_kullanilabilir_b, self.vram_kullanilabilir_b):
            if miktar is not None and (type(miktar) is not int or miktar < 0):
                raise ValueError("kaynak miktarları negatif olmayan tam sayı olmalı")
        if set(self.ajan_motorlari) - MOTORLAR:
            raise ValueError("bilinmeyen ajan motoru")
        if any(v not in {"installed", "missing", "unknown"} for v in self.ajan_motorlari.values()):
            raise ValueError("ajan motoru durumu installed|missing|unknown olmalı")
        if self.worker_id == "":
            turet = hashlib.sha256(f"yh-worker-v1:{self.makine_id}".encode()).hexdigest()[:32]
            object.__setattr__(self, "worker_id", turet)
        if not isinstance(self.worker_id, str) or not _WORKER_ID.fullmatch(self.worker_id):
            raise ValueError("worker_id opak 128-bit hex kimlik olmalı")
        if self.makine_rolu not in {"controller", "worker", "controller_worker"}:
            raise ValueError("makine_rolu geçersiz")
        if self.izolasyon_sinifi not in IZOLASYON_SINIFLARI:
            raise ValueError("izolasyon_sinifi geçersiz")
        if set(self.ajan_motor_surumleri) - MOTORLAR or set(self.test_edilmis_yetenekler) - set(YETENEKLER):
            raise ValueError("motor sürümü veya test edilmiş yetenek kimliği geçersiz")
        if any(not isinstance(v, str) or not v.strip() or hassas_mi(v) for v in self.ajan_motor_surumleri.values()):
            raise ValueError("motor sürümü boş veya hassas bilgi içeriyor")
        if any(v not in DURUMLAR for v in self.test_edilmis_yetenekler.values()):
            raise ValueError("test yetenek durumu geçersiz")
        for ad, metin in (("python_surumu", self.python_surumu), ("python_yorumlayici", self.python_yorumlayici),
                          ("sandbox_provider_id", self.sandbox_provider_id),
                          ("sandbox_provider_surumu", self.sandbox_provider_surumu),
                          ("guvenlik_profili", self.guvenlik_profili)):
            if not isinstance(metin, str) or not metin.strip() or hassas_mi(metin):
                raise ValueError(f"{ad} geçersiz veya hassas bilgi içeriyor")
        if any(not isinstance(k, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,64}", k) or type(v) not in {int, str, bool}
               or (isinstance(v, str) and hassas_mi(v)) for k, v in self.kaynak_durumu.items()):
            raise ValueError("kaynak_durumu güvenli skaler alanlardan oluşmalı")
        for ad in (*self.yerel_model_servisleri, *self.mcp_servisleri):
            if not isinstance(ad, str) or not ad.strip() or hassas_mi(ad):
                raise ValueError("servis adları boş veya hassas bilgi içeriyor")
        try:
            datetime.fromisoformat(self.snapshot_zamani)
        except (TypeError, ValueError) as e:
            raise ValueError("worker snapshot zamanı ISO biçiminde olmalı") from e
        object.__setattr__(self, "ajan_motorlari", dict(self.ajan_motorlari))
        object.__setattr__(self, "yerel_model_servisleri", tuple(self.yerel_model_servisleri))
        object.__setattr__(self, "mcp_servisleri", tuple(self.mcp_servisleri))
        object.__setattr__(self, "ajan_motor_surumleri", dict(self.ajan_motor_surumleri))
        object.__setattr__(self, "test_edilmis_yetenekler", dict(self.test_edilmis_yetenekler))
        object.__setattr__(self, "kaynak_durumu", dict(self.kaynak_durumu))

    @property
    def kimlik(self) -> str:
        """Makine ve donanım/araç yapılandırmasının sabit kimliği; çalışma anı kaynakları kimlik dışında kalır."""
        govde = {
            "makine_id": self.makine_id, "isletim_sistemi": self.isletim_sistemi, "yh_surumu": self.yh_surumu,
            "cpu": self.cpu, "cpu_cekirdek": self.cpu_cekirdek, "ram_toplam_b": self.ram_toplam_b,
            "gpu": self.gpu, "vram_toplam_b": self.vram_toplam_b, "ajan_motorlari": self.ajan_motorlari,
            "yerel_model_servisleri": self.yerel_model_servisleri, "mcp_servisleri": self.mcp_servisleri,
            "worker_id": self.worker_id, "makine_rolu": self.makine_rolu, "ajan_motor_surumleri": self.ajan_motor_surumleri,
            "python_surumu": self.python_surumu, "python_yorumlayici": self.python_yorumlayici,
            "sandbox_provider_id": self.sandbox_provider_id, "sandbox_provider_surumu": self.sandbox_provider_surumu,
            "izolasyon_sinifi": self.izolasyon_sinifi, "guvenlik_profili": self.guvenlik_profili,
        }
        ham = json.dumps(govde, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(ham).hexdigest()

    def sozluk(self) -> dict[str, Any]:
        return {
            "kimlik": self.kimlik, "makine_id": self.makine_id, "isletim_sistemi": self.isletim_sistemi,
            "yh_surumu": self.yh_surumu, "cpu": self.cpu, "cpu_cekirdek": self.cpu_cekirdek,
            "ram_toplam_b": self.ram_toplam_b, "ram_kullanilabilir_b": self.ram_kullanilabilir_b,
            "gpu": self.gpu, "vram_toplam_b": self.vram_toplam_b,
            "vram_kullanilabilir_b": self.vram_kullanilabilir_b,
            "snapshot_zamani": self.snapshot_zamani,
            "ajan_motorlari": dict(self.ajan_motorlari), "yerel_model_servisleri": list(self.yerel_model_servisleri),
            "mcp_servisleri": list(self.mcp_servisleri),
            "worker_id": self.worker_id, "makine_rolu": self.makine_rolu,
            "ajan_motor_surumleri": dict(self.ajan_motor_surumleri), "python_surumu": self.python_surumu,
            "python_yorumlayici": self.python_yorumlayici, "sandbox_provider_id": self.sandbox_provider_id,
            "sandbox_provider_surumu": self.sandbox_provider_surumu, "izolasyon_sinifi": self.izolasyon_sinifi,
            "guvenlik_profili": self.guvenlik_profili, "test_edilmis_yetenekler": dict(self.test_edilmis_yetenekler),
            "kaynak_durumu": dict(self.kaynak_durumu),
        }

    @classmethod
    def sozlukten(cls, ham: Mapping[str, Any]) -> WorkerProfili:
        """Kayıttaki sözlükten yalnız bilinen alanlarla profil kurar; eski kayıtlar deterministik kimlik alır."""
        alanlar = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in ham.items() if k in alanlar})


def worker_kimlik_yolu(ayar: _Ayar) -> Path:
    """Makineye özel, git dışı kalıcı Worker kimliği dosyası (`_durum/` .gitignore'da, MOT-EKP-2a)."""
    return ayar.durum_dizini / "eko" / "worker-id"


def kalici_worker_id(dosya: Path) -> str:
    """Varsa kayıtlı opak Worker kimliğini okur, yoksa bir kez üretip yazar. Donanım/kişi bilgisi kullanmaz.

    Bozuk içerikli dosya üzerine yazılmaz; hata verilir.
    """
    for _ in range(2):
        try:
            icerik = dosya.read_text(encoding="ascii").strip()
        except FileNotFoundError:
            dosya.parent.mkdir(parents=True, exist_ok=True)
            yeni = secrets.token_hex(16)
            try:
                tanitici = os.open(dosya, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                continue  # eşzamanlı üretim: diğerinin yazdığını oku
            with os.fdopen(tanitici, "w", encoding="ascii", newline="\n") as f:
                f.write(yeni + "\n")
            return yeni
        except (OSError, UnicodeDecodeError) as e:
            raise ValueError(f"Worker kimliği okunamadı ({type(e).__name__})") from e
        if not _WORKER_ID.fullmatch(icerik):
            raise ValueError("kayıtlı Worker kimliği bozuk; dosya değiştirilmedi")
        return icerik
    raise ValueError("Worker kimliği üretilemedi")


def _refs_dogrula(refs: object) -> list[str]:
    if not isinstance(refs, (list, tuple)) or any(not isinstance(r, str) or not _KANIT_REF.fullmatch(r) for r in refs):
        raise ValueError("kanıt referansı yalnızca hassas olmayan opak kimlik olabilir")
    temiz = list(refs)
    if any(hassas_mi(r) for r in temiz):
        raise ValueError("kanıt referansı hassas bilgi içeriyor")
    return temiz


def _sonuc_dogrula(durum: object, refs: list[str]) -> str:
    if durum not in DURUMLAR - {"unknown", "documented"}:
        raise ValueError("test sonucu passed|failed|blocked olmalı")
    if durum == "passed" and not refs:
        raise ValueError("passed sonucu en az bir kanıt referansı ister")
    return str(durum)


def yetenek_kaydi(
    profil: YurutmeProfili,
    kategori: str,
    durum: str,
    *,
    hata: BaseException | None = None,
    kanit_referanslari: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Yanıt, istisna mesajı veya dosya yolu almadan güvenli test kaydı üretir."""
    if not isinstance(kategori, str) or not _KATEGORI.fullmatch(kategori) or hassas_mi(kategori):
        raise ValueError("test kategorisi boş, serbest metin ya da hassas olamaz")
    refs = _refs_dogrula(kanit_referanslari)
    return {
        "kayit_tipi": "yurutme_yetenek", "zaman": _simdi(),
        "profil": profil.sozluk(), "kategori": kategori, "durum": _sonuc_dogrula(durum, refs),
        "hata_sinifi": type(hata).__name__ if hata is not None else None,
        "kanit_referanslari": refs,
    }


def _temiz_kayit(kayit: Mapping[str, Any]) -> dict[str, Any]:
    """Kaydı şemaya göre yeniden kurar: bilinmeyen alan düşer, serbest metin ve hassas içerik reddedilir."""
    tur = kayit.get("kayit_tipi")
    if tur not in {"yurutme_yetenek", "worker_profil", "ajan_test"}:
        raise ValueError("bilinmeyen değerlendirme kayıt türü")
    raw = kayit.get("profil")
    if not isinstance(raw, Mapping):
        raise ValueError("profil eksik")
    temiz: dict[str, Any]
    if tur == "worker_profil":
        temiz = {"kayit_tipi": tur, "profil": WorkerProfili.sozlukten(raw).sozluk()}
    elif tur == "yurutme_yetenek":
        profil = YurutmeProfili.sozlukten(raw)
        kategori = kayit.get("kategori")
        if not isinstance(kategori, str) or not _KATEGORI.fullmatch(kategori):
            raise ValueError("yetenek kategorisi geçersiz")
        refs = _refs_dogrula(kayit.get("kanit_referanslari", []))
        hata = kayit.get("hata_sinifi")
        if hata is not None and (not isinstance(hata, str) or not _HATA_SINIFI.fullmatch(hata)):
            raise ValueError("hata sınıfı geçersiz")
        temiz = {
            "kayit_tipi": tur, "zaman": zaman_dogrula(kayit.get("zaman") or _simdi(), "zaman"),
            "profil": profil.sozluk(), "kategori": kategori, "durum": _sonuc_dogrula(kayit.get("durum"), refs),
            "hata_sinifi": hata, "kanit_referanslari": refs,
        }
    else:
        profil = YurutmeProfili.sozlukten(raw)
        if kayit.get("durum") != "blocked" or kayit.get("kategori") != "acceptance_suite":
            raise ValueError("ajan test kaydı bu aşamada yalnız blocked ön koşul sonucu olabilir")
        worker_ref = kayit.get("worker_ref")
        if not isinstance(worker_ref, str) or not re.fullmatch(r"[a-f0-9]{64}", worker_ref):
            raise ValueError("worker profil referansı geçersiz")
        temiz = {
            "kayit_tipi": tur, "baslangic": zaman_dogrula(kayit.get("baslangic") or _simdi(), "baslangic"),
            "bitis": zaman_dogrula(kayit.get("bitis") or _simdi(), "bitis"),
            "profil": profil.sozluk(), "worker_ref": worker_ref, "kategori": "acceptance_suite",
            "durum": "blocked", "hata_sinifi": "IsolationUnavailable",
            "oturum_tahmini": 2, "model_cagrisi_alt_sinir": 2, "model_cagrisi_ust_sinir": None,
            "kanit_referanslari": [],
        }
    _hassas_tara(temiz)
    return temiz


def kaydet_yetenek(ayar: _Ayar, kayit: dict[str, Any]) -> Path:
    """Yürütme kanıtını mevcut JSONL değerlendirme günlüğüne ekler."""
    if kayit.get("kayit_tipi") != "yurutme_yetenek":
        raise ValueError("yalnız yürütme yetenek kaydı yazılabilir")
    return kaydet_kayit(ayar, kayit)


def kaydet_kayit(ayar: _Ayar, kayit: Mapping[str, Any]) -> Path:
    """Yürütme, worker ve harness kayıtlarını doğrulayıp ortak değerlendirme JSONL'sine ekler."""
    return model_degerlendirme.gunluge_ekle(ayar, _temiz_kayit(kayit))


class YetenekDefteri:
    """Kanıtlı yetenek kayıtlarının tek okuyucusu: (profil kimliği, yetenek) için son geçerli durum.

    Şemaya uymayan, kanıtsız `passed` ya da hassas içerikli kayıtlar yok sayılır.
    """

    def __init__(self, durumlar: Mapping[tuple[str, str], str]) -> None:
        self._durumlar = dict(durumlar)

    @classmethod
    def kayitlardan(cls, kayitlar: Iterable[Mapping[str, Any]]) -> YetenekDefteri:
        durumlar: dict[tuple[str, str], str] = {}
        for kayit in kayitlar:
            if not isinstance(kayit, Mapping) or kayit.get("kayit_tipi") != "yurutme_yetenek":
                continue
            try:
                temiz = _temiz_kayit(kayit)
            except (ValueError, TypeError):
                continue
            if temiz["kategori"] in YETENEKLER:
                durumlar[(temiz["profil"]["kimlik"], temiz["kategori"])] = temiz["durum"]
        return cls(durumlar)

    @classmethod
    def oku(cls, ayar: _Ayar) -> YetenekDefteri:
        return cls.kayitlardan(model_degerlendirme.sonuclar(ayar))

    def durum(self, profil_kimligi: str, yetenek: str) -> str | None:
        return self._durumlar.get((profil_kimligi, yetenek))


def claude_adapter(
    calistir: Callable[..., tuple[int, str]], ayar: Any, istem: str, model: str, efor: str, yuva: int | None = None,
) -> tuple[int, str]:
    """İnce uyumluluk katmanı; mevcut claude_calistir sözleşmesini aynen çağırır."""
    return calistir(ayar, istem, model, efor) if yuva is None else calistir(ayar, istem, model, efor, yuva)

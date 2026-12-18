"""3 Katmanlı Hibrit Otomatik Seçim Motoru (`yh_ajan.secici`).

"Bu işi hangi sağlayıcı ve model daha iyi yapar?" sorusunu 3 katmanda yanıtlar:
1. **Deterministik Ön Kapılar (<5 ms, 0 token):** LOCAL_ONLY, aylık bütçe freni, canlı sağlık
   önbelleği (TTL 60 sn), kota/soğuma ve araç yeterlilik doğrulaması.
2. **Hibrit İş Profili Çıkarımı:** Önce 0-token kural + metadata çıkarıcı; görev belirsizse ve
   yerel LLM servisi halihazırda sıcaksa (<= 1.5 sn) strict-JSON anlamsal sınıflandırıcı.
3. **Çok-Faktörlü Puanlama + Öğrenme (`YetenekDefteri`):** Sağlayıcı/model uzmanlık matrisi +
   `yh eval` & gerçek koşu EMA başarı puanı + kota bolluğu + maliyet verimi - gecikme cezası.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .adaptorler import loopback_mu
from .kota import KotaDefteri, ev_dizini
from .tipler import (
    IS_TURLERI,
    AdaySkoru,
    AjanIstegi,
    GorevProfili,
    RotaAdayi,
    SaglayiciDurumu,
)

if TYPE_CHECKING:
    from .yonlendirici import YonlendirmePolitikasi

YETENEK_DOSYASI = "yetenek_skorlari.json"
EMA_ALPHA = 0.25
NOTR_BASARI = 0.75
SAGLIK_TTL_SN = 60.0

# Katman/motor bazlı varsayılan uzmanlık matrisi (0.0..1.0).
# Proje `.yolharitasi.toml` `[yonlendirme.uzmanlik]` veya `kisi.toml` ile ezilebilir.
VARSAYILAN_UZMANLIK: dict[str, dict[str, float]] = {
    "k3b_codex": {
        "kod_yazma": 0.96,
        "hata_ayiklama": 0.97,
        "kod_inceleme": 0.96,
        "mimari_planlama": 0.85,
        "uzun_baglam_analiz": 0.78,
        "gorsel_ui": 0.74,
        "arastirma_belge": 0.75,
        "hizli_sohbet": 0.72,
        "yerel_cihaz_dosya": 0.78,
    },
    "k3a_claude": {
        "kod_yazma": 0.96,
        "hata_ayiklama": 0.95,
        "kod_inceleme": 0.94,
        "mimari_planlama": 0.97,
        "uzun_baglam_analiz": 0.89,
        "gorsel_ui": 0.84,
        "arastirma_belge": 0.88,
        "hizli_sohbet": 0.85,
        "yerel_cihaz_dosya": 0.82,
    },
    "k2_neon": {
        "kod_yazma": 0.88,
        "hata_ayiklama": 0.87,
        "kod_inceleme": 0.89,
        "mimari_planlama": 0.93,
        "uzun_baglam_analiz": 0.98,
        "gorsel_ui": 0.98,
        "arastirma_belge": 0.95,
        "hizli_sohbet": 0.86,
        "yerel_cihaz_dosya": 0.80,
    },
    "k1_hydrogen": {
        "kod_yazma": 0.78,
        "hata_ayiklama": 0.76,
        "kod_inceleme": 0.79,
        "mimari_planlama": 0.74,
        "uzun_baglam_analiz": 0.86,
        "gorsel_ui": 0.87,
        "arastirma_belge": 0.90,
        "hizli_sohbet": 0.95,
        "yerel_cihaz_dosya": 0.82,
    },
    "k0a_yerel": {
        "kod_yazma": 0.68,
        "hata_ayiklama": 0.65,
        "kod_inceleme": 0.66,
        "mimari_planlama": 0.58,
        "uzun_baglam_analiz": 0.55,
        "gorsel_ui": 0.42,
        "arastirma_belge": 0.72,
        "hizli_sohbet": 0.88,
        "yerel_cihaz_dosya": 0.96,
    },
    "k0b_omniroute": {
        "kod_yazma": 0.72,
        "hata_ayiklama": 0.68,
        "kod_inceleme": 0.73,
        "mimari_planlama": 0.66,
        "uzun_baglam_analiz": 0.74,
        "gorsel_ui": 0.45,
        "arastirma_belge": 0.83,
        "hizli_sohbet": 0.85,
        "yerel_cihaz_dosya": 0.52,
    },
}

_GOREV_TURU_ESLEME: dict[str, str] = {
    "kod": "kod_yazma",
    "kod_yazma": "kod_yazma",
    "hata_ayiklama": "hata_ayiklama",
    "hata": "hata_ayiklama",
    "bugfix": "hata_ayiklama",
    "kod_inceleme": "kod_inceleme",
    "inceleme": "kod_inceleme",
    "review": "kod_inceleme",
    "ikinci_gorus": "kod_inceleme",
    "mimari": "mimari_planlama",
    "mimari_planlama": "mimari_planlama",
    "plan": "mimari_planlama",
    "uzun_baglam": "uzun_baglam_analiz",
    "uzun_baglam_analiz": "uzun_baglam_analiz",
    "gorsel": "gorsel_ui",
    "gorsel_ui": "gorsel_ui",
    "ui": "gorsel_ui",
    "arastirma": "arastirma_belge",
    "arastirma_belge": "arastirma_belge",
    "sohbet": "hizli_sohbet",
    "hizli_sohbet": "hizli_sohbet",
    "yerel": "yerel_cihaz_dosya",
    "yerel_cihaz_dosya": "yerel_cihaz_dosya",
}

_KADEME_IS_TURU: dict[str, str] = {
    "T0_arama": "arastirma_belge",
    "T1_hizli": "hizli_sohbet",
    "T2_standart": "kod_yazma",
    "T3_derin": "mimari_planlama",
    "T4_inceleme": "kod_inceleme",
}

_IPUCLARI: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "gorsel_ui",
        (
            "görsel", "gorsel", "ekran görüntüsü", "ekran goruntusu", "screenshot",
            "tasarım görseli", "resim", "fotoğraf", "fotograf", "kamera", "image",
            "layout", "css", "arayüz", "arayuz", "xr ", "quest 3", "pixel",
        ),
    ),
    (
        "kod_inceleme",
        (
            "kod incele", "code review", "pr incele", "diff incele", "ikinci görüş",
            "ikinci gorus", "güvenlik denetimi", "guvenlik denetimi", "regresyon denetimi",
            "çapraz kontrol", "capraz kontrol", "denetle", "audit",
        ),
    ),
    (
        "hata_ayiklama",
        (
            "hata ayıkla", "hata ayikla", "kök neden", "kok neden", "root cause",
            "traceback", "exception", "crash", "çök", "cokuyor", "test düştü",
            "test dustu", "fail", "bug", "bozuldu", "onar", "düzelt", "duzelt", "fix",
        ),
    ),
    (
        "mimari_planlama",
        (
            "mimari", "architecture", "tasarım kararı", "tasarim karari",
            "sistem tasarımı", "sistem tasarimi", "yol haritası", "yol haritasi",
            "faz planı", "faz plani", "sözleşme tasarla", "sozlesme tasarla",
        ),
    ),
    (
        "uzun_baglam_analiz",
        (
            "tüm repo", "tum repo", "bütün proje", "butun proje", "kod tabanı",
            "kod tabani", "geniş bağlam", "genis baglam", "envanter çıkar",
            "envanter cikar", "baştan sona analiz", "bastan sona analiz",
        ),
    ),
    (
        "arastirma_belge",
        (
            "araştır", "arastir", "research", "karşılaştır", "karsilastir",
            "benchmark", "belge yaz", "doküman", "dokuman", "özetle", "ozetle",
            "rapor hazırla", "rapor hazirla", "readme", "changelog",
        ),
    ),
    (
        "yerel_cihaz_dosya",
        (
            "akıllı ev", "akilli ev", "yazıcı", "yazici", "3b yazıcı", "kamera aç",
            "masaüstü dosya", "klasör düzenle", "klasor duzenle", "local_only",
        ),
    ),
    (
        "hizli_sohbet",
        (
            "sohbet", "soru cevap", "kısaca açıkla", "kisaca acikla", "merhaba",
            "nasılsın", "nasilsin", "saat kaç", "saat kac",
        ),
    ),
    (
        "kod_yazma",
        (
            "kod yaz", "kodu yaz", "fonksiyon", "sınıf", "sinif", "modül", "modul",
            "implement", "refactor", "test yaz", "testini yaz", "python", "typescript",
            "endpoint", "api ekle", "cli ekle", "paket",
        ),
    ),
)

_EMBED_RE = re.compile(r"(?i)(embed|rerank|bge-|e5-|nomic-embed|text-embedding)")

_SINIF_SEMASI: dict[str, Any] = {
    "type": "object",
    "properties": {
        "is_turu": {"type": "string", "enum": list(IS_TURLERI)},
        "karmasiklik": {"type": "string", "enum": ["S", "M", "L"]},
        "neden": {"type": "string"},
    },
    "required": ["is_turu", "karmasiklik"],
    "additionalProperties": False,
}

_SINIF_SISTEM = (
    "Görev sınıflandırıcısın. Verilen görev metnini yalnız JSON olarak sınıfla. "
    "is_turu: kod_yazma | hata_ayiklama | kod_inceleme | mimari_planlama | "
    "uzun_baglam_analiz | gorsel_ui | arastirma_belge | hizli_sohbet | yerel_cihaz_dosya. "
    "karmasiklik: S (basit/tek adım), M (orta/normal), L (karmaşık/çok dosyalı/mimari)."
)


class YetenekDefteri:
    """`yh eval` ve gerçek ajan koşularından (motor, model, is_turu) başarı EMA defteri."""

    def __init__(self, yol: Path | None = None) -> None:
        self.yol = yol or (ev_dizini() / YETENEK_DOSYASI)
        self._kilit = threading.Lock()
        self._bellek: dict[str, Any] = {"kayitlar": {}, "eval": {}}

    def _oku(self) -> dict[str, Any]:
        try:
            ham = json.loads(self.yol.read_text(encoding="utf-8"))
            if isinstance(ham, dict):
                ham.setdefault("kayitlar", {})
                ham.setdefault("eval", {})
                self._bellek = ham
                return ham
        except (FileNotFoundError, PermissionError, OSError, ValueError):
            pass
        return {
            "kayitlar": dict(self._bellek.get("kayitlar", {})),
            "eval": dict(self._bellek.get("eval", {})),
        }

    def _yaz(self, veri: dict[str, Any]) -> None:
        self._bellek = veri
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            gecici = self.yol.with_suffix(f".{os.getpid()}.tmp")
            gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            os.replace(gecici, self.yol)
        except (PermissionError, OSError):
            pass

    @staticmethod
    def _anahtar(motor: str, model: str, is_turu: str) -> str:
        return f"{motor.strip().lower()}|{model.strip().lower()}|{is_turu.strip().lower()}"

    def sonuc_kaydet(
        self,
        motor: str,
        model: str,
        is_turu: str,
        basarili: bool,
        *,
        sure_sn: float = 0.0,
        simdi: float | None = None,
    ) -> None:
        """Gerçek bir görev sonucunu EMA ile kaydeder (0 ek token)."""
        t = time.time() if simdi is None else simdi
        hedef = 1.0 if basarili else 0.0
        with self._kilit:
            veri = self._oku()
            for m_key in dict.fromkeys((model.strip(), "")):  # hem model bazlı hem motor geneli (boşsa tek kayıt)
                k = self._anahtar(motor, m_key, is_turu)
                eski = veri["kayitlar"].get(k)
                if not isinstance(eski, dict):
                    eski = {"ema": NOTR_BASARI, "sure_ema": 0.0, "sayi": 0, "basari": 0}
                n = int(eski.get("sayi") or 0) + 1
                ema = float(eski.get("ema", NOTR_BASARI))
                yeni_ema = (1.0 - EMA_ALPHA) * ema + EMA_ALPHA * hedef
                sure_eski = float(eski.get("sure_ema") or 0.0)
                if sure_sn > 0:
                    yeni_sure = sure_sn if sure_eski <= 0 else (1.0 - EMA_ALPHA) * sure_eski + EMA_ALPHA * sure_sn
                else:
                    yeni_sure = sure_eski
                veri["kayitlar"][k] = {
                    "ema": round(yeni_ema, 4),
                    "sure_ema": round(yeni_sure, 2),
                    "sayi": n,
                    "basari": int(eski.get("basari") or 0) + (1 if basarili else 0),
                    "guncelleme": t,
                }
            self._yaz(veri)

    def eval_aktar(
        self,
        motor: str,
        model: str,
        *,
        kod_orani: float,
        arac_orani: float,
        simdi: float | None = None,
    ) -> None:
        """`yh eval` sonucunu ortak yetenek defterine aktarır."""
        t = time.time() if simdi is None else simdi
        with self._kilit:
            veri = self._oku()
            k = f"{motor.strip().lower()}|{model.strip().lower()}"
            veri["eval"][k] = {
                "kod": round(max(0.0, min(1.0, float(kod_orani))), 4),
                "arac": round(max(0.0, min(1.0, float(arac_orani))), 4),
                "guncelleme": t,
            }
            self._yaz(veri)

    def basari_ve_gecikme(self, motor: str, model: str, is_turu: str) -> tuple[float, float]:
        """`(kanitli_basari [0..1], gecikme_cezasi [0..1])` döndürür."""
        with self._kilit:
            veri = self._oku()
        kayitlar = veri.get("kayitlar", {})
        ev = veri.get("eval", {})
        kayit = kayitlar.get(self._anahtar(motor, model, is_turu)) or kayitlar.get(self._anahtar(motor, "", is_turu))
        eval_kayit = ev.get(f"{motor.strip().lower()}|{model.strip().lower()}")

        basari = NOTR_BASARI
        gecikme_ceza = 0.0
        if isinstance(kayit, dict) and int(kayit.get("sayi") or 0) > 0:
            basari = float(kayit.get("ema", NOTR_BASARI))
            sure = float(kayit.get("sure_ema") or 0.0)
            # 120 sn üzeri ortalama sürelerde kademeli ceza (en çok 1.0)
            if sure > 30.0:
                gecikme_ceza = min(1.0, (sure - 30.0) / 300.0)

        if isinstance(eval_kayit, dict):
            kod_p = float(eval_kayit.get("kod", NOTR_BASARI))
            arac_p = float(eval_kayit.get("arac", NOTR_BASARI))
            eval_p = 0.6 * kod_p + 0.4 * arac_p
            kayit_var = isinstance(kayit, dict) and int(kayit.get("sayi") or 0) > 0
            basari = 0.65 * basari + 0.35 * eval_p if kayit_var else eval_p

        return round(max(0.0, min(1.0, basari)), 4), round(max(0.0, min(1.0, gecikme_ceza)), 4)

    def durum_oku(self) -> dict[str, Any]:
        with self._kilit:
            return self._oku()


class SaglikOnbellegi:
    """`yokla_hepsi()` sonuçlarını kısa süreli (TTL 60 sn) önbellekte tutar."""

    def __init__(self, ttl_sn: float = SAGLIK_TTL_SN) -> None:
        self.ttl_sn = ttl_sn
        self._kilit = threading.Lock()
        self._zaman = 0.0
        self._veri: dict[str, SaglayiciDurumu] | None = None

    def al(
        self,
        yoklayici: Callable[[], dict[str, SaglayiciDurumu]],
        *,
        tazele: bool = False,
        simdi: float | None = None,
    ) -> dict[str, SaglayiciDurumu]:
        t = time.monotonic() if simdi is None else simdi
        with self._kilit:
            if not tazele and self._veri is not None and (t - self._zaman) < self.ttl_sn:
                return dict(self._veri)
        taze = yoklayici()
        with self._kilit:
            self._veri = dict(taze)
            self._zaman = t
        return dict(taze)

    def sifirla(self) -> None:
        with self._kilit:
            self._veri = None
            self._zaman = 0.0


_GENEL_SAGLIK = SaglikOnbellegi()


def canli_yerel_uc_bul(politika: YonlendirmePolitikasi, *, zaman_asimi: float = 0.4) -> tuple[str, str] | None:
    """Çalışan ilk loopback sohbet modeli ucunu `(adres, model_id)` olarak bulur; yalnız embedding varsa atlar."""
    aday_adresler: list[str] = []
    for adr in (
        politika.yerel_http_adres,
        politika.strata_adres,
        "http://127.0.0.1:10100/inference/v1",
        "http://127.0.0.1:8091/v1",
        politika.lm_studio_adres,
    ):
        temiz = adr.strip().rstrip("/")
        if temiz and loopback_mu(temiz) and temiz not in aday_adresler:
            aday_adresler.append(temiz)

    for adres in aday_adresler:
        url = adres + "/models" if adres.endswith("/v1") else adres + "/v1/models"
        istek_http = urllib.request.Request(url, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(istek_http, timeout=zaman_asimi) as r:
                veri = json.loads(r.read().decode("utf-8", errors="replace"))
        except (OSError, TimeoutError, urllib.error.URLError, ValueError):
            continue
        modeller = veri.get("data", []) if isinstance(veri, dict) else []
        for m in modeller:
            if not isinstance(m, dict):
                continue
            mid = str(m.get("id") or "").strip()
            if mid and not _EMBED_RE.search(mid):
                return adres, mid
    return None


def yerel_llm_sinifla(
    istem: str,
    adres: str,
    model: str,
    *,
    zaman_asimi: float = 1.5,
) -> tuple[str, str, str] | None:
    """Sıcak yerel sohbet modelinden strict JSON `(is_turu, karmasiklik, neden)` alır; hata/timeout → None."""
    if not istem.strip() or not loopback_mu(adres):
        return None
    url = adres.rstrip("/") + ("/chat/completions" if adres.rstrip("/").endswith("/v1") else "/v1/chat/completions")
    govde = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 100,
        "stream": False,
        "messages": [
            {"role": "system", "content": _SINIF_SISTEM},
            {"role": "user", "content": istem.strip()[:1200]},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "yh_gorev_sinifi", "strict": True, "schema": _SINIF_SEMASI},
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(govde, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=zaman_asimi) as r:
            yanit = json.loads(r.read().decode("utf-8", errors="replace"))
        icerik = str(((yanit.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        if "{" not in icerik or "}" not in icerik:
            return None
        veri = json.loads(icerik[icerik.index("{") : icerik.rindex("}") + 1])
    except (OSError, TimeoutError, urllib.error.URLError, ValueError, KeyError, TypeError):
        return None
    tur = str(veri.get("is_turu") or "").strip()
    karm = str(veri.get("karmasiklik") or "M").strip().upper()
    neden = str(veri.get("neden") or "").strip()[:120]
    if tur not in IS_TURLERI:
        return None
    if karm not in ("S", "M", "L"):
        karm = "M"
    return tur, karm, neden


def _gorev_satiri(istem: str) -> str:
    for s in istem.splitlines():
        if re.match(r"\s*görev\s*:", s, re.IGNORECASE):
            return s.split(":", 1)[1].strip()
    return istem.strip()


def gorev_profili_cikar(
    istek: AjanIstegi,
    politika: YonlendirmePolitikasi,
    *,
    yerel_siniflayici: Callable[[str, str, str], tuple[str, str, str] | None] | None = None,
    yerel_bulucu: Callable[[YonlendirmePolitikasi], tuple[str, str] | None] | None = None,
) -> GorevProfili:
    """Katman 2: İsteğin iş profilini çıkarır (önce 0-token kurallar, belirsizde sıcak yerel LLM)."""
    boyut = istek.boyut.strip().upper() if istek.boyut else "M"
    if boyut not in ("S", "M", "L"):
        boyut = "M"
    arac_yog = "yok" if not istek.arac_gerekli else ("okuma" if istek.salt_okuma else "yazma")
    gorsel_var = bool(istek.gorseller)
    uzun_baglam = len(istek.istem) >= 25_000
    baglam = "cok_yuksek" if uzun_baglam else ("dusuk" if boyut == "S" and len(istek.istem) < 2000 else "orta")

    # 1) Kesin üst sinyaller (LOCAL_ONLY, görsel eki, kod_inceleme, açık kademe, açık görev türü)
    if istek.gizlilik.upper() == "LOCAL_ONLY":
        return GorevProfili("yerel_cihaz_dosya", boyut, baglam, arac_yog, gorsel_var, "acik", "LOCAL_ONLY kilidi")
    if gorsel_var or istek.gorev_turu in ("gorsel", "gorsel_ui"):
        return GorevProfili("gorsel_ui", boyut, baglam, arac_yog, True, "acik", "görsel girdi/tür")
    if istek.kod_inceleme or istek.gorev_turu in ("kod_inceleme", "inceleme", "review", "ikinci_gorus"):
        arac_inc = "okuma" if istek.salt_okuma else arac_yog
        return GorevProfili("kod_inceleme", boyut, baglam, arac_inc, False, "acik", "kod inceleme/ikinci görüş")
    if istek.kademe in _KADEME_IS_TURU:
        return GorevProfili(_KADEME_IS_TURU[istek.kademe], boyut, baglam, arac_yog, False, "acik", f"kademe {istek.kademe}")

    acik_tur = _GOREV_TURU_ESLEME.get(istek.gorev_turu.strip().lower(), "")
    if acik_tur and istek.gorev_turu.strip().lower() not in ("", "kod"):
        return GorevProfili(acik_tur, boyut, baglam, arac_yog, acik_tur == "gorsel_ui", "acik", f"açık tür: {istek.gorev_turu}")

    # 2) Metin ipuçları (0-token deterministik)
    odak = _gorev_satiri(istek.istem).casefold()
    tam = istek.istem.casefold()
    for tur, ipuclari in _IPUCLARI:
        if any(ip in odak for ip in ipuclari):
            return GorevProfili(
                tur,
                boyut,
                "cok_yuksek" if tur == "uzun_baglam_analiz" else baglam,
                arac_yog,
                tur == "gorsel_ui",
                "kural",
                f"ipucu: {tur}",
            )
    if uzun_baglam:
        return GorevProfili("uzun_baglam_analiz", "L", "cok_yuksek", arac_yog, False, "kural", "uzun bağlam (>25K karakter)")

    # 3) Belirsiz serbest istemde sıcak yerel LLM varsa anlamsal sınıflandır (<= 1.5 sn, kapalıysa anında atla)
    if istek.yerel_siniflandirici and odak:
        bul = yerel_bulucu or canli_yerel_uc_bul
        sinifla = yerel_siniflayici or yerel_llm_sinifla
        with contextlib.suppress(Exception):
            uc = bul(politika)
            if uc is not None:
                res = sinifla(odak, uc[0], uc[1])
                if res is not None:
                    tur_l, karm_l, neden_l = res
                    return GorevProfili(
                        tur_l,
                        karm_l if not istek.boyut else boyut,
                        "cok_yuksek" if tur_l == "uzun_baglam_analiz" else baglam,
                        arac_yog,
                        tur_l == "gorsel_ui",
                        "yerel_llm",
                        neden_l or f"yerel sınıflandırıcı ({uc[1]})",
                    )

    # 4) Varsayılan: dosya/kod uzantısı geçiyorsa kod_yazma, araçsız kısa metinse hizli_sohbet
    if not istek.arac_gerekli and len(tam) < 300:
        return GorevProfili("hizli_sohbet", boyut, baglam, arac_yog, False, "kural", "kısa araçsız istek")
    return GorevProfili("kod_yazma", boyut, baglam, arac_yog, False, "kural", "varsayılan kod görevi")


def _uzmanlik_puani(aday: RotaAdayi, is_turu: str, politika: YonlendirmePolitikasi) -> float:
    ozel = getattr(politika, "uzmanlik_matrisi", None)
    if isinstance(ozel, Mapping):
        for anahtar in (aday.katman, aday.motor):
            tablo = ozel.get(anahtar)
            if isinstance(tablo, Mapping) and is_turu in tablo:
                return max(0.0, min(1.0, float(tablo[is_turu])))
    tablo = VARSAYILAN_UZMANLIK.get(aday.katman)
    if tablo and is_turu in tablo:
        return tablo[is_turu]
    return 0.70


def _maliyet_verimi(aday: RotaAdayi, profil: GorevProfili) -> float:
    """Basit/orta işlerde hızlı ve ücretsiz katmanlara hafif verim bonusu verir; derin L işlerde güçlü modelleri ezmez."""
    if profil.karmasiklik == "L" or profil.is_turu in ("mimari_planlama", "hata_ayiklama", "kod_inceleme"):
        if aday.katman in ("k3a_claude", "k3b_codex", "k2_neon"):
            return 0.90
        if aday.katman == "k1_hydrogen":
            return 0.65
        return 0.60
    if profil.is_turu in ("hizli_sohbet", "arastirma_belge", "yerel_cihaz_dosya") or profil.karmasiklik == "S":
        return {
            "k0a_yerel": 1.0,
            "k0b_omniroute": 0.96,
            "k1_hydrogen": 0.94,
            "k2_neon": 0.72,
            "k3b_codex": 0.74,
            "k3a_claude": 0.70,
        }.get(aday.katman, 0.75)
    # Normal M boy kod işi
    return {
        "k0a_yerel": 0.85,
        "k0b_omniroute": 0.84,
        "k1_hydrogen": 0.86,
        "k3b_codex": 0.88,
        "k3a_claude": 0.86,
        "k2_neon": 0.82,
    }.get(aday.katman, 0.80)


def adaylari_puanla(
    adaylar: Sequence[RotaAdayi],
    profil: GorevProfili,
    istek: AjanIstegi,
    politika: YonlendirmePolitikasi,
    kota: KotaDefteri,
    yetenek: YetenekDefteri | None = None,
    *,
    simdi: float | None = None,
) -> list[AdaySkoru]:
    """Katman 3: Uygun tüm adayları uzmanlık × kanıtlı başarı × kota bolluğu × maliyet verimi ile sıralar."""
    yd = yetenek or YetenekDefteri()
    sira = list(politika.motor_sirasi)
    onceki = istek.onceki_motor.strip().lower()
    sonuclar: list[AdaySkoru] = []

    for aday in adaylar:
        uzman = _uzmanlik_puani(aday, profil.is_turu, politika)
        basari, gecikme = yd.basari_ve_gecikme(aday.motor, aday.model, profil.is_turu)
        bolluk = kota.kota_bollugu(aday.motor, esik=politika.limit_esigi, simdi=simdi)
        maliyet = _maliyet_verimi(aday, profil)

        # Kullanıcının motor_sirasi tercihi yalnız yakın eşitlikte küçük bağ kırıcıdır (en çok +0.024)
        try:
            idx = sira.index(aday.motor)
            sira_bonus = max(0.0, (len(sira) - idx) / max(len(sira), 1)) * 0.024
        except ValueError:
            sira_bonus = 0.0

        # Çapraz doğrulama / ikinci görüş / başarısızlık sonrası farklı sağlayıcı tercihi
        farklilik = 0.0
        if onceki and aday.motor == onceki:
            farklilik = -0.35

        # Uzun bağlamda geniş pencereli modellere (Gemini Neon / Claude) ek uyum
        baglam_bonus = 0.0
        if profil.baglam_ihtiyaci == "cok_yuksek":
            if aday.katman == "k2_neon":
                baglam_bonus = 0.08
            elif aday.katman == "k3a_claude":
                baglam_bonus = 0.04
            elif aday.katman == "k0a_yerel":
                baglam_bonus = -0.15

        # VAREZ yerel-önce profili: S/M işlerde (sohbet, dosya, ekran, basit/orta kod) yerel direct_http 1. sıradadır;
        # karmaşık L veya tüm-repo/mimari işlerde bulut (Claude/Codex/Gemini) önde kalır.
        yerel_oncelik = 0.0
        etkin_profil = (istek.profil or getattr(politika, "profil", "yh_kalite") or "yh_kalite").strip().lower()
        if (
            etkin_profil == "varez_yerel"
            and aday.katman == "k0a_yerel"
            and aday.motor == "direct_http"
            and profil.karmasiklik != "L"
            and profil.is_turu not in ("mimari_planlama", "uzun_baglam_analiz")
        ):
            yerel_oncelik = 0.34

        toplam = (
            0.42 * uzman
            + 0.23 * basari
            + 0.15 * bolluk
            + 0.10 * maliyet
            - 0.10 * gecikme
            + sira_bonus
            + farklilik
            + baglam_bonus
            + yerel_oncelik
        )
        neden = (
            f"{profil.is_turu}: uzman={uzman:.2f}, basari={basari:.2f}, "
            f"kota={bolluk:.2f}, maliyet={maliyet:.2f}"
        )
        sonuclar.append(
            AdaySkoru(
                aday=aday,
                toplam=round(toplam, 4),
                uzmanlik=round(uzman, 4),
                kanitli_basari=round(basari, 4),
                kota_bollugu=round(bolluk, 4),
                maliyet_verimi=round(maliyet, 4),
                gecikme_cezasi=round(gecikme, 4),
                neden=neden,
            )
        )

    sonuclar.sort(key=lambda x: (-x.toplam, -x.uzmanlik, x.aday.motor))
    return sonuclar


__all__ = [
    "SAGLIK_TTL_SN",
    "VARSAYILAN_UZMANLIK",
    "SaglikOnbellegi",
    "YetenekDefteri",
    "_GENEL_SAGLIK",
    "adaylari_puanla",
    "canli_yerel_uc_bul",
    "gorev_profili_cikar",
    "yerel_llm_sinifla",
]

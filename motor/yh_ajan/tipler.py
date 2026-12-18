"""Ortak AI ajan yürütme veri tipleri ve protokolleri (VAREZ + Yol Haritası tek çekirdek).

Sıfır dış bağımlılık: yalnız Python 3.11+ standart kütüphanesi. Hem `yolharitasi` (`yh-kos`)
hem `varez` (`merkez`, `relay`, `claude`, `selfdev`, `phase`, `night`) bu tek sözleşmeyi kullanır.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

SOZLESME_SURUMU = "1.1.0"
MOTORLAR: tuple[str, ...] = ("claude", "gemini", "codex", "opencode", "direct_http")
CLI_MOTORLAR: tuple[str, ...] = ("claude", "gemini", "codex", "opencode")
VARSAYILAN_OTO_SIRA: tuple[str, ...] = ("claude", "gemini", "codex", "opencode")
IS_TURLERI: tuple[str, ...] = (
    "kod_yazma",
    "hata_ayiklama",
    "kod_inceleme",
    "mimari_planlama",
    "uzun_baglam_analiz",
    "gorsel_ui",
    "arastirma_belge",
    "hizli_sohbet",
    "yerel_cihaz_dosya",
)
KADEMELER: tuple[str, ...] = ("T0_arama", "T1_hizli", "T2_standart", "T3_derin", "T4_inceleme")
KATMAN_SIRASI: tuple[str, ...] = (
    "k0a_yerel",
    "k0b_omniroute",
    "k1_hydrogen",
    "k2_neon",
    "k3a_claude",
    "k3b_codex",
)
YEREL_KATMANLAR: frozenset[str] = frozenset({"k0a_yerel"})
DIS_KATMANLAR: frozenset[str] = frozenset(
    {"k0b_omniroute", "k1_hydrogen", "k2_neon", "k3a_claude", "k3b_codex"}
)
GUVENILIR_CLI_MOTORLAR: frozenset[str] = frozenset({"claude", "gemini", "codex"})


class AjanHatasi(RuntimeError):
    """Ön denetim, gizlilik, bütçe veya sağlayıcı hatası."""

    def __init__(self, mesaj: str, *, kod: str = "hata") -> None:
        super().__init__(mesaj)
        self.kod = kod


@dataclass(frozen=True)
class AjanIstegi:
    """Motordan bağımsız tek ajan çalıştırma isteği."""

    istem: str
    calisma_dizini: Path
    motor: str = "oto"  # "oto" | "claude" | "gemini" | "codex" | "opencode" | "direct_http"
    model: str = ""  # boşsa katman/politika eşlemesinden çözülür
    efor: str = "medium"  # low | medium | high | xhigh
    gizlilik: str = "SAFE_TO_SHARE"  # SAFE_TO_SHARE | LOCAL_ONLY
    boyut: str = "M"  # S | M | L
    gorev_turu: str = "kod"  # sohbet | arastirma | kod | mimari | gorsel | ikinci_gorus
    arac_gerekli: bool = True
    salt_okuma: bool = False
    izin_kipi: str = "auto"  # auto | acceptEdits | plan | default
    zaman_asimi_sn: float = 3600.0
    bosta_asimi_sn: float = 0.0
    yasak_yollar: tuple[str, ...] = ()
    izinli_araclar: tuple[str, ...] = ()
    butce_tavan_usd: float = 0.0
    sema: dict[str, Any] | None = None
    oturum_kimligi: str = ""
    ortam_ek: Mapping[str, str] = field(default_factory=dict)
    dislanacak_motorlar: tuple[str, ...] = ()
    hafif: bool = True
    gecis_izinli: bool = True  # True: kota/erişim hatasında sıradaki uygun sağlayıcıya geçer
    gorseller: tuple[str, ...] = ()  # görsel dosya yolları (codex -i / görsel yönlendirme)
    kod_inceleme: bool = False  # True: inceleme kademesi / codex exec review
    kademe: str = ""  # "" | T0_arama | T1_hizli | T2_standart | T3_derin | T4_inceleme
    onceki_motor: str = ""  # ikinci görüş / yükseltmede farklı sağlayıcı seçimi için
    devir_ozeti: str = ""  # sağlayıcılar arası oturum devrinde taşınan kısa bağlam özeti
    yerel_siniflandirici: bool = True  # sıcak yerel LLM açıksa belirsiz işte anlamsal sınıflandırma
    profil: str = ""  # "" (politika varsayılanı) | "yh_kalite" | "varez_yerel" (yerel-önce, OpenCode'suz)


@dataclass(frozen=True)
class GorevProfili:
    """Hibrit sınıflandırıcının çıkardığı standart iş profili."""

    is_turu: str = "kod_yazma"
    karmasiklik: str = "M"  # S | M | L
    baglam_ihtiyaci: str = "orta"  # dusuk | orta | cok_yuksek
    arac_yogunlugu: str = "yazma"  # yok | okuma | yazma
    gorsel_var: bool = False
    kaynak: str = "kural"  # kural | yerel_llm | acik
    neden: str = ""


@dataclass(frozen=True)
class AdaySkoru:
    """Bir (sağlayıcı, model, katman) adayının açıklanabilir çok-faktörlü puanı."""

    aday: RotaAdayi
    toplam: float
    uzmanlik: float
    kanitli_basari: float
    kota_bollugu: float
    maliyet_verimi: float
    gecikme_cezasi: float
    neden: str = ""


@dataclass(frozen=True)
class AjanOlay:
    """Tüm sağlayıcıların canlı olarak ürettiği tek ortak akış olayı."""

    tur: str  # tool_start | tool_end | text | usage | rate_limit | error | done
    arac: str = ""
    ayrinti: str = ""
    metin: str = ""
    cikti: tuple[str, ...] = ()
    kullanim: dict[str, int] | None = None
    limit: dict[str, dict[str, float | None]] | None = None
    model: str = ""
    hata: str = ""
    zaman: float = 0.0


@dataclass(frozen=True)
class AjanSonucu:
    """Çalıştırma sonrası normalize edilmiş tek sonuç."""

    ok: bool
    cikis_kodu: int
    motor: str
    model: str = ""
    katman: str = ""
    ozet: str = ""
    ham_cikti: str = ""
    kullanim: dict[str, int] | None = None
    araclar: tuple[str, ...] = ()
    limitler: dict[str, dict[str, float | None]] = field(default_factory=dict)
    hata: str = ""
    hata_sinifi: str = ""  # "" | "limit" | "erisim" | "zaman_asimi" | "gizlilik" | "butce" | "calisma"
    sure_sn: float = 0.0
    maliyet_usd: float = 0.0
    yapilandirilmis: Any = None
    denemeler: tuple[dict[str, Any], ...] = ()
    oturum_kimligi: str = ""
    ihlal_yollari: tuple[str, ...] = ()


@dataclass(frozen=True)
class SaglayiciDurumu:
    """Bir sağlayıcının makinedeki gerçek kurulum / erişim durumu."""

    motor: str
    kurulu: bool
    yol: str = ""
    surum: str = ""
    hazir: bool = False
    neden: str = ""
    alt_tur: str = ""  # ör. gemini için "agy" | "gemini"


@dataclass(frozen=True)
class RotaAdayi:
    motor: str
    model: str
    katman: str
    dis: bool
    araclar_izinli: bool


@dataclass(frozen=True)
class RotaKarari:
    """Yönlendiricinin seçtiği birincil aday + otomatik yedekleme kuyruğu."""

    secilen: RotaAdayi | None
    yedekler: tuple[RotaAdayi, ...] = ()
    neden: str = ""
    red_kodu: str = ""  # "" | "local_only_yerel_yok" | "butce_dolu" | "motor_yok"
    profil: GorevProfili | None = None
    skorlar: tuple[AdaySkoru, ...] = ()


OlayDinleyici = Callable[[AjanOlay], None]


class SaglayiciAdaptoru(Protocol):
    """Her AI ajan çalıştırıcısının uyguladığı tek ortak arayüz."""

    ad: str
    istem_stdin: bool

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu: ...

    def komut_kur(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        ozel_komut: str = "",
        gecici_dizin: Path | None = None,
    ) -> list[str]: ...

    def satir_coz(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]: ...

    def sonuc_topla(self, ham: str, durum: dict[str, Any], cikis_kodu: int) -> AjanSonucu: ...

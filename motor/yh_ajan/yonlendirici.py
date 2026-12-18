"""Ortak 6 katmanlı yönlendirici ve kesintisiz çok-sağlayıcılı çalıştırıcı (VAREZ + YH tek kaynak).

`docs/YONLENDIRME_KURALLARI.md` kurallarını doğrudan uygular:
- `k0a_yerel` → `k0b_omniroute` → `k1_hydrogen` → `k2_neon` → `k3a_claude` → `k3b_codex`
- `LOCAL_ONLY` sert gizlilik kilidi: bulut ve OmniRoute kesin yasak, yalnız `k0a_yerel`.
- $18 yumuşak fren / $20 aylık sert tavan: ücretli katmanlar atlanır, ücretsiz Katman 0'a geçilir.
- Araç yeterlilik kapısı: doğrulanmamış ücretsiz/yerel model araç/dosya/komut çalıştırmaz.
- Kesintisiz otomatik geçiş (failover): kota/erişim hatasında sıradaki uygun motora geçer.
"""

from __future__ import annotations

import contextlib
import shutil
import tempfile
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from .adaptorler import (
    DirectHTTPAdaptoru,
    adaptor_al,
    claude_stream_json_cevir,
)
from .guvenlik import YasakYolBekcisi, gizli_icerir_mi, guvenli_calistir, temiz_ortam
from .kota import KotaDefteri, kasa_anahtar_oku, kisi_ayar_oku
from .secici import (
    _GENEL_SAGLIK,
    YetenekDefteri,
    adaylari_puanla,
    gorev_profili_cikar,
)
from .tipler import (
    CLI_MOTORLAR,
    GUVENILIR_CLI_MOTORLAR,
    VARSAYILAN_OTO_SIRA,
    AdaySkoru,
    AjanHatasi,
    AjanIstegi,
    AjanSonucu,
    GorevProfili,
    OlayDinleyici,
    RotaAdayi,
    RotaKarari,
    SaglayiciDurumu,
)

AracDogrulayici = Callable[[str, str], bool]


@dataclass(frozen=True)
class YonlendirmePolitikasi:
    """Proje `.yolharitasi.toml` + `kisi.toml` birleşik yönlendirme politikası."""

    motor: str = "oto"  # "oto" | "claude" | "gemini" | "codex" | "opencode" | "direct_http"
    motor_sirasi: tuple[str, ...] = VARSAYILAN_OTO_SIRA
    butce_aylik_usd: float = 20.0
    butce_fren_usd: float = 18.0
    limit_esigi: float = 95.0
    # Katman -> (motor, model)
    katman_esleme: Mapping[str, tuple[str, str]] = field(
        default_factory=lambda: {
            "k0a_yerel": ("opencode", "qwen/Qwen4-35B-A3B-Q4_K_M"),
            "k0b_omniroute": ("opencode", "omniroute/cfp/openai/gpt-oss-120b"),
            "k1_hydrogen": ("gemini", "gemini-4-hydrogen"),
            "k2_neon": ("gemini", "gemini-4-neon"),
            "k3a_claude": ("claude", "sonnet"),
            "k3b_codex": ("codex", ""),
        }
    )
    # Claude sınıf adından (haiku|sonnet|opus) sağlayıcı bazlı model eşlemesi
    model_esleme: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    # Özel CLI yolları (`kisi.toml [araclar]` veya `[kos]`)
    ozel_komutlar: Mapping[str, str] = field(default_factory=dict)
    # Loopback HTTP servis adresleri
    yerel_http_adres: str = "http://127.0.0.1:8091/v1"
    yerel_http_model: str = "Qwen4-35B-A3B-Q4_K_M"
    strata_adres: str = "http://127.0.0.1:8080/v1"
    lm_studio_adres: str = "http://127.0.0.1:1234/v1"
    omniroute_adres: str = "http://127.0.0.1:20128/v1"
    omniroute_modeller: tuple[str, ...] = (
        "cfp/openai/gpt-oss-120b",
        "cfp/meta-llama/llama-3.3-70b-instruct-fp8-fast",
    )
    arac_guvenilir: tuple[str, ...] = ()
    uzmanlik_matrisi: Mapping[str, Mapping[str, float]] = field(default_factory=dict)
    yerel_siniflandirici: bool = True
    profil: str = "yh_kalite"  # "yh_kalite" | "varez_yerel" (VAREZ yerel-önce, OpenCode'suz en düşük ms)

    @classmethod
    def ayardan(
        cls,
        ham_toml: Mapping[str, Any] | None = None,
        kisi_toml: Mapping[str, Any] | None = None,
    ) -> YonlendirmePolitikasi:
        ham = ham_toml or {}
        kisi = kisi_ayar_oku() if kisi_toml is None else kisi_toml
        kos = ham.get("kos", {}) if isinstance(ham.get("kos"), Mapping) else {}
        yon = ham.get("yonlendirme", {}) if isinstance(ham.get("yonlendirme"), Mapping) else {}
        mrk = ham.get("merkez", {}) if isinstance(ham.get("merkez"), Mapping) else {}
        ys = kisi.get("yerel_servis", {}) if isinstance(kisi.get("yerel_servis"), Mapping) else {}
        arac = kisi.get("araclar", {}) if isinstance(kisi.get("araclar"), Mapping) else {}

        motor = str(kos.get("motor") or "oto").strip().lower()
        ham_sira = kos.get("motor_sirasi")
        if isinstance(ham_sira, list) and ham_sira:
            sira = tuple(str(x).strip().lower() for x in ham_sira if str(x).strip())
        else:
            sira = VARSAYILAN_OTO_SIRA

        yerel_adres = str(
            ys.get("yerel_qwen_adres")
            or ys.get("qwen_adres")
            or yon.get("opencode_yerel_uc")
            or "http://127.0.0.1:8091/v1"
        ).rstrip("/")
        if yerel_adres and not yerel_adres.endswith("/v1"):
            yerel_adres += "/v1"
        yerel_model = str(
            ys.get("yerel_qwen_model")
            or mrk.get("yerel_model")
            or yon.get("opencode_yerel_model")
            or "Qwen4-35B-A3B-Q4_K_M"
        ).strip()
        strata_adres = str(ys.get("strata_adres") or yon.get("strata_uc") or "http://127.0.0.1:8080").rstrip("/")
        if strata_adres and not strata_adres.endswith("/v1"):
            strata_adres += "/v1"
        lm_adres = str(ys.get("lm_studio_adres") or "http://127.0.0.1:1234").rstrip("/")
        if not lm_adres.endswith("/v1"):
            lm_adres += "/v1"
        omni_adres = str(ys.get("omniroute_adres") or yon.get("omniroute_uc") or "http://127.0.0.1:20128").rstrip("/")
        if not omni_adres.endswith("/v1"):
            omni_adres += "/v1"
        omni_ham = yon.get("omniroute_ucretsiz_modeller")
        omni_modeller = (
            tuple(str(m).strip() for m in omni_ham if str(m).strip())
            if isinstance(omni_ham, list) and omni_ham
            else ("cfp/openai/gpt-oss-120b", "cfp/meta-llama/llama-3.3-70b-instruct-fp8-fast")
        )
        ilk_omni = str(mrk.get("omniroute_model") or omni_modeller[0]).strip()
        omni_oc = ilk_omni if ilk_omni.startswith("omniroute/") else f"omniroute/{ilk_omni}"
        yerel_oc = yerel_model if "/" in yerel_model else f"qwen/{yerel_model}"

        katman_esleme: dict[str, tuple[str, str]] = {
            "k0a_yerel": ("opencode", yerel_oc),
            "k0b_omniroute": ("opencode", omni_oc),
            "k1_hydrogen": ("gemini", str(yon.get("hizli_bulut") or "gemini-4-hydrogen").strip()),
            "k2_neon": ("gemini", str(yon.get("derin_bulut") or mrk.get("gemini_model") or "gemini-4-neon").strip()),
            "k3a_claude": ("claude", "sonnet"),
            "k3b_codex": ("codex", str(kos.get("codex_model") or mrk.get("codex_model") or "").strip()),
        }
        # `[kos.katman_esleme]` varsa üstüne yaz
        if isinstance(kos.get("katman_esleme"), Mapping):
            for k, v in kos["katman_esleme"].items():
                if isinstance(v, Mapping) and v.get("motor"):
                    katman_esleme[str(k)] = (str(v["motor"]).strip().lower(), str(v.get("model") or "").strip())

        model_esleme: dict[str, dict[str, str]] = {
            "opencode": {
                "haiku": str(kos.get("opencode_model_haiku") or omni_oc).strip(),
                "sonnet": str(kos.get("opencode_model_sonnet") or omni_oc).strip(),
                "opus": str(kos.get("opencode_model_opus") or omni_oc).strip(),
            },
            "gemini": {
                "haiku": katman_esleme["k1_hydrogen"][1],
                "sonnet": katman_esleme["k1_hydrogen"][1],
                "opus": katman_esleme["k2_neon"][1],
            },
            "codex": {
                "haiku": str(
                    kos.get("codex_model_haiku") or mrk.get("codex_model_haiku") or katman_esleme["k3b_codex"][1]
                ).strip(),
                "sonnet": str(
                    kos.get("codex_model_sonnet") or mrk.get("codex_model_sonnet") or katman_esleme["k3b_codex"][1]
                ).strip(),
                "opus": str(
                    kos.get("codex_model_opus") or mrk.get("codex_model_opus") or katman_esleme["k3b_codex"][1]
                ).strip(),
            },
            "claude": {"haiku": "haiku", "sonnet": "sonnet", "opus": "opus"},
        }

        ozel_komutlar: dict[str, str] = {}
        for ad in CLI_MOTORLAR:
            val = str(kos.get(ad) or arac.get(ad) or "").strip()
            if val:
                ozel_komutlar[ad] = val

        guvenilir = tuple(
            str(x).strip()
            for x in (
                *(kos.get("arac_guvenilir", []) if isinstance(kos.get("arac_guvenilir"), list) else []),
                *(mrk.get("arac_guvenilir", []) if isinstance(mrk.get("arac_guvenilir"), list) else []),
            )
            if str(x).strip()
        )

        uzmanlik: dict[str, dict[str, float]] = {}
        ham_uzm = yon.get("uzmanlik")
        if isinstance(ham_uzm, Mapping):
            for k, v in ham_uzm.items():
                if isinstance(v, Mapping):
                    uzmanlik[str(k).strip().lower()] = {
                        str(ik).strip().lower(): float(iv)
                        for ik, iv in v.items()
                        if isinstance(iv, (int, float)) and not isinstance(iv, bool)
                    }

        return cls(
            motor=motor,
            motor_sirasi=sira,
            butce_aylik_usd=float(yon.get("butce_aylik_usd", 20.0)),
            butce_fren_usd=float(yon.get("butce_fren_usd", 18.0)),
            limit_esigi=float(kos.get("limit_esigi", 95.0)),
            katman_esleme=katman_esleme,
            model_esleme=model_esleme,
            ozel_komutlar=ozel_komutlar,
            yerel_http_adres=yerel_adres,
            yerel_http_model=yerel_model,
            strata_adres=strata_adres,
            lm_studio_adres=lm_adres,
            omniroute_adres=omni_adres,
            omniroute_modeller=omni_modeller,
            arac_guvenilir=guvenilir,
            uzmanlik_matrisi=uzmanlik,
            yerel_siniflandirici=bool(yon.get("yerel_siniflandirici", True)),
            profil=str(mrk.get("profil") or yon.get("profil") or kos.get("profil") or "yh_kalite").strip().lower(),
        )


def _model_sinifi(model: str, boyut: str) -> str:
    m = model.strip().lower()
    for s in ("haiku", "sonnet", "opus"):
        if s in m:
            return s
    b = boyut.strip().upper()
    if b == "L":
        return "opus"
    if b == "S":
        return "haiku"
    return "sonnet"


def _model_coz(motor: str, istek: AjanIstegi, politika: YonlendirmePolitikasi, varsayilan: str) -> str:
    if istek.model:
        # OpenCode 'saglayici/model' doğrudan geçer; başka motorun adıysa sınıf üzerinden eşle
        if motor == "opencode" and "/" in istek.model:
            return istek.model
        if motor == "claude" and any(s in istek.model.lower() for s in ("haiku", "sonnet", "opus", "claude")):
            return istek.model
        if motor == "gemini" and any(s in istek.model.lower() for s in ("gemini", "hydrogen", "neon")):
            return istek.model
        if motor == "codex" and any(s in istek.model.lower() for s in ("gpt", "codex", "o3", "o4")):
            return istek.model
    sinif = _model_sinifi(istek.model, istek.boyut)
    es = politika.model_esleme.get(motor, {})
    return es.get(sinif, varsayilan) or varsayilan


def yokla_hepsi(politika: YonlendirmePolitikasi | None = None) -> dict[str, SaglayiciDurumu]:
    """Kurulu tüm CLI motorları ve yerel HTTP servislerini gerçek yoklama ile raporlar."""
    pol = politika or YonlendirmePolitikasi.ayardan()
    sonuc: dict[str, SaglayiciDurumu] = {}
    for ad in CLI_MOTORLAR:
        sonuc[ad] = adaptor_al(ad).yokla(pol.ozel_komutlar.get(ad, ""))
    sonuc["yerel_qwen"] = DirectHTTPAdaptoru(pol.yerel_http_adres).yokla()
    sonuc["yerel_strata"] = DirectHTTPAdaptoru(pol.strata_adres).yokla()
    sonuc["yerel_lmstudio"] = DirectHTTPAdaptoru(pol.lm_studio_adres).yokla()
    omni_key = kasa_anahtar_oku("omniroute")
    sonuc["omniroute"] = DirectHTTPAdaptoru(pol.omniroute_adres, api_key=omni_key).yokla()
    return sonuc


def _arac_izinli_mi(
    motor: str,
    model: str,
    politika: YonlendirmePolitikasi,
    arac_dogrulayici: AracDogrulayici | None,
    *,
    etkin_profil: str = "",
) -> bool:
    if motor in GUVENILIR_CLI_MOTORLAR:
        return True
    if motor == "direct_http":
        if (etkin_profil or politika.profil) == "varez_yerel":
            return True
        if model in politika.arac_guvenilir:
            return True
        if arac_dogrulayici is not None:
            return bool(arac_dogrulayici(motor, model))
        return False
    if model in politika.arac_guvenilir:
        return True
    if "/" in model and model.split("/", 1)[1] in politika.arac_guvenilir:
        return True
    if arac_dogrulayici is not None:
        return bool(arac_dogrulayici(motor, model))
    return False


def _katman_adaylari(
    istek: AjanIstegi,
    politika: YonlendirmePolitikasi,
    arac_dogrulayici: AracDogrulayici | None,
    profil: GorevProfili | None = None,
) -> list[RotaAdayi]:
    """İsteğin gizlilik, iş profili, boyut ve motor sırasına göre aday havuzu."""
    etkin_profil = (istek.profil or politika.profil or "yh_kalite").strip().lower()
    # 1) LOCAL_ONLY sert kilidi: yalnız k0a_yerel (bulut ve OmniRoute KESİN YASAK)
    if istek.gizlilik.upper() == "LOCAL_ONLY":
        oc_motor, oc_model = politika.katman_esleme.get("k0a_yerel", ("opencode", f"qwen/{politika.yerel_http_model}"))
        adaylar: list[RotaAdayi] = []
        if etkin_profil == "varez_yerel":
            arac_dh = _arac_izinli_mi(
                "direct_http", politika.yerel_http_model, politika, arac_dogrulayici, etkin_profil=etkin_profil
            )
            adaylar.append(RotaAdayi("direct_http", politika.yerel_http_model, "k0a_yerel", False, arac_dh))
            return adaylar
        if istek.arac_gerekli and not istek.salt_okuma:
            arac_ok = _arac_izinli_mi(oc_motor, oc_model, politika, arac_dogrulayici, etkin_profil=etkin_profil)
            adaylar.append(RotaAdayi(oc_motor, oc_model, "k0a_yerel", False, arac_ok))
        else:
            adaylar.append(RotaAdayi("direct_http", politika.yerel_http_model, "k0a_yerel", False, False))
            arac_ok_oc = _arac_izinli_mi(oc_motor, oc_model, politika, arac_dogrulayici, etkin_profil=etkin_profil)
            adaylar.append(RotaAdayi(oc_motor, oc_model, "k0a_yerel", False, arac_ok_oc))
        return adaylar

    # 2) Açık motor istendiyse (oto değilse) o motoru öne al
    hedef_motor = (istek.motor or politika.motor or "oto").strip().lower()
    sira_motorlar: list[str] = []
    if hedef_motor != "oto":
        sira_motorlar.append(hedef_motor)
    if etkin_profil == "varez_yerel" and hedef_motor == "oto" and "direct_http" not in sira_motorlar:
        sira_motorlar.append("direct_http")
    if istek.gecis_izinli or hedef_motor == "oto":
        for m in politika.motor_sirasi:
            if m not in sira_motorlar:
                sira_motorlar.append(m)

    dislanan = {m.strip().lower() for m in istek.dislanacak_motorlar if m.strip()}
    is_turu = profil.is_turu if profil is not None else "kod_yazma"
    karm = profil.karmasiklik if profil is not None else (istek.boyut.strip().upper() or "M")
    derin_gemini = (
        karm == "L"
        or is_turu in ("mimari_planlama", "gorsel_ui", "uzun_baglam_analiz", "kod_inceleme", "arastirma_belge", "hata_ayiklama")
        or (profil is not None and profil.baglam_ihtiyaci == "cok_yuksek")
    )

    adaylar = []
    for m in sira_motorlar:
        if m in dislanan:
            continue
        if m == "claude":
            if karm == "L" or is_turu in ("mimari_planlama", "kod_inceleme"):
                vars_c = "opus"
            elif karm == "S" and is_turu == "hizli_sohbet":
                vars_c = "haiku"
            else:
                vars_c = "sonnet"
            model = _model_coz("claude", istek, politika, vars_c)
            adaylar.append(RotaAdayi("claude", model, "k3a_claude", True, True))
        elif m == "gemini":
            katman = "k2_neon" if derin_gemini else "k1_hydrogen"
            vars_m = politika.katman_esleme.get(katman, ("gemini", "gemini-4-neon"))[1]
            model = _model_coz("gemini", istek, politika, vars_m) if istek.model else vars_m
            adaylar.append(RotaAdayi("gemini", model, katman, True, True))
        elif m == "codex":
            vars_m = politika.katman_esleme.get("k3b_codex", ("codex", ""))[1]
            model = _model_coz("codex", istek, politika, vars_m)
            adaylar.append(RotaAdayi("codex", model, "k3b_codex", True, True))
        elif m == "opencode":
            # Önce OmniRoute ücretsiz bulut havuzu (k0b), sonra yerel GPU (k0a)
            omni_m = _model_coz("opencode", istek, politika, politika.katman_esleme.get("k0b_omniroute", ("opencode", ""))[1])
            yerel_m = politika.katman_esleme.get("k0a_yerel", ("opencode", f"qwen/{politika.yerel_http_model}"))[1]
            if omni_m:
                arac_omni = _arac_izinli_mi("opencode", omni_m, politika, arac_dogrulayici)
                adaylar.append(RotaAdayi("opencode", omni_m, "k0b_omniroute", True, arac_omni))
            if yerel_m and yerel_m != omni_m:
                arac_yerel = _arac_izinli_mi("opencode", yerel_m, politika, arac_dogrulayici)
                adaylar.append(RotaAdayi("opencode", yerel_m, "k0a_yerel", False, arac_yerel))
        elif m == "direct_http":
            mdl_dh = istek.model or politika.yerel_http_model
            arac_dh = _arac_izinli_mi("direct_http", mdl_dh, politika, arac_dogrulayici, etkin_profil=etkin_profil)
            adaylar.append(RotaAdayi("direct_http", mdl_dh, "k0a_yerel", False, arac_dh))

    return adaylar


def rotala(
    istek: AjanIstegi,
    politika: YonlendirmePolitikasi | None = None,
    kota: KotaDefteri | None = None,
    *,
    yoklama: Mapping[str, SaglayiciDurumu] | None = None,
    arac_dogrulayici: AracDogrulayici | None = None,
    yetenek: YetenekDefteri | None = None,
    canli_yokla: bool = False,
    yerel_siniflayici: Callable[[str, str, str], tuple[str, str, str] | None] | None = None,
    yerel_bulucu: Callable[[YonlendirmePolitikasi], tuple[str, str] | None] | None = None,
    simdi: float | None = None,
) -> RotaKarari:
    """3 Katmanlı Hibrit Seçim Motoru: ön kapılar → iş profili → çok-faktörlü puanlama."""
    pol = politika or YonlendirmePolitikasi.ayardan()
    kd = kota or KotaDefteri()
    yd = yetenek or YetenekDefteri()
    butce = kd.butce_durumu(aylik_tavan_usd=pol.butce_aylik_usd, fren_usd=pol.butce_fren_usd, simdi=simdi)
    ucretli_yasak = bool(butce["fren_asildi"] or butce["tavan_asildi"])

    # Katman 2: İş profili çıkarımı (0-token kurallar + opsiyonel sıcak yerel LLM)
    etkin_profil = (istek.profil or pol.profil or "yh_kalite").strip().lower()
    # VAREZ yerel-önce profilinde sesli/canlı gecikme yaratmamak için ekstra sınıflandırıcı LLM çağrısı yapılmaz
    sinif_acik = bool(istek.yerel_siniflandirici and pol.yerel_siniflandirici and etkin_profil != "varez_yerel")
    etkin_istek = replace(istek, yerel_siniflandirici=sinif_acik, profil=etkin_profil)
    profil = gorev_profili_cikar(
        etkin_istek,
        pol,
        yerel_siniflayici=yerel_siniflayici,
        yerel_bulucu=yerel_bulucu,
    )

    etkin_yoklama = yoklama
    if etkin_yoklama is None and canli_yokla:
        etkin_yoklama = _GENEL_SAGLIK.al(lambda: yokla_hepsi(pol))

    ham_adaylar = _katman_adaylari(istek, pol, arac_dogrulayici, profil=profil)
    uygunlar: list[RotaAdayi] = []
    nedenler: list[str] = []

    # Katman 1: Deterministik ön kapılar
    for a in ham_adaylar:
        if ucretli_yasak and a.katman in ("k1_hydrogen", "k2_neon", "k3a_claude", "k3b_codex"):
            nedenler.append(f"{a.motor}: aylık bütçe freni ({butce['harcanan_usd']}$ ≥ {pol.butce_fren_usd}$)")
            continue
        if istek.arac_gerekli and not istek.salt_okuma and not a.araclar_izinli:
            nedenler.append(f"{a.motor}({a.model}): araç yeterliliği doğrulanmadı")
            continue
        ok_kota, kota_neden = kd.uygun_mu(a.motor, esik=pol.limit_esigi, simdi=simdi)
        if not ok_kota:
            nedenler.append(kota_neden)
            continue
        if etkin_yoklama is not None:
            anahtar = "yerel_qwen" if a.motor == "direct_http" else a.motor
            dur = etkin_yoklama.get(anahtar)
            if dur is not None and not dur.kurulu:
                nedenler.append(f"{a.motor}: kurulu değil")
                continue
            if dur is not None and a.motor == "direct_http" and not dur.hazir:
                nedenler.append(f"{a.motor}: servis erişilemiyor")
                continue
        uygunlar.append(a)

    if not uygunlar:
        red = (
            "local_only_yerel_yok"
            if istek.gizlilik.upper() == "LOCAL_ONLY"
            else ("butce_dolu" if ucretli_yasak else "motor_yok")
        )
        return RotaKarari(None, (), "; ".join(nedenler) or "uygun AI sağlayıcısı bulunamadı", red_kodu=red, profil=profil)

    # Katman 3: Çok-faktörlü puanlama ("bu işi kim daha iyi yapar?")
    hedef_motor = (istek.motor or pol.motor or "oto").strip().lower()
    puanli: list[AdaySkoru] = adaylari_puanla(uygunlar, profil, istek, pol, kd, yd, simdi=simdi)

    if hedef_motor != "oto":
        # Açıkça istenen motoru en öne sabitler; kalan yedekler yine puan sırasındadır
        birincil = [s for s in puanli if s.aday.motor == hedef_motor]
        digerleri = [s for s in puanli if s.aday.motor != hedef_motor]
        puanli = [*birincil, *digerleri]

    sec_skor = puanli[0]
    sec = sec_skor.aday
    ek = f" (atlanan: {'; '.join(nedenler[:3])})" if nedenler else ""
    ozet = (
        f"{sec.katman} → {sec.motor}"
        + (f"/{sec.model}" if sec.model else "")
        + f" [{profil.is_turu}, skor={sec_skor.toplam:.2f}]"
        + ek
    )
    return RotaKarari(
        sec,
        tuple(s.aday for s in puanli[1:]),
        ozet,
        profil=profil,
        skorlar=tuple(puanli),
    )


_KADEME_ESLEME: dict[str, tuple[str, str]] = {
    # kademe -> (model_sinifi, varsayilan_efor)
    "T0_arama": ("haiku", "low"),
    "T1_hizli": ("haiku", "low"),
    "T2_standart": ("sonnet", "medium"),
    "T3_derin": ("opus", "high"),
    "T4_inceleme": ("opus", "high"),
}


def devir_paketi_hazirla(onceki_motor: str, sonuc: AjanSonucu, calisma_dizini: Path) -> str:
    """Bir sağlayıcı yarıda kesildiğinde (kota/erişim) öteki sağlayıcıya aktarılacak kısa bağlam devir notu."""
    satirlar = [
        f"[SAGLAYICI DEVRI: önceki motor={onceki_motor} ({sonuc.hata_sinifi or 'hata'})]",
        "Önceki sağlayıcı kota/erişim nedeniyle görevi tamamlayamadı; aynı görevi kaldığı yerden bitir.",
    ]
    if sonuc.araclar:
        satirlar.append(f"Önceki araç adımları: {', '.join(sonuc.araclar[-8:])}")
    if sonuc.ozet and sonuc.ozet != sonuc.hata:
        satirlar.append(f"Önceki kısmi özet: {sonuc.ozet[:300]}")
    with contextlib.suppress(Exception):
        import subprocess

        r = subprocess.run(
            ["git", "-C", str(calisma_dizini), "status", "--short"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        degisen = [s.strip() for s in (r.stdout or "").splitlines() if s.strip()][:12]
        if degisen:
            satirlar.append("Çalışma ağacındaki mevcut değişiklikler: " + "; ".join(degisen))
    return "\n".join(satirlar)


def _istem_hazirla(istek: AjanIstegi, *, devir_notu: str = "") -> str:
    parcalar: list[str] = []
    if istek.yasak_yollar and not istek.salt_okuma:
        parcalar.append("[SINIR] Şu yasak yollara kesinlikle dokunma/yazma: " + ", ".join(istek.yasak_yollar[:20]))
    if istek.devir_ozeti.strip():
        parcalar.append(f"[OTURUM DEVRI]\n{istek.devir_ozeti.strip()[:2000]}")
    if devir_notu.strip():
        parcalar.append(devir_notu.strip())
    parcalar.append(istek.istem)
    return "\n\n".join(p for p in parcalar if p)


def calistir(
    istek: AjanIstegi,
    *,
    politika: YonlendirmePolitikasi | None = None,
    kota: KotaDefteri | None = None,
    olay_cb: OlayDinleyici | None = None,
    pid_cb: Callable[[int], None] | None = None,
    iptal_olayi: threading.Event | None = None,
    arac_dogrulayici: AracDogrulayici | None = None,
    yoklama: Mapping[str, SaglayiciDurumu] | None = None,
    surec_baslatici: Callable[..., Any] | None = None,
) -> AjanSonucu:
    """Ortak giriş noktası: politikayı uygular, yasak yolları korur, limit/erişimde bağlam devriyle yedekler."""
    pol = politika or YonlendirmePolitikasi.ayardan()
    kd = kota or KotaDefteri()
    yd = YetenekDefteri()
    if istek.kademe in _KADEME_ESLEME:
        sinif, k_efor = _KADEME_ESLEME[istek.kademe]
        istek = replace(
            istek,
            model=istek.model or sinif,
            efor=istek.efor or k_efor,
            salt_okuma=istek.salt_okuma or istek.kademe in ("T0_arama", "T4_inceleme"),
        )
    karar = rotala(istek, pol, kd, yoklama=yoklama, arac_dogrulayici=arac_dogrulayici, yetenek=yd)
    is_turu = karar.profil.is_turu if karar.profil is not None else "kod_yazma"
    if karar.secilen is None:
        hata_sinif = (
            "gizlilik"
            if karar.red_kodu == "local_only_yerel_yok"
            else ("butce" if karar.red_kodu == "butce_dolu" else "erisim")
        )
        return AjanSonucu(
            ok=False,
            cikis_kodu=2,
            motor=istek.motor,
            ozet=karar.neden,
            hata=karar.neden,
            hata_sinifi=hata_sinif,
        )

    siradakiler = [karar.secilen, *(karar.yedekler if istek.gecis_izinli else ())]
    denemeler: list[dict[str, Any]] = []
    son_sonuc: AjanSonucu | None = None
    devir_notu = ""

    for aday in siradakiler:
        etkin_istem = _istem_hazirla(istek, devir_notu=devir_notu)
        aday_istek = replace(
            istek,
            istem=etkin_istem,
            # Sağlayıcı değiştiğinde önceki sağlayıcıya özel oturum kimliği yeni motora taşınmaz
            oturum_kimligi=istek.oturum_kimligi if (not denemeler) else "",
        )
        if aday.dis and gizli_icerir_mi(aday_istek.istem):
            hata = "istemde gizli anahtar/token kalıbı tespit edildi; dış sağlayıcıya gönderilmedi"
            return AjanSonucu(
                ok=False, cikis_kodu=2, motor=aday.motor, model=aday.model, katman=aday.katman,
                ozet=hata, hata=hata, hata_sinifi="gizlilik", denemeler=tuple(denemeler),
            )

        bekci = (
            YasakYolBekcisi(aday_istek.calisma_dizini, aday_istek.yasak_yollar)
            if (aday_istek.yasak_yollar and not aday_istek.salt_okuma)
            else None
        )
        if bekci is not None:
            bekci.anlik_al()

        bas = time.monotonic()
        if aday.motor == "direct_http":
            adres = pol.omniroute_adres if aday.katman == "k0b_omniroute" else pol.yerel_http_adres
            anahtar = kasa_anahtar_oku("omniroute") if aday.katman == "k0b_omniroute" else ""
            if aday_istek.arac_gerekli and aday.katman == "k0a_yerel":
                from .yerel_dongu import DirectToolLoop

                sonuc = DirectToolLoop(adres, api_key=anahtar).calistir(
                    aday_istek, aday.model, olay_cb=olay_cb, iptal_olayi=iptal_olayi
                )
            else:
                sonuc = DirectHTTPAdaptoru(adres, api_key=anahtar).calistir(aday_istek, aday.model)
            sonuc = replace(sonuc, katman=aday.katman)
        else:
            adaptor = adaptor_al(aday.motor)
            gecici = Path(tempfile.mkdtemp(prefix="yh_ajan_"))
            durum: dict[str, Any] = {}
            try:
                try:
                    komut = adaptor.komut_kur(
                        aday_istek,
                        aday.model,
                        ozel_komut=pol.ozel_komutlar.get(aday.motor, ""),
                        gecici_dizin=gecici,
                    )
                except AjanHatasi as e:
                    sonuc = AjanSonucu(
                        ok=False, cikis_kodu=127 if e.kod == "erisim" else 2,
                        motor=aday.motor, model=aday.model, katman=aday.katman,
                        ozet=str(e), hata=str(e), hata_sinifi=e.kod, sure_sn=time.monotonic() - bas,
                    )
                else:
                    ortam_ek = dict(aday_istek.ortam_ek)
                    if (
                        aday.motor == "opencode"
                        and aday.katman == "k0b_omniroute"
                        and "OMNIROUTE_API_KEY" not in ortam_ek
                        and (anahtar := kasa_anahtar_oku("omniroute"))
                    ):
                        ortam_ek["OMNIROUTE_API_KEY"] = anahtar
                    env = temiz_ortam(ortam_ek)

                    def _satir(s: str, _ad: Any = adaptor, _dur: dict[str, Any] = durum) -> None:
                        for ev in _ad.satir_coz(s, _dur):
                            if olay_cb is not None:
                                olay_cb(ev)

                    try:
                        rc, ham, kesme = guvenli_calistir(
                            komut,
                            cwd=aday_istek.calisma_dizini,
                            env=env,
                            stdin_metin=aday_istek.istem if adaptor.istem_stdin else None,
                            zaman_asimi_sn=aday_istek.zaman_asimi_sn,
                            bosta_asimi_sn=aday_istek.bosta_asimi_sn,
                            satir_cb=_satir,
                            pid_cb=pid_cb,
                            iptal_olayi=iptal_olayi,
                            surec_baslatici=surec_baslatici,
                        )
                    except OSError as e:
                        sonuc = AjanSonucu(
                            ok=False, cikis_kodu=127, motor=aday.motor, model=aday.model, katman=aday.katman,
                            ozet=f"{aday.motor} başlatılamadı: {e}", hata=str(e), hata_sinifi="erisim",
                            sure_sn=time.monotonic() - bas,
                        )
                    else:
                        sonuc = adaptor.sonuc_topla(ham, durum, rc)
                        if kesme:
                            sonuc = replace(
                                sonuc,
                                ok=False,
                                hata=f"{kesme} ({int(aday_istek.zaman_asimi_sn)} sn)",
                                hata_sinifi="zaman_asimi" if "asimi" in kesme else "iptal",
                            )
                        sonuc = replace(
                            sonuc,
                            katman=aday.katman,
                            model=sonuc.model or aday.model,
                            sure_sn=round(time.monotonic() - bas, 3),
                        )
            finally:
                shutil.rmtree(gecici, ignore_errors=True)

        # Sağlayıcıdan bağımsız yasak yol denetimi ve otomatik geri alma
        if bekci is not None:
            ihlaller = bekci.denetle_ve_geri_al()
            if ihlaller:
                hata_i = f"yasak yol ihlali geri alındı ({aday.motor}): {', '.join(ihlaller[:8])}"
                sonuc = replace(
                    sonuc,
                    ok=False,
                    cikis_kodu=2,
                    hata=hata_i,
                    ozet=hata_i,
                    hata_sinifi="guvenlik",
                    ihlal_yollari=tuple(ihlaller),
                )

        # Ortak kota ve yetenek defterlerini güncelle
        if sonuc.limitler:
            kd.limit_kaydet(aday.motor, sonuc.limitler)
        if sonuc.ok:
            kd.basari_kaydet(aday.motor, sonuc.maliyet_usd)
            yd.sonuc_kaydet(aday.motor, sonuc.model or aday.model, is_turu, True, sure_sn=sonuc.sure_sn)
        else:
            if sonuc.hata_sinifi in ("limit", "erisim"):
                kd.hata_kaydet(aday.motor, sonuc.hata_sinifi, sonuc.hata)
            elif sonuc.hata_sinifi not in ("gizlilik", "iptal"):
                yd.sonuc_kaydet(aday.motor, sonuc.model or aday.model, is_turu, False, sure_sn=sonuc.sure_sn)

        denemeler.append(
            {
                "motor": aday.motor,
                "model": sonuc.model or aday.model,
                "katman": aday.katman,
                "ok": sonuc.ok,
                "cikis_kodu": sonuc.cikis_kodu,
                "hata_sinifi": sonuc.hata_sinifi,
                "sure_sn": sonuc.sure_sn,
            }
        )
        son_sonuc = replace(sonuc, denemeler=tuple(denemeler))
        if sonuc.ok:
            return son_sonuc
        # Kota / erişim hatasında veya varez_yerel modunda yerel direct_http başarısızlığında sıradaki sağlayıcıya devret
        yerel_yukselt = (
            aday.motor == "direct_http"
            and (istek.profil or pol.profil) == "varez_yerel"
            and sonuc.hata_sinifi in ("calisma", "zaman_asimi")
        )
        if sonuc.hata_sinifi not in ("limit", "erisim") and not yerel_yukselt:
            return son_sonuc
        devir_notu = devir_paketi_hazirla(aday.motor, sonuc, aday_istek.calisma_dizini)

    assert son_sonuc is not None
    return son_sonuc


__all__ = [
    "YonlendirmePolitikasi",
    "calistir",
    "claude_stream_json_cevir",
    "rotala",
    "yokla_hepsi",
]

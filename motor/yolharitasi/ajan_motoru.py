"""P03 + Ortak AI Ajan Çekirdeği (`yh_ajan`): `yh kos` işçi ajan motorları.

Tek ortak AI çalıştırma katmanı (`motor/yh_ajan/`) üzerinden tüm sağlayıcıları destekler:
- `claude`   — Claude Code CLI (`claude -p --output-format stream-json ...`)
- `gemini`   — Antigravity Gemini 4 CLI (`agy -p`) veya resmi `gemini` CLI
- `codex`    — OpenAI Codex CLI (`codex exec --json -`)
- `opencode` — OpenCode CLI (`opencode run --format json`, OmniRoute + yerel Qwen4/LM Studio)
- `oto`      — Ortak 6 katmanlı yönlendirici (`["claude", "gemini", "codex", "opencode"]` + kota/bütçe failover)

Tüm motorlar canlı akışta ortak `yh_ajan.AjanOlay` üretir (VS Code kokpit + `kos_canli.json` canlı güncellenir)
ve bitişte `claude_bicimi` ile mevcut `yh kos` ölçüm/kayıt sözleşmesine bağlanır.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from yh_ajan import (
    AjanIstegi,
    AjanOlay,
    ClaudeAdaptoru,
    CodexAdaptoru,
    GeminiAdaptoru,
    OpenCodeAdaptoru,
    YonlendirmePolitikasi,
    arac_yolu_bul,
)
from yh_ajan.adaptorler import claude_stream_json_cevir

from .hata import YhHata

if TYPE_CHECKING:
    from .ayar import Ayar

MOTORLAR = ("claude", "gemini", "codex", "opencode", "direct_http", "oto")
VARSAYILAN_MOTOR = "oto"
MODEL_SINIFLARI = ("haiku", "sonnet", "opus")
ISTEM_SINIRI = 30000  # Windows komut satırı 32767 karakter; OpenCode istemi argümandan alır


@dataclass(frozen=True)
class AjanCiktisi:
    """İşçi çıktısının motordan bağımsız özü. `kullanim`: girdi / cikti / cache_okuma / cache_yazma / arac / token
    (`token` = girdi + cache okuma + cache yazma, Claude ölçümüyle aynı anlam); okunamazsa None."""

    ozet: str
    kullanim: dict[str, int] | None = None
    araclar: list[str] = field(default_factory=list)
    model: str = ""
    hata: str = ""


class AjanMotoru(Protocol):
    ad: str
    istem_stdin: bool  # True: istem stdin'den; False: komut satırında

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]: ...

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]: ...

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi: ...


def _kos(ayar: Ayar) -> dict[str, Any]:
    k = ayar.ham.get("kos", {})
    return k if isinstance(k, dict) else {}


def _politika(ayar: Ayar) -> YonlendirmePolitikasi:
    return YonlendirmePolitikasi.ayardan(ayar.ham)


def _gorev_turu(istem: str) -> str:
    """Paket isteminden yönlendiricinin tanıdığı görev türünü çıkar; belirsizde kod varsay."""
    satir = next((s.split(":", 1)[1].strip() for s in istem.splitlines()
                  if re.match(r"\s*görev\s*:", s, re.IGNORECASE)), istem)
    metin = satir.casefold()
    for tur, ipuclari in (
        ("gorsel", ("görsel", "gorsel", "resim", "tasarım görseli", "image")),
        ("mimari", ("mimari", "architecture", "tasarım kararı", "sistem tasarımı")),
        ("arastirma", ("araştır", "research", "inceleme", "karşılaştır", "benchmark")),
        ("sohbet", ("sohbet", "soru cevap", "açıkla")),
    ):
        if any(ipucu in metin for ipucu in ipuclari):
            return tur
    return "kod"


def _komut_bul(ayar: Ayar, ad: str, ortam_adi: str) -> list[str]:
    metin = os.environ.get(ortam_adi) or str(_kos(ayar).get(ad, "")) or ""
    if metin.strip():
        parca = [p.strip('"') for p in shlex.split(metin, posix=os.name != "nt")]
        if len(parca) == 1 and (bulunan := shutil.which(parca[0])):
            parca[0] = bulunan
        return parca
    parca, _ = arac_yolu_bul(ad)
    return parca or [ad]


class ClaudeMotoru:
    """Claude Code CLI işçisi (`claude -p`, MOT-VRM-6b-4)."""

    ad = "claude"
    istem_stdin = True

    def __init__(self) -> None:
        self._adaptor = ClaudeAdaptoru()

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        from . import kos  # kos.oturum_komutu / kos.claude_komutu: testler kos üzerinden yamar

        k = _kos(ayar)
        kip = str(k.get("izin_kipi", "auto"))  # kişi yok: izin sorusu takılırsa madde boş geçer
        return kos.oturum_komutu(kos.claude_komutu(ayar), model, efor, kip, bool(k.get("hafif", True)))

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        return self._adaptor.satir_coz(satir, durum)

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        from . import kos
        from .saglayici import kullanim_ayikla

        olcum = kullanim_ayikla(cikti, ayrinti=True)
        kullanim = None
        model = ""
        if olcum is not None:
            kullanim = {a: int(olcum.get(a, 0)) for a in ("girdi", "cikti", "cache_okuma", "cache_yazma", "arac", "token")}
            model = str(olcum.get("model") or "")
        return AjanCiktisi(ozet=kos._ozet(cikti), kullanim=kullanim, model=model)


def opencode_komutu(ayar: Ayar) -> list[str]:
    """`YH_OPENCODE` ortam değişkeni > `[kos] opencode` ayarı > kurulu `opencode` ikilisi."""
    metin = os.environ.get("YH_OPENCODE") or str(_kos(ayar).get("opencode", "")) or ""
    if metin.strip():
        parca = [p.strip('"') for p in shlex.split(metin, posix=os.name != "nt")]
        if len(parca) == 1 and (bulunan := shutil.which(parca[0])):
            parca[0] = bulunan
        return parca
    parca, _ = arac_yolu_bul("opencode")
    return parca or ["opencode"]


def codex_komutu(ayar: Ayar) -> list[str]:
    """`YH_CODEX` > `[kos] codex` > PATH / VS Code Codex eklentisi `codex.exe`."""
    return _komut_bul(ayar, "codex", "YH_CODEX")


def gemini_komutu(ayar: Ayar) -> list[str]:
    """`YH_GEMINI` > `[kos] gemini` > `agy.exe` (`~/.gemini/bin`) > `gemini` CLI."""
    return _komut_bul(ayar, "gemini", "YH_GEMINI")


def model_sinifi(model: str) -> str | None:
    """kos'un model adı (`haiku`, `sonnet`, `opus` ya da tam Claude kimliği) hangi sınıfa düşer; düşmezse None."""
    m = model.strip().lower()
    return next((s for s in MODEL_SINIFLARI if s in m), None)


def opencode_modeli(ayar: Ayar, model: str) -> str:
    """kos model adı > OpenCode modeli (`sağlayıcı/model`). Ayar yoksa YhHata: işçi başlamaz, neden açık yazılır."""
    if "/" in model:
        return model.strip()  # zaten OpenCode biçimi
    sinif = model_sinifi(model)
    if sinif is None:
        raise YhHata(f"opencode motoru: model {model!r} haiku / sonnet / opus sınıfına düşmüyor")
    deger = str(_kos(ayar).get(f"opencode_model_{sinif}", "")).strip()
    if not deger:
        raise YhHata(
            f"opencode motoru: [kos] opencode_model_{sinif} ayarı yok (ör. opencode_model_{sinif} = \"omniroute/<model>\")"
        )
    return deger


def gemini_modeli(ayar: Ayar, model: str) -> str:
    """kos model adı > Gemini 4 modeli (`gemini-4-hydrogen` | `gemini-4-neon` veya açık model adı)."""
    m = model.strip()
    if m and any(k in m.lower() for k in ("gemini", "hydrogen", "neon")):
        return m
    pol = _politika(ayar)
    sinif = model_sinifi(m) or "sonnet"
    ozel = str(_kos(ayar).get(f"gemini_model_{sinif}", "")).strip()
    if ozel:
        return ozel
    return pol.model_esleme.get("gemini", {}).get(sinif, "gemini-4-neon" if sinif == "opus" else "gemini-4-hydrogen")


def codex_modeli(ayar: Ayar, model: str) -> str:
    """kos model adı > Codex modeli (boşsa Codex kendi varsayılanını kullanır)."""
    m = model.strip()
    if m and any(k in m.lower() for k in ("gpt", "codex", "o3", "o4")):
        return m
    sinif = model_sinifi(m) or "sonnet"
    ozel = str(_kos(ayar).get(f"codex_model_{sinif}", "")).strip() or str(_kos(ayar).get("codex_model", "")).strip()
    if ozel:
        return ozel
    return _politika(ayar).model_esleme.get("codex", {}).get(sinif, "")


class OpencodeMotoru:
    """`opencode run --format json` işçisi (OmniRoute + yerel Qwen4/LM Studio). Ortak `yh_ajan.OpenCodeAdaptoru` kullanır."""

    ad = "opencode"
    istem_stdin = False

    def __init__(self) -> None:
        self._adaptor = OpenCodeAdaptoru()

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        if len(istem) > ISTEM_SINIRI:
            raise YhHata(f"opencode motoru: istem {len(istem)} karakter, komut satırı sınırı {ISTEM_SINIRI}")
        argv = [*opencode_komutu(ayar), "run", istem, "--model", opencode_modeli(ayar, model), "--format", "json"]
        if bool(_kos(ayar).get("opencode_oto", False)):
            argv.append("--auto")
        return argv

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        return self._adaptor.satir_coz(satir, durum)

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        durum: dict[str, Any] = {}
        for s in cikti.splitlines():
            self._adaptor.satir_coz(s, durum)
        sonuc = self._adaptor.sonuc_topla(cikti, durum, 0)
        return AjanCiktisi(
            ozet=sonuc.ozet,
            kullanim=sonuc.kullanim,
            araclar=list(sonuc.araclar),
            model=sonuc.model,
            hata=sonuc.hata,
        )


class CodexMotoru:
    """OpenAI Codex CLI işçisi (`codex exec --json -`). Ortak `yh_ajan.CodexAdaptoru` kullanır."""

    ad = "codex"
    istem_stdin = True

    def __init__(self) -> None:
        self._adaptor = CodexAdaptoru()

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        parca = codex_komutu(ayar)
        if not parca:
            raise YhHata("codex motoru: codex komutu bulunamadı")
        istek = AjanIstegi(
            istem=istem,
            calisma_dizini=Path(ayar.kod_kok),
            motor="codex",
            model=codex_modeli(ayar, model),
            efor=efor,
            izin_kipi=str(_kos(ayar).get("izin_kipi", "auto")),
        )
        ozel = " ".join(f'"{p}"' if " " in p else p for p in parca)
        return self._adaptor.komut_kur(istek, istek.model, ozel_komut=ozel)

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        return self._adaptor.satir_coz(satir, durum)

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        durum: dict[str, Any] = {}
        for s in cikti.splitlines():
            self._adaptor.satir_coz(s, durum)
        sonuc = self._adaptor.sonuc_topla(cikti, durum, 0)
        return AjanCiktisi(
            ozet=sonuc.ozet,
            kullanim=sonuc.kullanim,
            araclar=list(sonuc.araclar),
            model=sonuc.model,
            hata=sonuc.hata,
        )


class GeminiMotoru:
    """Antigravity (`agy -p`) / resmi Gemini CLI işçisi. Ortak `yh_ajan.GeminiAdaptoru` kullanır."""

    ad = "gemini"
    istem_stdin = False

    def __init__(self) -> None:
        self._adaptor = GeminiAdaptoru()

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        parca = gemini_komutu(ayar)
        if not parca:
            raise YhHata("gemini motoru: agy / gemini CLI bulunamadı")
        istek = AjanIstegi(
            istem=istem,
            calisma_dizini=Path(ayar.kod_kok),
            motor="gemini",
            model=gemini_modeli(ayar, model),
            efor=efor,
            izin_kipi=str(_kos(ayar).get("izin_kipi", "auto")),
        )
        ozel = " ".join(f'"{p}"' if " " in p else p for p in parca)
        return self._adaptor.komut_kur(istek, istek.model, ozel_komut=ozel)

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        return self._adaptor.satir_coz(satir, durum)

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        durum: dict[str, Any] = {}
        for s in cikti.splitlines():
            self._adaptor.satir_coz(s, durum)
        sonuc = self._adaptor.sonuc_topla(cikti, durum, 0)
        return AjanCiktisi(
            ozet=sonuc.ozet,
            kullanim=sonuc.kullanim,
            araclar=list(sonuc.araclar),
            model=sonuc.model,
            hata=sonuc.hata,
        )


def motor_sec(ayar: Ayar, istem: str = "") -> AjanMotoru:
    """`[kos] motor = claude | gemini | codex | opencode | oto`; yoksa oto. Bilinmeyen değer YhHata."""
    ad = str(_kos(ayar).get("motor", VARSAYILAN_MOTOR)).strip().lower() or VARSAYILAN_MOTOR
    if ad == "oto":
        return oto_motor_sec(ayar, istem=istem)
    return motor_adla(ad, "[kos] motor")


def _kisa_secim_nedeni(neden: str) -> str:
    """RotaKarari.neden metninden panel / durum satırına uygun kısa seçim gerekçesi çıkarır."""
    s = (neden or "").strip()
    if not s:
        return ""
    m = re.search(r"\[([^\]]+)\]", s)
    if m:
        return m.group(1).strip()[:80]
    return s.split(" (atlanan:", 1)[0].strip()[:80]


class DirectHttpMotoru:
    """OpenCode'suz doğrudan loopback HTTP yerel işçi (`127.0.0.1:8091` Qwen4 + `DirectToolLoop`)."""

    ad = "direct_http"
    istem_stdin = True

    def __init__(self) -> None:
        self._adaptor = ClaudeAdaptoru()

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        import sys

        pol = _politika(ayar)
        hedef_model = model if (model and model not in MODEL_SINIFLARI) else pol.yerel_http_model
        return [
            sys.executable,
            "-m",
            "yh_ajan.yerel_dongu",
            "--adres",
            pol.yerel_http_adres,
            "--model",
            hedef_model,
            "--kok",
            str(Path(ayar.kod_kok).resolve()),
            "--efor",
            efor or "medium",
            "--tur",
            _gorev_turu(istem),
        ]

    def satir_olaylari(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        return self._adaptor.satir_coz(satir, durum)

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        return ClaudeMotoru().cikti_ayikla(cikti)


def motor_sec_ayrinti(ayar: Ayar, istem: str = "") -> tuple[AjanMotoru, str, str]:
    """`(motor, secili_model, secim_neden)` döner. Sabit motorda `secili_model` ve `secim_neden` boştur."""
    ad = str(_kos(ayar).get("motor", VARSAYILAN_MOTOR)).strip().lower() or VARSAYILAN_MOTOR
    if ad == "oto":
        return oto_motor_sec_karar(ayar, istem=istem)
    return motor_adla(ad, "[kos] motor"), "", ""


def oto_motor_sec_karar(
    ayar: Ayar,
    *,
    dislanan: tuple[str, ...] = (),
    istem: str = "",
) -> tuple[AjanMotoru, str, str]:
    """Ortak `yh_ajan` 3 katmanlı hibrit seçicisi + kota defterine göre `(motor, model, kisa_neden)` döner."""
    import time

    from yh_ajan import KotaDefteri, rotala

    from . import degerlendirme, kos, yedek_motor

    haric = list(dislanan)
    if "claude" not in haric and kos.limit_doldu(ayar, time.time(), esik=yedek_motor.esik(ayar)):
        haric.append("claude")

    pol = _politika(ayar)
    tur = _gorev_turu(istem)
    yeterli_oc = set(degerlendirme.yeterli_modeller(ayar, "opencode"))
    istek = AjanIstegi(
        istem=istem,
        calisma_dizini=Path(ayar.kod_kok),
        motor="oto",
        gorev_turu=tur,
        arac_gerekli=True,
        dislanacak_motorlar=tuple(haric),
    )
    karar = rotala(
        istek,
        pol,
        KotaDefteri(),
        arac_dogrulayici=lambda m, mdl: (m == "opencode" and mdl in yeterli_oc) or (m == "direct_http" and bool(mdl)),
    )
    if karar.secilen is not None and karar.secilen.motor in ("claude", "gemini", "codex", "opencode", "direct_http"):
        return (
            motor_adla(karar.secilen.motor, "[kos] motor"),
            karar.secilen.model,
            _kisa_secim_nedeni(karar.neden),
        )
    # Claude explicitly dışlandıysa (ör. haftalık kota %100) yedekler de
    # kullanılamaz durumda olabilir. Sessizce Claude'a dönmek kota kararını
    # geçersiz kılar ve çağrıyı tekrar aynı limite gönderir.
    if "claude" in haric:
        raise YhHata(f"uygun yedek motor yok; Claude dışlandı: {karar.neden}")
    return ClaudeMotoru(), "", ""


def oto_motor_sec(ayar: Ayar, *, dislanan: tuple[str, ...] = (), istem: str = "") -> AjanMotoru:
    """Ortak `yh_ajan` 3 katmanlı hibrit seçicisi + kota defterine göre en uygun motoru seçer."""
    motor, _, _ = oto_motor_sec_karar(ayar, dislanan=dislanan, istem=istem)
    return motor


def motor_adla(ad: str, kaynak: str = "motor") -> AjanMotoru:
    """Motor adından motor (`yh eval --motor`, `yh kos`). Bilinmeyen ad YhHata."""
    ad = ad.strip().lower() or "claude"
    if ad == "claude":
        return ClaudeMotoru()
    if ad == "gemini":
        return GeminiMotoru()
    if ad == "codex":
        return CodexMotoru()
    if ad == "opencode":
        return OpencodeMotoru()
    if ad == "direct_http":
        return DirectHttpMotoru()
    raise YhHata(f"{kaynak} = {ad!r} tanınmıyor (claude | gemini | codex | opencode | direct_http | oto)")


def claude_bicimi(c: AjanCiktisi, ham: str) -> str:
    """Claude dışı motorun çıktısı koşunun geri kalanı için Claude stream-json sözleşmesine çevrilir."""
    from yh_ajan import AjanSonucu

    sonuc = AjanSonucu(
        ok=not c.hata,
        cikis_kodu=1 if c.hata and not c.ozet else 0,
        motor="harici",
        model=c.model,
        ozet=c.ozet,
        ham_cikti=ham,
        kullanim=c.kullanim,
        araclar=tuple(c.araclar),
        hata=c.hata,
    )
    return claude_stream_json_cevir(sonuc)

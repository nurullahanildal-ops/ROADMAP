"""P04: Claude limiti dolarken yedek motor. Ayar yoksa (`[kos] yedek_motor` yok) davranış aynen eskisi.

Karar (`karar`), Claude limiti `[kos] yedek_esigi` (varsayılan %95) ya da üstündeyken seçilen madde için:

- Madde daha önce yedekte doğrulamadan düştüyse (`claude_bekler:: evet`): bekler, ikinci kez yedeğe gitmez.
- `boyut::` S ya da M değilse (L / XL ya da yazılmamış): bekler.
- Yalıtım yok (`yalitim_var()`; P37 gelene dek False): yalnız çalışma ağacı dışına yazmayan iş yedeğe gider. Ölçüt:
  `tur:: dis_eylem` değil, SSH gerekmiyor, `dosyalar::` yazılmış ve hepsi kod kökü içinde göreli yol.
- Yedek motor için `yh eval yeterlilik` ile `eval/yeterli.json`'a yazılmış model yoksa: S/M de bekler; kişiye bir kez
  soru kutusunda bilgi gider (aynı limit penceresinde yinelenmez).
- Hepsi tamamsa madde yedek motorla koşar: `_durum/yedek_motor.json`'a kayıt, `motor_gecis` olayı. İşçi
  (`kos.claude_calistir`) istemdeki `PAKET <kod>` kaydını bulursa yedek motoru ve yeterli modeli kullanır.

Kayıt sonrası (`sonuc_isle`, `kos.kaydet` çağırır): yedekte koşan madde TAMAM değilse `claude_bekler:: evet` olur ve
`motor_gecis` olayı (motor claude) yazılır; kayıt her durumda silinir.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .ajan_motoru import AjanMotoru
    from .ayar import Ayar
    from .bicim import Madde

VARSAYILAN_ESIK = 95
UYGUN_BOYUTLAR = ("S", "M")
KAYIT = "yedek_motor.json"
CLAUDE_BEKLER = "claude_bekler"
DENENEN_MOTORLAR = "denenen_motorlar"
KUTU_SORUSU = (
    "Claude limiti dolmak üzere; yedek motor (OpenCode) için yeterliliği ölçülmüş model yok, S/M işler de bekliyor. "
    "Bir modeli ölçmek için: yh eval yeterlilik --motor opencode --model <sağlayıcı/model>"
)
KUTU_SECENEKLERI = ["Claude limitinin açılmasını bekle", "Bir modeli yh eval yeterlilik ile ölçeceğim"]


def yalitim_var() -> bool:
    """İşçiyi çalışma ağacına hapseden yalıtım (P37) var mı. Henüz yok: yedek motor yalnız ağaç dışına yazmayan işe."""
    return False


def _kos(ayar: Ayar) -> dict[str, Any]:
    k = ayar.ham.get("kos", {})
    return k if isinstance(k, dict) else {}


def yedek_motor(ayar: Ayar) -> str | None:
    """`[kos] yedek_motor` (`gemini` | `codex` | `opencode` | `oto`); yoksa None."""
    ad = str(_kos(ayar).get("yedek_motor", "")).strip().lower()
    return ad or None


def esik(ayar: Ayar) -> int:
    return int(_kos(ayar).get("yedek_esigi", VARSAYILAN_ESIK))


def bekleme_limiti(ayar: Ayar, simdi: float) -> tuple[str, float | None] | None:
    """Sürücünün limit beklemesi: yedek açıkken yedek eşiği, değilse `limit_esigi` (eski davranış)."""
    from . import kos

    return kos.limit_doldu(ayar, simdi, esik=esik(ayar) if yedek_motor(ayar) else None)


def _kayit_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / KAYIT


def _oku(ayar: Ayar) -> dict[str, Any]:
    try:
        veri = json.loads(_kayit_yolu(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return veri if isinstance(veri, dict) else {}


def _yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    from .olay import Kilit

    yol = _kayit_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with Kilit(ayar.durum_dizini, ad=".yedek_kilit"):
        gecici = yol.with_name(yol.name + ".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        gecici.replace(yol)


def agac_ici_mi(ayar: Ayar, m: Madde) -> tuple[bool, str]:
    """İş çalışma ağacı dışına yazmaz mı (yalıtım yokken yedek motorun ön koşulu)."""
    from . import kos
    from .sira import dis_eylem, dosyalar

    if dis_eylem(m):
        return False, "dış eylem"
    if kos.ssh_gerekir(m):
        return False, "SSH gerekir"
    yollar = dosyalar(m)
    if not yollar:
        return False, "dosyalar:: yazılmamış (ağaç dışına yazmadığı bilinmiyor)"
    kok = ayar.kod_kok.resolve()
    for y in yollar:
        s = str(y).strip().strip("`")
        if not s or s.startswith("~") or PureWindowsPath(s).is_absolute() or PurePosixPath(s).is_absolute() \
                or PureWindowsPath(s).drive or ".." in re.split(r"[\\/]", s):
            return False, f"ağaç dışı yol: {s}"
        if not (kok / s).resolve().is_relative_to(kok):
            return False, f"ağaç dışı yol: {s}"
    return True, ""


@dataclass(frozen=True)
class Karar:
    yedek: bool  # True: madde yedek motorla koşar; False: bekler
    neden: str
    model: str = ""


def _boyut(m: Madde) -> str:
    return str(m.deger("boyut") or "").strip().upper()


def _uygunluk(ayar: Ayar, m: Madde) -> str:
    """Yedeğe gitmeme nedeni; uygunsa boş."""
    if str(m.deger(CLAUDE_BEKLER) or "").strip().lower() in ("evet", "true", "1"):
        return "yedekte doğrulama düştü, Claude bekleniyor"
    if _boyut(m) not in UYGUN_BOYUTLAR:
        return f"boyut {_boyut(m) or 'yok'} (yedek yalnız S / M)"
    if not yalitim_var():
        ok, neden = agac_ici_mi(ayar, m)
        if not ok:
            return f"yalıtım yok: {neden}"
    return ""


def _denenen_motorlar(m: Madde) -> tuple[str, ...]:
    ham = str(m.deger(DENENEN_MOTORLAR) or "").strip()
    if not ham:
        return ()
    return tuple(dict.fromkeys(x.strip().lower() for x in re.split(r"[,;\s]+", ham) if x.strip()))


def karar(ayar: Ayar, m: Madde, simdi: float, baslat: bool = True) -> Karar | None:
    """None: yedek kapalı ya da Claude limiti eşiğin altında (eski davranış). Değilse yedek mi bekle mi.

    `oto` kipinde sabit Gemini sırası kullanılmaz: ortak `yh_ajan` yönlendiricisi maddenin görev türü, boyutu,
    daha önce başarısız olan motorları (`denenen_motorlar`) ve kota/yeterlilik durumuna göre en uygun sağlayıcıyı seçer.
    Tek motor açıkça verilmişse (`opencode`, `codex`, `gemini`) o motorun kuralları uygulanır.
    """
    from yh_ajan import GUVENILIR_CLI_MOTORLAR, AjanIstegi, KotaDefteri, rotala

    from . import ajan_motoru, degerlendirme, kos, olay

    ad = yedek_motor(ayar)
    if not ad:
        return None
    dolu = kos.limit_doldu(ayar, simdi, esik=esik(ayar))
    if dolu is None:
        return None
    if str(m.deger(CLAUDE_BEKLER) or "").strip().lower() in ("evet", "true", "1"):
        return Karar(False, "yedekte doğrulama düştü, Claude bekleniyor")

    kd = KotaDefteri()
    if ad == "oto":
        denenen = _denenen_motorlar(m)
        pol = ajan_motoru._politika(ayar)
        istem_metni = f"görev: {m.baslik}\nkod: {m.kod}\nboyut: {_boyut(m) or 'M'}"
        tur = ajan_motoru._gorev_turu(istem_metni)
        # Yeterlilik kapısı: opencode/yerel yalnız yh eval + ağaç içi uygunluk geçerse araçlı işe girer
        agac_ok = yalitim_var() or agac_ici_mi(ayar, m)[0]
        boyut_sm = _boyut(m) in UYGUN_BOYUTLAR
        yeterli_oc = set(degerlendirme.yeterli_modeller(ayar, "opencode")) if (agac_ok and boyut_sm) else set()

        def _arac_ok(motor_ad: str, model_ad: str) -> bool:
            return motor_ad == "opencode" and model_ad in yeterli_oc

        istek = AjanIstegi(
            istem=istem_metni,
            calisma_dizini=ayar.kod_kok,
            motor="oto",
            boyut=_boyut(m) or "M",
            gorev_turu=tur,
            arac_gerekli=True,
            dislanacak_motorlar=tuple(dict.fromkeys(("claude", *denenen))),
        )
        rk = rotala(istek, pol, kd, arac_dogrulayici=_arac_ok, simdi=simdi)
        if rk.secilen is None:
            return Karar(False, rk.neden or "uygun yedek motor yok")
        aday = rk.secilen.motor
        model = rk.secilen.model
        if baslat:
            veri = _oku(ayar)
            veri.setdefault("maddeler", {})[m.id] = {
                "kod": m.kod, "motor": aday, "model": model,
                "neden": ajan_motoru._kisa_secim_nedeni(rk.neden),
                "zaman": datetime.now().isoformat(timespec="seconds"),
            }
            _yaz(ayar, veri)
            olay.yaz(
                ayar.durum_dizini, "motor_gecis", id=m.id, kod=m.kod, motor=aday, model=model,
                neden=f"Claude {kos.LIMIT_ADI[dolu[0]]} limiti ≥ %{esik(ayar)} ({rk.neden})",
            )
        return Karar(True, "", model)

    adaylar = (ad,)
    son_neden = ""
    for aday in adaylar:
        if aday in GUVENILIR_CLI_MOTORLAR:
            ok_k, kota_neden = kd.uygun_mu(aday, simdi=simdi)
            if not ok_k:
                son_neden = kota_neden
                continue
            if aday == "gemini":
                model = ajan_motoru.gemini_modeli(ayar, "opus" if _boyut(m) == "L" else "sonnet")
            else:
                model = ajan_motoru.codex_modeli(ayar, "sonnet")
            if baslat:
                veri = _oku(ayar)
                veri.setdefault("maddeler", {})[m.id] = {
                    "kod": m.kod, "motor": aday, "model": model,
                    "zaman": datetime.now().isoformat(timespec="seconds"),
                }
                _yaz(ayar, veri)
                olay.yaz(
                    ayar.durum_dizini, "motor_gecis", id=m.id, kod=m.kod, motor=aday, model=model,
                    neden=f"Claude {kos.LIMIT_ADI[dolu[0]]} limiti ≥ %{esik(ayar)}",
                )
            return Karar(True, "", model)

        if neden := _uygunluk(ayar, m):
            son_neden = neden
            continue
        modeller = degerlendirme.yeterli_modeller(ayar, aday)
        if not modeller:
            if baslat:
                _bilgi_ver(ayar, dolu)
            son_neden = f"{aday} için yeterli model yok (yh eval yeterlilik)"
            continue
        model = modeller[0]
        if baslat:
            veri = _oku(ayar)
            veri.setdefault("maddeler", {})[m.id] = {
                "kod": m.kod, "motor": aday, "model": model,
                "neden": f"Claude limiti ≥ %{esik(ayar)}",
                "zaman": datetime.now().isoformat(timespec="seconds"),
            }
            _yaz(ayar, veri)
            olay.yaz(
                ayar.durum_dizini, "motor_gecis", id=m.id, kod=m.kod, motor=aday, model=model,
                neden=f"Claude {kos.LIMIT_ADI[dolu[0]]} limiti ≥ %{esik(ayar)}",
            )
        return Karar(True, "", model)
    return Karar(False, son_neden or f"{ad} kullanılamıyor")


def dur_metni(ayar: Ayar, m: Madde, k: Karar, simdi: float) -> str:
    """Bekleyen madde için sürücünün limit bekleyişine düşen DUR metni."""
    from . import kos

    dolu = kos.limit_doldu(ayar, simdi, esik=esik(ayar))
    ad, t = dolu if dolu else ("five_hour", None)
    saat = datetime.fromtimestamp(t).strftime("%d.%m %H:%M") if t else "bilinmiyor"
    return f"DUR limit: {kos.LIMIT_ADI[ad]} limiti ≥ %{esik(ayar)} · {m.kod} bekler: {k.neden} · sıfırlanma {saat}"


def _bilgi_ver(ayar: Ayar, dolu: tuple[str, float | None]) -> None:
    """Yeterli model yok bilgisi: limit penceresi başına bir kez kutuya ve olaya."""
    from . import kutu, olay

    pencere = f"{dolu[0]}:{dolu[1]}"
    veri = _oku(ayar)
    if veri.get("bilgi") == pencere:
        return
    veri["bilgi"] = pencere
    _yaz(ayar, veri)
    olay.yaz(ayar.durum_dizini, "yedek_model_yok", motor=yedek_motor(ayar), pencere=pencere)
    try:
        kutu.ekle(ayar.kok.name, ayar.kok, KUTU_SORUSU, KUTU_SECENEKLERI, KUTU_SECENEKLERI[0], ajan="yh kos")
    except Exception as e:  # noqa: BLE001 — kutu yazılamazsa koşu durmaz, olaya düşer
        olay.yaz(ayar.durum_dizini, "yedek_bilgi_hata", neden=f"{type(e).__name__}: {e}"[:200])


def _istem_kodu(istem: str) -> str | None:
    m = re.search(r"^PAKET (\S+)", istem, re.MULTILINE)
    return m.group(1) if m else None


def isci_motoru_ayrinti(ayar: Ayar, istem: str, model: str) -> tuple[AjanMotoru, str, str]:
    """`(motor, model, secim_neden)`: yedek kaydı varsa onu, yoksa `motor_sec_ayrinti` sonucunu döner."""
    from . import ajan_motoru

    kod = _istem_kodu(istem)
    if kod:
        for kayit in _oku(ayar).get("maddeler", {}).values():
            if isinstance(kayit, dict) and kayit.get("kod") == kod:
                return (
                    ajan_motoru.motor_adla(str(kayit["motor"]), "[kos] yedek_motor"),
                    str(kayit["model"]),
                    str(kayit.get("neden") or ""),
                )
    motor, oto_model, neden = ajan_motoru.motor_sec_ayrinti(ayar, istem)
    return motor, (model or oto_model), neden


def isci_motoru(ayar: Ayar, istem: str, model: str) -> tuple[AjanMotoru, str]:
    """İşçinin motoru ve modeli: istemdeki madde yedek kaydındaysa yedek motor + yeterli model, değilse `motor_sec`."""
    motor, secili_model, _ = isci_motoru_ayrinti(ayar, istem, model)
    return motor, secili_model


def yedekte_mi(ayar: Ayar, kimlik: str) -> bool:
    return kimlik in _oku(ayar).get("maddeler", {})


def sonuc_isle(ayar: Ayar, kimlik: str, sonuc: str) -> list[str]:
    """`kos.kaydet` sonrası: yedekte koşan madde TAMAM değilse `oto` kipte öteki sağlayıcıya yükseltilir (`denenen_motorlar`),
    tekil yedekte (ör. `opencode`) ya da başka uygun yedek kalmadıysa `claude_bekler:: evet`. Kayıt silinir."""
    from . import islem, olay
    from .harita import Harita

    veri = _oku(ayar)
    kayit = veri.get("maddeler", {}).pop(kimlik, None)
    if not isinstance(kayit, dict):
        return []
    _yaz(ayar, veri)
    motor_ad = str(kayit.get("motor") or "")
    if sonuc.startswith("TAMAM"):
        olay.yaz(ayar.durum_dizini, "yedek_tamam", id=kimlik, kod=kayit.get("kod"), motor=motor_ad, model=kayit.get("model"))
        return []
    if yedek_motor(ayar) == "oto" and motor_ad:
        m = Harita.yukle(ayar).madde(kimlik)
        denenen = list(_denenen_motorlar(m))
        if motor_ad not in denenen:
            denenen.append(motor_ad)
        islem._alan(ayar, kimlik, DENENEN_MOTORLAR, ", ".join(denenen))
        # Başka güvenilir yedek kaldıysa Claude'a kilitleme; sıradaki sağlayıcı denensin
        kalan = [x for x in ("codex", "gemini") if x not in denenen]
        if kalan:
            olay.yaz(
                ayar.durum_dizini, "motor_gecis", id=kimlik, kod=kayit.get("kod"), motor=kalan[0],
                onceki=motor_ad, model=kayit.get("model"),
                neden=f"{motor_ad} doğrulamadan düştü: sıradaki uygun sağlayıcıya yükseltiliyor",
            )
            return [
                f"UYARI {kayit.get('kod')}: {motor_ad} ({kayit.get('model') or '-'}) doğrulamadan düştü; "
                f"sıradaki sağlayıcı denenecek ({', '.join(kalan)})"
            ]
    islem._alan(ayar, kimlik, CLAUDE_BEKLER, "evet")
    olay.yaz(ayar.durum_dizini, "motor_gecis", id=kimlik, kod=kayit.get("kod"), motor="claude",
             model=kayit.get("model"), neden="yedekte doğrulama düştü: madde Claude'u bekler")
    return [f"UYARI {kayit.get('kod')}: yedek motorda ({kayit.get('model')}) doğrulama düştü; madde Claude'u bekler"]

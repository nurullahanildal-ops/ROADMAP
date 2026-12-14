"""P03: işçi ajan motoru. `yh kos` işçisini hangi ajan CLI'sinin yürüteceği burada seçilir.

Taslak dal `yh/yerel/omniroute-isci-taslak` (eko/yurutme.py) motorları `claude-code-cli` ve `opencode` diye tanıdı;
`claude_adapter` bugünkü `claude_calistir` sözleşmesini aynen çağıran ince katmandı. Burada aynı ayrım koşuya bağlanır:

- `ClaudeMotoru`: bugünkü davranış. `claude -p --output-format stream-json ...` (`saglayici.oturum_komutu`), istem stdin.
- `OpencodeMotoru`: `opencode run <istem> --model <sağlayıcı/model> --format json`. Çıktı NDJSON olay akışı; son `text`
  parçası özet, `step_finish` parçalarının `tokens` toplamı kullanım. Model eşlemesi `[kos] opencode_model_haiku |
  _sonnet | _opus` (kos'un model adı bu üç sınıftan birine düşer; `sağlayıcı/model` biçimi olduğu gibi geçer).
- `motor_sec(ayar)`: `[kos] motor = claude | opencode`; ayar yoksa `claude` (eski davranış aynen).

OpenCode'un çıktısı koşunun geri kalanı (özet, kullanım, limit) değişmesin diye `claude_bicimi` ile Claude stream-json
sözleşmesine çevrilir. Anahtar ve gizli değer motor komutuna yazılmaz: OpenCode anahtarını kendi ayarından ve ortamdan
(`OMNIROUTE_API_KEY`) okur.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol

from .hata import YhHata

if TYPE_CHECKING:
    from .ayar import Ayar

MOTORLAR = ("claude", "opencode")
VARSAYILAN_MOTOR = "claude"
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

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi: ...


def _kos(ayar: Ayar) -> dict[str, Any]:
    k = ayar.ham.get("kos", {})
    return k if isinstance(k, dict) else {}


class ClaudeMotoru:
    """Bugünkü işçi: yeni `claude -p` oturumu (MOT-VRM-6b-4)."""

    ad = "claude"
    istem_stdin = True

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        from . import kos  # kos.oturum_komutu / kos.claude_komutu: testler kos üzerinden yamar

        k = _kos(ayar)
        kip = str(k.get("izin_kipi", "auto"))  # kişi yok: izin sorusu takılırsa madde boş geçer
        return kos.oturum_komutu(kos.claude_komutu(ayar), model, efor, kip, bool(k.get("hafif", True)))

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
    """`YH_OPENCODE` ortam değişkeni > `[kos] opencode` ayarı > `opencode` (PATH'te aranır)."""
    metin = os.environ.get("YH_OPENCODE") or str(_kos(ayar).get("opencode", "")) or "opencode"
    parca = [p.strip('"') for p in shlex.split(metin, posix=os.name != "nt")]
    if len(parca) == 1 and (bulunan := shutil.which(parca[0])):
        parca[0] = bulunan
    return parca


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


def _olay_parcasi(o: dict[str, Any]) -> dict[str, Any]:
    p = o.get("part")
    return p if isinstance(p, dict) else o


def _olay_turu(o: dict[str, Any]) -> str:
    """`step_finish` / `step-finish` ve üst düzey ya da `part` içindeki tür aynı sayılır."""
    tur = str(o.get("type") or "")
    if tur in ("", "part", "message.part.updated"):
        tur = str(_olay_parcasi(o).get("type") or "")
    return tur.replace("-", "_")


class OpencodeMotoru:
    """`opencode run --format json` işçisi. Efor OpenCode'da bayrak değildir; yok sayılır."""

    ad = "opencode"
    istem_stdin = False

    def komut(self, ayar: Ayar, istem: str, model: str, efor: str) -> list[str]:
        if len(istem) > ISTEM_SINIRI:
            raise YhHata(f"opencode motoru: istem {len(istem)} karakter, komut satırı sınırı {ISTEM_SINIRI}")
        return [*opencode_komutu(ayar), "run", istem, "--model", opencode_modeli(ayar, model), "--format", "json"]

    def cikti_ayikla(self, cikti: str) -> AjanCiktisi:
        """NDJSON: `text` parçalarının sonuncusu özet; `step_finish` parçalarının `tokens` toplamı kullanım; `tool_use`
        olayları araç sayısı; `error` olayı hata. JSON olmayan satır yok sayılır."""
        metin = ""
        araclar: list[str] = []
        top = {"girdi": 0, "cikti": 0, "cache_okuma": 0, "cache_yazma": 0}
        adim = 0
        model = ""
        hata = ""
        for satir in cikti.splitlines():
            t = satir.strip()
            if not t.startswith("{"):
                continue
            try:
                o = json.loads(t)
            except ValueError:
                continue
            if not isinstance(o, dict):
                continue
            tur, p = _olay_turu(o), _olay_parcasi(o)
            if tur == "text" and isinstance(p.get("text"), str) and p["text"].strip():
                metin = p["text"]
            elif tur == "tool_use" or (tur == "tool" and isinstance(p.get("state"), dict)):
                araclar.append(str(p.get("tool") or p.get("name") or "arac"))
            elif tur == "step_finish" and isinstance(p.get("tokens"), dict):
                tk = p["tokens"]
                cache = tk.get("cache") if isinstance(tk.get("cache"), dict) else {}
                top["girdi"] += int(tk.get("input") or 0)
                top["cikti"] += int(tk.get("output") or 0) + int(tk.get("reasoning") or 0)
                top["cache_okuma"] += int(cache.get("read") or 0)
                top["cache_yazma"] += int(cache.get("write") or 0)
                adim += 1
                model = str(p.get("modelID") or o.get("modelID") or model)
            elif tur == "error":
                ham_e = o.get("error")
                e: dict[str, Any] = ham_e if isinstance(ham_e, dict) else p
                ham_v = e.get("data")
                veri: dict[str, Any] = ham_v if isinstance(ham_v, dict) else {}
                hata = str(veri.get("message") or e.get("message") or e.get("name") or "opencode hatası")
        satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
        kullanim = None
        if adim:
            kullanim = {**top, "arac": len(araclar), "token": top["girdi"] + top["cache_okuma"] + top["cache_yazma"]}
        return AjanCiktisi(ozet=satirlar[-1] if satirlar else hata, kullanim=kullanim, araclar=araclar, model=model,
                           hata=hata)


def motor_sec(ayar: Ayar) -> AjanMotoru:
    """`[kos] motor = claude | opencode`; yoksa claude. Bilinmeyen değer YhHata (sessizce Claude'a dönmez)."""
    return motor_adla(str(_kos(ayar).get("motor", VARSAYILAN_MOTOR)), "[kos] motor")


def motor_adla(ad: str, kaynak: str = "motor") -> AjanMotoru:
    """Motor adından motor (`yh eval --motor`, P32). Bilinmeyen ad YhHata."""
    ad = ad.strip().lower() or VARSAYILAN_MOTOR
    if ad == "claude":
        return ClaudeMotoru()
    if ad == "opencode":
        return OpencodeMotoru()
    raise YhHata(f"{kaynak} = {ad!r} tanınmıyor (claude | opencode)")


def claude_bicimi(c: AjanCiktisi, ham: str) -> str:
    """Claude dışı motorun çıktısı koşunun geri kalanı için Claude stream-json sözleşmesine çevrilir: her araç bir
    `tool_use`, kullanım bir asistan iletisinde ve `result` olayında. Ham metin JSON olmayan satır olarak eklenmez
    (özet `result`tan okunur)."""
    satirlar = []
    for i, ad in enumerate(c.araclar):
        icerik = [{"type": "tool_use", "id": f"oc-{i}", "name": ad, "input": {}}]
        satirlar.append({"type": "assistant", "message": {"id": f"oc-a{i}", "content": icerik}})
    usage = None
    if c.kullanim is not None:
        usage = {
            "input_tokens": c.kullanim["girdi"], "output_tokens": c.kullanim["cikti"],
            "cache_read_input_tokens": c.kullanim["cache_okuma"],
            "cache_creation_input_tokens": c.kullanim["cache_yazma"],
        }
        ileti: dict[str, Any] = {"id": "oc-son", "content": [], "usage": usage}
        if c.model:
            ileti["model"] = c.model
        satirlar.append({"type": "assistant", "message": ileti})
    sonuc: dict[str, Any] = {"type": "result", "result": c.ozet, "is_error": bool(c.hata) and not c.ozet}
    if usage is not None:
        sonuc["usage"] = usage
    satirlar.append(sonuc)
    if not c.araclar and c.kullanim is None and not c.ozet and ham.strip():
        return ham  # tanınmayan çıktı: olduğu gibi (hata iletisi görünür kalsın)
    return "\n".join(json.dumps(s, ensure_ascii=False) for s in satirlar) + "\n"

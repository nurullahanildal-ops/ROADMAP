"""P05: `yh motor durum [--json]`. İşçi motorlarının hazır olup olmadığını salt okur.

- OmniRoute: `[kos] omniroute_url` (varsayılan `http://localhost:20128/v1`) altında `GET /models`, 3 sn zaman aşımı.
  Anahtar yalnız `OMNIROUTE_API_KEY` ortam değişkeninden okunur, yalnız istek başlığına gider; çıktıya, günlüğe, olaya
  yazılmaz. Hata iletisi de anahtar içerirse maskelenir.
- OpenCode: komut PATH'te mi (`ajan_motoru.opencode_komutu`: `YH_OPENCODE` > `[kos] opencode` > `opencode`).
- Claude: var olan limit kaydı (`kos.limit_satirlari`, `kos.limit_doldu`); canlı `claude` çağrılmaz.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .ayar import Ayar

VARSAYILAN_URL = "http://localhost:20128/v1"
ZAMAN_ASIMI = 3.0
ANAHTAR_ORTAMI = "OMNIROUTE_API_KEY"


def omniroute_url(ayar: Ayar) -> str:
    k = ayar.ham.get("kos", {})
    deger = str(k.get("omniroute_url", "") if isinstance(k, dict) else "").strip()
    return (deger or VARSAYILAN_URL).rstrip("/")


def _maskele(metin: str, anahtar: str) -> str:
    return metin.replace(anahtar, "***") if anahtar else metin


def omniroute_durumu(ayar: Ayar, zaman_asimi: float = ZAMAN_ASIMI) -> dict[str, Any]:
    """`GET <url>/models`. Dönüş: url, ayakta, model_sayisi (okunabildiyse), anahtar (var | yok), hata."""
    url = omniroute_url(ayar)
    anahtar = os.environ.get(ANAHTAR_ORTAMI, "").strip()
    sonuc: dict[str, Any] = {"url": url, "ayakta": False, "model_sayisi": None,
                             "anahtar": "var" if anahtar else "yok", "hata": ""}
    istek = urllib.request.Request(f"{url}/models", headers={"Accept": "application/json"})  # noqa: S310
    if anahtar:
        istek.add_header("Authorization", f"Bearer {anahtar}")
    yerel = urllib.parse.urlsplit(url).hostname in ("localhost", "127.0.0.1", "::1")
    acici = urllib.request.build_opener(urllib.request.ProxyHandler({})) if yerel else urllib.request.build_opener()
    try:
        with acici.open(istek, timeout=zaman_asimi) as yanit:  # yerel geçit vekil sunucuya gitmez
            govde = yanit.read(4 * 1024 * 1024)
            sonuc["ayakta"] = True
            try:
                veri = json.loads(govde.decode("utf-8", errors="replace"))
            except ValueError:
                veri = None
            if isinstance(veri, dict) and isinstance(veri.get("data"), list):
                sonuc["model_sayisi"] = len(veri["data"])
    except urllib.error.HTTPError as e:
        sonuc["ayakta"] = True  # sunucu yanıt verdi (ör. 401: anahtar eksik / yanlış)
        sonuc["hata"] = f"HTTP {e.code}"
    except (urllib.error.URLError, OSError, ValueError) as e:
        neden = getattr(e, "reason", e)
        sonuc["hata"] = _maskele(str(neden), anahtar)[:200]
    return sonuc


def opencode_durumu(ayar: Ayar) -> dict[str, Any]:
    from .ajan_motoru import opencode_komutu

    komut = opencode_komutu(ayar)
    yol = shutil.which(komut[0]) if komut else None
    if yol is None and komut and Path(komut[0]).is_file():
        yol = komut[0]
    return {"komut": komut[0] if komut else "", "pathte": yol is not None, "yol": yol or ""}


def claude_durumu(ayar: Ayar, simdi: float | None = None) -> dict[str, Any]:
    from . import kos

    t = time.time() if simdi is None else simdi
    dolu = kos.limit_doldu(ayar, t)
    return {
        "limit": kos.limit_satirlari(ayar, t),
        "dolu": None if dolu is None else {"ad": dolu[0], "sifirlanma": dolu[1]},
    }


def durum(ayar: Ayar) -> dict[str, Any]:
    from .ajan_motoru import VARSAYILAN_MOTOR

    k = ayar.ham.get("kos", {})
    secili = str(k.get("motor", VARSAYILAN_MOTOR) if isinstance(k, dict) else VARSAYILAN_MOTOR) or VARSAYILAN_MOTOR
    return {
        "motor": secili.strip().lower(),
        "omniroute": omniroute_durumu(ayar),
        "opencode": opencode_durumu(ayar),
        "claude": claude_durumu(ayar),
    }


def metin(d: dict[str, Any]) -> str:
    o, oc, c = d["omniroute"], d["opencode"], d["claude"]
    satirlar = [f"seçili motor: {d['motor']}"]
    om = f"OmniRoute {o['url']} · ayakta: {'evet' if o['ayakta'] else 'hayır'}"
    if o["model_sayisi"] is not None:
        om += f" · {o['model_sayisi']} model"
    om += f" · anahtar ({ANAHTAR_ORTAMI}): {o['anahtar']}"
    if o["hata"]:
        om += f" · {o['hata']}"
    satirlar.append(om)
    satirlar.append(f"OpenCode · PATH'te: {'evet' if oc['pathte'] else 'hayır'}" + (f" ({oc['yol']})" if oc["yol"] else ""))
    if c["dolu"]:
        satirlar.append(f"Claude · limit dolu: {c['dolu']['ad']}")
    satirlar += [f"Claude · {s}" for s in c["limit"]] or ["Claude · limit kaydı yok (yh kos limit ile okunur)"]
    return "\n".join(satirlar)

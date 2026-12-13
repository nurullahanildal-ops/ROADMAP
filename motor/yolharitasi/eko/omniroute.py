"""YH'nin OmniRoute canlı kataloğu ve yerel model durumuna salt-okunur erişimi.

Adresler makineye özeldir: `~/.yolharitasi/kisi.toml` `[yerel_servis]` (ortak `.yolharitasi.toml` değil).
`lm_studio_adres` bu makinedeki LM Studio REST API'sidir (`/api/v0/models`); yazılmamışsa sorgulanmaz.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from ..ayar import yerel_servis_oku
from ..hata import YhHata
from .kasa import oku as kasa_oku

ANAHTAR_HEDEFI = "OmniRoute/yh"  # Windows Kimlik Bilgisi Yöneticisi hedef adı; değer hiçbir yere yazılmaz


def _get(url: str, anahtar: str | None = None, zaman_asimi: int = 8) -> Any:
    basliklar = {"Accept": "application/json"}
    if anahtar:
        basliklar["Authorization"] = f"Bearer {anahtar}"
    istek = urllib.request.Request(url, headers=basliklar)
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            return json.loads(yanit.read())
    except (OSError, TimeoutError, urllib.error.URLError, json.JSONDecodeError) as e:
        raise YhHata(f"yerel servis bağlantısı başarısız ({type(e).__name__})") from e


def _omniroute_adresi() -> str:
    adres = yerel_servis_oku().omniroute_adres
    if not adres:
        raise YhHata("OmniRoute adresi yok: ~/.yolharitasi/kisi.toml [yerel_servis] omniroute_adres (makineye özel)")
    return adres


def katalog_oku(ayar: Any) -> list[dict[str, Any]]:
    """Canlı OmniRoute katalog girdileri; API anahtarı yalnızca Windows kasasından okunur."""
    adres = _omniroute_adresi()
    anahtar = kasa_oku(ANAHTAR_HEDEFI)
    if not anahtar:
        raise YhHata(f"Windows kasasında {ANAHTAR_HEDEFI} API anahtarı yok")
    govde = _get(f"{adres}/v1/models", anahtar)
    modeller = govde.get("data") if isinstance(govde, dict) else None
    if not isinstance(modeller, list):
        raise YhHata("OmniRoute model kataloğu beklenen biçimde değil")
    return [m for m in modeller if isinstance(m, dict) and isinstance(m.get("id"), str)]


def model_durumlari(ayar: Any) -> dict[str, Any]:
    """API sağlık, canlı model kataloğu ve (yapılandırılmışsa) bu makinedeki LM Studio model durumları."""
    yerel = yerel_servis_oku()
    adres = _omniroute_adresi()
    saglik = _get(f"{adres}/api/health")
    katalog = katalog_oku(ayar)
    lm_adres = yerel.lm_studio_adres
    lm_modeller: list[dict[str, Any]] = []
    erisim = False
    if lm_adres:
        try:
            lm = _get(f"{lm_adres}/api/v0/models")
            lm_modeller = [m for m in (lm.get("data", []) if isinstance(lm, dict) else []) if isinstance(m, dict)]
            erisim = True
        except YhHata:
            pass
    return {
        "omniroute": {"adres": adres, "saglik": saglik.get("status", "bilinmiyor") if isinstance(saglik, dict) else "bilinmiyor"},
        "katalog_sayisi": len(katalog),
        "modeller": katalog,
        "lm_studio": {
            "adres": lm_adres,
            "erisilebilir": erisim,
            "modeller": [{"id": m.get("id"), "durum": m.get("state"), "tur": m.get("type")} for m in lm_modeller],
        },
    }


def metin(durum: dict[str, Any]) -> str:
    omni = durum["omniroute"]
    lm = durum["lm_studio"]
    if not lm["adres"]:
        lm_satir = "LM Studio: yapılandırılmadı (kisi.toml [yerel_servis] lm_studio_adres)"
    else:
        lm_satir = f"LM Studio: {'erişilebilir' if lm['erisilebilir'] else 'erişilemiyor'} · {lm['adres']}"
    satirlar = [f"OmniRoute: {omni['saglik']} · {omni['adres']}", f"canlı katalog: {durum['katalog_sayisi']} model", lm_satir]
    satirlar.extend(f"  {m['id']} · {m['durum']}" for m in lm["modeller"])
    return "\n".join(satirlar)

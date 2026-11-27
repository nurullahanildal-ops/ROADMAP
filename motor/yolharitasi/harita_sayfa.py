"""VS Code dışı yedek: veri gömülü tek dosya `_durum/Harita.html` (F-0012, MOT-HRT-2d). Sayfa ve kokpit betiği
`harita/` klasöründendir; veri `haritaveri.veri` çıktısıdır. Dosya kendi başına açılır (sunucu, ağ yok)."""

from __future__ import annotations

import json
import os
import tempfile
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import haritaveri
from .ayar import Ayar
from .harita import Harita

KAYNAK = Path(__file__).resolve().parent.parent.parent / "harita"
DOSYA = "Harita.html"
ACICI: Callable[[str], object] = webbrowser.open
_BETIK = '<script src="kokpit.js"></script>'


def html(veri: dict[str, Any], kaynak: Path = KAYNAK) -> str:
    """Sayfaya betik ve veriyi gömer. `</` kaçırılır: veri içindeki metin script'i kapatamaz."""
    sayfa = (kaynak / "harita.html").read_text(encoding="utf-8")
    betik = (kaynak / "kokpit.js").read_text(encoding="utf-8").replace("</script", r"<\/script")
    js = json.dumps(veri, ensure_ascii=False).replace("</", r"<\/").replace("\u2028", r"\u2028").replace("\u2029", r"\u2029")
    if _BETIK not in sayfa:
        raise ValueError("harita.html'de kokpit.js satırı yok")
    gomulu = f'<script id="veri" type="application/json">{js}</script>\n<script>\n{betik}\n</script>'
    return sayfa.replace(_BETIK, gomulu, 1)


def yaz(ayar: Ayar, h: Harita, otomatik: bool = False) -> Path:
    hedef_dizin = Path(tempfile.gettempdir()) / "yh-harita" if ayar.salt_okuma else ayar.durum_dizini
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    hedef = hedef_dizin / DOSYA
    hedef.write_text(html(haritaveri.veri(ayar, h, otomatik)), encoding="utf-8", newline="\n")
    return hedef


def ac(hedef: Path, acici: Callable[[str], object] = webbrowser.open) -> str:
    """Tarayıcıda açar; açılamazsa (False ya da hata) yine adres döner. Dönüş: dosya adresi."""
    adres = hedef.resolve().as_uri()
    # testler / sessiz ortam: tarayıcı hiç çağrılmaz
    if os.environ.get("YH_TARAYICI") == "0" and acici in (webbrowser.open, ACICI):
        return adres + "  (tarayıcı açılamadı: adresi elle aç)"
    try:
        acti = bool(acici(adres))
    except Exception:
        acti = False
    return adres if acti else adres + "  (tarayıcı açılamadı: adresi elle aç)"

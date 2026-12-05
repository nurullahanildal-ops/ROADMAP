"""Kişiye elle verilen kopyalama komutu (MOT-BAS-121, ders: kopyalama komutu PowerShell sözdiziminde olmalı).

Korunan yola (`.claude/`, `CLAUDE.md`) yazım reddedilince dosyayı kişi kopyalar. Kişinin kabuğu PowerShell: bash biçimi
(`mkdir -p`, `&&`, `/c/...` yolu) orada çalışmaz ya da sessizce başka yere yazar. Bu modül komutu PowerShell biçiminde
üretir ve sonuna `Test-Path` koyar (kişi `True` görmeli); kişi "yaptım" deyince `dosya_geldi_mi` ile denetlenir.
"""

from __future__ import annotations

import re
from pathlib import Path, PureWindowsPath

# PowerShell'de çalışmayan ya da başka anlam taşıyan bash kalıpları.
_BASH_KALIPLARI = (
    (re.compile(r"\bmkdir\s+-p\b"), "mkdir -p"),
    (re.compile(r"&&"), "&&"),
    (re.compile(r"(?:^|[\s'\"])/[a-zA-Z]/"), "/c/ biçimli yol"),
    (re.compile(r"(?:^|;|\||&)\s*cp\s"), "cp"),
)


def windows_yolu(yol: str | Path) -> str:
    """`/c/Depo/x`, `C:/Depo/x` ya da `Path` → `C:\\Depo\\x`. Göreli yol ayracı `\\` olur."""
    s = str(yol)
    m = re.match(r"^/([a-zA-Z])(/.*)?$", s)
    if m:
        s = f"{m.group(1).upper()}:{m.group(2) or '/'}"
    return str(PureWindowsPath(s))


def _tirnak(yol: str) -> str:
    """PowerShell tek tırnak: içteki `'` ikilenir."""
    return "'" + yol.replace("'", "''") + "'"


def kopyala_komutu(kaynak: str | Path, hedef: str | Path) -> str:
    """Kişiye verilecek PowerShell komutu: hedef klasörü aç, kopyala, varlığını göster.

    Tek satır, adımlar `;` ile: soru alanı (`soru::`) tek satırlıktır, çok satırlı komut alandan taşar ve panelde
    görünmez (EKL-KUR-11). Son adım `Test-Path` `True` yazmalı.
    """
    k = windows_yolu(kaynak)
    h = windows_yolu(hedef)
    klasor = str(PureWindowsPath(h).parent)
    return "; ".join(
        (
            f"New-Item -ItemType Directory -Force {_tirnak(klasor)} | Out-Null",
            f"Copy-Item -Force {_tirnak(k)} {_tirnak(h)}",
            f"Test-Path {_tirnak(h)}",
        )
    )


def bash_kalintisi(komut: str) -> list[str]:
    """Kişiye verilecek komutta PowerShell'de çalışmayan bash kalıpları (boş liste: temiz)."""
    return [ad for desen, ad in _BASH_KALIPLARI if desen.search(komut)]


def dosya_geldi_mi(kaynak: str | Path, hedef: str | Path) -> bool:
    """Kişi "kopyaladım" dedikten sonra denetim: hedef var ve içeriği kaynakla aynı."""
    k, h = Path(kaynak), Path(hedef)
    return h.is_file() and k.is_file() and h.read_bytes() == k.read_bytes()

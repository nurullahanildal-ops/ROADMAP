"""Uzak / ssh özelliğinin son maddesi gerçek makine denemesi olmadan kapanmaz (MOT-BAS-151 önlemi).

Ders: "Sahte ssh testleri gerçek uzak makine hatalarını yakalamaz". 105a-d testleri yeşildi, gerçek iki makinede sekiz
hata çıktı (ssh seçimi, CLIXML, PowerShell regex, argparse, git adresi, gizli kapı). Sahte çalıştırıcı PowerShell
kaçışını, OpenSSH uyarılarını, Windows git yol biçimini ve CLI ayrıştırmayı sınamaz.

Kapı: `dosyalar::` alanı uzak / ssh modülüne dokunan madde, kardeşleri içinde açık kalan son yapraksa (özelliğin son
maddesi), kanıtında gerçek makine denemesi ister: `kişi: …` beyanı ya da "gerçek makine" ifadesi. Ara maddeler
sahte ssh testiyle kapanır.
"""

from __future__ import annotations

import re

from .bicim import BITMIS, Madde
from .harita import Harita
from .sira import dosyalar

# Gerçek makinede davranışı sahte ssh ile sınanamayan modüller.
UZAK_MODULLER = frozenset(
    {
        "motor/yolharitasi/uzak.py",
        "motor/yolharitasi/uzak_ssh.py",
        "motor/yolharitasi/uzak_yuva.py",
        "motor/yolharitasi/makine.py",
    }
)

_GERCEK = re.compile(r"gerçek\s+(?:iki\s+)?makine", re.IGNORECASE)


def uzak_mi(m: Madde) -> bool:
    """Madde uzak / ssh modülüne dokunuyor mu (`dosyalar::`)."""
    return any(d.lstrip("./") in UZAK_MODULLER for d in dosyalar(m))


def son_acik_mi(h: Harita, m: Madde) -> bool:
    """Madde kardeşleri içinde açık kalan son yaprak mı (üstü yoksa tek başına özellik sayılır)."""
    if m.ust is None:
        return True
    return all(h.etkin(k) in BITMIS for k in m.ust.cocuklar if k is not m)


def gercek_kanit_var(kanit: str, turler: list[str]) -> bool:
    return "kişi" in turler or bool(_GERCEK.search(kanit))


def uzak_kapisi(h: Harita, m: Madde, kanit: str, turler: list[str]) -> str | None:
    """Kapanış engeli metni ya da None."""
    if not uzak_mi(m) or not son_acik_mi(h, m) or gercek_kanit_var(kanit, turler):
        return None
    return (
        "uzak / ssh özelliğinin son maddesi; sahte ssh testi gerçek makine hatalarını yakalamaz. "
        "Gerçek makinede dene: yh makine denetle <ad>, yh uzak <ad> -- <komut>, uzak yuva koşusu; "
        'sonra kanıta "gerçek makine: …" ya da "kişi: …" yaz'
    )

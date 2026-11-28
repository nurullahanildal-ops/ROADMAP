"""Canlı madde ara kaydı (MOT-KOS-52a): yürüyen maddenin ilerlemesi `_durum/ara/<id>.md` içinde, madde başına.

Yeni oturum ya da başka hesap sohbeti okumadan kaldığı yerden sürsün diye. Boyut sınırlı: son `SATIR_SINIRI` satır
kalır. Madde `yh bitti` ile ya da `kos kaydet` TAMAM ile kapanınca kayıt silinir; döndü ve duraklat kaydı tutar.
"""

from __future__ import annotations

import contextlib
import re
import time
from pathlib import Path

from .ayar import Ayar
from .harita import Harita

SATIR_SINIRI = 12  # kayıtta en çok bu kadar ilerleme satırı
SATIR_UZUNLUGU = 240  # tek satır en çok bu kadar karakter
_SIRADA = "sırada:"


def ara_dizini(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "ara"


def ara_yolu(ayar: Ayar, kimlik: str) -> Path:
    guvenli = re.sub(r"[^A-Za-z0-9_.-]", "_", kimlik)
    return ara_dizini(ayar) / f"{guvenli}.md"


def _tek(metin: str) -> str:
    s = " ".join(metin.split())
    return s if len(s) <= SATIR_UZUNLUGU else s[: SATIR_UZUNLUGU - 1] + "…"


def oku(ayar: Ayar, kimlik: str) -> list[str]:
    """Kayıttaki satırlar (başlık hariç); kayıt yoksa boş."""
    try:
        metin = ara_yolu(ayar, kimlik).read_text(encoding="utf-8")
    except OSError:
        return []
    return [s for s in metin.splitlines()[1:] if s.strip()]


def ekle(ayar: Ayar, kimlik: str, kod: str, yapilan: str, sirada: str = "") -> Path:
    """Kayda bir satır: `- SS:DD:SN yapılan`; `sirada` verilirse en sondaki tek `sırada:` satırı yenilenir."""
    yapilan = _tek(yapilan)
    if not yapilan:
        raise ValueError("yapılan boş")
    satirlar = [s for s in oku(ayar, kimlik) if not s.startswith(_SIRADA)]
    eski_sirada = [s for s in oku(ayar, kimlik) if s.startswith(_SIRADA)]
    satirlar.append(f"- {time.strftime('%H:%M:%S')} {yapilan}")
    satirlar = satirlar[-SATIR_SINIRI:]
    if sirada.strip():
        satirlar.append(f"{_SIRADA} {_tek(sirada)}")
    else:
        satirlar.extend(eski_sirada)  # sıradaki adım yeni değilse eskisi kalır
    yol = ara_yolu(ayar, kimlik)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(f"# Ara kayıt: {kod}\n" + "\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
    return yol


def sil(ayar: Ayar, kimlik: str) -> bool:
    """Madde kapandı: kayıt silinir. Kayıt vardıysa True."""
    yol = ara_yolu(ayar, kimlik)
    var = yol.exists()
    with contextlib.suppress(OSError):
        yol.unlink()
    with contextlib.suppress(OSError):
        ara_dizini(ayar).rmdir()  # boşsa kalkar
    return var


def yaz(ayar: Ayar, girdi: str, yapilan: str, sirada: str = "") -> str:
    """`yh ara KOD "yapılan" [--sirada …]`."""
    m = Harita.yukle(ayar).madde(girdi)
    yol = ekle(ayar, m.id, m.kod, yapilan, sirada)
    return f"ara kayıt: {m.kod} · {len(oku(ayar, m.id))} satır · {yol}"

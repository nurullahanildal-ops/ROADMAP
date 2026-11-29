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
_AYRAC = chr(10)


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


def mekanik(ayar: Ayar, kimlik: str, kod: str, dosyalar: list[str], test: str = "") -> Path | None:
    """MOT-KOS-52b: model token harcamadan kayda değişen dosya + son test satırı yazılır. Aynı içerik arka arkaya
    tekrarlanmaz; yazılacak bir şey yoksa None."""
    parca = []
    if dosyalar:
        ek = f" (+{len(dosyalar) - 5})" if len(dosyalar) > 5 else ""
        parca.append("değişen: " + ", ".join(dosyalar[:5]) + ek)
    if test.strip():
        parca.append("test: " + test.strip())
    if not parca:
        return None
    metin = _tek("[otomatik] " + " · ".join(parca))
    son = [s for s in oku(ayar, kimlik) if not s.startswith(_SIRADA)]
    if son and son[-1].split(" ", 2)[-1] == metin:
        return ara_yolu(ayar, kimlik)
    return ekle(ayar, kimlik, kod, metin)


_TEST_SATIRI = re.compile(r"^(?:Ran \d+ tests? in [\d.]+s|OK(?: \(.*\))?|FAILED \(.*\)|\d+ passed.*|All checks passed!)\s*$")


def son_test_satiri(metin: str) -> str:
    """Çıktı metninde en son test özeti (`Ran N tests … OK/FAILED`); yoksa boş."""
    bulunan: list[str] = []
    for s in metin.splitlines():
        s = s.strip()
        if _TEST_SATIRI.match(s):
            bulunan.append(s)
    for i in range(len(bulunan) - 1, -1, -1):
        if bulunan[i].startswith(("OK", "FAILED")):
            onceki = bulunan[i - 1] if i > 0 and bulunan[i - 1].startswith("Ran ") else ""
            return f"{onceki} {bulunan[i]}".strip()
    return bulunan[-1] if bulunan else ""


def son_test_izden(yol: Path, bayt: int = 200_000) -> str:
    """Oturum izinin (jsonl) son `bayt` baytından en son test özeti."""
    import json

    try:
        with yol.open("rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - bayt))
            ham = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    parcalar: list[str] = []
    for satir in ham.splitlines():
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        parcalar.append(_metinler(o))
    return son_test_satiri(_AYRAC.join(parcalar))


def _metinler(o: object) -> str:
    if isinstance(o, str):
        return o
    if isinstance(o, list):
        return _AYRAC.join(_metinler(x) for x in o)
    if isinstance(o, dict):
        return _AYRAC.join(_metinler(v) for v in o.values())
    return ""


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

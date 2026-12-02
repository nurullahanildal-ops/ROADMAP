"""Ucuz ajan turu (MOT-KOS-76b, F-0053): dosya listesi olmayan hazır işlere ucuz modelle dosya listesi çıkarır.

Paralel koşunun çakışma kuralı dosya bilgisine bakar; eski / içe aktarılmış işlerde `dosyalar::` yok, sezgisel tahmin
(`dosya_tahmin`) zayıf kalabilir. Bu tur koşu başında (`esdongu`) ve `yh ice` sonrasında çalışır:

- aday: açık, hazır (bekleme nedeni yok), yaprak, kesin `dosyalar::` yazılmamış madde; önbellekte aynı metinle yoksa;
- istem: adayların başlık / kabul / sade metni + depodaki izlenen dosyalar; araçsız tek `claude -p` çağrısı (ucuz model);
- çıktı: yalnız izlenen dosyalardan, madde başına en çok `EN_COK`; `_durum/dosya_tahmin.json`'a yazılır (ajan sezgiyi
  ezer), `_durum/dosya_ajan.json` önbelleğine de (metin değişmedikçe yeniden sorulmaz). Notlara YAZILMAZ.

Kapatma: `[kos] dosya_ajan = false` ya da `YH_DOSYA_AJAN=0`. Model: `[kos] dosya_ajan_model` (varsayılan haiku).
Hata (claude yok, zaman aşımı, bozuk çıktı) turu sessizce boş geçer; koşu durmaz.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from typing import Any

from .ayar import Ayar
from .bicim import Madde
from .dosya_tahmin import CIKTI, EN_COK, _metin, hazirlar, izlenen, tahmin_oku
from .harita import Harita
from .sira import bekleme_nedeni

ONBELLEK = "dosya_ajan.json"
EN_COK_MADDE = 25
EN_COK_DOSYA = 800
ZAMAN = 180
MODEL = "haiku"
JSON_DESEN = re.compile(r"\{.*\}", re.S)

Calistir = Callable[[Ayar, str, str], str]  # (ayar, istem, model) -> metin çıktı


def etkin(ayar: Ayar) -> bool:
    if os.environ.get("YH_DOSYA_AJAN", "").strip() == "0":
        return False
    return bool(ayar.ham.get("kos", {}).get("dosya_ajan", True))


def model(ayar: Ayar) -> str:
    return str(ayar.ham.get("kos", {}).get("dosya_ajan_model") or MODEL)


def _karma(m: Madde) -> str:
    return hashlib.sha1(_metin(m).encode("utf-8")).hexdigest()[:12]


def onbellek_oku(ayar: Ayar) -> dict[str, dict[str, Any]]:
    try:
        v = json.loads((ayar.durum_dizini / ONBELLEK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): d for k, d in v.items() if isinstance(d, dict)} if isinstance(v, dict) else {}


def _yaz(ayar: Ayar, ad: str, veri: dict[str, Any]) -> None:
    yol = ayar.durum_dizini / ad
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def adaylar(ayar: Ayar, h: Harita) -> list[Madde]:
    """Dosyasız hazır işler; önbellekte aynı metinle yanıtı olanlar hariç."""
    ob = onbellek_oku(ayar)
    sonuc = []
    for m in hazirlar(h):
        if bekleme_nedeni(h, m, otomatik=True) is not None:
            continue
        o = ob.get(m.kod.upper())
        if o and o.get("karma") == _karma(m):
            continue
        sonuc.append(m)
    return sonuc[:EN_COK_MADDE]


def istem(maddeler: list[Madde], dosyalar: list[str]) -> str:
    satir = [
        "Bir yazılım deposundaki işler için hangi dosyalara dokunulacağını tahmin et.",
        "Yalnız aşağıdaki dosya listesinden seç; her işe en çok "
        f"{EN_COK} dosya; emin değilsen boş liste. Test dosyalarını yazma.",
        'Yanıt YALNIZ tek JSON nesnesi: {"<KOD>": ["yol", ...], ...}. Açıklama yazma.',
        "",
        "İşler:",
    ]
    for m in maddeler:
        ek = " · ".join(f"{ad}: {' '.join(m.alanlar.get(ad, []))}" for ad in ("kabul", "sade") if m.alanlar.get(ad))
        satir.append(f"- {m.kod}: {m.baslik}" + (f" · {ek}" if ek else ""))
    satir += ["", "Dosyalar:", *dosyalar[:EN_COK_DOSYA]]
    return "\n".join(satir)


def ayikla(cikti: str, kodlar: set[str], dosyalar: set[str]) -> dict[str, list[str]]:
    """Ajan çıktısından geçerli kısım: bilinen kod, izlenen dosya, en çok EN_COK. Bozuksa boş."""
    mm = JSON_DESEN.search(cikti or "")
    if not mm:
        return {}
    try:
        v = json.loads(mm.group(0))
    except ValueError:
        return {}
    if not isinstance(v, dict):
        return {}
    sonuc: dict[str, list[str]] = {}
    for k, d in v.items():
        k = str(k).strip().upper()
        if k not in kodlar or not isinstance(d, list):
            continue
        yollar: list[str] = []
        for y in d:
            y = str(y).strip().replace("\\", "/").lstrip("./")
            if y in dosyalar and y not in yollar and not y.startswith("tests/"):
                yollar.append(y)
        sonuc[k] = yollar[:EN_COK]
    return sonuc


def claude_calistir(ayar: Ayar, metin: str, mdl: str) -> str:
    """Araçsız tek `claude -p` çağrısı; metin çıktı."""
    from .kos import claude_komutu

    komut = [*claude_komutu(ayar), "-p", "--output-format", "text", "--model", mdl, "--tools", ""]
    komut += ["--strict-mcp-config", "--disable-slash-commands"]
    r = subprocess.run(  # noqa: S603
        komut,
        input=metin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=ZAMAN,
        cwd=ayar.kok,
        env={**os.environ, "YH_KOS_SURUCU": "1"},
    )
    return r.stdout if r.returncode == 0 else ""


def tur(ayar: Ayar, h: Harita | None = None, calistir: Calistir | None = None, neden: str = "") -> dict[str, list[str]]:
    """Bir tur: adaylara ucuz ajan; sonuç tahmin dosyasına + önbelleğe. Dönüş: bu turda yazılan kod → dosyalar."""
    if not etkin(ayar):
        return {}
    h = h or Harita.yukle(ayar)
    ad = adaylar(ayar, h)
    if not ad:
        return {}
    d = izlenen(ayar)
    if not d:
        return {}
    try:
        cikti = (calistir or claude_calistir)(ayar, istem(ad, d), model(ayar))
    except (OSError, subprocess.SubprocessError):
        cikti = ""
    sonuc = ayikla(cikti, {m.kod.upper() for m in ad}, set(d))
    if not sonuc:
        _olay(ayar, neden, len(ad), 0)
        return {}
    ob = onbellek_oku(ayar)
    kodu = {m.kod.upper(): m for m in ad}
    for k, yollar in sonuc.items():
        ob[k] = {"karma": _karma(kodu[k]), "dosyalar": yollar}
    _yaz(ayar, ONBELLEK, ob)
    t = tahmin_oku(ayar)
    for k, yollar in sonuc.items():
        if yollar:
            t[k] = yollar
    _yaz(ayar, CIKTI, t)
    _olay(ayar, neden, len(ad), len([y for y in sonuc.values() if y]))
    return sonuc


def ajan_tahmini(ayar: Ayar) -> dict[str, list[str]]:
    """Önbellekteki dolu ajan yanıtları (sezgisel tahmin yeniden üretilirken ajanınki korunur)."""
    return {k: [str(y) for y in o.get("dosyalar", [])] for k, o in onbellek_oku(ayar).items() if o.get("dosyalar")}


def _olay(ayar: Ayar, neden: str, aday: int, yazilan: int) -> None:
    try:
        from . import olay

        olay.yaz(ayar.durum_dizini, "dosya_ajan", neden=neden, aday=aday, yazilan=yazilan)
    except Exception:  # noqa: BLE001, S110 — kayıt yazılamazsa tur bozulmaz
        pass

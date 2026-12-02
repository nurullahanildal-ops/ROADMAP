"""MOT-KOS-78a / 78b: başka projede paralel güvence. İş ağacı yalnız git'teki dosyalardan açılır; git'e girmeyen bağımlılık
(node_modules, .venv, .env, derleme çıktısı) orada yoktur. yh kendi deposunda yalnız standart kitaplık kullandığı için bunu
görmez; başka projede üç ajanın üçü de test kuramaz, iş tekrar → engel olur.

- hazirla (78a): `[paralel] hazirla` komutu yeni iş ağacında bir kez koşar (kayıt `_durum/agac_hazir.json`). Komut hata
  verirse ya da ağaçta git'e görünen dosya bırakırsa (sonra sürücü onu commit'ler) ağaç kullanılmaz: iş ana kökte, tek
  başına (seri) yürür.
- sina (78b): `yh kos sina` iki iş ağacı açar; ikisinde hazırlık, sonra `[tarif] test` aynı anda koşar. İkisi geçer ve ağaçlar
  temiz kalırsa geçti (ortak veritabanı / port / sabit geçici ad çakışması burada görünür). Sonuç `_durum/paralel_sinama.json`;
  `gecti()` okur (oto kip tavanı, MOT-KOS-75a). Ağaçlar her durumda kapatılmaya çalışılır; kirli kalan rapora yazılır.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

from . import is_agaci, olay
from .ayar import Ayar
from .kanit import komut_calistir

HAZIR = "agac_hazir.json"
SINAMA = "paralel_sinama.json"
ZAMAN_ASIMI = 1800
SINA_ONEK = "sina-"


def hazirla_komutu(ayar: Ayar) -> str:
    return str(ayar.ham.get("paralel", {}).get("hazirla", "")).strip()


def test_komutu(ayar: Ayar) -> str:
    return str(ayar.ham.get("tarif", {}).get("test", "")).strip()


def _oku(ayar: Ayar, ad: str) -> dict[str, Any]:
    try:
        v = json.loads((ayar.durum_dizini / ad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _yaz(ayar: Ayar, ad: str, v: dict[str, Any]) -> None:
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    (ayar.durum_dizini / ad).write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def hazirla(ayar: Ayar, wt: Path, kod: str, yeni: bool = True, kaydet: bool = True) -> tuple[bool, str]:
    """İş ağacında hazırlık. Komut yoksa (True, "hazırlık yok"). `yeni` değilse (var olan ağaç) önceki başarı yeter."""
    komut = hazirla_komutu(ayar)
    if not komut:
        return True, "hazırlık yok"
    kayit = _oku(ayar, HAZIR)
    anahtar = kod.strip().upper()
    if not yeni and kayit.get(anahtar) == "tamam":
        return True, "hazır"
    ok, cikti = komut_calistir(komut, wt, ZAMAN_ASIMI)
    if ok and (kirli := is_agaci._kirli(wt)):
        ok = False
        cikti = "hazırlık git'e görünen dosya bıraktı (.gitignore'a ekle): " + ", ".join(s[3:] for s in kirli[:5])
    if kaydet:
        kayit[anahtar] = "tamam" if ok else "hata"
        _yaz(ayar, HAZIR, kayit)
        olay.yaz(ayar.durum_dizini, "agac_hazirla", id=anahtar, durum="tamam" if ok else "hata", ozet=cikti[-300:] or None)
    return ok, cikti


def sina(ayar: Ayar, n: int = 2, komut: str = "", zaman_asimi: int = ZAMAN_ASIMI) -> dict[str, Any]:
    """`n` iş ağacında hazırlık + test aynı anda. Dönüş ve kayıt: {tarih, gecti, n, neden, sure, komut, hazirla, kalan}."""
    test = komut or test_komutu(ayar)
    bas = time.monotonic()
    kok = ayar.kok
    kodlar = [f"{SINA_ONEK}{i}" for i in range(1, max(2, n) + 1)]
    neden, basarili, kalan = "", False, []
    acik: list[tuple[str, Path]] = []
    if not test:
        neden = "test komutu yok ([tarif] test)"
    else:
        try:
            for k in kodlar:
                if is_agaci.yol(kok, k).exists():
                    is_agaci.kapat(kok, k)
                acik.append((k, is_agaci.ac(kok, k)))
            for k, wt in acik:
                ok, cikti = hazirla(ayar, wt, k, kaydet=False)
                if not ok:
                    neden = f"hazırlık geçmedi ({k}): {cikti[-200:]}"
                    break
            if not neden:
                with ThreadPoolExecutor(max_workers=len(acik)) as havuz:
                    sonuc = list(havuz.map(lambda kw: komut_calistir(test, kw[1], zaman_asimi), acik))
                kotu = [(k, c) for (k, _), (ok, c) in zip(acik, sonuc, strict=True) if not ok]
                kirli = [(k, is_agaci._kirli(wt)) for k, wt in acik]
                kirli = [(k, d) for k, d in kirli if d]
                if kotu:
                    neden = f"test aynı anda geçmedi ({kotu[0][0]}): {kotu[0][1][-200:]}"
                elif kirli:
                    yollar = ", ".join(s[3:] for s in kirli[0][1][:5])
                    neden = f"test iş ağacında git'e görünen dosya bıraktı (.gitignore'a ekle): {yollar}"
                else:
                    basarili, neden = True, f"{len(acik)} iş ağacında test aynı anda geçti"
        except is_agaci.IsAgaciHata as e:
            neden = f"iş ağacı açılamadı: {e}"
        finally:
            for k, _ in acik:
                r = is_agaci.kapat(kok, k)
                if r.get("durum") not in ("kapandi", "yok"):
                    kalan.append(f"{k}: {r.get('neden', '')}")
    v = {
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "gecti": basarili,
        "n": len(kodlar),
        "neden": neden,
        "sure": round(time.monotonic() - bas),
        "komut": test,
        "hazirla": hazirla_komutu(ayar),
        "kalan": kalan,
    }
    _yaz(ayar, SINAMA, v)
    olay.yaz(ayar.durum_dizini, "paralel_sinama", gecti=basarili, neden=neden[:300], sure=v["sure"], kalan=kalan or None)
    return v


def gecti(ayar: Ayar) -> tuple[bool, str]:
    """Bu projede paralel güvenli mi: son sınama geçti ve o günden beri test / hazırlık komutu değişmedi."""
    v = _oku(ayar, SINAMA)
    if not v:
        return False, "paralel sınaması yok (yh kos sina)"
    if not v.get("gecti"):
        return False, f"paralel sınaması geçmedi: {v.get('neden', '')} (düzelt, sonra yh kos sina)"
    if v.get("komut") != test_komutu(ayar) or v.get("hazirla", "") != hazirla_komutu(ayar):
        return False, "paralel sınaması eski: test ya da hazırlık komutu değişti (yh kos sina)"
    return True, f"paralel sınaması geçti ({v.get('tarih', '')})"


def metin(v: dict[str, Any]) -> str:
    s = f"paralel sınaması: {'geçti' if v['gecti'] else 'geçmedi'} · {v['n']} iş ağacı · {v['sure']} sn · {v['neden']}"
    if v.get("kalan"):
        s += "\nkapatılamayan iş ağacı (elle bak): " + "; ".join(v["kalan"])
    return s

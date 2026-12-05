"""Canlı kasayı okuyan testler için yarışa dayanıklı yardımcılar (MOT-CEK-7).

Testler koşarken başka bir yh süreci (kos sürücüsü, kanca) `_durum/` altına yazar: `.kilit` açılıp silinir,
`kos_canli.json.<pid>.tmp` yazılıp yerine konur, `olaylar.jsonl` sonuna satır eklenir. `shutil.copytree` listelediği
geçici dosya kopyalanmadan silinince `shutil.Error` verir; Windows'ta `shutil.copy2` kaynağı yazmaya kapalı açar ve
o anda eklenen olay `PermissionError` ile düşer. Buradaki kopya geçici dosyaları atlar, kaybolan dosyayı yok sayar ve
kaynağı yazıcıyı engellemeden okur.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

from yolharitasi import olay

GECICI = (".kilit", "*.tmp")


def gecici_mi(p: Path) -> bool:
    return any(p.match(k) for k in GECICI)


def _kopyala(kaynak: str, hedef: str) -> str:
    for deneme in range(20):
        try:
            veri = Path(kaynak).read_bytes()  # open(): Windows'ta paylaşımlı açılır, yazıcıyı kilitlemez
            break
        except FileNotFoundError:
            return hedef  # listeden sonra silinen geçici dosya
        except PermissionError:  # Windows: os.replace anında hedef dosya kısa süre açılamaz
            if deneme == 19:
                raise
            time.sleep(0.01)
    Path(hedef).write_bytes(veri)
    return hedef


def kasa_kopyala(kaynak: Path, hedef: Path) -> None:
    shutil.copytree(kaynak, hedef, ignore=shutil.ignore_patterns(*GECICI), copy_function=_kopyala)


def jsonl_oku(metin: str) -> list[dict[str, Any]]:
    """Olay günlüğü anlık görüntüsü; yazılmakta olan yarım son satır (sonda `\\n` yok) atlanır."""
    satirlar = metin.split("\n")
    tam = satirlar[:-1]  # son parça ya boş ya yarım satır
    return [json.loads(s) for s in tam if s.strip()]


def gunluk_birlestir(durum_dizini: Path, atla: str) -> list[dict[str, Any]]:
    """Kasa kopyasında arşiv + canlı günlüğü tek canlı dosyada toplar, `atla` türündeki olayları ayıklar.

    Canlı günlük eşiği aşınca arşive döner (R-14); yalnız canlı dosyayı okuyan test o anda olayları bulamaz.
    Yalnız kopyada çağrılır: arşiv parçaları silinir.
    """
    kayitlar = [x for x in olay.oku(durum_dizini) if x["olay"] != atla]
    metin = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kayitlar)
    (durum_dizini / olay.GUNLUK).write_text(metin, encoding="utf-8")
    shutil.rmtree(durum_dizini / olay.ARSIV, ignore_errors=True)
    return kayitlar

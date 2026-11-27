"""Olay günlüğü (`_durum/olaylar.jsonl`, eklenir, üretilmez) ve yazıcı kilidi (TASARIM §18, §23.5)."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Any

from .hata import YhHata

GUNLUK = "olaylar.jsonl"
KILIT = ".kilit"
EKLE_BEKLE = 5.0  # sn: paylaşım ihlalinde yeniden deneme süresi
EKLE_ARA = 0.01


def simdi() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def yaz(durum_dizini: Path, olay: str, **veri: Any) -> dict[str, Any]:
    durum_dizini.mkdir(parents=True, exist_ok=True)
    kayit: dict[str, Any] = {"zaman": simdi(), "olay": olay, **veri}
    satir = json.dumps(kayit, ensure_ascii=False) + "\n"
    son = time.monotonic() + EKLE_BEKLE
    while True:
        try:
            with (durum_dizini / GUNLUK).open("a", encoding="utf-8", newline="\n") as f:
                f.write(satir)
            return kayit
        except PermissionError:
            # Windows: başka süreç dosyayı kopyalarken paylaşım ihlali verir; kısa süre sonra düzelir.
            if time.monotonic() >= son:
                raise
            time.sleep(EKLE_ARA)


def oku(durum_dizini: Path) -> list[dict[str, Any]]:
    yol = durum_dizini / GUNLUK
    if not yol.is_file():
        return []
    sonuc = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        if s.strip():
            try:
                sonuc.append(json.loads(s))
            except json.JSONDecodeError:
                continue
    return sonuc


class Kilit:
    """Aynı anda iki yazıcıyı önler. Bayat kilit (> `bayat` sn) kaldırılır."""

    def __init__(self, durum_dizini: Path, bekle: float = 10.0, bayat: float = 120.0) -> None:
        self.yol = durum_dizini / KILIT
        self.bekle = bekle
        self.bayat = bayat
        self._fd: int | None = None

    def __enter__(self) -> Kilit:
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        son = time.monotonic() + self.bekle
        while True:
            try:
                self._fd = os.open(self.yol, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self._fd, str(os.getpid()).encode())
                return self
            except FileExistsError:
                try:
                    if time.time() - self.yol.stat().st_mtime > self.bayat:
                        self.yol.unlink(missing_ok=True)
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > son:
                    raise YhHata(f"harita kilitli (başka bir yazıcı çalışıyor): {self.yol}") from None
                time.sleep(0.05)

    def __exit__(self, tur: type[BaseException] | None, deger: BaseException | None, iz: TracebackType | None) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
        self.yol.unlink(missing_ok=True)

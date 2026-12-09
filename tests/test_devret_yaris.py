"""S-0149: sürücünün kendi yeniden başlatması ile bekçi aynı anda `devret` çağırırsa tek sürücü açılır."""

from __future__ import annotations

import threading
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import kos, olay


class DevretYarisTesti(KasaTesti):
    def test_iki_eszamanli_devret_tek_surucu_acar(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_devret", pid=41, azami=5, kip="gece")
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        ilk_basladi, birak = threading.Event(), threading.Event()
        baslayanlar: list[int] = []
        yasayan: set[int] = set()
        sonuclar: dict[str, str] = {}

        def baslat(komut: list[str], gunluk: Path) -> int:
            baslayanlar.append(100 + len(baslayanlar))
            yasayan.add(baslayanlar[-1])
            ilk_basladi.set()
            birak.wait(10)
            return baslayanlar[-1]

        def cagir(ad: str) -> None:
            sonuclar[ad] = kos.devret(self.ayar, baslat=baslat, canli=yasayan.__contains__)

        a = threading.Thread(target=cagir, args=("a",))
        a.start()
        self.assertTrue(ilk_basladi.wait(10))
        b = threading.Thread(target=cagir, args=("b",))
        b.start()
        b.join(0.5)
        self.assertTrue(b.is_alive(), "ikinci çağrı kilidi beklemeli")
        birak.set()
        a.join(10)
        b.join(10)
        self.assertEqual(baslayanlar, [100])
        self.assertTrue(sonuclar["a"].startswith("DEVREDİLDİ pid 100"))
        self.assertTrue(sonuclar["b"].startswith("ZATEN SÜRÜYOR pid 100"))


if __name__ == "__main__":
    unittest.main()

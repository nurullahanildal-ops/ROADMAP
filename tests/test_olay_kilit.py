"""MOT-KOS-82: kilit bırakılırken gerçek bir okuyucu dosyayı açık tutuyorsa (Windows WinError 32) bırakma çökmez."""

from __future__ import annotations

import contextlib
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi.olay import Kilit


class GercekOkuyucuTest(unittest.TestCase):
    def test_okuyucu_kapaninca_silinir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            k = Kilit(Path(d), bekle=2)
            k.__enter__()
            okuyucu = open(k.yol, encoding="utf-8")  # noqa: SIM115 - bilerek açık tutulur
            threading.Timer(0.3, okuyucu.close).start()
            k.__exit__(None, None, None)  # PermissionError fırlatmamalı
            self.assertFalse(k.yol.exists())

    def test_okuyucu_kapanmazsa_sonraki_yazici_alir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            k = Kilit(Path(d), bekle=2)
            k.silme_suresi = 0.2
            k.__enter__()
            okuyucu = open(k.yol, encoding="utf-8")  # noqa: SIM115
            try:
                k.__exit__(None, None, None)
            finally:
                okuyucu.close()
            with Kilit(Path(d), bekle=2):  # alamazsa `bekle` dolunca YhHata verir: ayrıca süre sınırı gerekmez
                pass

    def test_eszamanli_yazicilar_ve_okuyucular(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            hatalar: list[BaseException] = []
            dur = threading.Event()

            def oku() -> None:
                yol = Path(d) / Kilit(Path(d)).yol.name
                while not dur.is_set():
                    with contextlib.suppress(OSError):
                        yol.read_text(encoding="utf-8")

            def yaz() -> None:
                try:
                    for _ in range(15):
                        with Kilit(Path(d), bekle=10):
                            pass
                except BaseException as e:  # noqa: BLE001
                    hatalar.append(e)

            okuyucular = [threading.Thread(target=oku) for _ in range(2)]
            yazicilar = [threading.Thread(target=yaz) for _ in range(3)]
            for t in okuyucular + yazicilar:
                t.start()
            for t in yazicilar:
                t.join()
            dur.set()
            for t in okuyucular:
                t.join()
            self.assertEqual(hatalar, [])


class AdaletTest(unittest.TestCase):
    def test_bekleyen_birakandan_once_alir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            sira: list[str] = []
            basladi = threading.Event()

            def a() -> None:
                for _ in range(20):
                    with Kilit(Path(d), bekle=10):
                        sira.append("A")
                        basladi.set()
                        time.sleep(0.02)

            def b() -> None:
                basladi.wait()
                with Kilit(Path(d), bekle=10):
                    sira.append("B")

            ts = [threading.Thread(target=a), threading.Thread(target=b)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            self.assertLessEqual(sira.index("B"), 3, "".join(sira))

    def test_yavas_birakmada_yazicilar_ac_kalmaz(self) -> None:
        class YavasKilit(Kilit):
            def __exit__(self, tur, deger, iz) -> None:  # type: ignore[no-untyped-def]
                time.sleep(0.25)  # yavaş disk / antivirüs taklidi
                super().__exit__(tur, deger, iz)

        with tempfile.TemporaryDirectory() as d:
            hatalar: list[BaseException] = []
            beklemeler: list[float] = []

            def yaz() -> None:
                try:
                    for _ in range(8):
                        t0 = time.monotonic()
                        with YavasKilit(Path(d), bekle=10):
                            beklemeler.append(time.monotonic() - t0)
                except BaseException as e:  # noqa: BLE001
                    hatalar.append(e)

            ts = [threading.Thread(target=yaz) for _ in range(3)]
            bas = time.monotonic()
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            toplam = time.monotonic() - bas
            self.assertEqual(hatalar, [])
            # Süre değil oran (yük altındaki CI'da da tutarlı): adaletsiz kilitte aç kalan yazıcı öbür ikisinin bütün
            # işini (24 alışın 16'sı) bekler, oran ~0.67; adil kilitte en uzun bekleme birkaç alış, oran ~0.1.
            oran = max(beklemeler) / toplam
            ileti = f"en uzun {max(beklemeler):.2f} sn / toplam {toplam:.2f} sn"
            self.assertLess(oran, 0.4, ileti)  # süre-sınırı: bağıl oran (aynı koşunun toplam süresine göre)

    def test_bekleyen_yokken_bekleme_eklenmez(self) -> None:
        with tempfile.TemporaryDirectory() as d, mock.patch.object(Kilit, "_uyu") as uyku:
            for _ in range(10):
                with Kilit(Path(d), bekle=10):
                    pass
            uyku.assert_not_called()
        self.assertEqual(Kilit._bekleyenler, {})

    def test_yogun_cekismede_hizli(self) -> None:
        """Bekleyen bırakma bildirimiyle uyanır: yoklama 30 sn iken yoklamayı beklemeden alır."""
        with tempfile.TemporaryDirectory() as d, mock.patch.object(Kilit, "yoklama", 30.0):
            a = Kilit(Path(d), bekle=60)
            a.__enter__()
            sonuc: list[float] = []

            def b() -> None:
                t0 = time.monotonic()
                with Kilit(Path(d), bekle=60):
                    sonuc.append(time.monotonic() - t0)

            th = threading.Thread(target=b)
            th.start()
            time.sleep(0.3)  # B beklemeye girsin
            a.__exit__(None, None, None)
            th.join()
            self.assertEqual(len(sonuc), 1)
            self.assertLess(sonuc[0], Kilit.yoklama)  # süre-sınırı: sınanan davranış (bildirimsiz ilk yoklama 30 sn)


if __name__ == "__main__":
    unittest.main()

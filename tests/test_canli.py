"""MOT-CEK-7: canlı kasa kopyası başka bir yh yazıcısıyla yarışta düşmez, yazıcıyı da düşürmez."""

from __future__ import annotations

import contextlib
import os
import tempfile
import threading
import unittest
from collections import Counter
from pathlib import Path
from typing import Any
from unittest import mock

from tests.canli import gunluk_birlestir, jsonl_oku, kasa_kopyala
from yolharitasi import olay
from yolharitasi.dosya import gecici_sil


class KasaKopyaYarisTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-yaris-"))
        self.kasa = self.kok / "kasa"
        self.durum = self.kasa / "_durum"
        self.durum.mkdir(parents=True)
        for i in range(20):
            (self.kasa / f"n{i}.md").write_text("x" * 2000, encoding="utf-8")

    def tearDown(self) -> None:
        gecici_sil(self.kok)

    def test_yazici_ile_yarista_dusmez(self) -> None:
        # Yazıcı kos sürücüsü gibi: kilit al, olay ekle; canlı durumu .tmp + os.replace ile yaz, .tmp'yi sil.
        dur = threading.Event()
        ilk = threading.Event()  # yazıcı en az bir olay yazdı: kopyada olaylar.jsonl olmalı
        yazici: Counter[str] = Counter()

        def calkala() -> None:
            while not dur.is_set():
                try:
                    with olay.Kilit(self.durum):
                        olay.yaz(self.durum, "deneme", veri="y" * 300)
                    yazici["olay"] += 1
                    ilk.set()
                except OSError as e:
                    yazici[type(e).__name__] += 1
                g = self.durum / f"kos_canli.json.{os.getpid()}.tmp"
                with contextlib.suppress(OSError):
                    g.write_text("{}", encoding="utf-8")
                    os.replace(g, self.durum / "kos_canli.json")
                with contextlib.suppress(OSError):
                    g.unlink()

        t = threading.Thread(target=calkala)
        t.start()
        try:
            # Yavaş CI'da yazıcı iplik geç zamanlanırsa ilk kopya olay günlüğünden önce alınıyordu (kopya0'da
            # olaylar.jsonl yok): yarış kopya ile yazıcı arasında sınansın, iplik başlangıcıyla değil.
            self.assertTrue(ilk.wait(30), "yazıcı ilk olayı yazamadı")
            for i in range(60):
                hedef = self.kok / f"kopya{i}"
                kasa_kopyala(self.kasa, hedef)  # eski copytree + copy2 burada shutil.Error veriyordu
                self.assertFalse(list(hedef.rglob("*.tmp")))
                jsonl_oku((hedef / "_durum" / "olaylar.jsonl").read_text(encoding="utf-8"))
                gecici_sil(hedef)
        finally:
            dur.set()
            t.join()
        self.assertGreater(yazici["olay"], 0)
        self.assertEqual(yazici["PermissionError"], 0, "kopya olay günlüğünü yazmaya kilitledi")

    def test_gecici_izin_hatasinda_yeniden_dener(self) -> None:
        gercek = Path.open
        kalan = [3]

        def sahte(yol: Path, *a: Any, **k: Any) -> Any:
            if yol.name == olay.GUNLUK and kalan[0] > 0:
                kalan[0] -= 1
                raise PermissionError(13, "paylaşım ihlali")
            return gercek(yol, *a, **k)

        with mock.patch.object(Path, "open", sahte):
            olay.yaz(self.durum, "deneme")
        self.assertEqual(kalan[0], 0)
        self.assertEqual(len(olay.oku(self.durum)), 1)

    def test_kalici_izin_hatasi_sonunda_yukselir(self) -> None:
        def sahte(yol: Path, *a: Any, **k: Any) -> Any:
            raise PermissionError(13, "kalıcı")

        with (
            mock.patch.object(olay, "EKLE_BEKLE", 0.05),
            mock.patch.object(Path, "open", sahte),
            self.assertRaises(PermissionError),
        ):
            olay.yaz(self.durum, "deneme")

    def test_arsivlenen_gunluk_birlesir(self) -> None:
        # EKO-KSF-7: günlük arşive dönünce canlı dosya boş kalır; birleştirme eski olayları geri getirir.
        olay.yaz(self.durum, "bitti", id="A-1")
        olay.yaz(self.durum, "devir")
        self.assertIsNotNone(olay.arsivle(self.durum, esik=0))
        olay.yaz(self.durum, "deneme")
        self.assertEqual([x["olay"] for x in gunluk_birlestir(self.durum, atla="devir")], ["bitti", "deneme"])
        self.assertEqual([x["olay"] for x in olay.oku(self.durum)], ["bitti", "deneme"])
        self.assertEqual(olay.parcalar(self.durum), [])

    def test_yarim_son_satir_atlanir(self) -> None:
        self.assertEqual(jsonl_oku('{"olay": "a"}\n{"olay": "b"}\n{"ola'), [{"olay": "a"}, {"olay": "b"}])
        self.assertEqual(jsonl_oku('{"olay": "a"}\n'), [{"olay": "a"}])
        with self.assertRaises(ValueError):
            jsonl_oku('{"ola\n{"olay": "b"}\n')  # tam satır bozuksa düşer


if __name__ == "__main__":
    unittest.main()

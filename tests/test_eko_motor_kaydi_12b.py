"""EKO-CKR-12b: motor depoları şirketin altında kayıtlı (F-0088, K-0743). Gerçek kayıt dosyası salt okunur sınanır."""

from __future__ import annotations

import json
import tomllib
import unittest
from pathlib import Path

from yolharitasi.eko import grafik, sema

EKO = Path(__file__).resolve().parents[1] / "yol-haritasi" / "eko"
SIRKET = "Varez Şirket"


class MotorKaydiTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.belge = tomllib.loads((EKO / "projeler.toml").read_text(encoding="utf-8"))
        self.projeler = self.belge["proje"]

    def test_kayit_gecerli(self) -> None:
        self.assertEqual(sema.dogrula(self.belge), [])

    def test_her_motor_sirketin_altinda_gorunen_adli(self) -> None:
        motorlar = [p for p in self.projeler if p.get("tur") == "motor"]
        self.assertGreaterEqual(len(motorlar), 9)
        for p in motorlar:
            with self.subTest(p["ad"]):
                self.assertEqual(p.get("ust"), SIRKET)
                self.assertTrue(p.get("gorunen", "").startswith("Varez "))

    def test_sirket_kayitli_ve_kok(self) -> None:
        sirket = [p for p in self.projeler if p["ad"] == SIRKET]
        self.assertEqual(len(sirket), 1)
        self.assertEqual(sirket[0].get("tur"), "sirket")
        self.assertNotIn("ust", sirket[0])

    def test_kayitta_makine_yolu_yok(self) -> None:
        for p in self.projeler:
            for alan in ("kok", "yol"):
                self.assertNotIn(alan, p)

    def test_grafik_sirket_motorlara_sahip_ve_guncel(self) -> None:
        g = grafik.yukle(EKO)
        self.assertEqual(g.hatalar, [])
        sahip = {k.hedef for k in g.kenarlar if k.kaynak == grafik.kimlik("proje", SIRKET) and k.iliski == "sahiptir"}
        motorlar = {grafik.kimlik("proje", p["ad"]) for p in self.projeler if p.get("tur") == "motor"}
        self.assertEqual(sahip, motorlar)
        self.assertEqual(json.loads((EKO / grafik.DOSYA).read_text(encoding="utf-8")), g.sozluk())


if __name__ == "__main__":
    unittest.main()

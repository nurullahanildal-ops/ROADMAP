"""EKO-DOG-7: teslimde genel `[kos] yalniz` satırı silinince koşunun hangi alanları alacağı (bu deponun ayarıyla).

Sonuç: `ana` ve `laptop` kendi tablosunu kullandığı için değişmez; yalnız tablosu olmayan makine EKO'dan bütün projeye
geçer. Masaüstü sınırı (`makine_alan`, `makine_faz`) bu satıra bağlı değildir."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

from tests.test_sorgu_uygula import KasaTesti
from yolharitasi import operasyon, sahiplik, sira, sorgu, sorgu_uygula
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita

KOK = Path(__file__).resolve().parents[1]


class TeslimKapsamTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.ayar = yukle(KOK)
        self.ayar.ham["kos"].pop("yalniz", None)
        self.h = Harita.yukle(self.ayar)

    def test_makine_basina_kapsam(self) -> None:
        beklenen = {"ana": ([], False), "laptop": (["MOT", "EKL", "YAY"], True), "tablosuz": ([], False)}
        for ad, (dallar, odunc) in beklenen.items():
            with self.subTest(makine=ad), mock.patch.object(sira, "_makine_ad", return_value=ad):
                self.assertEqual((sira.kapsam(self.h), sira.odunc_acik(self.h)), (dallar, odunc))
        self.assertEqual(operasyon._makine_kapsami(self.ayar), {"ana": [], "laptop": ["MOT", "EKL", "YAY"]})

    def test_masaustu_siniri_satira_bagli_degil(self) -> None:
        sinirli = [
            m for m in self.h.maddeler.values()
            if m.alan.kod.upper().startswith(("EKO-DSK", "EKO-KSF"))
        ]
        self.assertTrue(sinirli)
        self.assertEqual([m.kod for m in sinirli if sahiplik._makine_siniri(m, self.ayar) != "ana"], [])
        self.assertEqual(self.ayar.ham["kos"]["makine_faz"], {"FAZ 6": "ana", "FAZ 0": "ana"})


class BoslukluYolKapanisTesti(KasaTesti):
    """Not adında boşluk olsa da `düzeltme: <yol>:<satır>` kanıtı tanınır (MOT-SRG-27)."""

    def test_bosluklu_yol(self) -> None:
        yol = "alanlar/Sorgu 5 — yanlış karar.md"
        (self.kok / "alanlar").mkdir(exist_ok=True)
        (self.kok / yol).write_text("tuzak\nduzeltildi\n", encoding="utf-8", newline="\n")
        (self.kok / "test_kod.py").write_text("x\n", encoding="utf-8", newline="\n")
        sorgu.yaz(self.ayar, {"bulgular": [{"ozet": "x", "kanit": f"{yol}:1", "madde": "be-ses-2"}]})
        alinti = sorgu_uygula.alinti_izi(self.ayar, f"{yol}:1")
        for yazim in (yol, yol.replace("/", "\\")):
            kanit = f"test 3/3 · düzeltme: {yazim}:2 · dosya: test_kod.py"
            self.assertEqual(sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", alinti, kanit), "")
        kanit = f"test 3/3 · düzeltme: {yol}:1 · dosya: test_kod.py"
        self.assertTrue(sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", alinti, kanit))


if __name__ == "__main__":
    unittest.main()

import json
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import dosya_tahmin as dt


class GercekKayitTesti(KasaTesti):
    def test_kayit_yazilir_birikir_ve_yh_klasoru_girmez(self) -> None:
        ayar = self.ayar
        y = dt.kaydet_gercek(ayar, "a-b-1", ["src/x.py", "yol-haritasi/Roadmap.md", r"src\y.py"])
        self.assertEqual(y, ["src/x.py", "src/y.py"])
        dt.kaydet_gercek(ayar, "A-B-1", ["src/z.py"])
        v = json.loads((ayar.durum_dizini / dt.GERCEK).read_text(encoding="utf-8"))
        self.assertEqual(v["A-B-1"], ["src/x.py", "src/y.py", "src/z.py"])

    def test_gecmis_kaydi_icerir_ve_olcumde_sonra_sayilir(self) -> None:
        dt.kaydet_gercek(self.ayar, "A-B-1", ["src/x.py"])
        with mock.patch.object(dt, "_git_gecmisi", return_value=dt.Gecmis()):
            g = dt.gecmis_oku(self.ayar)
        self.assertEqual(g.dosyalar["A-B-1"], {"src/x.py"})
        self.assertEqual(g.ilk["A-B-1"], dt.SONRA)

    def test_bozuk_kayit_bos_sayilir(self) -> None:
        (self.ayar.durum_dizini / dt.GERCEK).write_text("{bozuk", encoding="utf-8")
        self.assertEqual(dt.gercek_oku(self.ayar), {})

    def test_ipucu_listesi_varsa_none_yoksa_metin(self) -> None:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if x.yaprak)
        with mock.patch.object(dt, "_kesin", return_value=["a.py"]):
            self.assertIsNone(dt.ipucu(self.ayar, h, m))
        with mock.patch.object(dt, "_kesin", return_value=[]), mock.patch.object(dt, "izlenen", return_value=[]):
            self.assertIn("tahmin de çıkmadı", dt.ipucu(self.ayar, h, m) or "")
        with (
            mock.patch.object(dt, "_kesin", return_value=[]),
            mock.patch.object(dt, "tahmin_et", return_value={"src/x.py": (3.0, ["metin"])}),
        ):
            self.assertIn("tahmin: src/x.py", dt.ipucu(self.ayar, h, m) or "")


if __name__ == "__main__":
    unittest.main()

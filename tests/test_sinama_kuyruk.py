import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.sinama import GeciciDalHata, SinamaKuyrugu, gecici_dalda


class KuyrukTesti(unittest.TestCase):
    def test_ayni_sha_iki_kez_eklenmez(self):
        k = SinamaKuyrugu()
        self.assertTrue(k.ekle("a1"))
        self.assertFalse(k.ekle("a1"))

    def test_iki_makine_ayni_sha_almaz(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        self.assertEqual(k.al("m1"), "a1")
        self.assertIsNone(k.al("m2"))

    def test_eski_sha_bayat(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.ekle("b2")
        self.assertEqual(k.durum("a1"), "bayat")
        self.assertEqual(k.al("m1"), "b2")
        self.assertIsNone(k.al("m2"))

    def test_alinan_eski_sha_bayatlamaz_ama_birakilinca_bayat(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        k.ekle("b2")
        self.assertEqual(k.durum("a1"), "alindi")
        self.assertTrue(k.birak("a1", "m1"))
        self.assertEqual(k.durum("a1"), "bayat")

    def test_en_yeni_birakilinca_tekrar_bekler(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        k.birak("a1", "m1")
        self.assertEqual(k.al("m2"), "a1")

    def test_bitir_yanlis_makine(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        with self.assertRaises(ValueError):
            k.bitir("a1", "m2")
        k.bitir("a1", "m1")
        self.assertEqual(k.durum("a1"), "bitti")
        with self.assertRaises(KeyError):
            k.bitir("yok", "m1")

    def test_dict_gidis_donus(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.ekle("b2")
        k.al("m1")
        k2 = SinamaKuyrugu.dict_ten(k.dict_e())
        self.assertEqual(k2.dict_e(), k.dict_e())
        with self.assertRaises(ValueError):
            SinamaKuyrugu.dict_ten({"x": {"durum": "garip"}})

    def test_bos_sha(self):
        with self.assertRaises(ValueError):
            SinamaKuyrugu().ekle("")


class GeciciDalTesti(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.kok = Path(self._t.name)
        self.addCleanup(self._t.cleanup)
        self.g("init", "-q")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        (self.kok / "a.txt").write_text("bir")
        self.g("add", ".")
        self.g("commit", "-q", "-m", "ilk")
        self.sha = self.g("rev-parse", "HEAD")

    def g(self, *arg):
        p = subprocess.run(
            ["git", "-C", str(self.kok), *arg], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
        )
        return p.stdout.strip()

    def test_ac_kos_temizle(self):
        with gecici_dalda(self.kok, self.sha, "m1") as agac:
            self.assertEqual((agac / "a.txt").read_text(), "bir")
            self.assertIn("yh/sinama/m1-", self.g("branch"))
        self.assertFalse(agac.exists())
        self.assertNotIn("yh/sinama", self.g("branch"))

    def test_hata_olsa_da_temizlenir(self):
        with self.assertRaises(RuntimeError), gecici_dalda(self.kok, self.sha) as agac:
            raise RuntimeError("x")
        self.assertFalse(agac.exists())
        self.assertNotIn("yh/sinama", self.g("branch"))

    def test_gecersiz_sha(self):
        with self.assertRaises(GeciciDalHata), gecici_dalda(self.kok, "0" * 40):
            pass
        with self.assertRaises(ValueError), gecici_dalda(self.kok, "--x"):
            pass


if __name__ == "__main__":
    unittest.main()


class KuyrugaEkleTesti(unittest.TestCase):
    def test_commit_kuyruga_girer_tekrar_girmez(self):
        import json
        from types import SimpleNamespace

        from yolharitasi import kos

        with tempfile.TemporaryDirectory() as d:
            ayar = SimpleNamespace(durum_dizini=Path(d))
            self.assertTrue(kos.sinama_kuyruguna_ekle(ayar, "a1"))
            self.assertFalse(kos.sinama_kuyruguna_ekle(ayar, "a1"))
            self.assertFalse(kos.sinama_kuyruguna_ekle(ayar, None))
            self.assertTrue(kos.sinama_kuyruguna_ekle(ayar, "b2"))
            ham = json.loads((Path(d) / "sinama_kuyruk.json").read_text(encoding="utf-8"))
            self.assertEqual(ham["a1"]["durum"], "bayat")
            self.assertEqual(ham["b2"]["durum"], "bekliyor")


class ElleCommitKuyrukTesti(unittest.TestCase):
    def test_elle_commit_sha_kuyruga_eklenir(self):
        from types import SimpleNamespace
        from unittest import mock

        from yolharitasi import koruma, kos

        ayar = SimpleNamespace(kod_kok=Path("."), durum_dizini=Path("."))
        m = SimpleNamespace(id="X-1")
        with (
            mock.patch.object(koruma, "_git", return_value=(0, "true")),
            mock.patch.object(koruma, "degisenler", return_value=["a.py"]),
            mock.patch.object(koruma, "kasa_yollari", return_value=[]),
            mock.patch.object(koruma, "oto_commit", return_value="abc123"),
            mock.patch.object(kos, "yazi_kaydi", return_value=["a.py"]),
            mock.patch("yolharitasi.sira.dosyalar", return_value=[]),
            mock.patch.object(kos, "sinama_kuyruguna_ekle") as ekle,
        ):
            r = koruma.elle_commit(ayar, m)
        self.assertEqual(r["sha"], "abc123")
        ekle.assert_called_once_with(ayar, "abc123")

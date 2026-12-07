"""EKO-GIT-3c: motor/yolharitasi/eko/saglik.py birim testleri."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from yolharitasi.ayar import eko_oku
from yolharitasi.eko import saglik as eko_saglik
from yolharitasi.hata import YhHata

EKO = '[eko]\ngitea_adres = "http://localhost:3000"\nssh_port = 2222\ngitea_servis = "gitea"\n'


class TestServisDurum(unittest.TestCase):

    def test_running_doner_calisiyor(self):
        m = MagicMock()
        m.stdout = "STATE              : 4  RUNNING"
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            self.assertEqual(eko_saglik._servis_durum("gitea"), "çalışıyor")

    def test_stopped_doner_durdurulmus(self):
        m = MagicMock()
        m.stdout = "STATE              : 1  STOPPED"
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            self.assertEqual(eko_saglik._servis_durum("gitea"), "durdurulmuş")

    def test_bos_cikti_bilinmiyor(self):
        m = MagicMock()
        m.stdout = ""
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            self.assertEqual(eko_saglik._servis_durum("gitea"), "bilinmiyor")

    def test_hata_baslar_hata_ile(self):
        with patch("yolharitasi.eko.saglik.subprocess.run", side_effect=Exception("test")):
            sonuc = eko_saglik._servis_durum("gitea")
            self.assertTrue(sonuc.startswith("hata:"))


class TestHttpDurum(unittest.TestCase):

    def test_200_ok(self):
        m = MagicMock()
        m.status = 200
        m.__enter__ = lambda self: self
        m.__exit__ = MagicMock(return_value=False)
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", return_value=m):
            self.assertEqual(eko_saglik._http_durum("http://localhost:3000"), "200 OK")

    def test_baglanti_hatasi(self):
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", side_effect=OSError("refused")):
            sonuc = eko_saglik._http_durum("http://localhost:3000")
            self.assertIn("bağlantı hatası", sonuc)

    def test_http_hata_kodu(self):
        import urllib.error
        exc = urllib.error.HTTPError("http://localhost:3000", 404, "Not Found", {}, None)
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", side_effect=exc):
            sonuc = eko_saglik._http_durum("http://localhost:3000")
            self.assertIn("404", sonuc)


class TestSurumAl(unittest.TestCase):

    def test_surum_doner(self):
        m = MagicMock()
        m.read.return_value = json.dumps({"version": "1.21.3"}).encode()
        m.__enter__ = lambda self: self
        m.__exit__ = MagicMock(return_value=False)
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", return_value=m):
            self.assertEqual(eko_saglik._surum_al("http://localhost:3000/api/v1/version"), "1.21.3")

    def test_hata_bilinmiyor(self):
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", side_effect=OSError):
            self.assertEqual(eko_saglik._surum_al("http://localhost:3000/api/v1/version"), "bilinmiyor")

    def test_bos_yanit_bilinmiyor(self):
        m = MagicMock()
        m.read.return_value = json.dumps({}).encode()
        m.__enter__ = lambda self: self
        m.__exit__ = MagicMock(return_value=False)
        with patch("yolharitasi.eko.saglik.urllib.request.urlopen", return_value=m):
            self.assertEqual(eko_saglik._surum_al("http://localhost:3000/api/v1/version"), "bilinmiyor")


class TestSshLsRemote(unittest.TestCase):

    def test_basarili(self):
        m = MagicMock()
        m.returncode = 0
        m.stderr = ""
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            self.assertEqual(eko_saglik._ssh_ls_remote("localhost", 2222), "OK")

    def test_hata_doner(self):
        m = MagicMock()
        m.returncode = 128
        m.stderr = "Connection refused"
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            sonuc = eko_saglik._ssh_ls_remote("localhost", 2222)
            self.assertIn("hata:", sonuc)

    def test_repository_stderr_ok(self):
        m = MagicMock()
        m.returncode = 1
        m.stderr = "repository not found"
        with patch("yolharitasi.eko.saglik.subprocess.run", return_value=m):
            self.assertEqual(eko_saglik._ssh_ls_remote("localhost", 2222), "OK")


class TestGitSaglik(unittest.TestCase):

    def _mock_saglik(
        self,
        servis: str = "çalışıyor",
        http: str = "200 OK",
        surum: str = "1.21.3",
        ssh: str = "OK",
    ) -> eko_saglik.SaglikSonucu:
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(eko_saglik, "_servis_durum", return_value=servis),
            patch.object(eko_saglik, "_http_durum", return_value=http),
            patch.object(eko_saglik, "_surum_al", return_value=surum),
            patch.object(eko_saglik, "_ssh_ls_remote", return_value=ssh),
        ):
            Path(d, ".yolharitasi.toml").write_text(EKO, encoding="utf-8")
            return eko_saglik.git_saglik(Path(d))

    def test_ayar_yoksa_aga_cikmaz(self):
        with tempfile.TemporaryDirectory() as d, patch.object(eko_saglik, "_http_durum") as http:
            self.assertRaises(YhHata, eko_saglik.git_saglik, Path(d))
        http.assert_not_called()

    def test_servis_adi_yoksa_denetlenmez(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, ".yolharitasi.toml").write_text(
                EKO.replace('gitea_servis = "gitea"\n', ""), encoding="utf-8"
            )
            with (
                patch.object(eko_saglik, "_servis_durum") as servis,
                patch.object(eko_saglik, "_http_durum", return_value="200 OK"),
                patch.object(eko_saglik, "_surum_al", return_value="1"),
                patch.object(eko_saglik, "_ssh_ls_remote", return_value="OK"),
            ):
                s = eko_saglik.git_saglik(Path(d))
        servis.assert_not_called()
        self.assertTrue(s.temiz)
        self.assertEqual(s.servis, "denetlenmiyor")

    def test_adres_ve_port_ayardan(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, ".yolharitasi.toml").write_text(
                '[eko]\ngitea_adres = "http://ornek:8080/"\nssh_port = 2200\n', encoding="utf-8"
            )
            with (
                patch.object(eko_saglik, "_servis_durum", return_value="çalışıyor"),
                patch.object(eko_saglik, "_http_durum", return_value="200 OK") as http,
                patch.object(eko_saglik, "_surum_al", return_value="1"),
                patch.object(eko_saglik, "_ssh_ls_remote", return_value="OK") as ssh,
            ):
                eko_saglik.git_saglik(Path(d))
        http.assert_called_once_with("http://ornek:8080")
        ssh.assert_called_once_with("ornek", 2200)

    def test_gecersiz_deger_reddedilir(self):
        for satir in ('gitea_adres = "file:///c:/x"', 'gitea_adres = "http://-oX"', 'ssh_port = "22"',
                      'katilim_makine = "a b"'):
            with self.subTest(satir), tempfile.TemporaryDirectory() as d:
                Path(d, ".yolharitasi.toml").write_text(f"[eko]\n{satir}\n", encoding="utf-8")
                with self.assertRaises(YhHata):
                    eko_oku(Path(d))

    def test_hepsi_ok_temiz(self):
        s = self._mock_saglik()
        self.assertTrue(s.temiz)
        self.assertEqual(s.servis, "çalışıyor")
        self.assertEqual(s.http, "200 OK")
        self.assertEqual(s.surum, "1.21.3")
        self.assertEqual(s.ssh, "OK")

    def test_servis_durdurulmus_kirli(self):
        s = self._mock_saglik(servis="durdurulmuş")
        self.assertFalse(s.temiz)

    def test_http_hatali_kirli(self):
        s = self._mock_saglik(http="bağlantı hatası: refused")
        self.assertFalse(s.temiz)

    def test_surum_bilinmiyor_kirli(self):
        s = self._mock_saglik(surum="bilinmiyor")
        self.assertFalse(s.temiz)

    def test_ssh_hatali_kirli(self):
        s = self._mock_saglik(ssh="hata: Connection refused")
        self.assertFalse(s.temiz)


class TestMetin(unittest.TestCase):

    def test_dort_satir(self):
        s = eko_saglik.SaglikSonucu(
            servis="çalışıyor", http="200 OK", ssh="OK", surum="1.21.3", temiz=True
        )
        m = eko_saglik.metin(s)
        self.assertIn("servis:", m)
        self.assertIn("http:", m)
        self.assertIn("ssh:", m)
        self.assertIn("surum:", m)

    def test_degerler_gorünür(self):
        s = eko_saglik.SaglikSonucu(
            servis="durdurulmuş", http="bağlantı hatası", ssh="hata: ...", surum="bilinmiyor", temiz=False
        )
        m = eko_saglik.metin(s)
        self.assertIn("durdurulmuş", m)
        self.assertIn("bilinmiyor", m)

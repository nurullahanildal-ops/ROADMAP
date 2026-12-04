"""MOT-KOS-102b: SSH çekirdeği (sahte çalıştırıcı; gerçek ağ yok)."""

import base64
import subprocess
import unittest
from types import SimpleNamespace

from yolharitasi import uzak_ssh
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")


def _coz(argv):
    kodlu = argv[-1].rsplit(" ", 1)[1]
    return base64.b64decode(kodlu).decode("utf-16-le")


class SshCekirdegi(unittest.TestCase):
    def test_yalniz_anahtar_secenekleri(self):
        a = uzak_ssh.argv(M, "Get-Date")
        s = " ".join(a)
        for o in ("BatchMode=yes", "PasswordAuthentication=no", "KbdInteractiveAuthentication=no",
                  "PreferredAuthentications=publickey"):
            self.assertIn(o, s)
        self.assertEqual(a[-3:-1], ["--", "kul@ana"])

    def test_encoded_command_gidis_donus(self):
        betik = "Write-Output 'çay' \"x\""
        a = uzak_ssh.argv(M, betik)
        self.assertIn("-EncodedCommand", a[-1])
        self.assertNotIn("çay", a[-1])
        coz = _coz(a)
        self.assertTrue(coz.endswith(betik))
        self.assertIn("Set-Location -LiteralPath 'D:/proje'", coz)

    def test_hedef_secenek_gibi_okunamaz(self):
        for kotu in ("-oProxyCommand=calc", "a b", "", "x;y", "a\nb"):
            with self.assertRaises(YhHata):
                uzak_ssh.hedef_dogrula(kotu)

    def test_dizin_yalniz_kok_ya_da_cikti(self):
        self.assertTrue(uzak_ssh.yol_icinde(M, "D:/proje/alt"))
        self.assertTrue(uzak_ssh.yol_icinde(M, r"d:\Cikti\log"))
        for kotu in ("D:/baska", "D:/proje/../baska", "D:/projex", "C:/proje", "proje", "", "D:/"):
            self.assertFalse(uzak_ssh.yol_icinde(M, kotu), kotu)
        with self.assertRaises(YhHata):
            uzak_ssh.argv(M, "dir", dizin="C:/Windows")

    def test_cikti_yok_makinede_yalniz_kok(self):
        m = Makine(ad="a", ssh="u@h", kok="D:/p")
        self.assertFalse(uzak_ssh.yol_icinde(m, "D:/cikti"))

    def test_tirnak_kacisi(self):
        m = Makine(ad="a", ssh="u@h", kok="D:/o'brien")
        self.assertIn("'D:/o''brien'", _coz(uzak_ssh.argv(m, "x")))

    def test_cok_uzun_betik_reddi(self):
        with self.assertRaises(YhHata):
            uzak_ssh.argv(M, "a" * 5000)

    def test_clixml_suzgeci(self):
        ham = '#< CLIXML\r\n<Objs Version="1.1.0.1" xmlns="x"><Obj S="progress"><TN/></Obj>\r\n</Objs>merhaba\r\n'
        self.assertEqual(uzak_ssh.clixml_suz(ham), "merhaba")
        self.assertEqual(uzak_ssh.clixml_suz("düz\nmetin"), "düz\nmetin")
        self.assertEqual(uzak_ssh.clixml_suz(""), "")

    def test_calistir_sonuc_ve_suzgec(self):
        goruldu = {}

        def sahte(komut, **kw):
            goruldu["komut"], goruldu["kw"] = komut, kw
            return SimpleNamespace(returncode=0, stdout="ok\n", stderr="#< CLIXML\n<Objs><S/></Objs>")

        s = uzak_ssh.calistir(M, "x", calistirici=sahte)
        self.assertTrue(s.tamam)
        self.assertEqual((s.cikti, s.hata), ("ok", ""))
        self.assertEqual(goruldu["kw"]["stdin"], subprocess.DEVNULL)
        self.assertEqual(goruldu["komut"][0], uzak_ssh.ssh_komutu())

    def test_zaman_asimi_ve_ssh_yok(self):
        def asim(komut, **kw):
            raise subprocess.TimeoutExpired(komut, 1)

        def yok(komut, **kw):
            raise FileNotFoundError

        self.assertEqual(uzak_ssh.calistir(M, "x", calistirici=asim).kod, 124)
        s = uzak_ssh.calistir(M, "x", calistirici=yok)
        self.assertEqual(s.kod, 255)
        self.assertIn("OpenSSH", s.hata)

    def test_hata_kodu_aynen(self):
        s = uzak_ssh.calistir(
            M, "x", calistirici=lambda k, **kw: SimpleNamespace(returncode=3, stdout="", stderr="kötü")
        )
        self.assertEqual((s.kod, s.hata, s.tamam), (3, "kötü", False))


if __name__ == "__main__":
    unittest.main()

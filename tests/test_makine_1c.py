"""MOT-KOS-102c: `yh makine denetle` (sahte çalıştırıcı; gerçek ağ yok)."""

import unittest

from yolharitasi import makine, uzak_ssh
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")

TAM = "\n".join(
    [
        "YH|ssh|ok|baglandi",
        "YH|git|ok|git version 2.45.0",
        "YH|python|ok|Python 3.12.4",
        "YH|bagimlilik|ok|tomllib",
        "YH|yh|ok|0.1.0",
        "YH|node|ok|v20.1.0",
        "YH|claude|ok|2.0.1",
        "YH|claude-giris|ok|giris var",
    ]
)


def _sahte(cikti="", kod=0, hata=""):
    return lambda m, betik, *a, **k: uzak_ssh.Sonuc(kod, cikti, hata)


class Denetim(unittest.TestCase):
    def test_hepsi_hazir(self):
        b = makine.denetle(M, _sahte(TAM))
        self.assertEqual([x.ad for x in b], list(makine.KONTROLLER))
        self.assertTrue(all(x.tamam for x in b))
        self.assertTrue(makine.rapor(M, b).endswith("sonuç: hazır"))

    def test_eksik_listelenir(self):
        c = TAM.replace("YH|node|ok|v20.1.0", "YH|node|yok|").replace("YH|git|ok|git version 2.45.0", "YH|git|yok|")
        b = {x.ad: x for x in makine.denetle(M, _sahte(c))}
        self.assertFalse(b["node"].tamam)
        self.assertFalse(b["git"].tamam)
        self.assertTrue(b["claude"].tamam)
        r = makine.rapor(M, list(b.values()))
        self.assertIn("eksik 2: git, Node", r)

    def test_eski_python_eksik(self):
        b = {x.ad: x for x in makine.denetle(M, _sahte(TAM.replace("3.12.4", "3.9.1")))}
        self.assertFalse(b["python"].tamam)
        self.assertIn("en az 3.11", b["python"].ayrinti)

    def test_eksik_satir_eksik_sayilir(self):
        b = {x.ad: x for x in makine.denetle(M, _sahte("YH|ssh|ok|baglandi"))}
        self.assertTrue(b["ssh"].tamam)
        self.assertFalse(b["claude-giris"].tamam)

    def test_ssh_kurulamadi(self):
        b = makine.denetle(M, _sahte("", 255, "Permission denied (publickey)."))
        self.assertFalse(b[0].tamam)
        self.assertIn("Permission denied", b[0].ayrinti)
        self.assertTrue(all(not x.tamam for x in b))

    def test_salt_okur_betik(self):
        s = makine.DENETIM_BETIGI
        for yasak in ("Remove-Item", "Set-Content", "Out-File", "Install-", "winget", "npm install", "pip install", "git pull"):
            self.assertNotIn(yasak, s)
        self.assertIn("WindowsApps", s)  # Mağaza kısayolu sayılmaz

    def test_betik_ssh_argv_uretir(self):
        a = uzak_ssh.argv(M, makine.DENETIM_BETIGI)
        self.assertIn("-EncodedCommand", a[-1])


if __name__ == "__main__":
    unittest.main()

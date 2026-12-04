"""MOT-KOS-103b: uzak koşuda gizli bilgi kapısı (sahte git ve sahte uzak; gerçek ağ yok)."""

import unittest
from pathlib import Path

from yolharitasi import uzak, uzak_ssh
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
YEREL = Path("C:/yerel")
OK = "YH|kod|0\nYH|log|D:/cikti/a1.log"
# parçalı yazılır: tam adres bu dosyada dursa paket gizlilik taraması takılır
EPOSTA = "kisi" + "@" + "gercekalan.com"


class SahteGit:
    def __init__(self, dosyalar="", icerik=""):
        self.dosyalar, self.icerik, self.cagrilar = dosyalar, icerik, []

    def __call__(self, kok, argv):
        self.cagrilar.append(argv)
        if argv[:2] == ["remote", "get-url"]:
            return 0, "ssh://x"
        if argv[0] == "ls-tree":
            return 0, self.dosyalar
        if argv[0] == "grep":
            return (0, self.icerik) if self.icerik else (1, "")
        return 0, ""

    def itildi(self):
        return any(c[0] == "push" for c in self.cagrilar)


def _uzak():
    cagri = []

    def f(m, bt, zaman):
        cagri.append(bt)
        return uzak_ssh.Sonuc(0, OK, "")

    f.cagri = cagri
    return f


class GizliKapi(unittest.TestCase):
    def test_env_dosyasi_dali_itmez(self):
        g, u = SahteGit(dosyalar="src/a.py\0.env\0"), _uzak()
        with self.assertRaises(uzak.GizliEngel) as e:
            uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=u)
        self.assertIn(".env", str(e.exception))
        self.assertIn("--gizli-izin", str(e.exception))
        self.assertFalse(g.itildi())
        self.assertEqual(u.cagri, [])

    def test_anahtar_dosyasi_takilir(self):
        g = SahteGit(dosyalar="a/id_rsa\0b/sunucu.pem\0")
        with self.assertRaises(uzak.GizliEngel):
            uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak())
        self.assertFalse(g.itildi())

    def test_icerik_gizlilik_taramasina_takilir(self):
        g = SahteGit(dosyalar="notlar.md\0", icerik=f"HEAD:notlar.md:3:ben {EPOSTA} adresindeyim")
        with self.assertRaisesRegex(YhHata, "notlar.md: içerik e-posta"):
            uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak())
        self.assertFalse(g.itildi())

    def test_hata_degeri_yazmaz(self):
        g = SahteGit(icerik=f"HEAD:n.md:1:{EPOSTA}")
        with self.assertRaises(uzak.GizliEngel) as e:
            uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak())
        self.assertNotIn("gercekalan", str(e.exception))

    def test_izinle_gecer_ve_uyarir(self):
        g, u = SahteGit(dosyalar=".env\0"), _uzak()
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=u, izin=True)
        self.assertTrue(s.tamam)
        self.assertTrue(g.itildi())
        self.assertTrue(any("kişi onayıyla" in x for x in s.uyari))

    def test_temiz_agac_sorusuz_gider(self):
        g = SahteGit(dosyalar="a.py\0.env.example\0", icerik="HEAD:a.py:1:print('merhaba')")
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak())
        self.assertTrue(s.tamam)
        self.assertTrue(g.itildi())
        self.assertFalse(any("gizli" in x for x in s.uyari))

    def test_tarama_pushtan_once(self):
        g = SahteGit()
        uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak())
        yon = [c[0] for c in g.cagrilar]
        self.assertLess(yon.index("ls-tree"), yon.index("push"))


if __name__ == "__main__":
    unittest.main()

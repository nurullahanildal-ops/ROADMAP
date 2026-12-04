"""MOT-KOS-103a: `yh uzak` (sahte git ve sahte uzak; gerçek ağ yok)."""

import unittest
from pathlib import Path

from yolharitasi import uzak, uzak_ssh
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
YEREL = Path("C:/yerel")


class SahteGit:
    def __init__(self, uzak_var=True, kirli="", push_kod=0):
        self.uzak_var, self.kirli, self.push_kod = uzak_var, kirli, push_kod
        self.cagrilar = []

    def __call__(self, kok, argv):
        self.cagrilar.append(argv)
        if argv[:2] == ["remote", "get-url"]:
            return (0, "ssh://x") if self.uzak_var else (2, "")
        if argv[0] == "status":
            return 0, self.kirli
        if argv[0] == "push":
            return self.push_kod, "" if self.push_kod == 0 else "rejected\nfatal: nope"
        return 0, ""


def _uzak(cikti="", kod=0, hata=""):
    cagri = []

    def f(m, bt, zaman):
        cagri.append((bt, zaman))
        return uzak_ssh.Sonuc(kod, cikti, hata)

    f.cagri = cagri
    return f


OK = "YH|kod|0\nYH|log|D:/cikti/a1.log\nYH|son|satir bir\nYH|son|satir iki"


class UzakKos(unittest.TestCase):
    def test_basari_ozet_ve_kod(self):
        g, u = SahteGit(), _uzak(OK)
        s = uzak.calistir(M, YEREL, "pytest -q", ad="a1", git=g, uzakta=u)
        self.assertTrue(s.tamam)
        self.assertEqual(s.log, "D:/cikti/a1.log")
        self.assertEqual(s.son, ["satir bir", "satir iki"])
        self.assertIn("çıkış kodu 0", uzak.rapor(M, s))

    def test_dal_itilir_yalniz_push_ve_okuma(self):
        g = SahteGit()
        uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak(OK))
        self.assertIn(["push", "ikinci", "HEAD:refs/heads/yh/uzak/a1"], g.cagrilar)
        for c in g.cagrilar:  # ana ağaç / stash'e dokunan komut yok, force yok
            self.assertNotIn(c[0], {"stash", "checkout", "reset", "restore", "clean", "merge"})
            self.assertNotIn("--force", c)
            self.assertNotIn("-f", c)

    def test_betik_ayri_calisma_agaci_ve_gunluk(self):
        u = _uzak(OK)
        uzak.calistir(M, YEREL, "pytest -q", ad="a1", git=SahteGit(), uzakta=u)
        bt = u.cagri[0][0]
        self.assertIn("worktree add --detach", bt)
        self.assertIn("'yh/uzak/a1'", bt)
        self.assertIn("is-", bt)
        self.assertIn("pytest -q", bt)
        self.assertIn("worktree remove --force", bt)

    def test_komut_tirnagi_kacar(self):
        u = _uzak(OK)
        uzak.calistir(M, YEREL, "echo 'a'", ad="a1", git=SahteGit(), uzakta=u)
        self.assertIn("'echo ''a'''", u.cagri[0][0])

    def test_sifirdan_farkli_cikis_kodu_geri_gelir(self):
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=SahteGit(), uzakta=_uzak("YH|kod|3\nYH|son|hata var"))
        self.assertFalse(s.tamam)
        self.assertEqual(s.kod, 3)
        self.assertIn("çıkış kodu 3", uzak.rapor(M, s))

    def test_ssh_dustu_sonuc_alinamadi(self):
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=SahteGit(), uzakta=_uzak("", 255, "baglanti reddedildi"))
        self.assertEqual(s.kod, 255)
        self.assertTrue(any("sonuç alınamadı" in x for x in s.uyari))

    def test_calisma_agaci_acilamadi(self):
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=SahteGit(), uzakta=_uzak("YH|kod|125\nYH|hata|calisma agaci acilamadi"))
        self.assertEqual(s.kod, 125)
        self.assertIn("calisma agaci acilamadi", uzak.rapor(M, s))

    def test_kirli_agac_uyarisi_ama_dokunmaz(self):
        g = SahteGit(kirli=" M a.py")
        s = uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak(OK))
        self.assertTrue(any("commit'lenmemiş" in x for x in s.uyari))

    def test_uzak_baglantisi_yoksa_hata_ve_push_yok(self):
        g = SahteGit(uzak_var=False)
        with self.assertRaisesRegex(YhHata, "yh makine kur"):
            uzak.calistir(M, YEREL, "x", ad="a1", git=g, uzakta=_uzak(OK))
        self.assertFalse(any(c[0] == "push" for c in g.cagrilar))

    def test_push_reddi_uzakta_kosmaz(self):
        u = _uzak(OK)
        with self.assertRaisesRegex(YhHata, "dal itilemedi"):
            uzak.calistir(M, YEREL, "x", ad="a1", git=SahteGit(push_kod=1), uzakta=u)
        self.assertEqual(u.cagri, [])

    def test_girdi_dogrulama(self):
        for komut, makine, ad in (("", M, "a1"), ("x", M, "A B"), ("x", Makine(ad="m", ssh="k@a", kok="D:/p"), "a1")):
            with self.assertRaises(YhHata):
                uzak.calistir(makine, YEREL, komut, ad=ad, git=SahteGit(), uzakta=_uzak(OK))

    def test_varsayilan_ad_zaman_damgali(self):
        self.assertRegex(uzak.yeni_ad(0), r"^uzak-\d{8}-\d{6}$")

    def test_betik_ssh_boyut_siniri_icinde(self):
        bt = uzak.betik(M, "a1", "x" * 1000)
        self.assertLessEqual(len(uzak_ssh.kodla(uzak_ssh.betik_hazirla(M, bt, M.cikti))), uzak_ssh.KODLU_EN_COK)

    def test_ayristir_bozuk_kod(self):
        self.assertIsNone(uzak.ayristir("YH|kod|abc")[0])


if __name__ == "__main__":
    unittest.main()

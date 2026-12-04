"""MOT-KOS-102d: `yh makine kur` (sahte uzak ve sahte yerel git; gerçek ağ yok)."""

import unittest
from pathlib import Path

from yolharitasi import makine, uzak_ssh
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
URL = "kul@ana:D:/proje"  # 105e: sürücülü yolda scp biçimi

UZAK_OLUSTU = "\n".join(
    ["YH|kok|olustu|D:/proje", "YH|cikti|olustu|D:/cikti", "YH|depo|olustu|D:/proje", "YH|ayar|ok|updateInstead"]
)
UZAK_VAR = UZAK_OLUSTU.replace("olustu", "var")


def _uzak(cikti="", kod=0, hata=""):
    return lambda m, betik, *a, **k: uzak_ssh.Sonuc(kod, cikti, hata)


class SahteGit:
    def __init__(self, uzak=None, ssh=None):
        self.ayar = {}
        if uzak is not None:
            self.ayar["remote"] = uzak
        if ssh is not None:
            self.ayar["ssh"] = ssh
        self.cagrilar = []

    def __call__(self, kok, argv):
        self.cagrilar.append(argv)
        if argv[:2] == ["remote", "get-url"]:
            return (0, self.ayar["remote"]) if "remote" in self.ayar else (2, "")
        if argv[:2] == ["remote", "add"]:
            self.ayar["remote"] = argv[3]
            return 0, ""
        if argv[:3] == ["config", "--local", "--get"]:
            return (0, self.ayar["ssh"]) if "ssh" in self.ayar else (1, "")
        if argv[:2] == ["config", "--local"]:
            self.ayar["ssh"] = argv[3]
            return 0, ""
        return 1, "?"


class Kur(unittest.TestCase):
    def test_ilk_kurulum(self):
        g = SahteGit()
        a = makine.kur(M, Path("."), _uzak(UZAK_OLUSTU), g, True)
        self.assertFalse(any(x.durum in ("hata", "kisiye") for x in a))
        self.assertEqual(g.ayar["remote"], URL)
        self.assertEqual(g.ayar["ssh"], makine.SSH_KOMUTU)
        self.assertTrue(makine.kur_raporu(M, a).endswith("sonuç: kurulu"))

    def test_tekrar_bozmaz(self):
        g = SahteGit(uzak=URL, ssh=makine.SSH_KOMUTU)
        a = makine.kur(M, Path("."), _uzak(UZAK_VAR), g, True)
        self.assertTrue(all(x.durum in ("var", "yapildi") for x in a))
        self.assertFalse(any(c[:2] in (["remote", "add"], ["config", "--local"]) and c[2] != "--get" for c in g.cagrilar))

    def test_baska_adres_ezilmez(self):
        g = SahteGit(uzak="ssh://baska/x", ssh="ssh -v")
        a = {x.ad: x for x in makine.kur(M, Path("."), _uzak(UZAK_VAR), g, True)}
        self.assertEqual(a["uzak-bağlantı"].durum, "hata")
        self.assertEqual(a["ssh-komutu"].durum, "hata")
        self.assertEqual(g.ayar["remote"], "ssh://baska/x")
        self.assertEqual(g.ayar["ssh"], "ssh -v")

    def test_ssh_yok_kisiye_yerele_dokunmaz(self):
        g = SahteGit()
        a = makine.kur(M, Path("."), _uzak("", 255, "Permission denied"), g, True)
        self.assertEqual(a[0].durum, "kisiye")
        self.assertEqual(g.cagrilar, [])
        r = makine.kur_raporu(M, a)
        self.assertIn("administrators_authorized_keys", r)
        self.assertIn("tamamlanmadı", r)

    def test_uzak_git_yok_kisiye(self):
        c = "YH|kok|var|D:/proje\nYH|git|yok|git kurulu degil"
        a = makine.kur(M, Path("."), _uzak(c), SahteGit(), True)
        self.assertTrue(any(x.ad == "git" and x.durum == "kisiye" for x in a))

    def test_sistem_openssh_yoksa_kisiye(self):
        g = SahteGit()
        a = {x.ad: x for x in makine.kur(M, Path("."), _uzak(UZAK_VAR), g, False)}
        self.assertEqual(a["ssh-komutu"].durum, "kisiye")
        self.assertNotIn("ssh", g.ayar)

    def test_betik_ayari_ve_ciktiyi_icerir(self):
        b = makine.kur_betigi(M)
        self.assertIn("updateInstead", b)
        self.assertIn("'D:/cikti'", b)
        self.assertNotIn("'D:/cikti'", makine.kur_betigi(Makine(ad="x", ssh="a@b", kok="D:/p")))

    def test_plan_onaysiz_yazi(self):
        p = "\n".join(makine.kur_plani(M))
        self.assertIn(URL, p)
        self.assertIn("core.sshCommand", p)


if __name__ == "__main__":
    unittest.main()

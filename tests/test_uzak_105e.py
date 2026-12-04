"""MOT-KOS-105e: gerçek iki makine denemesinde bulunan hatalar (sahte çalıştırıcı; gerçek ağ yok)."""

import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import makine, uzak_ssh
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")

PQ = (
    "** WARNING: connection is not using a post-quantum key exchange algorithm.\n"
    "** This session may be vulnerable to \"store now, decrypt later\" attacks.\n"
    "kul@ana: Permission denied (publickey)."
)

CLIXML = (
    '#< CLIXML\n<Objs Version="1.1.0.1" xmlns="http://schemas.microsoft.com/powershell/2004/04">'
    "<S S=\"Error\">Set-Location : Cannot find path 'D:/proje' because it does not exist._x000D__x000A_</S>"
    '<S S="Error">At line:1 char:125_x000D__x000A_</S></Objs>'
)


class SshKomutu(unittest.TestCase):
    def test_windows_sistem_openssh(self):
        with mock.patch.object(uzak_ssh.os, "name", "nt"), mock.patch.object(uzak_ssh.os.path, "isfile", return_value=True):
            self.assertEqual(uzak_ssh.ssh_komutu(), uzak_ssh.SISTEM_SSH)

    def test_sistem_yoksa_path(self):
        with mock.patch.object(uzak_ssh.os, "name", "nt"), mock.patch.object(uzak_ssh.os.path, "isfile", return_value=False):
            self.assertEqual(uzak_ssh.ssh_komutu(), "ssh")
        with mock.patch.object(uzak_ssh.os, "name", "posix"):
            self.assertEqual(uzak_ssh.ssh_komutu(), "ssh")

    def test_argv_varsayilan_ve_acik(self):
        self.assertEqual(uzak_ssh.argv(M, "x")[0], uzak_ssh.ssh_komutu())
        self.assertEqual(uzak_ssh.argv(M, "x", ssh_exe="benim-ssh")[0], "benim-ssh")


class HataOzeti(unittest.TestCase):
    def test_uyari_satirlari_atlanir(self):
        self.assertEqual(uzak_ssh.hata_ozeti(PQ), "kul@ana: Permission denied (publickey).")

    def test_yalniz_uyari_varsa_o(self):
        self.assertTrue(uzak_ssh.hata_ozeti("** WARNING: x").startswith("** WARNING"))

    def test_bos_ise_kod(self):
        self.assertEqual(uzak_ssh.hata_ozeti("", "", 7), "çıkış kodu 7")

    def test_denetle_asil_nedeni_yazar(self):
        b = makine.denetle(M, lambda m, betik: uzak_ssh.Sonuc(255, "", PQ))
        self.assertIn("Permission denied", b[0].ayrinti)


class ClixmlHata(unittest.TestCase):
    def test_hata_akisi_korunur(self):
        t = uzak_ssh.clixml_suz(CLIXML)
        self.assertIn("Cannot find path 'D:/proje'", t)
        self.assertNotIn("_x000D_", t)
        self.assertNotIn("<S", t)

    def test_ilerleme_atilir(self):
        ham = '#< CLIXML\n<Objs><Obj S="progress"><TN><T>x</T></TN></Obj></Objs>'
        self.assertEqual(uzak_ssh.clixml_suz(ham), "")


class DenetimBetigi(unittest.TestCase):
    def test_kok_yoklanir(self):
        b = makine.denetim_betigi(M)
        self.assertIn("$Kok='D:/proje'", b)
        self.assertIn("Test-Path -LiteralPath $Kok", b)
        self.assertIn("proje kökü yok", b)
        self.assertTrue(b.endswith(makine.DENETIM_BETIGI))

    def test_windowsapps_deseni_gecerli(self):
        # '\WindowsApps\' .NET regex'te geçersiz (sonda tek `\`); hata yutulur, hiç Python bulunmazdı.
        self.assertIn(r"-notmatch '\\WindowsApps\\'", makine.DENETIM_BETIGI)

    def test_kok_yok_yh_eksik(self):
        cikti = "YH|ssh|ok|baglandi\nYH|yh|yok|proje kökü yok: D:/proje (yh makine kur)"
        b = {x.ad: x for x in makine.denetle(M, lambda m, betik: uzak_ssh.Sonuc(0, cikti, ""))}
        self.assertTrue(b["ssh"].tamam)
        self.assertFalse(b["yh"].tamam)
        self.assertIn("yh makine kur", b["yh"].ayrinti)

    def test_denetle_kok_onekini_kullanmaz(self):
        goruldu = {}

        def sahte(m, betik):
            goruldu["b"] = betik
            return uzak_ssh.Sonuc(0, "YH|ssh|ok|x", "")

        makine.denetle(M, sahte)
        self.assertNotIn("$ErrorActionPreference='Stop'", goruldu["b"])


class UzakCli(unittest.TestCase):
    def test_uzak_komut_ust_komutu_ezmez(self):
        from yolharitasi import cli

        a = cli._ayristirici().parse_args(["uzak", "ikinci", "--ad", "x", "--", "py", "-3", "-V"])
        self.assertEqual(a.komut, "uzak")
        self.assertEqual(a.uzak_komut, ["py", "-3", "-V"])


class UzakUrl(unittest.TestCase):
    def test_surucu_yolu_scp_bicimi(self):
        self.assertEqual(makine.uzak_url(M), "kul@ana:D:/proje")
        self.assertEqual(makine.uzak_url(Makine(ad="a", ssh="h", kok="D:\\p\\q", cikti="")), "h:D:/p/q")

    def test_surucusuz_ssh_bicimi(self):
        self.assertEqual(makine.uzak_url(Makine(ad="a", ssh="h", kok="/srv/p", cikti="")), "ssh://h/srv/p")

    def test_eski_adres_yenisine_cevrilir(self):
        cagri = []

        def git(kok, argv):
            cagri.append(argv)
            if argv[:2] == ["remote", "get-url"]:
                return 0, "ssh://kul@ana/D:/proje"
            if argv[:2] == ["remote", "set-url"]:
                return 0, ""
            if argv[:3] == ["config", "--local", "--get"]:
                return 0, makine.SSH_KOMUTU
            return 1, "?"

        adim = makine._yerel_adimlar(M, Path("."), git, True)
        self.assertIn(["remote", "set-url", "ikinci", "kul@ana:D:/proje"], cagri)
        self.assertEqual(adim[0].durum, "yapildi")


class BosKok(unittest.TestCase):
    def test_bos_kok_ipucu(self):
        self.assertIn("kökte dosya yok: yerelden it", makine.DENETIM_BETIGI)


class GizliIzin(unittest.TestCase):
    def test_alan_okunur(self):
        m = makine._makine({"ad": "a", "ssh": "h", "kok": "D:/p", "gizli_izin": True}, 1)
        self.assertTrue(m.gizli_izin)
        self.assertFalse(makine._makine({"ad": "a", "ssh": "h", "kok": "D:/p"}, 1).gizli_izin)

    def test_bool_olmali(self):
        from yolharitasi.hata import YhHata

        with self.assertRaises(YhHata):
            makine._makine({"ad": "a", "ssh": "h", "kok": "D:/p", "gizli_izin": "evet"}, 1)

    def test_uzak_makine_izniyle_gecer(self):
        from yolharitasi import uzak

        izinli = Makine(ad="a", ssh="h", kok="D:/p", cikti="D:/c", gizli_izin=True)
        with mock.patch.object(uzak, "gizli_tara", return_value=["x: içerik terim (satır 1)"]):
            with self.assertRaises(uzak.GizliEngel):
                uzak.calistir(M, Path("."), "py -V", git=lambda k, a: (0, ""), uzakta=lambda *a: None)

            def git(kok, argv):
                return (1, "durdu") if argv[0] == "push" else (0, "")

            # kapı geçildi: sıradaki adım (itme) koştu
            with self.assertRaisesRegex(YhHata, "dal itilemedi"):
                uzak.calistir(izinli, Path("."), "py -V", git=git, uzakta=lambda *a: None)

    def test_yuva_makine_izniyle_gecer(self):
        from yolharitasi import uzak, uzak_yuva

        ayar = mock.Mock()
        izinli = Makine(ad="a", ssh="h", kok="D:/p", cikti="D:/c", gizli_izin=True)

        def git(kok, *argv):
            return (0, "x") if argv[0] in ("config", "remote") else (1, "push yok")

        with mock.patch.object(uzak_yuva, "_git", side_effect=git), \
                mock.patch.object(uzak, "gizli_tara", return_value=["x: içerik terim (satır 1)"]):
            with self.assertRaisesRegex(uzak_yuva.UzakHazirDegil, "gizli bilgi"):
                uzak_yuva._hazirla(ayar, M, Path("."), "d")
            with self.assertRaisesRegex(uzak_yuva.UzakHazirDegil, "dal itilemedi"):
                uzak_yuva._hazirla(ayar, izinli, Path("."), "d")


if __name__ == "__main__":
    unittest.main()


class StderrDuzMetin105g(unittest.TestCase):
    def test_hata_kaydi_duz_metne_cevrilir(self) -> None:
        from yolharitasi import uzak

        bt = uzak.betik(M, "a1", "git status")
        self.assertIn("System.Management.Automation.ErrorRecord", bt)
        self.assertIn("$x.ToString()", bt)
        self.assertIn("ForEach-Object { Duz $_ }", bt)
        self.assertLess(bt.index("ErrorRecord"), bt.index("Out-File -Encoding utf8 -LiteralPath $log"))

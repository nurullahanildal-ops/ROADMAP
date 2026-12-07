"""EKO-GIT-6a: araclar/gitea/dump.ps1 yapı doğrulama testleri."""

import pathlib
import unittest

BETIK = pathlib.Path('araclar/gitea/dump.ps1')


class TestGiteaDumpBetik(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.icerik = BETIK.read_text(encoding='utf-8')

    def test_ascii(self):
        # PowerShell 5.1 BOM'suz dosyayı ANSI okur
        self.assertTrue(self.icerik.isascii())

    def test_dump_zip_ve_hedef(self):
        self.assertIn('dump --config', self.icerik)
        self.assertIn('--type zip', self.icerik)
        self.assertIn(r'C:\VAREZ_BACKUPS\gitea', self.icerik)

    def test_gunluk_gorev(self):
        self.assertIn('Register-ScheduledTask', self.icerik)
        self.assertIn('-Daily', self.icerik)
        self.assertIn('-Calistir', self.icerik)

    def test_otomatik_silme_yok(self):
        for yasak in ('Remove-Item', 'del ', 'rmdir', '.Delete('):
            self.assertNotIn(yasak, self.icerik)

    def test_disk_uyarisi(self):
        self.assertIn('AvailableFreeSpace', self.icerik)
        self.assertIn('Write-Warning', self.icerik)

    def test_yalniz_dogrulanan_zip_tasinir(self):
        dogrula = self.icerik.index('ZipFile]::OpenRead')
        self.assertLess(dogrula, self.icerik.index('Move-Item'))

    def test_kuru_mod_varsayilan_ve_onay(self):
        self.assertIn('if (-not $Kur)', self.icerik)
        self.assertIn('KURU', self.icerik)
        self.assertLess(self.icerik.rindex('Onayla "'), self.icerik.index('Register-ScheduledTask -TaskName'))

    def test_erisim_daraltilir(self):
        self.assertEqual(self.icerik.count('/inheritance:r'), 2)


    def test_gorev_kisi_oturumunda_yukseltilmis(self):
        # EKO-GIT-19: SYSTEM altinda gitea.exe Uygulama Denetimi'ne takiliyor (3077/4551); guvenlik ayari degismez.
        kayit = self.icerik[self.icerik.index('New-ScheduledTaskPrincipal'):]
        satir = kayit.splitlines()[0]
        self.assertIn('-UserId $kullanici', satir)
        self.assertIn('-LogonType Interactive', satir)
        self.assertIn('-RunLevel Highest', satir)
        self.assertNotIn('ServiceAccount', self.icerik)
        self.assertNotIn("-UserId 'SYSTEM'", self.icerik)
        self.assertIn('-StartWhenAvailable', self.icerik)
        self.assertIn('-WindowStyle Hidden', self.icerik)
        # Guvenlik ayarina dokunulmaz
        for yasak in ('Set-RuleOption', 'CiPolicy', 'VerifiedAndReputablePolicyState', 'Set-MpPreference'):
            self.assertNotIn(yasak, self.icerik)

    def test_dump_sirasinda_gitea_durur_ve_geri_baslar(self):
        # EKO-GIT-23: calisan Gitea queues/common/LOCK dosyasini kilitler, dump cikis 1 verir.
        dur = self.icerik.index('Stop-Process')
        dump = self.icerik.index('& $EXE dump')
        son = self.icerik.index('} finally {')
        basla = self.icerik.index('Start-ScheduledTask -TaskName $SUNUCU_GOREV')
        self.assertLess(dur, dump)
        self.assertLess(dump, son)
        self.assertLess(son, basla)
        self.assertIn('$_.Path -eq $EXE', self.icerik)
        self.assertIn("$SUNUCU_GOREV = 'gitea-baslat'", self.icerik)


if __name__ == '__main__':
    unittest.main()

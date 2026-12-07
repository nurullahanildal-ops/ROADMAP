"""EKO-GIT-6a: araclar/gitea/dump.ps1 yapı doğrulama testleri."""

import pathlib
import subprocess
import tempfile
import tomllib
import unittest

from yolharitasi.eko.katilim import degerler_oku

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

    def test_klasor_ayardan(self):
        # EKO-GIT-29: klasor betikte sabit degil; gorev kaydi degeri arguman olarak tasir.
        self.assertNotIn('VAREZ-SIRKET', self.icerik)
        self.assertIn("Eko-Deger $KurulumKok 'gitea_klasor' $KLASOR_DESENI", self.icerik)
        self.assertIn('-Calistir -KurulumKok `"$KURULUM_KOK`"', self.icerik)

    def test_kuru_mod_klasoru_ayardan_okur(self):
        with tempfile.TemporaryDirectory() as gecici:
            ayar = pathlib.Path(gecici) / 'ayar.toml'
            klasor = str(pathlib.PureWindowsPath('D:/servis/gitea'))
            ayar.write_text(f"[eko]\ngitea_klasor = '{klasor}'\n", encoding='utf-8')
            sonuc = self._kos('-AyarYolu', str(ayar))
            self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
            self.assertIn(r'D:\servis\gitea\dump.ps1', sonuc.stdout)
            # Ayar yoksa yedek alma durur; hicbir sey yazilmadan
            yok = self._kos('-AyarYolu', str(ayar) + '.yok', '-Calistir')
            self.assertNotEqual(yok.returncode, 0)
            self.assertIn('Ayar yok: gitea_klasor', yok.stderr)

    def test_depo_ayari_dolu(self):
        with open('.yolharitasi.toml', 'rb') as f:
            eko = tomllib.load(f)['eko']
        for anahtar in ('lan_ip', 'laptop_ip', 'gitea_klasor', 'klon_klasoru', 'yh_adres', 'ilk_gorevler'):
            self.assertTrue(eko.get(anahtar), anahtar)
        degerler_oku(pathlib.Path('.'))  # bicim denetimi

    @staticmethod
    def _kos(*arg):
        return subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                               '-File', str(BETIK), *arg], capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=60)


if __name__ == '__main__':
    unittest.main()

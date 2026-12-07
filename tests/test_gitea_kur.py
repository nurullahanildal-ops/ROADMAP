"""EKO-GIT-3a: araclar/gitea/kur.ps1 yapı doğrulama testleri."""

import pathlib
import unittest

BETIK = pathlib.Path('araclar/gitea/kur.ps1')


class TestGiteaKurBetik(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.icerik = BETIK.read_text(encoding='utf-8')

    def test_dosya_var(self):
        self.assertTrue(BETIK.exists())

    def test_surumu_sabiti_var(self):
        self.assertIn('GITEA_SURUMU', self.icerik)

    def test_sha256_sabiti_var(self):
        self.assertIn('GITEA_SHA256', self.icerik)

    def test_kurulum_yolu_dogru(self):
        self.assertIn(r'C:\VAREZ-SIRKET\80-SERVIS\gitea', self.icerik)

    def test_http_port_3000(self):
        self.assertIn('HTTP_PORT', self.icerik)
        self.assertIn('3000', self.icerik)

    def test_ssh_port_2222(self):
        self.assertIn('SSH_PORT', self.icerik)
        self.assertIn('2222', self.icerik)

    def test_kayit_kapali(self):
        self.assertIn('DISABLE_REGISTRATION', self.icerik)
        self.assertIn('true', self.icerik)

    def test_sqlite(self):
        self.assertIn('sqlite3', self.icerik)

    def test_sqlite_mutlak_yol(self):
        # DB PATH mutlak yol içermeli; $SQLITE_DB değişkeni C:\ ile başlayan yola işaret eder
        self.assertIn('PATH', self.icerik)
        self.assertIn('SQLITE_DB', self.icerik)

    def test_kuru_mod_varsayilan(self):
        # -Kur parametresi olmadan kuru çalışır
        self.assertIn('param([switch]$Kur)', self.icerik)
        self.assertIn('KURU', self.icerik)

    def test_sc_exe_delayed_auto(self):
        self.assertIn('delayed-auto', self.icerik)

    def test_kullanici_onay_isteniyor(self):
        # İndirme ve servis kaydı için onay fonksiyonu çağrılmalı
        self.assertIn('Onayla', self.icerik)

    def test_kurulum_klasoru_erisimi_daraltilir(self):
        # S-0096: miras izinle yonetici olmayan kullanici SYSTEM olarak calisan gitea.exe'yi degistirebilirdi
        self.assertIn('icacls $KURULUM_KOK /inheritance:r', self.icerik)
        self.assertIn("'*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F'", self.icerik)
        self.assertLess(self.icerik.index('/inheritance:r'), self.icerik.index('Copy-Item'))

    def test_sha256_dolu(self):
        # EKO-GIT-10: bos ozetle -Kur cikar; 1.22.6 Windows exe resmi ozeti yazili
        import re
        m = re.search(r"\$GITEA_SHA256\s*=\s*'([0-9a-f]*)'", self.icerik)
        self.assertIsNotNone(m)
        self.assertEqual(len(m.group(1)), 64)

    def test_sha256_dogrulama_var(self):
        self.assertIn('Get-FileHash', self.icerik)
        self.assertIn('SHA256', self.icerik)

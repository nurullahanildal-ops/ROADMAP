"""EKO-GIT-3b: araclar/gitea/guvenlik-duvari.ps1 yapı doğrulama testleri."""

import pathlib
import unittest

BETIK = pathlib.Path('araclar/gitea/guvenlik-duvari.ps1')


class TestGiteaDuvarBetik(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.icerik = BETIK.read_text(encoding='utf-8')

    def test_dosya_var(self):
        self.assertTrue(BETIK.exists())

    def test_laptop_ip_izinli(self):
        # Yalnız laptop + yerel erişebilmeli; adres parametreden ya da [eko] ayarından (EKO-GIT-28)
        self.assertIn("Eko-Deger $LaptopIp 'laptop_ip' $IP_DESENI", self.icerik)
        self.assertNotIn('10.77.', self.icerik)

    def test_loopback_kurala_yazilmaz(self):
        # New-NetFirewallRule -RemoteAddress geri döngü adresini reddeder (0x80070057); yerel trafik zaten süzülmez.
        satir = next(s for s in self.icerik.splitlines() if s.startswith('$IZINLI'))
        self.assertNotIn('127.0.0.1', satir)
        self.assertNotIn('::1', satir)
        self.assertNotIn('YEREL', satir)

    def test_kural_hatasi_betigi_durdurur(self):
        # NetSecurity cmdlet'leri $ErrorActionPreference'ı görmez: hata verip "TAMAMLANDI" yazılıyordu (2026-12-07).
        blok = self.icerik.split('New-NetFirewallRule `', 1)[1].split('}', 1)[0]
        self.assertIn('-ErrorAction Stop', blok)
        self.assertIn('kural yazilmadi', self.icerik)

    def test_http_port_3000(self):
        self.assertIn('3000', self.icerik)

    def test_ssh_port_2222(self):
        self.assertIn('2222', self.icerik)

    def test_gelen_yon(self):
        # Kurallar yalnız gelen (inbound) bağlantıya
        self.assertIn('-Direction Inbound', self.icerik)

    def test_izin_eylemi(self):
        self.assertIn('-Action Allow', self.icerik)

    def test_tcp_protokol(self):
        self.assertIn('-Protocol TCP', self.icerik)

    def test_uzak_adres_kapsamli(self):
        # İzin kuralı RemoteAddress ile dar kapsamlı olmalı
        self.assertIn('-RemoteAddress', self.icerik)
        self.assertIn('$IZINLI', self.icerik)

    def test_new_netfirewallrule(self):
        self.assertIn('New-NetFirewallRule', self.icerik)

    def test_genis_blok_kurali_yok(self):
        # Block, Allow'u yener; geniş blok kuralı izinli kaynağı da keserdi.
        # Default-deny'e güvenilir, açık Block kuralı yazılmaz.
        self.assertNotIn('-Action Block', self.icerik)

    def test_port_yonlendirme_yok(self):
        # netsh portproxy / NAT yönlendirme kullanılmamalı
        self.assertNotIn('portproxy', self.icerik.lower())
        self.assertIn('yonlendirme', self.icerik.lower())

    def test_kuru_mod_varsayilan(self):
        # -Kur parametresi olmadan kuru çalışır
        self.assertIn('param(', self.icerik)
        self.assertIn('$Kur', self.icerik)
        self.assertIn('KURU', self.icerik)

    def test_kullanici_onay_isteniyor(self):
        self.assertIn('Onayla', self.icerik)

    def test_kaldirma_modu_var(self):
        # Kuralları geri alma yolu olmalı
        self.assertIn('$Kaldir', self.icerik)
        self.assertIn('Remove-NetFirewallRule', self.icerik)

    def test_mevcut_genis_kural_taramasi(self):
        # Başka geniş izin kuralı varsa uyarmalı (default-deny'i gevşeten)
        self.assertIn('Get-NetFirewallPortFilter', self.icerik)


if __name__ == '__main__':
    unittest.main()

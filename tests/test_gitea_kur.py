"""EKO-GIT-3a: araclar/gitea/kur.ps1 yapı doğrulama testleri."""

import pathlib
import shutil
import subprocess
import tempfile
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

    def test_kisiye_ozel_sabit_yok(self):
        # EKO-GIT-28: klasör ve LAN adresi parametreden ya da [eko] ayarından gelir
        self.assertNotIn('VAREZ', self.icerik)
        self.assertNotIn('10.77.', self.icerik)
        self.assertIn("Eko-Deger $KurulumKok 'gitea_klasor'", self.icerik)
        self.assertIn("Eko-Deger $LanIp 'lan_ip'", self.icerik)

    @unittest.skipUnless(shutil.which('powershell'), 'powershell yok')
    def test_ayar_okuma_ve_bicim_denetimi(self):
        # Yalnız okuma bölümü koşulur; betiğin geri kalanı çalışmaz
        bolum = self.icerik[self.icerik.index('function Eko-Oku'):self.icerik.index('# ── Sabitler')]
        bolum = bolum.replace('if (-not $AyarYolu) { $AyarYolu = Join-Path', '$null = (Join-Path')
        bolum = bolum.replace(r"$PSScriptRoot '..\..\.yolharitasi.toml' }", "'a' 'b')")
        with tempfile.TemporaryDirectory() as gecici:
            ayar = pathlib.Path(gecici) / 'ayar.toml'
            ayar.write_text("[baska]\nlan_ip = \"192.0.2.1\"\n[eko]\nlan_ip = \"192.0.2.10\"\n"
                            "gitea_klasor = 'D:\\servis\\gitea'\n", encoding='utf-8')
            kod = f"$Kur = $false; $AyarYolu = '{ayar}'\n" + bolum + (
                "Eko-Deger '' 'lan_ip' $IP_DESENI\n"
                "Eko-Deger '' 'gitea_klasor' $KLASOR_DESENI\n"
                "Eko-Deger '' 'laptop_ip' $IP_DESENI\n"
                "foreach ($k in 'C:\\', 'C:\\Windows', 'C:\\gitea\\..') {\n"
                "  try { Eko-Deger $k 'gitea_klasor' $KLASOR_DESENI } catch { 'ret' } }\n"
                "foreach ($i in 'Any', '0.0.0.0') { try { Eko-Deger $i 'lan_ip' $IP_DESENI } catch { 'ret' } }\n"
                "$Kur = $true; try { Eko-Deger '' 'laptop_ip' $IP_DESENI } catch { 'ayar yok' }")
            betik = pathlib.Path(gecici) / 'sina.ps1'
            betik.write_text(kod, encoding='utf-8-sig')
            sonuc = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                                    '-File', str(betik)], capture_output=True, text=True, encoding='utf-8', errors='replace',
                                   timeout=60, check=True)
        self.assertEqual(sonuc.stdout.splitlines(), [
            '192.0.2.10', 'D:\\servis\\gitea', '<laptop_ip>', 'ret', 'ret', 'ret', 'ret', 'ret', 'ayar yok'])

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
        self.assertIn('param([switch]$Kur', self.icerik)
        self.assertIn('KURU', self.icerik)

    def test_servis_yerine_oturum_gorevi(self):
        # EKO-GIT-16: SYSTEM servisi Uygulama Denetimi'ne takiliyor (4551); oturumda yukseltilmis gorev
        self.assertNotIn('sc.exe create', self.icerik)
        self.assertIn('sc.exe delete $SERVIS_ADI', self.icerik)
        self.assertIn('New-ScheduledTaskTrigger -AtLogOn -User $kullanici', self.icerik)
        self.assertIn('-LogonType Interactive -RunLevel Highest', self.icerik)
        self.assertIn('-ExecutionTimeLimit ([TimeSpan]::Zero)', self.icerik)
        self.assertNotIn("-UserId 'SYSTEM'", self.icerik)

    def test_baslatici_korunan_koke_kopyalanir(self):
        # Yukseltilmis kosan betik yonetici olmayanin yazamadigi kokte olmali; kopya daraltmadan sonra
        self.assertIn('$BASLATICI       = "$KURULUM_KOK\\baslat.ps1"', self.icerik)
        self.assertIn('-File `"$BASLATICI`"', self.icerik)
        self.assertLess(self.icerik.index('/inheritance:r'),
                        self.icerik.index('Copy-Item -Path $BASLATICI_KAYNAK'))

    def test_yalniz_baslatici_app_ini_ezmez(self):
        self.assertIn('param([switch]$Kur, [switch]$YalnizBaslatici, [switch]$YalnizAyar,', self.icerik)
        atla = self.icerik.index('if ($YalnizBaslatici) {')
        son = self.icerik.index('}  # -YalnizBaslatici sonu')
        for adim in ('Invoke-WebRequest', 'Copy-Item -Path $gecici', 'Set-Content -Path $CONF'):
            self.assertTrue(atla < self.icerik.index(adim) < son, adim)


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

    def test_ssh_kullanicisi_ve_lan_adresi(self):
        # EKO-GIT-17: ssh://git@<lan_ip>:2222/...
        for satir in ("$SSH_KULLANICI   = 'git'",
                      'BUILTIN_SSH_SERVER_USER = $SSH_KULLANICI', 'SSH_DOMAIN         = $LAN_IP',
                      'DOMAIN             = $LAN_IP', 'ROOT_URL           = http://${LAN_IP}:$HTTP_PORT/'):
            self.assertIn(satir, self.icerik)
        self.assertNotIn('DOMAIN             = localhost', self.icerik)

    def test_yeni_kurulumda_lfs_acik(self):
        # EKO-GIT-32: LFS sunucusu yeni app.ini'de açık; nesneler veri klasöründe
        bas = self.icerik.index('$APP_INI = @"')
        app_ini = self.icerik[bas:self.icerik.index('$ayarlar = [ordered]')]
        server = app_ini[app_ini.index('[server]'):app_ini.index('[database]')]
        self.assertIn('LFS_START_SERVER   = true', server)
        self.assertIn('[lfs]\nPATH = $LFS_KOK', app_ini)
        self.assertIn('$LFS_KOK         = "$VERI_KOK\\lfs"', self.icerik)

    @unittest.skipUnless(shutil.which('powershell'), 'powershell yok')
    def test_kurulu_app_ini_gizli_anahtar_korunur(self):
        # Yalniz islev kosulur; betigin geri kalani calismaz
        bas = self.icerik.index('function Sunucu-Ayarla')
        islev = self.icerik[bas:self.icerik.index('# ── 0. On kontrol')]
        kod = ''.join(s for s in islev.splitlines(True) if not s.startswith('#')) + (
            "Sunucu-Ayarla @('[server]','DOMAIN = localhost','HTTP_PORT = 3000','',"
            "'[security]','SECRET_KEY = ornek','DOMAIN = kalir') "
            "([ordered]@{BUILTIN_SSH_SERVER_USER='git'; DOMAIN='10.77.0.1'})")
        sonuc = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', kod],
                               capture_output=True, text=True, encoding='utf-8', errors='replace',
                               timeout=60, check=True)
        self.assertEqual(sonuc.stdout.splitlines(), [
            '[server]', 'BUILTIN_SSH_SERVER_USER = git', 'DOMAIN = 10.77.0.1', 'HTTP_PORT = 3000', '',
            '[security]', 'SECRET_KEY = ornek', 'DOMAIN = kalir'])

    def test_sha256_dogrulama_var(self):
        self.assertIn('Get-FileHash', self.icerik)
        self.assertIn('SHA256', self.icerik)

    def test_yalniz_ayar_indirme_ve_gorev_kaydi_yapmaz(self):
        self.assertIn("[switch]$YalnizAyar", self.icerik)
        atla = self.icerik.index("2-3. Atlandi (-YalnizAyar)")
        self.assertLess(atla, self.icerik.index("Invoke-WebRequest"))
        dal = self.icerik.index("# ── 4b.")
        son = self.icerik.index("# ── 5. Baslatici")
        self.assertLess(self.icerik.index('Adim "app.ini yaz'), dal)
        govde = self.icerik[dal:son]
        self.assertIn("exit 0", govde)
        self.assertNotIn("Register-ScheduledTask", govde)

    def test_yalniz_ayar_yeniden_baslatir_ve_dogrular(self):
        govde = self.icerik[self.icerik.index("# ── 4b."):self.icerik.index("# ── 5. Baslatici")]
        self.assertLess(govde.index("Stop-Process"), govde.index("Start-ScheduledTask -TaskName"))
        self.assertIn("app.ini'de satir yok", govde)
        self.assertIn("/api/v1/version", govde)


class TestGiteaBaslatici(unittest.TestCase):
    """EKO-GIT-16: araclar/gitea/baslat.ps1."""

    @classmethod
    def setUpClass(cls):
        cls.icerik = pathlib.Path('araclar/gitea/baslat.ps1').read_text(encoding='utf-8')

    def test_git_bash_path_e_eklenir(self):
        self.assertIn("'Git\\bin'", self.icerik)
        self.assertIn("'bash.exe'", self.icerik)
        self.assertIn('$env:PATH = "$gitBin;$env:PATH"', self.icerik)

    def test_ilk_kurulumda_migrate(self):
        self.assertIn('if (-not (Test-Path $SQLITE_DB))', self.icerik)
        self.assertIn('& $EXE migrate --config $CONF', self.icerik)
        self.assertLess(self.icerik.index('migrate --config'), self.icerik.index("@('web'"))

    def test_tek_ornek(self):
        self.assertIn('Where-Object { $_.Path -eq $EXE }', self.icerik)
        self.assertLess(self.icerik.index('zaten calisiyor'), self.icerik.index("@('web'"))

    def test_web_bekler_ve_cikis_kodunu_verir(self):
        # Gorevin yeniden deneme ayari gitea cikis koduna bakar
        self.assertIn('-PassThru -Wait', self.icerik)
        self.assertIn('exit $surec.ExitCode', self.icerik)

    def test_guvenlik_ayarina_dokunmaz(self):
        for yasak in ('Set-MpPreference', 'CiTool', 'Set-ExecutionPolicy', 'VerifiedAndReputable'):
            self.assertNotIn(yasak, self.icerik)

    def test_ascii(self):
        # PowerShell 5.1 BOM'suz dosyayi ANSI okur
        self.assertTrue(self.icerik.isascii())

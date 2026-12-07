---
tur: plan
dugum: eko-git-16
tarih: 2026-12-07
---
# EKO-GIT-16 Gitea servisi Uygulama Denetimi'ne takılıyor: kalıcı açılış yolu

- Madde: [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-16|EKO-GIT-16]]
- Kabul: sc.exe start 4551 verdi, gitea.exe elle web komutuyla çalışıyor; güvenlik ayarı değişmez; başlatıcı PATH'e Git bash'i ekler (SCRIPT_TYPE uyarısı), ilk kurulumda gitea migrate koşar; yeniden açılışta /api/v1/version 200

## Uygulama planı

Durum (2026-12-07): `gitea` servisi kayıtlı, STOPPED; gitea.exe konsol oturumunda (oturum 1) elle, yönetici olarak çalışıyor.
Servis SYSTEM olarak başlayınca 4551 alıyor; aynı exe kişinin yönetici oturumunda çalışıyor. Güvenlik ayarı değişmeyecek,
bu yüzden servis yerine bilinen çalışan yol kalıcı yapılır: kişinin oturumunda yönetici yetkisiyle başlayan görev.

1. `araclar/gitea/baslat.ps1` (yeni): PATH'e Git `bin` (bash) ekler; `gitea.db` yoksa `gitea migrate --config` koşar;
   gitea zaten çalışıyorsa çıkar; sonra `gitea.exe web --config` (çalışma klasörü kurulum kökü), çıktı `log\baslat.log`.
2. `kur.ps1`: adım 5 servis yerine zamanlanmış görev `gitea-baslat`: tetik AtLogOn (bu kullanıcı), Interactive, RunLevel
   Highest (şifre saklanmaz), süre sınırı yok, çökerse 3 kez yeniden. Eski `gitea` servisi varsa durdurulup silinir.
   `baslat.ps1` korunan kurulum köküne kopyalanır (yönetici olmayan değiştiremez; görev yükseltilmiş koşar).
3. `kur.ps1 -Kur -YalnizBaslatici`: kurulu makinede yalnız 2. adım; indirme / app.ini yeniden yazılmaz (SECRET_KEY ezilmez).
4. Test: `tests/test_gitea_kur.py` servis beklentisi görev beklentisine döner; `baslat.ps1` için PATH, migrate, web,
   tek örnek denetimi. PowerShell `ParseFile` ile sözdizimi.
5. Kişi (el): yönetici PowerShell'de `kur.ps1 -Kur -YalnizBaslatici`, elle açılan gitea kapatılır, oturum kapat/aç ya da
   yeniden başlat; `http://localhost:3000/api/v1/version` 200.

## Riskler

- Görev oturum açılınca başlar, açılmadan önce Gitea yok. Laptop gece erişecekse masaüstünde oturum açık kalmalı.
  S4U (oturumsuz) seçeneği 4551'e takılabilir, denenmedi.
- Oturum kapanırsa gitea durur.
- `gitea dump` günlük görevi (dump.ps1) SYSTEM olarak koşuyor; aynı 4551'e takılabilir: yeni iş.

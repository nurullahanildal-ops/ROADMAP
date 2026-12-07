---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-GIT
kilometre: "[[FAZ 1 Ortak Git altyapısı]]"
---
# FAZ 1 Ortak Git altyapısı (3. parça)

- [x] **19** Gitea günlük yedek görevi (dump.ps1, SYSTEM) Uygulama Denetimi'ne takılıyor mu: dene, takılırsa kişi oturumuna taşı [id:: eko-git-19] ^eko-git-19
  - kabul:: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da 4551 görülürse görev kişi oturumunda yükseltilmiş koşar; güvenlik ayarı değişmez
  - efor:: sonnet-medium
  - oncelik:: P2
  - kisi:: el
  - dosyalar:: araclar/gitea/dump.ps1, tests/test_gitea_dump.py
  - sade:: Gitea'nın her gün aldığı yedek de servis gibi engellenebilir; denenip gerekirse düzeltilir
  - kuyruk:: sonra
  - bulundu:: eko-git-16
  - soru:: EKO-GIT-19 Gitea'nın her gün aldığı yedek de servis gibi engellenebilir; denenip gerekirse düzeltilir: bu iş senin onayını istiyor (el). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0101
  - secenek:: Evet, yap: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da…
  - secenek:: Bekle: önce el işini ben yapayım
  - secenek:: Hayır: Gitea'nın her gün aldığı yedek de servis gibi eng… yapılmasın
  - oneri:: Evet, yap: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da…
  - karar:: K-0368
  - onay:: kişi 2026-12-07: Evet, yap: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da… (panelden, 2026-12-07) (K-0368)
  - kanit:: CodeIntegrity/Operational 3077+3033 (2026-12-07 10:49): SYSTEM altinda gitea.exe yuklemesi engelli; dump gorevi kayitli degildi, oturum yonetici degil, Start-ScheduledTask denenemedi. dump.ps1 gorevi kisi oturumu + Interactive + Highest'a tasindi (gitea-baslat gibi), guvenlik ayari degismedi; kuru calistirma + ParseFile 0 hata; test 34/34 test_gitea_dump+test_gitea_kur · ruff/mypy temiz. Kisi uygulayacak: yonetici PS'de dump.ps1 -Kur, sonra Start-ScheduledTask Gitea-Gunluk-Dump, zip C:\VAREZ_BACKUPS\gitea
- [ ] **20** Kurulu Gitea'ya git@10.77.0.1 ayarını uygula (gitea durdur, kur.ps1 -Kur, başlat) ve laptop'tan SSH klonu dene [id:: eko-git-20] ^eko-git-20
  - efor:: sonnet-medium
  - dosyalar:: araclar/gitea/kur.ps1
  - sade:: Yeni adres ayarı çalışan sunucuya uygulanır ve laptop'tan klon denenir
  - kuyruk:: sonra
  - bulundu:: eko-git-17
  - oncelik:: P3
  - kanit:: 2026-12-07 elle oturum (K-0370 "Repository not found" sonrası): laptopta ~/.ssh hiç yoktu (anahtarsız klon olamazdı). Laptopta ~/.ssh/gitea_varez (ed25519) üretildi, varez hesabına "laptop-gitea" anahtarı eklendi (API, id 2), laptop ~/.ssh/config'e `Host gitea` (10.77.0.1:2222) yazıldı. Ölçüm: 10.77.0.1:3000 ve :2222 laptoptan açık; `ssh -p 2222 USER@10.77.0.1` "successfully authenticated", `git@` "Permission denied (publickey)"; `git clone ssh://USER@10.77.0.1:2222/varez/yh-deneme.git` geçti (e17223f), `git ls-remote gitea:varez/yh-deneme.git` geçti. API ssh_url hâlâ `USER@localhost`: yeni app.ini (git, 10.77.0.1) çalışan Gitea'ya yüklenmemiş; Gitea 12:10:48'den beri yeniden başlamamış, kurulum klasörü yönetici olmayan oturuma kapalı (app.ini okunamıyor).
  - soru:: Laptop Gitea'ya SSH ile bağlanıp klonladı; yalnız yeni ayar (kullanıcı git, adres 10.77.0.1) çalışan Gitea'ya yüklenmemiş ve bu oturum yönetici değil. Masaüstünde yönetici PowerShell aç, sırayla koş: Stop-Process -Name gitea -Force ; Start-ScheduledTask gitea-baslat ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; Start-ScheduledTask Gitea-Gunluk-Dump (son ikisi EKO-GIT-19 yedek görevi). Gerisini koşu dener. Yaptın mı?
  - secenek:: Yaptım: yönetici PowerShell'de komutları koştum
  - secenek:: Bilgisayarı yeniden başlattım (Gitea ayarı yüklenir, yedek görevi kurulmaz)
  - secenek:: Şimdilik kalsın: git@ yerine USER@ ile sürsün
  - oneri:: Yaptım: yönetici PowerShell'de komutları koştum
  - karar:: K-0375

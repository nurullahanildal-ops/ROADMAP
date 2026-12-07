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
- [?] **20** Kurulu Gitea'ya git@10.77.0.1 ayarını uygula (gitea durdur, kur.ps1 -Kur, başlat) ve laptop'tan SSH klonu dene [id:: eko-git-20] ^eko-git-20
  - efor:: sonnet-medium
  - dosyalar:: araclar/gitea/kur.ps1
  - sade:: Yeni adres ayarı çalışan sunucuya uygulanır ve laptop'tan klon denenir
  - kuyruk:: sonra
  - bulundu:: eko-git-17
  - oncelik:: P3
  - kanit:: 2026-12-07 elle oturum (K-0370 "Repository not found" sonrası): laptopta ~/.ssh hiç yoktu (anahtarsız klon olamazdı). Laptopta ~/.ssh/gitea_varez (ed25519) üretildi, varez hesabına "laptop-gitea" anahtarı eklendi (API, id 2), laptop ~/.ssh/config'e `Host gitea` (10.77.0.1:2222) yazıldı. Ölçüm: 10.77.0.1:3000 ve :2222 laptoptan açık; `ssh -p 2222 USER@10.77.0.1` "successfully authenticated", `git@` "Permission denied (publickey)"; `git clone ssh://USER@10.77.0.1:2222/varez/yh-deneme.git` geçti (e17223f), `git ls-remote gitea:varez/yh-deneme.git` geçti. API ssh_url hâlâ `USER@localhost`: yeni app.ini (git, 10.77.0.1) çalışan Gitea'ya yüklenmemiş; Gitea 12:10:48'den beri yeniden başlamamış, kurulum klasörü yönetici olmayan oturuma kapalı (app.ini okunamıyor).
  - soru:: 'Komutları koştum' dedin ama Gitea hâlâ 12:10'da açılan süreçle çalışıyor, yeni ayar yüklenmedi (git@ girişi reddediliyor). En kolayı: masaüstünü yeniden başlat. Ne yapalım?
  - karar:: K-0375
  - oneri:: Masaüstünü yeniden başlattım — en az uğraş, Gitea oturum açılınca kendiliğinden kalkar; yeni ayar dosyaya yazıldıysa git@ açılır, yazılmadıysa aynı kalır ve kurulum yeniden koşulur
  - secenek:: Masaüstünü yeniden başlattım — en az uğraş, Gitea oturum açılınca kendiliğinden kalkar; yeni ayar dosyaya yazıldıysa git@ açılır, yazılmadıysa aynı kalır ve kurulum yeniden koşulur
  - secenek:: Komutları yeniden koştum ya da hata aldım (metni yazacağım) — yönetici PowerShell ile Gitea durdur, kur.ps1 -Kur, başlat; ayarın yazılıp yazılmadığı hemen görülür, daha çok el işi
  - secenek:: Şimdilik kalsın, USER@ ile sürsün — laptoptan klon bununla geçti, iş gerekmez; sunucunun gösterdiği klon adresi localhost kalır, adres elle yazılır
  - bulunan:: 1/1
- [x] **22** İstek I-0016: soru EKO-GIT-20 için öneri seçeneklerini zenginleştir (cevabı kişi verir) [id:: eko-git-22] ^eko-git-22
  - oncelik:: P0
  - kaynak:: istek I-0016
  - sade:: Soru için Claude öneri hazırlar, karar kişide kalır.
  - efor:: sonnet-medium
  - bulundu:: eko-git-20
  - kanit:: dosya: yol-haritasi/alanlar/Ekosistem/FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü.md — EKO-GIT-20'ye 3 seçenek (gerekçe + sonuç), öneri ilkte, soru hâlâ [?]; kod değişmedi, test koşulmadı

---
tur: karar
id: K-0377
kapsam: madde
kaynak: kisi
tarih: 2026-12-07
dugum: eko-git-20
---
# K-0377 'Komutları koştum' dedin ama Gitea hâlâ 12:10'da açılan süreçle çalışıyor, yeni ayar yüklenmedi (git@ girişi reddediliyor). En kolayı: masaüstünü yeniden başlat. Ne yapalım?

- Soru: 'Komutları koştum' dedin ama Gitea hâlâ 12:10'da açılan süreçle çalışıyor, yeni ayar yüklenmedi (git@ girişi reddediliyor). En kolayı: masaüstünü yeniden başlat. Ne yapalım?
- Cevap: Ölçüm (elle oturum, 18:30): Gitea 18:22:15'te yeniden başladı (yeni PID 4740), yani yeniden başlatma oldu; ama API ssh_url hâlâ ssh://USER@localhost:2222 — app.ini'ye git/10.77.0.1 satırları hiç yazılmamış. Yeniden başlatma yetmez; çözüm EKO-GIT-24 (I-0018): kur.ps1 -Kur -YalnizAyar kipi, sonra kişiye tek yönetici komutu. Bu madde EKO-GIT-24'ü bekler.
- Seçenekler: Masaüstünü yeniden başlattım — en az uğraş, Gitea oturum açılınca kendiliğinden kalkar; yeni ayar dosyaya yazıldıysa git@ açılır, yazılmadıysa aynı kalır ve kurulum yeniden koşulur | Komutları yeniden koştum ya da hata aldım (metni yazacağım) — yönetici PowerShell ile Gitea durdur, kur.ps1 -Kur, başlat; ayarın yazılıp yazılmadığı hemen görülür, daha çok el işi | Şimdilik kalsın, USER@ ile sürsün — laptoptan klon bununla geçti, iş gerekmez; sunucunun gösterdiği klon adresi localhost kalır, adres elle yazılır

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]]
<!-- /yh:baglar -->

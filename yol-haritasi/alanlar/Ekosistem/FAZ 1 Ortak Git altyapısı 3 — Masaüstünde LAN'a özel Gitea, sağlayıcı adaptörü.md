---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-GIT
kilometre: "[[FAZ 1 Ortak Git altyapısı]]"
---
# FAZ 1 Ortak Git altyapısı (3. parça)

- [?] **19** Gitea günlük yedek görevi (dump.ps1, SYSTEM) Uygulama Denetimi'ne takılıyor mu: dene, takılırsa kişi oturumuna taşı [id:: eko-git-19] ^eko-git-19
  - kabul:: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da 4551 görülürse görev kişi oturumunda yükseltilmiş koşar; güvenlik ayarı değişmez
  - efor:: sonnet-medium
  - oncelik:: P2
  - kisi:: el
  - dosyalar:: araclar/gitea/dump.ps1
  - sade:: Gitea'nın her gün aldığı yedek de servis gibi engellenebilir; denenip gerekirse düzeltilir
  - kuyruk:: sonra
  - bulundu:: eko-git-16
  - soru:: EKO-GIT-19 Gitea'nın her gün aldığı yedek de servis gibi engellenebilir; denenip gerekirse düzeltilir: bu iş senin onayını istiyor (el). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0101
  - secenek:: Evet, yap: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da…
  - secenek:: Bekle: önce el işini ben yapayım
  - secenek:: Hayır: Gitea'nın her gün aldığı yedek de servis gibi eng… yapılmasın
  - oneri:: Evet, yap: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da…
- [ ] **20** Kurulu Gitea'ya git@10.77.0.1 ayarını uygula (gitea durdur, kur.ps1 -Kur, başlat) ve laptop'tan SSH klonu dene [id:: eko-git-20] ^eko-git-20
  - efor:: sonnet-medium
  - dosyalar:: araclar/gitea/kur.ps1
  - sade:: Yeni adres ayarı çalışan sunucuya uygulanır ve laptop'tan klon denenir
  - kuyruk:: sonra
  - bulundu:: eko-git-17

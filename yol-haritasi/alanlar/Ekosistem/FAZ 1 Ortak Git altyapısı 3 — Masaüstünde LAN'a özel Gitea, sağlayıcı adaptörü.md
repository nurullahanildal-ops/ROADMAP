---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-GIT
kilometre: "[[FAZ 1 Ortak Git altyapısı]]"
---
# FAZ 1 Ortak Git altyapısı (3. parça)

- [ ] **19** Gitea günlük yedek görevi (dump.ps1, SYSTEM) Uygulama Denetimi'ne takılıyor mu: dene, takılırsa kişi oturumuna taşı [id:: eko-git-19] ^eko-git-19
  - kabul:: Start-ScheduledTask Gitea-Gunluk-Dump sonrası yedek zip oluşur ya da 4551 görülürse görev kişi oturumunda yükseltilmiş koşar; güvenlik ayarı değişmez
  - efor:: sonnet-medium
  - oncelik:: P2
  - kisi:: el
  - dosyalar:: araclar/gitea/dump.ps1
  - sade:: Gitea'nın her gün aldığı yedek de servis gibi engellenebilir; denenip gerekirse düzeltilir
  - kuyruk:: sonra
  - bulundu:: eko-git-16

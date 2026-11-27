---
tur: karar
id: K-0053
kapsam: madde
kaynak: kisi
tarih: 2026-11-27
dugum: yay-her-3
---
# K-0053 YAY-HER-3 hangi durumdan kurulsun? Gece dalı yh/gece-2026-11-26 main'e birleşmemiş (18 commit), ağaçta commit'lenmemiş 29 dosya + izlenmeyen baglayicilar/ var, 1 test kırmızı (test_devir.test_kendi_haritasi). K-0032 yalnız yeni repoyu kapsıyor; ikinci projeye kurulum + commit (orada da commit'lenmemiş iş var) ayrıca izin ister. Yeni repo yolu da belli değil.

- Soru: YAY-HER-3 hangi durumdan kurulsun? Gece dalı yh/gece-2026-11-26 main'e birleşmemiş (18 commit), ağaçta commit'lenmemiş 29 dosya + izlenmeyen baglayicilar/ var, 1 test kırmızı (test_devir.test_kendi_haritasi). K-0032 yalnız yeni repoyu kapsıyor; ikinci projeye kurulum + commit (orada da commit'lenmemiş iş var) ayrıca izin ister. Yeni repo yolu da belli değil.
- Cevap: Kişi seçti: dal main'e birleşti (50a2649), ağaç temiz, test yeşil; o commit git archive ile C:\Projeler\RoadMapSkill'e tek commit (8b1326c), push yok. İkinci projeye kurulum ayrı adım, kişi izniyle. Not: kasa ve TASARIM'da ikinci proje adı geçiyor; herkese açmadan (1m) önce temizlenmeli.
- Seçenekler: önce kişi dalı inceler, birleştirir, ağaç temiz + test yeşil olur; sonra o commit git archive ile C:\Projeler\yh'ye tek commit; ikinci proje kurulumu ayrı maddede kişi commit'iyle (öneri) | şimdiki HEAD (fff7f00, commit'lenmemişler hariç) git archive ile yeni repoya; ikinci proje sonra | şimdiki ağaç (commit'lenmemişler dahil) yeni repoya, ikinci projeye de şimdi kur + commit

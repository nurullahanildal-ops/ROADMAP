---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-GIT
kilometre: "[[FAZ 1 Ortak Git altyapısı]]"
---
# FAZ 1 Ortak Git altyapısı (4. parça)

- [x] **26** İstek I-0020: hata EKO-GIT-25 için çözüm üret [id:: eko-git-26] ^eko-git-26
  - oncelik:: P0
  - kaynak:: istek I-0020
  - sade:: Panelden gelen hata isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: eko-git-25
  - kanit:: test 31/31 tests/test_suzgec.py + test_harita_suzgec.py · ruff/mypy temiz · suzgec._komut_denetle: komutla Türkçe bağlaç aynı satırdaysa yh sor reddeder · ders yazıldı
- [x] **27** Sorgu düzeltmesi: Ekosistem kararları (K-0324, K-0325, TASARIM §32) genel yol haritası motorunu te [id:: eko-git-27] ^eko-git-27
  - kaynak:: K-0403
  - efor:: sonnet-medium
  - alinti:: motor/yolharitasi/eko/saglik.py:11#36d78a22
  - oncelik:: P3
  - kanit:: test 75/75 (test_eko_katilim, test_eko_saglik, test_kur_kullanici, test_ortam, test_cli_esleme, test_gizlilik) · ruff/mypy temiz · Gitea adresi, SSH portu, katılım makinesi, hizmet adı .yolharitasi.toml [eko]'dan, öntanımsız; bölüm yoksa uygulanmaz · yh eko saglik git çıkış 0: http 200, ssh OK, sürüm 1.22.6, servis denetlenmiyor
  - bulunan:: 1/1
- [x] **28** Katılım kartı ve Gitea betiklerindeki kalan kişiye özel sabitler ayara taşınsın (klasör, GitHub adresi, ilk görevler, LAN IP) [id:: eko-git-28] ^eko-git-28
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/katilim.py, araclar/gitea/kur.ps1, araclar/gitea/guvenlik-duvari.ps1, tests/test_eko_katilim.py, tests/test_gitea_duvar.py, tests/test_gitea_kur.py
  - sade:: Başka birinin bilgisayarında da çalışsın diye kalan kişisel değerler ayardan okunsun
  - kuyruk:: sonra
  - bulundu:: eko-git-27
  - soru:: Yeni maddelerde yer / sıra: EKO-CKR-6b sırasız olabilir: EKO-GIT-28 ile aynı dosya (motor/yolharitasi/), aralarında bağ yok (+11 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0417
  - oncelik:: P3
  - kanit:: test 53/53 tests/test_eko_katilim.py tests/test_gitea_duvar.py tests/test_gitea_kur.py · ruff/mypy temiz · PS ParseFile 0 hata · gerçek kurulum yapılmadı, kişi uygulayacak
  - bulunan:: 1/1
- [x] **29** Bu makinenin [eko] ayarına lan_ip, laptop_ip, gitea_klasor, klon_klasoru, yh_adres, ilk_gorevler yazılsın; dump.ps1 klasör sabiti de ayardan okunsun [id:: eko-git-29] ^eko-git-29
  - efor:: sonnet-medium
  - dosyalar:: .yolharitasi.toml,araclar/gitea/dump.ps1,tests/test_gitea_dump.py
  - sade:: Bu bilgisayarın Gitea değerleri ayar dosyasına yazılsın, yedek betiği de oradan okusun
  - kuyruk:: sonra
  - bulundu:: eko-git-28
  - soru:: Yeni maddelerde yer / sıra: EKO-KTL-5 sırasız olabilir: EKO-GIT-29 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok; EKO-VRZ-1a sırasız olabilir: EKO-GIT-29 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok (+1 madde daha); MOT-KOS-122 sırasız olabilir: EKO-GIT-29 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok (+2 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0433
  - oncelik:: P3
  - kanit:: test 1231/1231 (2 atlandı) · ruff/mypy temiz · dosya: araclar/gitea/dump.ps1 · dump.ps1 kuru çalışma klasörü ayardan okudu; kurulu görev değişmedi, yenisi için kişi dump.ps1 -Kur uygulayacak
- [-] **30** Doublepc origin uzak adresi Gitea'ya (B5) [id:: eko-git-30] ^eko-git-30
  - efor:: sonnet-low
  - oncelik:: P3
  - sade:: Doublepc deposu artık dizüstünün klasörünü değil ortak Git sunucusunu gösterir
  - bulundu:: eko-dsk-6b
  - karar:: K-0775
  - iptal:: yanlış faz: FAZ 1 kapısını yeniden açtı; EKO-DSK altına taşındı

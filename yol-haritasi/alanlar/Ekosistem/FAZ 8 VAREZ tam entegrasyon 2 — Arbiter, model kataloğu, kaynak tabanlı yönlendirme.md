---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-VRZ
kilometre: "[[FAZ 8 VAREZ tam entegrasyon]]"
---
# FAZ 8 VAREZ tam entegrasyon (2. parça)

- [x] **9** Model klasörlerini ayara yaz [id:: eko-vrz-9] ^eko-vrz-9
  - efor:: sonnet-medium
  - dosyalar:: .yolharitasi.toml
  - sade:: Öteki model klasörleri de taransın diye ayara eklenir.
  - kuyruk:: sonra
  - bulundu:: eko-vrz-3a
  - oncelik:: P3
  - kanit:: dosya: .yolharitasi.toml · test 1508/1508 (2 atlandı; eko-vrz-9 listesi) · ölçüm: bu makinede 27 model dosyası, 73.3 GB (LM Studio 2, ComfyUI 18, TripoSG 3, HuggingFace 4), tarama hatası 0 · sınır: özet (sha256) hesaplanmadı, katalog dosyası yazılmadı
- [x] **10** Model kataloğunu komuttan yenile ve indirmeden önce sorgula [id:: eko-vrz-10] ^eko-vrz-10
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,motor/yolharitasi/eko/model.py,tests/test_eko_model.py
  - sade:: Model listesini yenile, indirmeden önce zaten var mı diye sor
  - kuyruk:: sonra
  - bulundu:: eko-vrz-3b
  - karar:: K-0889
  - oncelik:: P3
  - kanit:: dosya: motor/yolharitasi/cli.py, motor/yolharitasi/eko/model.py, tests/test_eko_model.py · test 45/45 (test_eko_model, test_eko_json, test_cli_esleme, test_altsurec_kodlama); eko-vrz-10 listesi 1571/1571 (6 atlandı; sonrasında yalnız cli.py'de değişken adı ve satır bölme değişti) · ruff ve mypy temiz · ölçüm: bu makinede 'yh eko model sorgu gemma' 1 kayıt döndü · sınır: 'yh eko model yenile' gerçek katalogda koşulmadı, yalnız sahte klasörle sınandı
- [x] **12** Çapraz proje sorun doğrulaması komuttan çalışsın [id:: eko-vrz-12] ^eko-vrz-12
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_eko_koord.py
  - sade:: Bir sorunun hangi projede doğrulandığı komutla görülüp sorun komutla kapatılabilsin.
  - kuyruk:: sonra
  - bulundu:: eko-vrz-6a
  - karar:: K-0895
  - oncelik:: P3
  - kanit:: dosya: motor/yolharitasi/cli.py, tests/test_eko_koord.py · test 1575/1575 (6 atlandı, pakette eko-vrz-12 listesi) · ruff ve mypy temiz · sınır: gerçek haritada [[sorun]] kaydı yok, kapatma yalnız sahte iki projeli testte sınandı
- [x] **13** Yönlendirici kısa sözcüğün ekli halini tanısın [id:: eko-vrz-13] ^eko-vrz-13
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/yonlendir.py,tests/test_eko_yonlendir.py
  - sade:: Cümlede kutulu yazınca kutu ile ilgili proje de aday olur
  - kuyruk:: sonra
  - bulundu:: eko-vrz-7d
  - oncelik:: P3
  - kanit:: dosya: motor/yolharitasi/eko/yonlendir.py · test 15/15 (tests.test_altsurec_kodlama tests.test_eko_senaryo tests.test_eko_yonlendir) · ruff ve mypy temiz · sınır: 3-4 harfli kök, sabit ek listesi

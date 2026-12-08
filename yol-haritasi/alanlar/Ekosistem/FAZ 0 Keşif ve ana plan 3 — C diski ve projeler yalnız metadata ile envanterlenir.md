---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan (3. parça)

- [x] **20** Önlem: Zamanlamaya bağlı test yavaş makinede kırılır [id:: eko-ksf-20] ^eko-ksf-20
  - oncelik:: P1
  - ders:: Zamanlamaya bağlı test yavaş makinede kırılır
  - kaynak:: ders Zamanlamaya bağlı test yavaş makinede kırılır
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 10/10
- [x] **21** Önlem: Çalışan Gitea'da gitea dump LOCK dosyasında düşer [id:: eko-ksf-21] ^eko-ksf-21
  - oncelik:: P1
  - ders:: Çalışan Gitea'da gitea dump LOCK dosyasında düşer
  - kaynak:: ders Çalışan Gitea'da gitea dump LOCK dosyasında düşer
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 10/10 tests/test_gitea_dump.py · önlem 56b8dbf8 ile kodda: araclar/gitea/dump.ps1 yedekte Gitea'yı durdurur, finally'de geri başlatır; test_dump_sirasinda_gitea_durur_ve_geri_baslar bunu denetler; bu maddede yeni kod yok
- [x] **22** Önlem: Projeler arası taşıma fikir bağlı maddede geri alınıyor [id:: eko-ksf-22] ^eko-ksf-22
  - oncelik:: P1
  - ders:: Projeler arası taşıma fikir bağlı maddede geri alınıyor
  - kaynak:: ders Projeler arası taşıma fikir bağlı maddede geri alınıyor
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 21/21 tests/test_tasi_proje.py · önlem dd8120cc ile kodda: tasi.py not bağını ikinci:<proje>:F-… yapar; test_not_bagli_madde_tasinir_ve_sim_ayni_sonucu_soyler bunu denetler; bu maddede yeni kod yok
- [x] **23** Önlem: Dış sorun düzeltmesi bir makinede kalınca kanıt CI koşusu hiç gelmez [id:: eko-ksf-23] ^eko-ksf-23
  - oncelik:: P1
  - ders:: Dış sorun düzeltmesi bir makinede kalınca kanıt CI koşusu hi
  - kaynak:: ders Dış sorun düzeltmesi bir makinede kalınca kanıt CI koşusu hi
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 137/137 geçti (tests/test_hazirla.py + hazirla'yı kullanan modüller); ruff ve mypy temiz; dosya: motor/yolharitasi/hazirla.py, tests/test_hazirla.py; CI bekleyen dış sorunda 'senden bekleyen' satırı itilmemiş commit / commit'siz dosya sayısını söyler
- [x] **24** Önlem: Ana sürücü boşta uzak ana dalı almazsa elle kapanan maddeyi açık sanar [id:: eko-ksf-24] ^eko-ksf-24
  - oncelik:: P1
  - ders:: Ana sürücü boşta uzak ana dalı almazsa elle kapanan maddeyi
  - kaynak:: ders Ana sürücü boşta uzak ana dalı almazsa elle kapanan maddeyi
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 19/19 geçti (tests/test_vekil.py + tests/test_kos_ekip_bekle.py); önlem kodu commit 69b586eb (ekip_kos._ana_bosta_al); yeni test '2 deneme kapanmadı' bekleyişinde elle kapanan maddenin alındığını sınar, bosta_esitle devre dışıyken kırılıyor; ruff ve mypy temiz; dosya: tests/test_vekil.py
- [x] **25** Önlem: Skill açıklaması modül adı yerine paket kodu üzerinden tetiklenmeli [id:: eko-ksf-25] ^eko-ksf-25
  - oncelik:: P1
  - ders:: Skill açıklaması modül adı yerine paket kodu üzerinden tetik
  - kaynak:: ders Skill açıklaması modül adı yerine paket kodu üzerinden tetik
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 392/392 geçti (2 atlandı; olcum'a bağlı testler + yeni tests/test_skill_tetik_25.py); skill yazım paket satırı paket kodu tetik kuralını taşır; ruff ve mypy temiz; dosya: tests/test_skill_tetik_25.py
- [x] **26** Önlem: Alt süreçle geçici klasöre yazan test kendi TEMP'ini vermeli [id:: eko-ksf-26] ^eko-ksf-26
  - oncelik:: P1
  - ders:: Alt süreçle geçici klasöre yazan test kendi TEMP'ini vermeli
  - kaynak:: ders Alt süreçle geçici klasöre yazan test kendi TEMP'ini vermeli
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: tests/test_altsurec_temp.py · test 3/3 · karşı sınama: EKO-KPT-16 öncesi test dosyasıyla koruma kırmızı (1 hata) · ruff temiz

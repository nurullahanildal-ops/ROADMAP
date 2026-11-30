---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (9. parça)

- [!] **49** İstek I-0005: sorun S-0042 için çözüm üret [id:: mot-bas-49] ^mot-bas-49
  - oncelik:: P0
  - kaynak:: istek I-0005
  - sade:: Panelden gelen sorun isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-bas-30a
  - soru:: git-town hâlâ kurulu değil (winget listesi boş). Onay verdin ama kurulum yapılmadı; ajan kuramaz. Nasıl sürelim?
  - secenek:: Şimdi elle kuruyorum: winget install git-town.git-town; bitince deney sürsün
  - secenek:: git-town'ı bırak; dal işini yh düz git ile yapsın (K-0130 değişir)
  - secenek:: Deneyi ertele; kurulum yapılana dek kos bu işi atlasın
  - oneri:: Şimdi elle kuruyorum: winget install git-town.git-town; bitince deney sürsün
  - karar:: K-0161
  - sorun:: S-0043
  - bekle:: kişinin `winget install git-town.git-town` kurulumu
  - bulunan:: 1/2
- [x] **50** Dış sorun için gelen panel isteği ajana çözüm maddesi açmasın; dış engel kalkana dek bekletsin (istek.uygula dis türünü ayırsın) [id:: mot-bas-50] ^mot-bas-50
  - efor:: sonnet-medium
  - sade:: Kurulum gibi kişinin yapacağı işler için ajan boşuna tekrar tekrar denemesin.
  - bulundu:: mot-bas-49
  - kanit:: test 22/22 (test_istek + test_istek_uctan_uca; yeni test_dis_sorun_istegi_madde_acmaz_engel_kalkana_dek_bekler); tam koşuda 4 hata önceden var, yh kos onceki-test HEAD'de de aynı (test_bekci, test_harita_webview iki, test_kasa_temiz); ruff temiz, mypy temiz; dosya: motor/yolharitasi/istek.py
- [!] **51** İstek I-0008: sorun S-0043 için çözüm üret [id:: mot-bas-51] ^mot-bas-51
  - oncelik:: P0
  - kaynak:: istek I-0008
  - sade:: Panelden gelen sorun isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-bas-49
  - sorun:: S-0044
  - bekle:: kişinin `winget install git-town.git-town` kurulumu
- [?] **52** yh-isci ajan gövdesine güvenlik açığı kayıt satırı (korunan yol, elle) [id:: mot-bas-52] ^mot-bas-52
  - efor:: opus-high
  - sade:: Gündüz işçisinin kendi talimatına da yolda görülen açığı kaydetme kuralı eklenir.
  - bulundu:: mot-bas-37c
  - soru:: İşçi ajan talimatı (.claude/agents/yh-isci.md) korunan yolda; işçi yazamaz. Güvenlik açığı kayıt satırı (kos sözleşmesindekiyle aynı metin, 'Yeni iş' satırının altına) hazır: scratchpad/yh-isci-guvenlik-satiri.md. Kim ekler?
  - secenek:: Ana oturum eklesin (izin veriyorum)
  - secenek:: Ben elle eklerim
  - secenek:: Eklenmesin, madde kapansın
  - oneri:: Ana oturum eklesin (izin veriyorum)
- [x] **53** Bitiş kartında Mimari ve Sıra satırları yalnız başlık gösteriyor (# Mimari denetim…, # Yeni sıra…), özet yok [id:: mot-bas-53] ^mot-bas-53
  - efor:: opus-high
  - sade:: Bitiş kartı mimari ve yeni sıra için başlık değil kısa özet göstersin.
  - bulundu:: mot-bas-45
  - kanit:: test 18/18 (test_bitis + test_mimari; yeni: başlık değil özet, eski kayıt çıktıdan, ozet_cikar) · tam: 1488 test, 4 önceden var olan ilgisiz hata (bekci/kasa_temiz K-0124 adı, harita_webview gezintiYeni) · ruff temiz · mypy temiz · dosya: motor/yolharitasi/zincir.py · dosya: motor/yolharitasi/bitis.py

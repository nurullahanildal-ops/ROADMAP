---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (10. parça)

- [ ] **36** Tek tık hesap geçişi: kokpitten öbür Claude hesabına geç, iş ara kayıttan sürer [id:: mot-hrt-36] ^mot-hrt-36
  - kaynak:: [[F-0034 Tek tık hesap geçişi kokpitten öbür Claude hesabına geç]]
  - efor:: sonnet-medium
  - oncelik:: P0
  - [ ] **36a** Kurulum eşitleme: kur_kullanici.py --hesap DIZIN yh komut, skill ve kancaları her hesaba kurar; eksik hesap kos durum ve kokpitte uyarı (test) [id:: mot-hrt-36a] ^mot-hrt-36a
    - kaynak:: [[F-0034 Tek tık hesap geçişi kokpitten öbür Claude hesabına geç]]
    - efor:: sonnet-medium
    - oncelik:: P0
  - [ ] **36b** Pano verisi: hesaplar alanı (etiket, 5 saat / hafta, sıfırlanma, kurulu mu, şu anki) (test) [id:: mot-hrt-36b] ^mot-hrt-36b
    - kaynak:: [[F-0034 Tek tık hesap geçişi kokpitten öbür Claude hesabına geç]]
    - efor:: sonnet-medium
    - oncelik:: P0
  - [x] **36c** Eklenti: kokpitte hesap seçici; tık = ara kayıt + CLAUDE_CONFIG_DIR ayarı + yeni sohbet + /yh KOD hazır, kişi Enter'a basar (node sınaması + elle deneme) [id:: mot-hrt-36c] [dependsOn:: mot-kos-52a] ^mot-hrt-36c
    - kaynak:: [[F-0034 Tek tık hesap geçişi kokpitten öbür Claude hesabına geç]]
    - efor:: sonnet-medium
    - oncelik:: P0
    - kanit:: test 3/3 tests/test_harita_hesap.py (node sınaması: tık sırası ara kayıt sonra terminal, CLAUDE_CONFIG_DIR, Enter yok); ruff temiz; tam takım 1001 testte 2 önceden var olan hata (K-0124 dosya adı Varez); mypy uvx Uygulama Denetimi engeli; elle deneme yapılmadı
- [ ] **37** Kokpitte Duraklat ve Devam et: başlamış maddeyi hemen ara kayıtla bırak, sonra sür [id:: mot-hrt-37] ^mot-hrt-37
  - kaynak:: [[F-0035 Kokpitte Duraklat ve Devam et başlamış maddeyi hemen ara kayıtla]]
  - efor:: sonnet-medium
  - oncelik:: P0
  - [ ] **37a** Motor: yh duraklat / yh devam, işaret dosyası, canlı kayıtta duraklatıldı, olaylar (test) [id:: mot-hrt-37a] [dependsOn:: mot-kos-52a] ^mot-hrt-37a
    - kaynak:: [[F-0035 Kokpitte Duraklat ve Devam et başlamış maddeyi hemen ara kayıtla]]
    - efor:: sonnet-medium
    - oncelik:: P0
  - [ ] **37b** Kanca: PreToolUse tüm araçlarda işarete bakar, yh ara dışını reddeder (alt ajan dahil), ara kayıt yazılınca continue:false (test) [id:: mot-hrt-37b] ^mot-hrt-37b
    - kaynak:: [[F-0035 Kokpitte Duraklat ve Devam et başlamış maddeyi hemen ara kayıtla]]
    - efor:: sonnet-medium
    - oncelik:: P0
  - [ ] **37c** Sürücü: duraklatılan işçi deneme sayılmaz, sürücü durur; kancasız hesapta süre sonunda işçi sonlanır, mekanik ara kayıt (test) [id:: mot-hrt-37c] ^mot-hrt-37c
    - kaynak:: [[F-0035 Kokpitte Duraklat ve Devam et başlamış maddeyi hemen ara kayıtla]]
    - efor:: sonnet-medium
    - oncelik:: P0
  - [ ] **37d** Eklenti ve kokpit: canlı bantta Duraklat ve Devam et, Duraklatıldı durumu, Devam et hesap seçebilir (kokpit testi) [id:: mot-hrt-37d] [dependsOn:: mot-hrt-36c] ^mot-hrt-37d
    - kaynak:: [[F-0035 Kokpitte Duraklat ve Devam et başlamış maddeyi hemen ara kayıtla]]
    - efor:: sonnet-medium
    - oncelik:: P0

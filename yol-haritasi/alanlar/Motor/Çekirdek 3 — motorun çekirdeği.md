---
tur: alan
kategori: "[[Motor]]"
kod: MOT-CEK
---
# Çekirdek (3. parça)

- [ ] **16** Bölünme adayı puanı [id:: mot-cek-16] ^mot-cek-16
  - kaynak:: [[F-0045 Bölünme adayı puanı]]
  - sade:: Çok büyük ya da yanlış boyutlanmış iş, başlamadan önce bölünmesi için işaretlenir.
  - efor:: sonnet-medium
  - [x] **16a** Saf puan fonksiyonu, ayar eşiği ve atıf satırı, test [id:: mot-cek-16a] ^mot-cek-16a
    - kaynak:: [[F-0045 Bölünme adayı puanı]]
    - sade:: İşin metni, dosya ve bağımlılık sayısından bir ile on arası büyüklük puanı çıkar.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: bolunme.py: saf puan() 1-10 (metin uzunluğu, dosyalar, bağımlılık, boyut, teknik terim, alt madde yokluğu), madde_puani, esik [kos] bolunme_esigi varsayılan 6, aday_mi; THIRD_PARTY.md agent-pm MIT atıf; tests/test_bolunme.py 9 test OK; ruff temiz; mypy 141 dosya temiz
  - [ ] **16b** Denetim ve sağlıkta eşik üstü alt maddesiz madde için plan önerisi, test [id:: mot-cek-16b] ^mot-cek-16b
    - kaynak:: [[F-0045 Bölünme adayı puanı]]
    - sade:: Puanı yüksek ve alt işi olmayan iş için denetim önce plan yazılmasını önerir.
    - efor:: sonnet-medium
    - oncelik:: P3

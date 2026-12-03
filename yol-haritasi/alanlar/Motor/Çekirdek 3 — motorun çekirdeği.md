---
tur: alan
kategori: "[[Motor]]"
kod: MOT-CEK
---
# Çekirdek (3. parça)

- [x] **16** Bölünme adayı puanı [id:: mot-cek-16] ^mot-cek-16
  - kaynak:: [[F-0045 Bölünme adayı puanı]]
  - sade:: Çok büyük ya da yanlış boyutlanmış iş, başlamadan önce bölünmesi için işaretlenir.
  - efor:: sonnet-medium
  - [x] **16a** Saf puan fonksiyonu, ayar eşiği ve atıf satırı, test [id:: mot-cek-16a] ^mot-cek-16a
    - kaynak:: [[F-0045 Bölünme adayı puanı]]
    - sade:: İşin metni, dosya ve bağımlılık sayısından bir ile on arası büyüklük puanı çıkar.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: bolunme.py: saf puan() 1-10 (metin uzunluğu, dosyalar, bağımlılık, boyut, teknik terim, alt madde yokluğu), madde_puani, esik [kos] bolunme_esigi varsayılan 6, aday_mi; THIRD_PARTY.md agent-pm MIT atıf; tests/test_bolunme.py 9 test OK; ruff temiz; mypy 141 dosya temiz
  - [x] **16b** Denetim ve sağlıkta eşik üstü alt maddesiz madde için plan önerisi, test [id:: mot-cek-16b] ^mot-cek-16b
    - kaynak:: [[F-0045 Bölünme adayı puanı]]
    - sade:: Puanı yüksek ve alt işi olmayan iş için denetim önce plan yazılmasını önerir.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: bolunme.oneri(): eşik üstü alt maddesiz açık madde için 'bölünmesi önerilir (puan N > eşik E): yh plan KOD'; dogrula.py uyari (hata değil, kapanışı durdurmaz), saglik.py satırı; tests/test_bolunme.py 12 test OK (3 yeni: dogrula uyarı, saglik + eşik ayarı, alt maddeli/iptal önerilmez); dogrula/saglik kullanan 568 test OK; ruff temiz; mypy 141 dosya temiz
- [x] **19** Kapanış kapısı: kanıttaki dosya: satırı oto commit'e girmiyorsa madde kapanmaz [id:: mot-cek-19] ^mot-cek-19
  - efor:: sonnet-medium
  - sade:: İşin yazdığı dosyaların hepsi kayda girmezse iş kapanmasın; yoksa testler bozuk çıkar.
  - bulundu:: mot-cek-18
  - soru:: MOT-KOS-90 kapandı ama onemsira.py değişikliği (iç onarım P3, K-0232) commit'e girmedi; aynı kırık yeniden çıkmasın diye commit'leyeyim mi?
  - secenek:: commit'le
  - secenek:: bekle
  - oneri:: commit'le
  - karar:: K-0252
  - kanit:: test 6/6 (test_kanit_commit_19) · tam takım Ran 2420 tests OK (skipped=12), 757 sn · ruff temiz, mypy 141 dosya temiz · dosya: motor/yolharitasi/koruma.py · dosya: motor/yolharitasi/islem.py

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
  - bulunan:: 0/1
- [ ] **50** Dış sorun için gelen panel isteği ajana çözüm maddesi açmasın; dış engel kalkana dek bekletsin (istek.uygula dis türünü ayırsın) [id:: mot-bas-50] ^mot-bas-50
  - efor:: sonnet-medium
  - sade:: Kurulum gibi kişinin yapacağı işler için ajan boşuna tekrar tekrar denemesin.
  - bulundu:: mot-bas-49

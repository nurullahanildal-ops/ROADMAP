---
tur: karar
id: K-0071
kapsam: proje
kaynak: kisi
tarih: 2026-11-27
konu: fikir
---
# K-0071 Obsidian token tasarrufu için gerekli değil (bilgiyi motor çekiyor). Ana harita ne olsun, Obsidian parçaları ne olsun?

- Soru: Obsidian token tasarrufu için gerekli değil (bilgiyi motor çekiyor). Ana harita ne olsun, Obsidian parçaları ne olsun?
- Cevap: VS Code eklentisi ana harita (kişi önerisi; ajan: evet, panel sohbetin yanında, canlı, tıkla-aç, durum çubuğu, Başlarken adımları). Aynı sayfa Harita.html olarak VS Code dışı yedek. Obsidian isteğe bağlı: notlar md kalır; yh-agac ve Harita.canvas varsayılan kurulumdan çıkar, yeni özellik almaz. K-0067'nin yerine.

## Ölçüm (MOT-KOS-56, 2026-11-29, K-0155)

Soru: büyük yarım projede "nerede kaldık / sıradaki iş". Proje: bu depo (43 alan notu, 340 KB). Token ≈ bayt / 4 (tahmin).

- Motorlu (`yh simdi` + `yh sira`): 2 444 bayt ≈ **611 token**.
- Motorsuz, en iyi durum (açık maddeleri `grep` ile süzmek): 19 630 bayt ≈ **4 900 token**. Fark ≈ 8 kat.
- Motorsuz, gerçekçi (Roadmap + tüm alan notlarını okumak): 375 621 bayt ≈ **94 000 token**. Fark ≈ 150 kat.

Sonuç: "bilgiyi motor çekiyor" öncülü bu soru için **doğrulandı**; Obsidian'a gerek yok. Sınır: tek proje, tek soru, bayt/4 tahmini; gerçek model token sayımı değil. Başka soru türleri ölçülmedi.

Ek ölçüm (K-0170, 2026-11-30; aynı depo, bayt / 4 tahmini):

- "Dosya nerede?" (`yh sor dosya_nerede onaytur`): motorlu 81 bayt ≈ **20 token**; motorsuz `git grep` 3 683 bayt ≈ 920; dosyaları
  okuyarak 66 818 bayt ≈ 16 700. Fark 46–800 kat.
- "Ne karar verildi?" (`yh sor ne_karar_verildi sorgu`): motorlu 1 029 bayt ≈ **257 token**; konuya süzülmüş karar notları
  26 420 bayt ≈ 6 600; bütün kararlar 101 495 bayt ≈ 25 400. Fark 25–100 kat.

Üç soru türünde de öncül tutuyor. Sınır sürüyor: tek proje, bayt / 4; gerçek model token sayımı ikinci projede yapılır (YAY-HER-13).

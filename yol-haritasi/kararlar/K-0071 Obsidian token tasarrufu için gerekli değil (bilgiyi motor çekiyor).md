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

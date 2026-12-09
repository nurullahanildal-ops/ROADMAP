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

## Gerçek token sayımı, ikinci proje (YAY-HER-13, 2026-12-09)

İkinci proje: yazılım, yarım (%47, 214 / 447 madde), harita 239 not, 1.9 MB. Ölçüm projenin geçici kopyasında yapıldı (asıl
projeye yazılmadı). Model: claude-opus-5-5, tek Claude Code oturumu.

Yöntem: her komut oturumda tek başına bir araç çağrısı. Oturum kaydındaki (`~/.claude/projects/<proje>/<oturum>.jsonl`) ardışık
iki API çağrısının girdi toplamı (`input + cache_read + cache_creation`) farkından önceki çağrının çıktı tokenı ve sabit ek yük
çıkarıldı. Ek yük iki boş kontrol çağrısıyla ölçüldü: ikisinde de 13 token. Sayı = modelin o araç sonucu için gerçekten okuduğu token.

| Soru | Motorlu | Motorsuz | Fark |
| --- | --- | --- | --- |
| Nerede kaldık (`yh simdi` + `yh sira` / Roadmap.md'yi okumak) | 734 token (1 300 B) | 42 041 token (71 890 B) | 57 kat |
| Dosya nerede, "gateway" (`yh sor dosya_nerede` / `git grep -l`) | 176 token (348 B) | 11 555 token (19 569 B) | 66 kat |
| Ne karar verildi, "devloop" (`yh sor ne_karar_verildi` / ilgili 2 karar notu) | 568 token (1 081 B) | 3 742 token (7 032 B) | 6.6 kat |

- Roadmap okuması öteki iki araçla aynı çağrıya düştü; değeri toplam farktan (53 772) ayrı ayrı yinelenen iki ölçüm (176, 11 555)
  çıkarılarak bulundu. Tablodaki öteki beş değer doğrudan ölçüm.
- Bayt / 4 tahmini bu içerikte yanlış: gerçek oran 1.7–2.0 bayt / token (Türkçe, wiki bağlantısı, yol). Eski bayt / 4 sayıları
  mutlak değerde yaklaşık 2 kat düşük; oranlar (motorlu / motorsuz) aynı kalıyor.
- Motorsuz "gerçekçi" durum (Roadmap + bütün alan notları, 280 KB) ölçülmedi; 1.75 bayt / token ile tahmini ~160 000 token.
- Karar sorusunda motorlu cevap eksik: ilk eşleşen karar (uzun tek onay turu) 1 KB sınırını doldurdu, asıl karar (K-0026,
  "Düzelt, sonra yeniden tara") çıkmadı. Motorsuz okuma cevabı verdi. Bu soru türünde tasarruf küçük ve cevap güvenilir değil:
  MOT-BEY-22.

Sonuç: "bilgiyi motor çekiyor" öncülü ikinci projede gerçek sayımla **nerede kaldık** ve **dosya nerede** için doğrulandı (57–66 kat).
**Ne karar verildi** için tasarruf 6.6 kat ama cevap eksik; MOT-BEY-22 kapanana kadar bu soru için doğrulanmış sayılmaz.
Sınır: tek oturum, tek model, her soru türünde tek sorgu.

## Uçtan uca oturum sayımı (YAY-HER-13 eki, 2026-12-09)

Yukarıdaki ölçüm yanıtın kaynağı olan araç çıktısını sayar ("motorsuz" = yh haritasını motorsuz okumak). Bu ek, aynı soruyu
yh'siz ve yh'li iki taze kopyada sıfırdan soran bütün oturumu sayar: ikinci projenin bugünkü hâli, iki kopya (motorsuz: yh yok;
motorlu: `yh init` + `yh yarim --hepsi --derinlik tam` 20/20, sorgu bulguları adımı boş geçildi, onay turları kopyada `hepsi`).
Her soru `claude -p` (sonnet), MCP kapalı, yazma araçları kapalı; sayı oturumun gerçek girdi token'ı (yeni + önbellek yazma +
önbellek okuma). Asıl projeye yazılmadı.

| Soru | Motorsuz | Motorlu | Fark |
| --- | --- | --- | --- |
| Nerede kaldık / sıradaki iş | 51 531 (1 tur) | 52 127 (1 tur) | +%1,2 |
| Dosya nerede (Bambu gönderimi) | 158 974 (3 tur) | 160 619 (3 tur) | +%1,0 |
| Ne karar verildi (kalıcı iş deposu) | 157 240 (3 tur) | 158 356 (3 tur) | +%0,7 |

Okuma: kısa, taze bir oturumda toplamı her turdaki sabit bağlam (sistem istemi, araçlar, kancalar; tur başına ~50 bin)
belirliyor; motorsuz ajan dosyaları baştan sona okumuyor, `Grep` ile az okuyor; bu proje "nerede kaldık" bilgisini kendi
SessionStart kancasıyla zaten veriyor. Bu koşulda tasarruf yok (motorlu ~%1 pahalı). İki ölçüm çelişmez: araç çıktısı
düzeyindeki 57–66 kat fark gerçek, ama oturum toplamına ancak uzun oturumda ve okunacak çok dosya olduğunda yansır.
Herkese açık metinde "token tasarrufu" bu sınırla yazılır. Ham sonuç: `yol-haritasi/rapor/token-olcum-yay-her-13.json`.

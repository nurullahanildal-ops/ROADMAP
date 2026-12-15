# Yerel model seçimi P39 ölçüm ve sınıf kararı

- Tarih: 2026-12-14

## Belirti
P39 sınıf × model ölçümü: hangi küçük işin yerel modelde (LM Studio) çözüleceği belli değildi; Claude limiti hızlı bitiyor

## Sebep
Ölçüm 2026-12-14: LM Studio 0.4.28+2, sunucu 127.0.0.1:1234, diskte tek dil modeli gemma-4-12b-it-qat (Q4_0, 7,15 GB) ve nomic-embed gömme modeli. json_schema destekleniyor (strict). Gemma 4 düşünmeyi varsayılan açık yapar (çağrı başına ~3 sn, 130 düşünme tokeni); reasoning_effort none ile 0. Sınav 50'şer örnek, düşünme kapalı, temperature 0: ozetle 50/50 (1,73 sn), bilgi_cikar 50/50 (1,23 sn), durum_anlat 50/50 (1,09 sn), metin_donustur 50/50 (1,18 sn), komut_coz 25/50 (0,72 sn), sinifla 22/50 (0,56 sn); şema uyumu hepsinde 50/50. Ekran kartı belleği model yüklüyken toplam 10,3-10,5 GB (boşta 1,7 GB; RTX 5060 Ti 16 GB). komut_coz komut adını yardım metninden çıkaramıyor (yh devir yerine yh sira); sinifla başlıktan alanı ayırt edemiyor (Motor / Ekosistem / Yayın sınırı belirsiz). yh eval yeterlilik yerel modelle koşulamadı: OpenCode bu modele OmniRoute üzerinden gidiyor, OmniRoute kapalı ve OMNIROUTE_API_KEY yok (a01-toplam denemesi 83 sn, 0 token, boş çıktı)

## Çözüm
Karar: ozetle, bilgi_cikar, durum_anlat, metin_donustur sınıflarında model gemma-4-12b-it-qat, yerel kullanılır. komut_coz ve sinifla eşik (0,90) altında: yerel atlanır, betik sonra üst motor. İstek varsayılanı düşünme kapalı ([yerel] dusunme = kapali, reasoning_effort none). Yeni indirme gerekmez. İkinci model karşılaştırması istenirse kişi onayıyla 3-4B bir model (~2-3 GB) indirilir; komut_coz için önce betik kapsamı genişletilir. eval yeterliliği için kişi OmniRoute'u anahtarıyla açar ya da OpenCode'a lm-studio sağlayıcısı ekler, sonra: yh eval yeterlilik --motor opencode --model omniroute/lm-studio/gemma-4-12b-it-qat

## Nasıl yakalanır
yh yerel yokla (json_schema, dusunme_kapali, vram_mb), yh yerel tablo (ölçülmeyen hücre 'ölçülmedi'), yh yerel sinav --yaz; yh saglik kaçış %20 uyarısı yerelin işe yaramadığını gösterir

## Tablo (sınıf × model, 2026-12-14)

| Sınıf | Model | Şema uyumu | Doğruluk | Ort. süre (sn) | Ekran kartı belleği (MB) |
| --- | --- | --- | --- | --- | --- |
| komut_coz | gemma-4-12b-it-qat | 50/50 | 25/50 (50%) | 0.72 | 10502 |
| ozetle | gemma-4-12b-it-qat | 50/50 | 50/50 (100%) | 1.73 | 10306 |
| sinifla | gemma-4-12b-it-qat | 50/50 | 22/50 (44%) | 0.56 | 10306 |
| bilgi_cikar | gemma-4-12b-it-qat | 50/50 | 50/50 (100%) | 1.23 | 10268 |
| durum_anlat | gemma-4-12b-it-qat | 50/50 | 50/50 (100%) | 1.09 | 10332 |
| metin_donustur | gemma-4-12b-it-qat | 50/50 | 50/50 (100%) | 1.18 | 10294 |
| basit_kod | — | ölçülmedi (iskelet) | ölçülmedi | ölçülmedi | ölçülmedi |

Ekran kartı belleği: model yüklüyken kartın toplam kullanımı (boşta 1,7 GB). Süreler, makinede aynı anda tam test takımı koşarken ölçüldü. `yh eval yeterlilik` (gemma, OpenCode): ölçülmedi (OmniRoute kapalı).

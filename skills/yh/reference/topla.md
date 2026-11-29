# topla (F-0027, TASARIM §28)

Amaç: yarım projede dallara, stash'e, worktree'ye, commit'lenmemiş işe ve yedek klasörlere dağılmış işi kayıpsız tek ana dala
toplamak; ölü ve kopya kodu kişi onayıyla temizlemek. Hazır araçlar iş yapar (git-town, vulture, knip, jscpd); yh envanter,
kayıpsızlık kanıtı, tek soru, haritaya bağlama ve geri almayı ekler.

| komut | iş | durum |
|---|---|---|
| `yh toplama onay\|ret <KALEM> [--soz "…"]` | kokpit panelindeki kalem kararını `_durum/toplama_onay.json`'a yazar, `toplama_karar` olayı; uygulamaz | var (35a) |
| `yh toplama-envanter [--json] [--yazma]` | git envanteri, salt okuma: dal (ana dala göre önde / geride, birleşmiş, içeriği ana dalda: squash / rebase / cherry-pick, uzağa göre önde / geride, yalnız uzakta, hiçbir dalda olmayan ayrık HEAD), stash (dal, taban ana dalda mı, izlenmeyen dahil dosyalar), worktree (dal, commit'siz dosya, kilitli, budanabilir), commit'siz iş (hazırlanmış / değişmiş / izlenmeyen); yaş ve dosyalar. `toplama.json`'un git türlerini baştan yazar, öteki türler ve onaylar kalır; `--yazma` yalnız gösterir | var (31a) |
| `yh toplama-kopya [--json] [--yazma]` | kopya / yedek klasörler, salt okuma: adı desene uyan klasör (yedek, backup, old, eski, kopya, `(1)`, `_v2`, tarih sonekli...) bulunur; her dosyası ana kodla karmayla karşılaştırılır: aynı, farklı (aynı yol, başka içerik), ana kodda yok. `toplama.json`'da yalnız `kopya_klasor` türünü baştan yazar, öteki türler ve onaylar kalır; `--yazma` yalnız gösterir | var (31b) |
| `yh toplama-kopyakod [--json] [--yazma]` | kopya kod, salt okuma: `npx jscpd` ile kopyala yapıştır kümeleri (en az 8 satır, 70 simge); rapor proje dışında geçici klasöre yazılır; aynı parça tek küme, kalem = küme (`kk.…`). `toplama.json`'da yalnız `kopya_kod` türünü baştan yazar; `npx` yoksa çalışmaz, Türkçe kurulum adımı verir, kurmaz | var (31d) |
| `yh topla tara` | araç denetimi + envanter, salt okuma; `_durum/toplama.json` yazar | yok (30b, 31) |
| `yh topla uygula` | arşiv etiketi + bundle, onaylı kalemler sırayla, her adımda taban testi; kırmızıda adım geri, sorun açılır | yok (32a, 34) |
| `yh topla dogrula` | her eski uç commit etiketle erişilebilir mi; değilse dur | yok (32b) |
| `yh topla geri` | etiketten dönüş, dal aracının geri alması varsa o | yok (32c) |

## Kurallar

- Silme yalnız arşiv etiketi + bundle alındıktan sonra ve kişi onayıyla (K-0129). Kod kendiliğinden silmez.
- Araç kurulumu (git-town) ve ilk `uvx` / `npx` indirmesi kişiye sorulur; araç yoksa Türkçe kurulum adımı verilir.
- Kokpitteki "Ana dala birleştir" düğmesi düz `git merge --no-ff` kalır (K-0130).
- Ölü kod silme grup başına tek commit, mesajda geri alma yolu; yalnız testler yeşilse.
- Ölü ve kopya kod bulgusu haritaya madde olarak düşer; dal kalemi `ayikla` ile iki kez sorulmaz (36a).

## Veri

- `_durum/toplama.json` (envanter ve öneri adımı yazar): `{"uretildi", "envanter": {tür: sayı}, "kalemler": [{"id", "tur", "ad",
  "ozet", "oneri", "neden"}]}`.
- Türler: `dal`, `stash`, `worktree`, `commitsiz`, `kopya_klasor`, `olu_kod`, `kopya_kod`; bilinmeyen tür panelde sona eklenir.
- Öneriler: `birlestir` · `tasi` · `arsivle_sil` · `dondur` · `kisiye` (boşsa `kisiye`).
- Kalem no `[A-Za-z0-9._-]{1,64}`; uymayan kalem düşer.
- `_durum/toplama_onay.json`: `{kalem: {karar: onay|ret, oneri, soz, zaman, kim}}`. Ayrı dosya: envanter yeniden üretilince onay
  kaybolmaz.
- Panel `toplama.json` yoksa görünmez. Okuma kipinde karar yazılmaz.

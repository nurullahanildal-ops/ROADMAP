# topla (F-0027, TASARIM §28)

Amaç: yarım projede dallara, stash'e, worktree'ye, commit'lenmemiş işe ve yedek klasörlere dağılmış işi kayıpsız tek ana dala
toplamak; ölü ve kopya kodu kişi onayıyla temizlemek. Dal işi düz git (K-0211; git-town bırakıldı); ölü ve kopya
kodda hazır araçlar iş yapar (vulture, knip, jscpd); yh envanter, kayıpsızlık kanıtı, tek soru, haritaya bağlama ve geri almayı ekler.

| komut | iş | durum |
|---|---|---|
| `yh toplama onay\|ret <KALEM> [--soz "…"]` | kokpit panelindeki kalem kararını `_durum/toplama_onay.json`'a yazar, `toplama_karar` olayı; uygulamaz | var (35a) |
| `yh toplama-envanter [--json] [--yazma]` | git envanteri, salt okuma: dal (ana dala göre önde / geride, birleşmiş, içeriği ana dalda: squash / rebase / cherry-pick, uzağa göre önde / geride, yalnız uzakta, hiçbir dalda olmayan ayrık HEAD), stash (dal, taban ana dalda mı, izlenmeyen dahil dosyalar), worktree (dal, commit'siz dosya, kilitli, budanabilir), commit'siz iş (hazırlanmış / değişmiş / izlenmeyen); yaş ve dosyalar. `toplama.json`'un git türlerini baştan yazar, öteki türler ve onaylar kalır; `--yazma` yalnız gösterir | var (31a) |
| `yh toplama-kopya [--json] [--yazma]` | kopya / yedek klasörler, salt okuma: adı desene uyan klasör (yedek, backup, old, eski, kopya, `(1)`, `_v2`, tarih sonekli...) bulunur; her dosyası ana kodla karmayla karşılaştırılır: aynı, farklı (aynı yol, başka içerik), ana kodda yok. `toplama.json`'da yalnız `kopya_klasor` türünü baştan yazar, öteki türler ve onaylar kalır; `--yazma` yalnız gösterir | var (31b) |
| `yh toplama-kopyakod [--json] [--yazma]` | kopya kod, salt okuma: `npx jscpd` ile kopyala yapıştır kümeleri (en az 8 satır, 70 simge); rapor proje dışında geçici klasöre yazılır; aynı parça tek küme, kalem = küme (`kk.…`). `toplama.json`'da yalnız `kopya_kod` türünü baştan yazar; `npx` yoksa çalışmaz, Türkçe kurulum adımı verir, kurmaz | var (31d) |
| `yh toplama-guvence [--dene] [--hedef DIR] [--json]` | yıkıcı adımdan önce bir kez: her uca arşiv etiketi (`yh-arsiv/<damga>/<tür>/<ad>`: yerel ve uzak dal, her stash girdisi, ayrık HEAD, commit'siz iş index'e dokunmadan iki commit) + `--all` bundle (`.git/yh-arsiv/`); bundle `verify` + her etiket başlıkta (HEAD satırı sayılmaz); kayıt `_durum/toplama_guvence.json`; uçlar değişmediyse yeniden yapmaz; yıkıcı adım `sart` ile ister; `.gitignore`'daki dosyalar girmez | var (32a) |
| `yh toplama-dogrula [--json]` | toplamadan sonra: güvencedeki her eski uç kendi arşiv etiketiyle erişilebilir mi (etiket aynı sha'da, commit var, geçmişi `rev-list --objects` ile tam); kayıpta çıkış 1, uç başına geri yolu (`update-ref` ya da bundle'dan `fetch`); bundle durumu yalnız uyarı; sonuç `toplama_guvence.json` `dogrulama`; okuma kipinde yazmaz; akış `durdur` ile ister | var (32b) |
| `yh toplama-geri [--dene] [--json]` | son güvencedeki uçları eski hâline döndürür: dal ve uzak ref eski commit'e (silinen dal yeniden açılır), açık dal `reset --keep` ile (commit'siz değişiklik çakışırsa git reddeder, adım atlanır), eksik stash eski sırada ve mesajla `stash store`, commit'siz iş temiz worktree'de görüntüden (index ve izlenmeyenler eski hâlinde), ayrık HEAD elle; etiket yoksa nesne, o da yoksa bundle; sonradan açılan dal / stash silinmez; atlanan adımda çıkış 1 ve elle komut; sonuç `toplama_guvence.json` `geri`; okuma kipinde yalnız `--dene` | var (32c) |
| `yh toplama-uygula [--dene] [--onay] [--dugum ID] [--json]` | onaylı kalemler sırayla: commit'siz işi dala taşı, worktree'de commit, stash'i dala al ya da düşür, dalı ana dala `--no-ff` kat (ayrık uç önce dala bağlanır), birleşmiş dalı ve worktree'yi sil, yedek klasörün ana kodda olmayan dosyalarını özgün yere taşı + klasörü git dışı arşive (`.git/yh-arsiv/klasor/`), dondur. Önce güvence (yoksa alınır) ve o anki hâlde taban; ana ağaç değişen her adımdan sonra taban yeniden, tabana göre yeni kırmızı ya da çatışma: adım geri (`reset --keep`, görüntüden), ağaç adım öncesi hâlde mi denetlenir, `--dugum`a sorun; tutmazsa durur. Harita ve önbellek dizini, yedek klasör yolları kirli sayılmaz. `kisiye`, ölü / kopya kod, onaydan sonra değişen öneri bekler. Kayıt `_durum/toplama_uygulama.json`; yapılan ikinci kez yapılmaz, geri alınan yeniden onay ister. `--onay` yoksa çıkış 2; geri alınan ya da atlanan adımda 1 | var (34a) |
| `yh topla tara` | araç denetimi + envanter, salt okuma; `_durum/toplama.json` yazar | yok (30b, 31) |
| `yh topla uygula` | arşiv etiketi + bundle, onaylı kalemler sırayla, her adımda taban testi; kırmızıda adım geri, sorun açılır; ölü kod en sonda dosya başına tek commit, mesajda `git revert` yolu | yok (çekirdek `toplama-uygula` var) |
| `yh topla dogrula` | her eski uç commit etiketle erişilebilir mi; değilse dur | yok (32b; çekirdek `toplama-dogrula` var) |
| `yh topla geri` | etiketten dönüş (düz git) | yok (32c; çekirdek `toplama-geri` var) |

## Kurallar

- Silme yalnız arşiv etiketi + bundle alındıktan sonra ve kişi onayıyla (K-0129). Kod kendiliğinden silmez.
- Araç kurulumu ve ilk `uvx` / `npx` indirmesi kişiye sorulur; araç yoksa Türkçe kurulum adımı verilir.
- Dal işi düz git, sorusuz: `merge --no-ff --no-edit -m`, ağa çıkmaz; uzak depo yokken de çalışır (K-0211, MOT-BAS-30a testi).
  git-town bırakıldı: imzasız exe Akıllı Uygulama Denetimi'ne takılıyor, kurulum çözmüyor.
- Kokpitteki "Ana dala birleştir" düğmesi düz `git merge --no-ff` kalır (K-0130, K-0211).
- Ölü kodda `arşivle ve sil` önerisi yalnız her bulgu güven ≥ 80 ve izsizse; öteki kalem kişiye sorulur.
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

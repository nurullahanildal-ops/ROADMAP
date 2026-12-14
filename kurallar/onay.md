# Onay kuralları

Hangi eylemin kişiye sorulmadan yapılamayacağını söyler. Bu dosya yalnız `yh onay degistir <eylem> <sor|sorma>`
ile değişir (gerçek terminalde, "evet" yazarak); yh işçisi ve Claude araçları yazamaz. Tablodaki ilk sekiz eylem
her zaman sorulur, gevşetilemez. Burada olmayan eylem de sorulur.

| eylem | kural | açıklama |
|---|---|---|
| `yayin` | her zaman sor | Paket, sürüm, site ya da içerik yayımlamak |
| `mesaj_gonder` | her zaman sor | E-posta, sohbet ya da bildirim göndermek |
| `para` | her zaman sor | Ödeme, fatura, abonelik; para hareketi |
| `satin_al` | her zaman sor | Ürün, hizmet ya da lisans satın almak |
| `sil` | her zaman sor | Geri alınamayan silme (dosya, veri, dal, kayıt) |
| `baski_baslat` | her zaman sor | 3B yazıcı ya da kâğıt baskısı başlatmak |
| `ana_dala_birlestir` | her zaman sor | Ana dala birleştirmek ya da itmek |
| `disari_dosya_paylas` | her zaman sor | Dosyayı depo ya da makine dışına paylaşmak |

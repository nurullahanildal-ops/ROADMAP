---
tur: karar
id: K-0641
kapsam: madde
kaynak: kisi
tarih: 2026-12-09
dugum: EKO-DOG-6a
konu: sorgu
---
# K-0641 FAZ 9 teslim planı (EKO-DOG-6a maddesi), Ekosistem bitince global `[kos] yalniz = ["EKO"]` satırı silinince koşunun yeniden bütün projeyi süreceğini varsayıyor. Bu varsayım yanlış. sira.kapsam'da makine tablosundaki `yalniz` global değerin yerine geçiyor ve iki makinenin de kendi tablosu var: ana'da `yalniz = []`, laptop'ta `["MOT","EKL","YAY"]`. Bu yüzden global satır şimdiden etkisiz. Silmek hiçbir şeyi değiştirmez ve laptop EKO'yu yine almaz.?

- Soru: FAZ 9 teslim planı (EKO-DOG-6a maddesi), Ekosistem bitince global `[kos] yalniz = ["EKO"]` satırı silinince koşunun yeniden bütün projeyi süreceğini varsayıyor. Bu varsayım yanlış. sira.kapsam'da makine tablosundaki `yalniz` global değerin yerine geçiyor ve iki makinenin de kendi tablosu var: ana'da `yalniz = []`, laptop'ta `["MOT","EKL","YAY"]`. Bu yüzden global satır şimdiden etkisiz. Silmek hiçbir şeyi değiştirmez ve laptop EKO'yu yine almaz.?
- Cevap: EKO-DOG-6a notunu düzelt: teslimde `[kos.makine.laptop] yalniz` satırı da kaldırılmalı (ya da EKO eklenmeli). Global satır ise ya şimdi silinmeli ya da 'etkisiz, makine tabloları geçerli' diye işaretlenmeli.

---
tur: karar
id: K-0102
kapsam: proje
kaynak: kisi
tarih: 2026-11-28
konu: sorgu
---
# K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok. `yh yarim` bir eylem istiyor, hepsini sırayla çalıştıran seçenek yok. Kos sürücüsü bu hattı süremiyor: adımlar haritada madde değil, kos.md ile kos.py'de 'yarim' geçmiyor. Kişi 10'dan fazla komutu elle doğru sırayla çalıştırmak zorunda.?

- Soru: Yarım proje koşusunu baştan sona tek komutla başlatan akış yok. `yh yarim` bir eylem istiyor, hepsini sırayla çalıştıran seçenek yok. Kos sürücüsü bu hattı süremiyor: adımlar haritada madde değil, kos.md ile kos.py'de 'yarim' geçmiyor. Kişi 10'dan fazla komutu elle doğru sırayla çalıştırmak zorunda.?
- Cevap: `yh kur` yarım projede (ya da `yh yarim hepsi`) hattı haritaya `hat:: yarim` maddeleri olarak yazsın: agac → amac --sor → mimari → backend → yapi → bulgular → taban → bosluk → ayikla → sira. Kişisiz adımları kos sürsün; kişi onayları tek soru turunda toplansın.
- Durum: çözüldü (MOT-BAS-46: `yh yarim --hepsi`; K-0164).
- Deneme: test `tests/test_yarim_hepsi.py` (gerçek komutlarla hattın sonuna) ve `tests/test_yarim_dagnik_uctan_uca.py`
  (dal + commit'siz iş + SQL açığı olan proje); elle deneme 2026-11-30 yapay dağınık projede: onay turu döngüsü, ayar
  dosyasının taşınması ve kaçan SQL açığı bulundu, MOT-BAS-58 / 59 / 60 ile düzeldi. Gerçek ikinci projede deneme: yol
  haritası bitince (K-0163).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 4 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26a|MOT-BAS-26a]], [[Başlangıç hattı 4 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26|MOT-BAS-26]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26b|MOT-BAS-26b]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26c|MOT-BAS-26c]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26d|MOT-BAS-26d]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26e|MOT-BAS-26e]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-26f|MOT-BAS-26f]]
<!-- /yh:baglar -->

---
tur: karar
id: K-0236
kapsam: proje
kaynak: kisi
tarih: 2026-12-03
konu: sorgu
---
# K-0236 Hız darboğazı jeton değil süre: iş başına jeton 961k (11-30) -> 277k (12-02) düştü, iş başına süre 156 sn -> 929 sn -> 1420 sn (12-03) çıktı. 12-01'den beri biten 108 işin 55'i tam test takımını (~2170 test, 296 dosya) koşuyor; işçi kuralı her işte test koşturuyor, tam takım tek koşuda 10+ dk.?

- Soru: Hız darboğazı jeton değil süre: iş başına jeton 961k (11-30) -> 277k (12-02) düştü, iş başına süre 156 sn -> 929 sn -> 1420 sn (12-03) çıktı. 12-01'den beri biten 108 işin 55'i tam test takımını (~2170 test, 296 dosya) koşuyor; işçi kuralı her işte test koşturuyor, tam takım tek koşuda 10+ dk.?
- Cevap: İşçi yalnız değişen dosyaya bağlı test modüllerini koşsun; tam takım (ölçüm 2026-12-03: 2188 test 853 sn, 14.2 dk) sürücüde birikmiş işlerde bir kez ya da paralel süreç havuzuyla koşsun; uykulu yük testleri 'yavaş' etiketiyle gece koşusuna

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Herkese açık sürüm 6 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-17|YAY-HER-17]], [[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-92|MOT-KOS-92]]
<!-- /yh:baglar -->

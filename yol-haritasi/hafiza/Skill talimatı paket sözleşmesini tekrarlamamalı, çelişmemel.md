# Skill talimatı paket sözleşmesini tekrarlamamalı, çelişmemeli

- Tarih: 2026-12-09

## Belirti
[soylendi] mot-bas skill'li işler skill'siz işlerin 2 katı token harcadı (S-0160); SKILL.md işçiye tam takımı mutlaka koş diyordu, paket ise tam takımı işçi koşmaz diyor

## Sebep
[soylendi] Skill metni paket sözleşmesinden önce yazılmış, sözleşme değişince güncellenmemiş; işçi her maddede binlerce testlik takımı koşup çıktısını okuyor, açıklama da komut adıyla başka işlerde tetikleniyordu

## Çözüm
[soylendi] SKILL.md'de test adımını paketle uyumla (kendi testi + dokunulan modülün testi, lint, tip); paket sözleşmesinde zaten olan satırları çıkar; açıklamayı yalnız paket koduna daralt; tetik kümesi ekle

## Nasıl yakalanır
[soylendi] Skill sağlığı sorunu açıldığında SKILL.md'de 'tam takım' ve paket sözleşmesi satırlarını grep ile ara

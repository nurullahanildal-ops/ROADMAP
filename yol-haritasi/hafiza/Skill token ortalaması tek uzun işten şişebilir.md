# Skill token ortalaması tek uzun işten şişebilir

- Tarih: 2026-12-10

## Belirti
[soylendi] mot-kos skill'li işler skill'siz işlerin 4,5 katı token göründü (S-0210)

## Sebep
[soylendi] Az sayıda denemede ortalama tek aykırı işe bağlı (mot-kos-128a 4,7M; öteki üçü 0,35-0,7M); token'ın çoğu önbellek okuması, yani uzun oturum. Skill metni yaklaşık 1 bin token

## Çözüm
[soylendi] Önce olay kayıtlarında iş başına token'a bak (kos_kaydet); skill'de dar okuma kuralını öne al, eskimiş bilgiyi düzelt, açıklamayı paket koduna daralt

## Nasıl yakalanır
[soylendi] Skill sağlığı sorununda iş başına token'ları tek tek listele, ortancayı ortalamayla karşılaştır

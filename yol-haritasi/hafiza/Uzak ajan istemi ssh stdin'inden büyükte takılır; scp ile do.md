# Uzak ajan istemi ssh stdin'inden büyükte takılır; scp ile dosya gönder

- Tarih: 2026-12-04

## Belirti
[soylendi] Uzak yuvada 2000 karakterlik istem 0.7 sn'de geçti, 3000+ karakter (~6 KB) istemde uzak PowerShell betiği ReadToEnd'de EOF beklerken takıldı; iş ağacı açılmadı, claude başlamadı, sağlık 600+ sn sonra düşürdü.

## Sebep
[soylendi] Windows OpenSSH + PowerShell -EncodedCommand altında ssh stdin'i ~4 KB üstü veride kapanışı (EOF) uzak sürece iletmiyor; küçük deneme istemi bu sınırı hiç aşmadığı için sorun görünmedi.

## Çözüm
[soylendi] İstem ssh stdin'inden gitmez: aynı ssh seçenekleriyle (BatchMode, yalnız anahtar) scp ile çıktı klasörüne istem-<ad>.txt olarak yazılır; scp geçici klasörde göreli dosya adıyla koşar (C: ana bilgisayar sanılmasın). Uzak betik [IO.File]::ReadAllText(UTF-8) ile okur, hemen siler; ssh süreci stdin=DEVNULL (MOT-KOS-117).

## Nasıl yakalanır
[soylendi] Uzak yolu gerçek boyutlu, çok baytlı girdiyle sına (20 000+ Türkçe karakter); betikte OpenStandardInput, Popen'de stdin=PIPE görülürse büyük girdi takılır. Küçük duman testi yetmez.

# Skill kopyası kişiye uzun PowerShell komutuyla verilmez

- Tarih: 2026-12-06

## Belirti
[soylendi] EKO-GIT-8: kişiye verilen New-Item/Copy-Item komutu hiçbir şey yazmadı, .claude/skills/eko-git oluşmadı (K-0338); eko-ksf'de de kopyayı ana oturum yaptı (K-0334)

## Sebep
[soylendi] İşçi korunan .claude/skills yoluna yazamıyor; uzun tek satır komut panel cevabında kesiliyor ve kişi çıktısız sonucu doğrulayamıyor

## Çözüm
[soylendi] Taslak hazırlanınca kopya ana oturuma (kişinin açtığı Claude oturumu) bırakılır: taslak okunur, kopyalanır, LF ve andığı dosyalar denetlenir, commit'lenir, sonra yh bitti. Kişiye yalnız 'kopyalansın mı' sorulur

## Nasıl yakalanır
[soylendi] Soru metninde New-Item ya da Copy-Item ile .claude/skills geçiyorsa

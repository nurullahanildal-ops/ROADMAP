# Heredoc ve çift tırnakta ters bölü yarılanır

- Tarih: 2026-11-26

## Belirti
[soylendi] Bash çift tırnak ya da alıntısız heredoc içine yazılan Windows yolu ve regex desenlerinde çift ters bölü tek olur; yol ve desen bozulur

## Sebep
[soylendi] Alıntısız heredoc (<<EOF) ve çift tırnak kabuk açılımı yapar; ters bölü kaçış sayılır. Bilgi kabuk davranışından yazıldı; bu depoda kaydı tutulmuş bir olay yok

## Çözüm
[soylendi] Heredoc sınırlayıcısını tek tırnakla yaz (<<'EOF'), argümanları tek tırnakla ver, yolları ileri eğik çizgiyle yaz (C:/Projeler/…), PowerShell'de @'…'@ kullan. Uzun içerikte Write aracı, sonra CRLF kontrolü

## Nasıl yakalanır
[soylendi] Yazılan dosyayı geri oku; yolda ters bölü eksik mi, desen bozuk mu bak

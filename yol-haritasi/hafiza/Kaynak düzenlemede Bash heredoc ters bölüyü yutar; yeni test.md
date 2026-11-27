# Kaynak düzenlemede Bash heredoc ters bölüyü yutar; yeni test adı var olan dosyayı ezebilir

- Tarih: 2026-11-27

## Belirti
regex içinde görünmez backspace (\b), dize içinde gerçek satır sonu; Write 'updated' dedi ve izlenen tests/test_uctan_uca.py ezildi

## Sebep
heredoc + python dizesi çift kaçış: \b tek \b olup backspace oldu; Write var olan dosyanın üzerine sormadan yazar

## Çözüm
kaynak değişikliği Edit aracıyla; yeni dosyadan önce git ls-files <yol>; ezilirse git show HEAD:<yol> ile geri al

## Nasıl yakalanır
grep -c $'\x08' dosya; git diff --stat ile beklenmeyen silme

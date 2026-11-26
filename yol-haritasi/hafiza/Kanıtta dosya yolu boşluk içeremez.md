# Kanıtta dosya yolu boşluk içeremez

- Tarih: 2026-11-26

## Belirti
yh bitti --kanit "dosya: <boşluklu yol>" "kanıt dosyası yok" hatası verir, madde kapanmaz

## Sebep
kanit.py DOSYA_RE = dosya:\s*(\S+) yolu ilk boşlukta keser; kesik yol köke göre aranır ve yoktur

## Çözüm
Boşluksuz bir dosya göster (test, kod, ASCII adlı not) ya da kanıtı commit SHA / test N/N ile ver

## Nasıl yakalanır
Hata metni: kanıt dosyası yok: <yolun ilk parçası>

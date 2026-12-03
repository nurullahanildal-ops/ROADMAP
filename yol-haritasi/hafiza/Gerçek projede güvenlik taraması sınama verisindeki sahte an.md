# Gerçek projede güvenlik taraması sınama verisindeki sahte anahtarları kritik saydı

- Tarih: 2026-12-04

## Belirti
ikinci proje yarım hattı 14/20'de durdu: 8 kritik açık; kapatılınca yeniden taramada yeni numarayla geri açıldı (döngü)

## Sebep
Biçimli anahtar kalıbı test / fixture / evaluation dosyasında da kritik sayılıyordu; tokens.json adı içerik bakılmadan gizli sayılıyordu; kapanmış açık geri gelince gerileme diye yeniden kaydediliyor

## Çözüm
Sınama yolundaki eşleşme ayrı başlık, ciddiyet düşük (MOT-BAS-127); tokens.json içerikte belirteç yoksa gizli değil. Kapatmak yetmez: tarama kuralı düzelmeli

## Nasıl yakalanır
Kritik güvenlik açığını kapatmadan önce yerlerin hepsi tests/ ya da fixture mı bak; değer yazdırmadan klasör başına sayım

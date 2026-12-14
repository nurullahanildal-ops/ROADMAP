# Gerçek projede güvenlik taraması sınama verisindeki sahte anahtarları kritik saydı

- Tarih: 2026-12-04

## Belirti
[soylendi] ikinci proje yarım hattı 14/20'de durdu: 8 kritik açık; kapatılınca yeniden taramada yeni numarayla geri açıldı (döngü)

## Sebep
[soylendi] Biçimli anahtar kalıbı test / fixture / evaluation dosyasında da kritik sayılıyordu; tokens.json adı içerik bakılmadan gizli sayılıyordu; kapanmış açık geri gelince gerileme diye yeniden kaydediliyor

## Çözüm
[soylendi] Sınama yolundaki eşleşme ayrı başlık, ciddiyet düşük (MOT-BAS-127); tokens.json içerikte belirteç yoksa gizli değil. Kapatmak yetmez: tarama kuralı düzelmeli

## Nasıl yakalanır
[soylendi] Kritik güvenlik açığını kapatmadan önce yerlerin hepsi tests/ ya da fixture mı bak; değer yazdırmadan klasör başına sayım

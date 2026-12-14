# Kararsız test maddesinde kök kaynakta: dosyalar:: yalnız test yazınca yazma sınırı engeli

- Tarih: 2026-12-04

## Belirti
[soylendi] MOT-KOS-86: işçi yarışı esdongu.py'de düzeltti, madde 'yazma sınırı aşıldı' engeline (S-0056) düştü; kapanış kişi onayına kaldı

## Sebep
[soylendi] bulunan kararsız-test maddesinde dosyalar:: yalnız test dosyası; yarışın kökü test edilen kaynak koddaydı

## Çözüm
[soylendi] kararsız test maddesi açarken dosyalar:: test dosyası yanında test edilen modülü de yaz; sonradan gerekirse kişi onayıyla (K-0253) dosyalar'a ekle, sonra kapat

## Nasıl yakalanır
[soylendi] yh ekle ile 'kararsız / tam testte kalıyor / yarış' başlıklı madde: dosyalar:: yalnız tests/ ise uyar

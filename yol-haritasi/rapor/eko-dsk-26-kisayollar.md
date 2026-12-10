# EKO-DSK-26: Masaüstü kısayolları yeni yola çevrildi (2026-12-10)

Eski kök `C:\Projeler\`, yeni kök `C:\VAREZ-SIRKET\02-PROJELER\`.

| Kısayol | Değişen alanlar | Kontrol |
|---|---|---|
| VAREZ Atölye | hedef, çalışma klasörü | hedef ve klasör var |
| Voice Control | hedef, çalışma klasörü, simge | hedef ve klasör var |

Göreli yollar (kökten sonrası aynı):

- Atölye: `Varez Modelleme Agent\VAREZ_Atolye_Baslat.cmd`
- Voice Control: `VarezVoiceControl\src\Varez.Voice.App\bin\x64\Release\net10.0-windows\VarezVoiceControl.exe`

## Geri alma

Kısayol özelliklerinde yukarıdaki yeni kökü eski kökle değiştir. Eski hedefler artık diskte yok.

## Tarama ve sınama

- Masaüstü (kullanıcı ve ortak), Başlat menüsü ve Quick Launch kısayolları tarandı: eski proje yoluna bakan yalnız bu ikisiydi.
- `scripts\atolye\baslat.py durum` yeni yerden çalıştı. Atölye ve Voice Control uygulamaları açılmadı.

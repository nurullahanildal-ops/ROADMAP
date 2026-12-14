# Ortak sıra

Kalan iş paketleri burada. Paket kişiye değil boşalan bilgisayara gider. İşi biten bilgisayar sıradaki "bekliyor" paketi alır.

## Kullanım

1. Paket almadan önce: `git switch ortak-sira`, sonra `git pull`.
2. Tabloda ilk "bekliyor" satırını seç. "Önce bitmeli" notu olan paketi, o paket bitmeden alma.
3. Satırı "alındı" yap. Kim + cihaz, dal ve tarih alanlarını doldur. Sonra commit ve push et (force yok).
4. Push reddedilirse başkası senden önce yazmış demektir. `git pull` yap ve tabloya yeniden bak. Paketi başkası aldıysa sıradakine geç.
5. Çalışırken "kaldığı yer" alanını güncel tut. PR açınca numarasını yaz. Bitince durumu "bitti" yap. Her değişiklik aynı biçimde gider: pull, düzenle, commit, push.
6. Bu dal main'e birleşmez, PR açılmaz. Paketin kodu kendi dalında ve kendi PR'ında durur.

Durum yalnız şu üç değerden biri olur: bekliyor / alındı / bitti.

## Cihazlar

- masaüstü (DESKTOP-HFSB1E9) = Nurullah'ın ekibi
- dizüstü (Nurullah) = arkadaşın ekibi

Eşgüdüm yalnız bu dal üzerinden yapılır. Bir ekip öbür ekibin cihazına ssh ile ya da başka bir yoldan komut göndermez, orada
tarama yapmaz.

## Paketler

Sıra yukarıdan aşağı. Plan klasörü (varez-plan, paket dosyaları) bu makinede bulunamadı. Paket adları CORE keşif raporundan alındı
(`C:\VAREZ-SIRKET-RAPOR\CORE-KESIF.md`, P42). P24, P25, P40 ve P41'in tanımı o raporda yok. Bu dört paketin tanımı kişiden alınacak.

| paket | durum | kim + cihaz | dal | PR | kaldığı yer | tarih |
|---|---|---|---|---|---|---|
| P38 Yerel model yönlendiricisi | alındı | arkadaşın ekibi, dizüstü (Nurullah) | yh/p38-yerel | #44 (taslak) | CI'da Python 3.12 düşüyor, 3.11 geçiyor. Arkadaş bitirip gönderecek. | 2026-12-14 |
| P39 Yerel modeli ölç ve seç | alındı | arkadaşın ekibi, dizüstü (Nurullah) | yh/p39-yerel-secim | #45 (taslak) | CI'da 3.11 ve 3.12 geçiyor. P38'in üstünde. Arkadaş bitirip gönderecek. | 2026-12-14 |
| P07 ROADMAP'i çağıran yh istemcisi (CORE) | bekliyor | | | | Kodun bir kısmı masaüstündeki CORE deposunda, `feat/r111-merkez` dalında (2e81570). Bu dal uzağa gönderilmemiş. Önce dalın sahibi ve main'e alınması kişiye sorulacak. | |
| P30 Sır kasası ve izin katmanı (CORE) | bekliyor | | | | | |
| P35 VS Code kokpiti | bekliyor | | | | | |
| P36 Mesajlaşma kanalı (CORE) | bekliyor | | | | Hesap ve token kişide. | |
| P40 (tanım bekleniyor) | bekliyor | | | | | |
| P24 (tanım bekleniyor) | bekliyor | | | | | |
| P25 (tanım bekleniyor) | bekliyor | | | | | |
| P41 (tanım bekleniyor) | bekliyor | | | | | |
| P13 Türkçe ses hattı, "Hey Varez" (CORE) | bekliyor | | | | | |
| P14 Düğüm ajanı ve cihaz ağı (CORE) | bekliyor | | | | Keşif raporu bu pakete ROADMAP'teki `yh/yerel/omniroute-isci-taslak` dalını da sayıyor. Dal masaüstünde, gönderilmemiş (1 commit). | |
| P33 Sesli komut yönlendirici ve masaüstü tarayıcı (CORE) | bekliyor | | | | | |
| P26 Sürümlü, testli beceri kütüphanesi (CORE) | bekliyor | | | | | |
| P15 3D ve Bambu (CORE) | bekliyor | | | | | |
| P16 Arduino (Varez Robotics) | bekliyor | | | | | |
| P17 İçerik hattı ve paylaşım onay kapısı (CORE) | bekliyor | | | | | |
| P34 Netleştirme sohbeti ve proje paketi (CORE) | bekliyor | | | | | |
| P18 Quest'te modeli 1:1 tutma ve düzenleme (CORE) | bekliyor | | | | | |
| P19 Quest lehim rehberi (CORE) | bekliyor | | | | | |

CORE: `01-VAREZ-MOTORU` deposu. Ötekiler ROADMAP deposunda.

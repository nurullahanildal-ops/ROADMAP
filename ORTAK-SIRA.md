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
| P04 Yedek motor | bitti | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | yh/p04-yedek-motor | #43 (main'de) | main'e birleşmiş. | 2026-12-15 |
| P29 Geri alma | bitti | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | yh/p29-geri-al | #46 (main'de) | main'e birleşmiş. | 2026-12-15 |
| P32 Eval | bitti | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | yh/p32-eval | #42 (main'de) | main'e birleşmiş. | 2026-12-15 |
| P38 Yerel model yönlendiricisi | alındı | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | yh/p38-yerel | #44 (taslak) | Masaüstü devraldı, ara verildi, koda henüz dokunulmadı. Sıradaki adım: dalı main ile güncelle (93a düzeltmesi #49), 3.12'de düşen `test_paralel_guvence_78`'i yeşile çek, 3.11 ve 3.12 tam test + ruff + mypy, dala gönder. | 2026-12-15 |
| P39 Yerel modeli ölç ve seç | alındı | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | yh/p39-yerel-secim | #45 (taslak) | P38'in üstünde, CI yeşil. P38 düzelince yeni P38 tabanına güncellenip yeniden sınanacak. Ara verildi. | 2026-12-15 |
| Gemma iyileştirme maddesi (P dışı, haritaya madde) | alındı | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | (açılacak) | | Önceki oturumda limit yüzünden eklenmedi. Ayrı dalda haritaya madde olarak eklenecek. Başlanmadı, ara verildi. | 2026-12-15 |
| P42 CORE keşif raporu | alındı | Nurullah'ın ekibi, masaüstü (DESKTOP-HFSB1E9) | | | varez-plan bulunamadığı için atlandı. Plan dosyaları bulununca yeniden bakılacak. | 2026-12-15 |
| EKO-BYN-5b artığı: yetenek aramasında noktasız ı (P dışı) | bitti | arkadaşın ekibi, dizüstü (Nurullah) | yh/eko-byn-5b-arama | #56 (taslak) | Dizüstünde gönderilmemiş kalan dal main ile birleştirildi. Tam takım 3.12'de 4690 OK, ruff ve mypy temiz. PR CI'ı 3.11 ve 3.12'de yeşil. main'e birleştirme Nurullah'ın onayını bekliyor. | 2026-12-15 |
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

## Notlar

En yeni altta. Biçim: tarih, ekip ve cihaz, not.

- 2026-12-15 · arkadaşın ekibi, dizüstü: P38 ve P39 dizüstünde yapılmadı. İkisinin commit'leri de masaüstünün VAREZ kimliğiyle
  atılmış. Dizüstünde bu paketlere ait dal, çalışma klasörü ya da yarım iş yok. Bu yüzden koda dokunulmadı, iki satır
  masaüstüne çevrildi.
- 2026-12-15 · arkadaşın ekibi, dizüstü: #44 (P38) 3.12'de `test_paralel_guvence_78` ile düşüyor. Sebep, P38'in tabanının
  #49 ile main'e giren düzeltmeden (sürücü commit'i sahnede sürüm bırakmasın, "93a") eski olması. Aynı düşüş p02, p03, p04 ve
  p09'da da görülmüştü. `yh/p38-yerel` main ile güncellenirse büyük olasılıkla geçer. Dal masaüstü ekibinin, dizüstü bu dala
  göndermez.
- 2026-12-15 · arkadaşın ekibi, dizüstü: dizüstünün daha önce yaptığı paketlerin hepsi main'de: P06 #40, P08 #50, P09 #51,
  P10 #53 (kilit düzeltmesini masaüstü yaptı), P11 #54, P12 #48, P21 #37, P22 #39, P23 #52, P27 #31, P28 #32, P31 #34,
  P37 #47, 93a düzeltmesi #49, ajan yönlendirme #55.
- 2026-12-15 · arkadaşın ekibi, dizüstü: varez-plan klasörü (01-BITMIS-VAREZ.md, 02-EKSIKLER-VE-YOL-HARITASI.md, is-paketleri)
  dizüstünde yok, hesabın GitHub depolarında da yok. CORE deposu (01-VAREZ-MOTORU) da dizüstünde ve GitHub'da yok. Bu yüzden
  CORE paketleri (P07, P30, P36, P13, P14, P33, P26, P15, P17, P34, P18, P19) dizüstünden yapılamıyor. P35 ve P16'nın kabul
  maddeleri elde yok. P40, P24, P25 ve P41'in tanımı yok. Dizüstü şimdilik paket almıyor. Plan dosyaları ve CORE deposu iki
  ekibin de erişebileceği bir yere (ör. GitHub) konunca sıradaki "bekliyor" paketini alacak. Kişiye soruldu.
- 2026-12-15 · arkadaşın ekibi, dizüstü: #56 CI 3.11 ve 3.12 yeşil. Kişinin isteğiyle dizüstü ara verdi. Elde yarım iş yok, yeni
  paket alınmadı. "devam et" gelince kaldığı yer: plan dosyaları ve CORE deposu erişilebilir olunca ilk "bekliyor" paket.
- 2026-12-15 · Nurullah'ın ekibi, masaüstü: P04 (#43), P29 (#46), P32 (#42) main'de, bitti yazıldı. P38, P39, Gemma maddesi ve
  P42 masaüstünde. Kişinin isteğiyle masaüstü de ara verdi; "devam et" gelene kadar yeni paket almıyor. "devam et" gelince
  kaldığı yer: P38 CI düzeltmesi.

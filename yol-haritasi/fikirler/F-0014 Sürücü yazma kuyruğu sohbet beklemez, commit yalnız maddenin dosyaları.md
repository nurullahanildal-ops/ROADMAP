---
tur: fikir
id: F-0014
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-32, mot-kos-32a, mot-kos-32b, mot-kos-32c, mot-kos-32d
ilerleme: 5/5
uygulandi: 2026-11-28
---
# F-0014 Sürücü yazma kuyruğu: sohbet beklemez, commit yalnız maddenin dosyaları

## Amaç

Gece sürücüsü çalışırken kişi sohbette fikir, karar ya da madde yazabilsin. Yazı kaybolmasın, kişi beklemesin, yazı sürücünün commit'ine de karışmasın. Haritada sürücünün nerede olduğu ve kuyruk görünür. Kişi seçimi: K-0075.

## Kabul

- Commit sınırı: sürücünün madde commit'i yalnız o maddenin işçisinin yazdığı yolları alır. Aynı zaman aralığında başka sohbetin yazdığı dosya girmez (test: madde sürerken dışarıdan yazılan karar dosyası commit'e girmez).
- İşçi yazı kaydı: sürücü ortamında (`YH_KOS_SURUCU`) yazma kancası işçinin dokunduğu yolları `_durum` altına kaydeder; `madde_commit` bu listeyi kullanır. Liste yoksa bugünkü fark yöntemine düşer (test).
- Yazma kuyruğu: sürücü canlıyken sohbetten gelen `yh` yazıları (fikir kartı, karar, ekle, bagla) ağaca yazılmaz, `_durum/kuyruk/` altına sıralı girer. Sürücü madde arasında ya da bitişte kuyruğu sırayla uygular ve olay yazar (test).
- Sohbet dosya yazısı: Edit / Write kancası engellemek yerine kuyruğa alınabilecek yolları (fikirler, kararlar) kuyruğa alır ve kişiye "kuyruğa alındı, sürücü bitince uygulanır" der. Kod dosyaları için bugünkü engel sürer (test).
- Harita: pano "sürücü şu an X'te, kuyrukta N yazı" gösterir; MOT-HRT-1a bunu okur (test).
- Çakışma: kuyruktaki yazı uygulanırken hedef madde değişmişse uygulanmaz, sorun açılır ve kişiye gösterilir (test).

## Boyut gerekçesi

M. Kanca, sürücü canlılık denetimi, madde commit'i ve olay günlüğü hazır. Yeni olanlar: işçi yazı kaydı, kuyruk dizini ve uygulayıcısı, harita alanı.

## İç tarama

- `kos.madde_commit` (`kos.py` 1399): madde süresince değişen yolları alıyor (`git add -A -- yollar`, `commit --only`). O aralıkta başka sohbetin yazdığı dosya da "değişen" sayılıyor. 2026-11-27'de bu sohbetin K-0071–K-0074 kararları ve F-0012 kartı MOT-CEK-3 commit'ine (21a4f7d) girdi.
- `kanca.yazma` (`kanca.py` 129, MOT-KOS-31): zincir sürerken Edit / Write'ı engelliyor. `yh` komutları (Bash) kancadan geçmediği için yazıyor; kart doldurma bu yüzden sürücü bitene kadar bekledi.
- `_durum/kos_canli.json`: sürücü pid, madde, araç zamanı; canlılık ve "şu an" bilgisi hazır.
- `olay.Kilit`: harita yazımı kilitli; kuyruk uygulayıcısı bunu kullanır.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu: kanca, kilit, canlılık ve commit yolu projede var. Dış tarama gerekmez; ağ taraması yapılmadı.

## Sorgular

- iç: `madde_commit`, `yazma` kancası, `kos_canli`, `Kilit` kod araması; bu oturumdaki karışmış commit (`git log` dosya adı).

## Seçilen yol

Commit'in sınırı işçinin kendi yazı kaydıyla daraltılır. Sohbet yazıları engellenmek yerine kuyruğa alınır, sürücü kendi sırasında uygular.

## Neden hazırı değil

Git'in kendi kilidi ya da worktree ayrımı aynı harita dosyalarını paylaşan iki yazarı sıralamaz. Harita tek kaynak olduğu için sıralama motorda olmalı.

## Lisans

Yeni dış bağımlılık yok; yalnız standart kitaplık.

## Yapı taslağı

alan: MOT-KOS

- 1 Sürücü yazma kuyruğu: sohbet beklemez, commit yalnız maddenin dosyaları (F-0014) | sade: Gece işi sürerken de sohbetten yazılabilir, yazılar karışmaz
  - 1a İşçi yazı kaydı ve commit sınırı: sürücü ortamında yazma kancası işçinin yollarını kaydeder; madde commit'i yalnız bunları alır; kayıt yoksa fark yöntemi (test) | sade: Gece işinin kaydı yalnız o işin dosyalarını içerir
  - 1b Yazma kuyruğu: sürücü canlıyken yh yazıları kuyruğa girer; madde arasında ve bitişte sırayla uygulanır; olay yazılır (test) | sade: Gece işi sürerken verilen kararlar sıraya girer, sonra uygulanır
  - 1c Sohbet kancası: fikir ve karar yolları engellenmez, kuyruğa alınır ve kişiye söylenir; kod dosyasında engel sürer (test) | sade: Kişi beklemez, yazısının sıraya alındığını görür
  - 1d Harita ve çakışma: pano sürücünün yerini ve kuyruk sayısını gösterir; uygulanamayan yazı sorun olur (test) | sade: Haritada gece işinin nerede olduğu ve sırada bekleyen yazılar görünür

## Etki

- Gece commit'leri temizlenir, bir maddenin commit'i yalnız o işi taşır.
- Sohbetten fikir ve karar yazımı sürücüyü beklemez.
- Kanca davranışı değişir: fikir ve karar yollarında engel yerine kuyruk.
- MOT-HRT-1a pano bu bilgiyi okur.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-32a|MOT-KOS-32a]], [[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-32b|MOT-KOS-32b]], [[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-32c|MOT-KOS-32c]], [[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-32d|MOT-KOS-32d]], [[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-32|MOT-KOS-32]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-33|MOT-KOS-33]]
<!-- /yh:baglar -->

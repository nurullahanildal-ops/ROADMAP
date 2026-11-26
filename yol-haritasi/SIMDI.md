<!-- yh:uretildi bicim=1 · elle düzenleme: `yh uret` üstüne yazar -->
# Şimdi

yol-haritasi · %56 (59 / 104 yaprak) · güncellendi 2026-11-26T21:33:54+03:00

▶ **[[Plan yürütücü#^mot-kos-10|MOT-KOS-10]]** Gece sürücüsü: betik her madde için yeni bir Claude oturumu açar, işi yaptırır, sonucu kaydeder ve sıradakine geçer; ayrı yönetici sohbet ve bağlam eşiği kalmaz · sırada
  Motor › Plan yürütücü › 10

## Sırada

1. [[Plan yürütücü#^mot-kos-10|MOT-KOS-10]] Gece sürücüsü: betik her madde için yeni bir Claude oturumu açar, işi yaptırır, sonucu kaydeder ve sıradakine geçer; ayrı yönetici sohbet ve bağlam eşiği kalmaz
2. [[Plan yürütücü#^mot-kos-11|MOT-KOS-11]] Kişi yokken çalışma: soru sorulmaz; kişi ya da onay gereken madde beklemeye alınıp atlanır, zincir yapılabilecek başka maddeyle sürer; plan ilerleyebildiği kadar ilerler
3. [[Plan yürütücü#^mot-kos-14|MOT-KOS-14]] Yazma sınırı denetimi: alt ajan yalnız maddenin dosyalarına yazdı mı, motor sonucu kaydederken değişen dosyalara bakar
4. [[Başlangıç hattı#^mot-bas-1n|MOT-BAS-1n]] Risk ve deneme: belirsiz teknik kararlar için küçük deneme (spike) maddesi; sonucu karar olur, sonra kod
5. [[Başlangıç hattı#^mot-bas-1o|MOT-BAS-1o]] Plan kapanışı: bütün ağaç gözden geçirilir, yh dogrula + kapsam temiz, kişi onayı; kod kapısını açan madde
6. [[Başlangıç hattı#^mot-bas-1p|MOT-BAS-1p]] Sonradan gelen ana dal: kod başladıktan sonra yeni dal eklenirse o dal için kısa hat (dal planı bitmeden o dalda kod yok)
7. [[Çekirdek#^mot-cek-2|MOT-CEK-2]] Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler
8. [[Bilgi katmanı ve görünüm#^mot-gor-2a|MOT-GOR-2a]] Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar
9. [[Bilgi katmanı ve görünüm#^mot-gor-2b|MOT-GOR-2b]] Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi
10. [[Bilgi katmanı ve görünüm#^mot-gor-2c|MOT-GOR-2c]] Grafik ekranı: eklenti dosyayı okuyup yuvarlak düğümleri ve üstten alta çizgileri çizer; yakınlaştırma, kaydırma, durum renkleri

## Kişi onayı bekliyor (kapı)

- [[Bilgi katmanı ve görünüm#^mot-gor-2f|MOT-GOR-2f]] Deneme: kişi grafiği bu depoda ve VAREZ kasasında açıp dener · kapı: kişi (el)
- [[Plan yürütücü#^mot-kos-4|MOT-KOS-4]] yh-isci alt ajan tipi: sözleşme sistem isteminde, Agent istemi yalnız paket (~600 bayt) · kapı: korunan yol (.claude/agents/yh-isci.md)
- [[Plan yürütücü#^mot-kos-13|MOT-KOS-13]] Gece dalı: kişi yokken yapılan iş ayrı bir dalda yürür, her madde ayrı commit olur, push yapılmaz; sabah kişi dalı inceleyip birleştirir · kapı: kişi (§8)
- [[Eklenti ve kurulum#^ekl-kur-1h|EKL-KUR-1h]] İki gerçek oturum `/yh` ile madde kapattı · kapı: kişi (el)
- [[VAREZ pilotu#^pil-vz-3|PIL-VZ-3]] Y7 İki hafta kullanım + §17 ölçümleri, `anlik "onay"` · kapı: kişi (el)

Biten / iptal yaprak: 61

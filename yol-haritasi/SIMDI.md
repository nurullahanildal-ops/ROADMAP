<!-- yh:uretildi bicim=1 · elle düzenleme: `yh uret` üstüne yazar -->
# Şimdi

yol-haritasi · %52 (88 / 168 yaprak) · güncellendi 2026-11-27T01:15:20+03:00

▶ **[[Plan yürütücü#^mot-kos-23a|MOT-KOS-23a]]** Ölçüm: kos kaydet madde başına araç çağrısı sayısını ve toplam girdi token'ını (input + cache okuma + cache yazma) olaya yazar; kos durum ve gece raporu gösterir · sırada
  Motor › Plan yürütücü › 23 › 23a

## Sırada

1. [[Plan yürütücü#^mot-kos-23a|MOT-KOS-23a]] Ölçüm: kos kaydet madde başına araç çağrısı sayısını ve toplam girdi token'ını (input + cache okuma + cache yazma) olaya yazar; kos durum ve gece raporu gösterir
2. [[Plan yürütücü#^mot-kos-23b|MOT-KOS-23b]] Hafif claude -p oturumu: claude_calistir --strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob ile başlatır ([kos] hafif = true varsayılan); --bare kullanılmaz (yalnız ANTHROPIC_API_KEY, abonelik girişi çalışmaz)
3. [[Plan yürütücü#^mot-kos-23c|MOT-KOS-23c]] Okuma kuralları sözleşmede: fikir / alan notu cat edilmez (yh goster); önce grep -n, sonra en çok 60 satır sed; 300 satırdan büyük dosya bütün okunmaz; test çıktısı -q | tail -20
4. [[Plan yürütücü#^mot-kos-23d|MOT-KOS-23d]] Paket bağlamı motordan: kos sonraki paketine ilgili TASARIM § özeti, kod haritasından maddenin dosyalarındaki fonksiyonların dosya:satır yerleri ve kaynak fikrin kısa özeti girer; alt ajan keşif okuması yapmaz
5. [[Plan yürütücü#^mot-kos-23f|MOT-KOS-23f]] Sıcak tekrar: sohbet içi zincirde TEKRAR geldi ve model değişmiyorsa yeni alt ajan açılmaz, SendMessage ile aynı ajana devam edilir (dosyaları yeniden okumaz); model değişiyorsa yeni ajan
6. [[Başlangıç hattı#^mot-bas-10c|MOT-BAS-10c]] Dosya yapısı: şablon çekirdeğiyle (MOT-BAS-1h) karşılaştır; gerekirse çekirdek önerisi (klasör iskeleti taslağı)
7. [[Başlangıç hattı#^mot-bas-10d|MOT-BAS-10d]] Bulgular haritaya: küçük düzeltme doğrudan madde; büyük mimari değişiklik kisi:: karar kapısı + tek turda soru (ölçüt: dokunduğu alan / çekirdek klasör)
8. [[Başlangıç hattı#^mot-bas-10e|MOT-BAS-10e]] Uçtan uca: örnek yarım projede 3 soru maddelere döner; boşluk analizi (2e) denetimden sonra (test_uctan_uca)
9. [[Bilgi katmanı ve görünüm#^mot-gor-2a|MOT-GOR-2a]] Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar
10. [[Bilgi katmanı ve görünüm#^mot-gor-2b|MOT-GOR-2b]] Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi

## Kişi kararı bekliyor

- [[Herkese açık sürüm#^yay-her-1k|YAY-HER-1k]] YAY-HER-1k kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır

## Kişi onayı bekliyor (kapı)

- [[Herkese açık sürüm#^yay-her-1a|YAY-HER-1a]] Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007) · kapı: kişi (karar)
- [[Herkese açık sürüm#^yay-her-1l|YAY-HER-1l]] Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre · kapı: kişi (karar)

## Açık sorunlar

- [[S-0018 YAY-HER-1k kişi onayı bekliyor (kapı kişi kategori]] (karar)

Biten / iptal yaprak: 93

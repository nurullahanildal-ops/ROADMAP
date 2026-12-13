---
tur: sorun
id: S-0240
madde: eko-byn-5b
sorun_turu: engel
durum: kapali
tarih: 2026-12-11
sinif: hata
kapanis: 2026-12-13
---
# S-0240 yh kos teşhis (hata): Maddenin kodu ve kendi 16 testi ilk denemenin 2. dakikasında hazırdı. Ruff ve mypy de temiz. İşçi 

- Madde: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|EKO-BYN-5b]]
- Belirti: teşhis: hata · Maddenin kodu ve kendi 16 testi ilk denemenin 2. dakikasında hazırdı. Ruff ve mypy de temiz. İşçi ise paketin verdiği "bağlı testler" listesini bekledi. Madde merkezi komut dosyasına dokunduğu için bu liste 143 dosyaya, yani neredeyse bütün takıma çıkıyor: 1494 test, 55 dakika. İki deneme de 1 saatlik süre sınırına bu yüzden takıldı. Listede hedeften bağımsız 6 kurulum testi hatası da var (kurulum testinde git clone başarısız oluyor, çıkış 128). Düzeltme ayrı bir motor maddesi ister: bağlı test listesine bir üst sınır konmalı ya da merkezi dosya için yalnız maddenin kendi testle

- Kapanış (2026-12-13, laptop dalı main ile birleştirilirken): EKO-BYN-5b main'de kapandı (3ca4fd69). Bu kaydın açtığı çözüm maddesi yalnız laptop dalındaydı ve kodu (eko-byn-9) main'de başka bir maddeye verilmiş; o madde main'e alınmadı. Laptop dalındaki hali `yedek/eko-byn-5b-birlestirme-oncesi` dalında duruyor. Belirtideki motor gözlemi (merkezi dosyaya dokunan maddede bağlı test listesinin bütün takıma çıkması) için ayrı madde açılmadı.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|EKO-BYN-5b]]
<!-- /yh:baglar -->

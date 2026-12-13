---
tur: sorun
id: S-0240
madde: eko-byn-5b
sorun_turu: engel
durum: acik
tarih: 2026-12-11
sinif: hata
cozum: eko-byn-9
---
# S-0240 yh kos teşhis (hata): Maddenin kodu ve kendi 16 testi ilk denemenin 2. dakikasında hazırdı. Ruff ve mypy de temiz. İşçi 

- Madde: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|EKO-BYN-5b]]
- Belirti: teşhis: hata · Maddenin kodu ve kendi 16 testi ilk denemenin 2. dakikasında hazırdı. Ruff ve mypy de temiz. İşçi ise paketin verdiği "bağlı testler" listesini bekledi. Madde merkezi komut dosyasına dokunduğu için bu liste 143 dosyaya, yani neredeyse bütün takıma çıkıyor: 1494 test, 55 dakika. İki deneme de 1 saatlik süre sınırına bu yüzden takıldı. Listede hedeften bağımsız 6 kurulum testi hatası da var (kurulum testinde git clone başarısız oluyor, çıkış 128). Düzeltme ayrı bir motor maddesi ister: bağlı test listesine bir üst sınır konmalı ya da merkezi dosya için yalnız maddenin kendi testle

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|EKO-BYN-5b]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-9|EKO-BYN-9]]
<!-- /yh:baglar -->

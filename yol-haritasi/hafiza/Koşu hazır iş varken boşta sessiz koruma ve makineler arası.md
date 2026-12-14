# Koşu hazır iş varken boşta: sessiz koruma ve makineler arası alan kilidi

- Tarih: 2026-12-11

## Belirti
[soylendi] Masaüstü sürücüsü canlı, sırada 45 madde, saatlerce 'bu makineye hazır iş yok' diye bekledi; laptop işleri bitirip itmişti.

## Sebep
[soylendi] 1) oto_al ağaçta harita dışı commit'siz dosya (projeler/Doublepc) görünce hiçbir şey yazmadan [] döndü, laptop dalları main'e girmedi. 2) hız 1 iken paralel_acik False, yerel 'aynı alan' kuralı makineler arasında da geçti: laptop alanda tek iş tutunca ayrık dosyalı hazır işler alınamadı. 3) 9 madde yalnız faz kapısında bekledi.

## Çözüm
[soylendi] engel_iz: korumalar sebebi koruma_engel.json + olay + kos durum'a yazar. sahiplik.uzak_cakisma: iki iş dosya bilgiliyse yalnız ortak dosya çakışır. [kos] bosta_faz_ac: iş kalmayınca faz kapısı esner. projeler/ .git/info/exclude'a alındı (taşıma bitince sil).

## Nasıl yakalanır
[soylendi] kos durum'da 'koruma' satırı; kos_ekip_bekle nedeninde 'koruma:'; kos plan --serit hızlanma 1.00x iken iki makine varsa kilit kuralına bak.

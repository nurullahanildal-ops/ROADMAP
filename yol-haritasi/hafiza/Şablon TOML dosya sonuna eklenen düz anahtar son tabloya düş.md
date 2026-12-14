# Şablon TOML: dosya sonuna eklenen düz anahtar son tabloya düşer

- Tarih: 2026-11-30

## Belirti
[soylendi] sablon.toml sonuna yazılan faktor_bolum üst düzeyde yok; son [[son_madde]] kaydının içinde çıktı

## Sebep
[soylendi] TOML'da [[tablo]] başlığından sonraki düz anahtar o tabloya aittir; dosya sonu üst düzey değildir

## Çözüm
[soylendi] Üst düzey anahtarı ilk [[...]] / [...] başlığından önce yaz; tablo dizilerini sona ekle

## Nasıl yakalanır
[soylendi] tomllib ile yükle: anahtar üst düzeyde mi, son tablonun içinde mi bak (test: assertNotIn son tabloda)

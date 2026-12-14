# Tam takım kırığı commitsiz düzeltmeden

- Tarih: 2026-12-03

## Belirti
[soylendi] Tam takım commit kopyasında test düşürüyor, çalışma ağacında aynı testler geçiyor

## Sebep
[soylendi] Commit testleri aldı, onları geçiren kod değişikliği başka oturumun commitsiz değişikliği olarak ağaçta kaldı

## Çözüm
[soylendi] Düşen testleri önce çalışma ağacında, sonra git archive HEAD kopyasında koş; ağaçta geçiyorsa kod yazma, eksik dosyaları sürücünün commitine bırak

## Nasıl yakalanır
[soylendi] git archive HEAD | tar -x ile ayrı kopyada aynı testler düşüp ağaçta geçiyor

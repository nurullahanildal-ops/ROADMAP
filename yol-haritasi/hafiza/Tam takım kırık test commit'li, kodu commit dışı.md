# Tam takım kırık: test commit'li, kodu commit dışı

- Tarih: 2026-12-03

## Belirti
[soylendi] Sürücünün tam takımı bir commit'te çok test düşürür; güncel çalışma ağacında aynı testler geçer

## Sebep
[soylendi] Biten işlerin test dosyası commit'e girmiş, karşılık gelen motor dosyaları (başka işle paylaşılan) commit dışı kalmış

## Çözüm
[soylendi] Temiz git worktree ile o SHA'da testleri koş; ağaçta geçiyorsa kod yazma, kanıtla kapat, eksik dosyaların commit'e girmesini bayrakla

## Nasıl yakalanır
[soylendi] git worktree add --detach <scratch> <sha> + PYTHONPATH=motor ile düşen modülleri koş; git status'ta değişmiş motor dosyaları

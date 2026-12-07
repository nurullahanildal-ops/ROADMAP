# Zamanlamaya bağlı test yavaş makinede kırılır

- Tarih: 2026-12-07

## Belirti
test_oto_genislik_77c masaüstünde geçti, laptop gece tam takımında her seferinde düştü (üçüncü yuva dolmadı; iş başı ek yük 8 sn > mutlak 5 sn sınırı)

## Sebep
Sahte iş sabit 1 sn uyudu; laptopta iş ağacı kurulumu bundan uzun sürdü. Ek yük sınırı makineye bağlı mutlak sayıydı

## Çözüm
Sabit uyku yerine koşul bekle (threading.Condition.wait_for, üst süreli); süre sınırını aynı makinedeki seri ölçüme bağıl yaz (ek_oto < 1.5 x ek_seri + 1)

## Nasıl yakalanır
Yeni yavaş / paralel testte time.sleep ile eşzamanlılık varsayımı ya da mutlak sn sınırı varsa: testi laptopta tek başına koştur (YH_YAVAS_TEST=1); masaüstünde geçmesi kanıt sayılmaz

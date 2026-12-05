# Yeni testte text=True alt süreç encoding'siz kalınca tam takım kırılır

- Tarih: 2026-12-05

## Belirti
tests.test_altsurec_kodlama düşer; kendi testleri yeşil olan iş tam takımda kırık çıkar

## Sebep
Yeni test dosyasındaki subprocess çağrısında text=True var, encoding yok; işçi yalnız etkilenen testleri koşar, kural testi listeye girmez

## Çözüm
Çağrıya encoding="utf-8", errors="replace" ekle

## Nasıl yakalanır
Test dosyasında subprocess yazınca tests.test_altsurec_kodlama de koş

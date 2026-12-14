# Koşu durunca CANLI.md eski kalıyor

- Tarih: 2026-12-04

## Belirti
[soylendi] Koşu DUR ile çıktı, kos_canli.json silindi ama CANLI.md 'Şimdi yürüyen' gösterdi; kişi koşu sürüyor sandı

## Sebep
[soylendi] canli_bitir ve canli_temizle yalnız JSON'a dokunuyordu, adım notu yalnız yeni maddede yazılıyordu

## Çözüm
[soylendi] Not silinmez: ilk satır '# Son yürüyen: KOD — bitti HH:MM:SS (neden)' olur; kaydet 'madde kaydedildi' yazar, sürücü çıkışı gerçek nedeni günceller; paralelde yalnız biten maddenin notu kapanır; eklenti canlı değilken 'son yürüyen' gösterir

## Nasıl yakalanır
[soylendi] Durum dosyası silinen her kapanış yolunda yan dosyaları (CANLI.md) da kapat; test: sürücü DUR ile çıkınca CANLI.md ilk satırı

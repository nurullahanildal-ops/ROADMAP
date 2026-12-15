# Gece koşusu öbür makinenin sahipliğinde çıkar, iki makine aynı zinciri süremez

- Tarih: 2026-12-06

## Belirti
[soylendi] Masaüstü EKO gece koşusu 'EKO-KSF-1a başlatılamaz: MOT-EKP-5a ile aynı dosya, başka makinede sahipli' ile çıktı; bekçi bu nedenle yeniden başlatmaz

## Sebep
[soylendi] Gece sürücüsü yalnız limitte bekliyordu; ekip sahipliği ve 'hazır madde yok' kişi kararı sayılıp koşu bitiyordu

## Çözüm
[soylendi] kos.ekip_bekler_mi + ekip_bekle: gece kipinde 5 dk bekle, yeniden seç (toplam ≤ 12 saat), seri ve paralel döngüde (04af9ba7). Koşu kapsamı için [kos] yalniz (377bcc74)

## Nasıl yakalanır
[soylendi] test_kos_ekip_bekle; olaylar.jsonl'da kos_ekip_bekle satırları

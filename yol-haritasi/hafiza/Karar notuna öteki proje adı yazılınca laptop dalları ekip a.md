# Karar notuna öteki proje adı yazılınca laptop dalları ekip al'da KIRIK görünür

- Tarih: 2026-12-09

## Belirti
[soylendi] ekip al: laptop dalı birleşik hâlde test KIRIK, düşen test_bekci.test_obur_proje_adi_yok; laptop kendi dalında testi geçiyor

## Sebep
[soylendi] Elle karar notu (K-0659) öteki proje adını içerdi; masaüstünde gizlilik.txt listesi var, laptopta yok (liste 0, test boş geçer). Hata main'deydi, laptop dalında değil

## Çözüm
[soylendi] Karar metni genelleştirildi (kişi onayı, 922e9b3a); gizlilik listesi korundu. Laptopta liste olmadığı için bekçi orada hiçbir adı yakalamaz

## Nasıl yakalanır
[soylendi] ekip al KIRIK'ta düşen testi önce main'de koş; test_bekci düşüyorsa içerik main'den gelir. Laptopta ~/.yolharitasi/gizlilik.txt var mı bak

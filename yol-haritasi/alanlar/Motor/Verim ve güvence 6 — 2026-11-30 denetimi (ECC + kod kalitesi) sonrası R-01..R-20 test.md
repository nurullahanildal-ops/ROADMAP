---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça)

- [x] **20** Kişiyi bekleme süresi [id:: mot-vrm-20] ^mot-vrm-20
  - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
  - sade:: Kişiye sorulan soruların ne kadar beklediği görünür ve ölçülür.
  - efor:: sonnet-medium
  - [x] **20a** Bekleyen sorulara yaş, cevap süresi ölçümü, test [id:: mot-vrm-20a] ^mot-vrm-20a
    - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
    - sade:: Bekleyen her sorunun kaç gündür beklediği yazılır, cevap süresi ölçülür.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: yeni soruyas.py (olay günlüğünden soru yaşı + cevap süresi ortancası), beyin.bekleyen_sorular satırına 'bekliyor: N gün' ve başlığa ortanca cevap süresi; tests/test_soru_yas.py 4 test + test_beyin 18 OK; ruff, mypy temiz
  - [x] **20b** Eski soru hatırlatması ve raporda bekleme süresi, test [id:: mot-vrm-20b] ^mot-vrm-20b
    - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
    - sade:: İki günden eski soru açılışta hatırlatılır; raporda toplam bekleme görünür.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: soruyas.bekleyenler/hatirlatma/toplam_metni; kanca açılışında 2 günden eski soru satırı (bağlam + görünen), kos.rapor_yaz başlığında toplam bekleme + en eski; tests/test_soru_hatirlat_20b.py 5 test + test_soru_yas, test_kanca, test_kos: 216 test OK; ruff ve mypy temiz

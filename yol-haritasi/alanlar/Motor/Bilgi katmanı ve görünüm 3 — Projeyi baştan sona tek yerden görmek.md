---
tur: alan
kategori: "[[Motor]]"
kod: MOT-GOR
efor: sonnet-medium
---
# Bilgi katmanı ve görünüm (3. parça)

Amaç: Projeyi baştan sona tek yerden görmek.

- [x] **5f** Görsel deneme: bu depoda iki harita üretilir, kişiye gösterilir; kişi nerede olduğumuzu ve ne kadar kaldığını haritadan söyleyebiliyorsa onay [id:: mot-gor-5f] [dependsOn:: mot-gor-5d, mot-gor-5e] ^mot-gor-5f
  - ust:: mot-gor-5
  - kabul:: kişi onayı
  - kisi:: onay
  - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde raporu]]
  - soru:: MOT-GOR-5f kişi onayı bekliyor (kapı: kişi (onay)); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: S-0022
  - karar:: K-0070
  - onay:: kişi 2026-11-27
  - kanit:: kişi: onay K-0070 (2026-11-27); dosya: yol-haritasi/Harita.canvas (24 metin kutusu, 35 ok, oran 0.48, Buradasın tek MOT-GOR-5f, %92 197/214); dosya: yol-haritasi/_durum/agac.json (yh-agac sunum aynı: %92 197/214, simdi MOT-GOR-5f); test 484/484, node agac_sinama 15/15, ruff+mypy temiz
  - sade:: İki harita kişiye gösterilir, nerede olduğumuz anlaşılıyorsa onaylanır.
- [x] **6** yh yapilanlar / tumyapilanlar sonunda cizim.agac_ac(ayar, acma) çağrısını bağla; --acma bayrağı (4f yardımcısı hazır) [id:: mot-gor-6] ^mot-gor-6
  - bulundu:: mot-gor-4f
  - kanit:: cli.py yapilanlar sonunda cizim.agac_ac(ayar, acma=a.acma) bagli (--tum dahil, --json'da stderr); test_yapilanlar harita_acilir/acma_acmaz/acma_hatasi/json_temiz; test 420/420, ruff ve mypy temiz
  - sade:: Rapor komutları bitince haritayı açma işi bağlanır, kapatma seçeneği olur.

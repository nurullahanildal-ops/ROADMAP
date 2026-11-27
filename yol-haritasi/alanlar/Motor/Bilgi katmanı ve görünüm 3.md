---
tur: alan
kategori: "[[Motor]]"
kod: MOT-GOR
efor: sonnet-medium
---
# Bilgi katmanı ve görünüm (3. parça)

- [ ] **5f** Görsel deneme: bu depoda iki harita üretilir, kişiye gösterilir; kişi nerede olduğumuzu ve ne kadar kaldığını haritadan söyleyebiliyorsa onay [id:: mot-gor-5f] [dependsOn:: mot-gor-5d, mot-gor-5e] ^mot-gor-5f
  - ust:: mot-gor-5
  - kabul:: kişi onayı
  - kisi:: onay
  - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - soru:: MOT-GOR-5f kişi onayı bekliyor (kapı: kişi (onay)); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: S-0022
  - karar:: K-0070
  - onay:: kişi 2026-11-27
- [x] **6** yh yapilanlar / tumyapilanlar sonunda cizim.agac_ac(ayar, acma) çağrısını bağla; --acma bayrağı (4f yardımcısı hazır) [id:: mot-gor-6] ^mot-gor-6
  - bulundu:: mot-gor-4f
  - kanit:: cli.py yapilanlar sonunda cizim.agac_ac(ayar, acma=a.acma) bagli (--tum dahil, --json'da stderr); test_yapilanlar harita_acilir/acma_acmaz/acma_hatasi/json_temiz; test 420/420, ruff ve mypy temiz

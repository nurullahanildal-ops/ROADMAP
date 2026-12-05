---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (23. parça)

- [!] **122** Uzak tam takım ölçümü: aynı HEAD'de yerel ve laptop süresi [id:: mot-kos-122] [dependsOn:: mot-kos-119] ^mot-kos-122
  - kabul:: MOT-KOS-119 commit'lendikten sonra: makineler.toml'da laptop için python = "py -3.14"; aynı HEAD'de yerel tam takım süresi ile [kos] tam_takim_makine = "laptop" açıkken laptop süresi (kos_tam_takim olayı) yazılır; laptopta ortam kaynaklı düşen test varsa not edilir; uzak daha yavaşsa ayar kapalı kalır. Ağ (ssh, uzak dal) gerekir; origin'e push yok.
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: .yolharitasi.toml
  - sade:: Testlerin laptopta mı ana makinede mi hızlı koştuğu ölçülüp ayar ona göre seçilsin
  - kuyruk:: sonra
  - bulundu:: mot-kos-119
  - sorun:: S-0088

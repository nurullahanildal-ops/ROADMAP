---
name: yh-kur
description: Yol haritası motorunu (yh) başka bir projeye kurmak için. Kişi bu deponun linkini verip "projeme kur" dediğinde ya da yarım kalmış bir projeye yol haritası istendiğinde kullan. Önce salt okuma keşif, sonra kişinin onayladığı kurulum planı.
---

# yh-kur — "projeme kur"

Komut: `py -3.12 <bu skill'in iki üst klasörü>/yh.py …`

1. **Keşif (salt okuma):** `yh kur --kesif <proje yolu>`. Projeye hiçbir dosya yazılmaz, proje kodu / testleri çalışmaz, ağ yok;
   önbellek `~/.yolharitasi/onbellek/<proje>/`. Bu tek istisnada projenin CLAUDE.md / AGENTS.md kurallarını bir kez oku.
2. **Kurulum planı** ("planın planı", önce sohbette göster; kaydetmeyi ayrıca sor):
   1. amaç cümlesi (kişiye doğrulat);
   2. kasa yeri, şablon (`yazilim | donanim-3b | arastirma | icerik`), kategori ve kilometre taşı taslağı;
   3. kaynak tablosu: kaynak → bağdaştırıcı → tahmini madde sayısı (biten iş alan başına tek satır);
   4. var olan takipçiyle ilişki (yerine geçmez; içe aktarılır ya da yan yana);
   5. `.yolharitasi.toml` taslağı, korunan yollar, bitti tanımı (bulunan test / lint komutları), `[arastirma] ag`;
   6. CLAUDE.md farkı (`yh uyarla`) ve çift kural taraması (`yh saglik --cift`);
   7. adımlar: her biri geri alınabilir, ayrı onaylı, geri alma yolu yazılı;
   8. en çok 5 soru, seçenekli ve önerili.
3. **Onaydan sonra:** `yh init` → içe aktarma → `yh kapsam` boş → `yh anlik kurulum` → `yh uret` → `yh devir`.
4. **Yarım proje:** açık dallar ve commit'lenmemiş işler `[/]` maddelere bağlanır; ilk kart kaldığımız yerden başlar.
5. **Taban:** `yh taban --onay` testleri bir kez çalıştırır; yalnız kişinin onayıyla.

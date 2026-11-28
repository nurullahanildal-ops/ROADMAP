---
name: yh-kur
description: Yol haritası motorunu (yh) başka bir projeye kurmak için. Kişi bu deponun linkini verip "projeme kur" dediğinde ya da yarım kalmış bir projeye yol haritası istendiğinde kullan. Önce salt okuma keşif, sonra kişinin onayladığı kurulum planı.
---

# yh-kur — "projeme kur"

Komut: `python3 <bu skill'in iki üst klasörü>/yh.py …` (Windows: `py -3`)

1. **Keşif (salt okuma):** `yh kur --kesif <proje yolu>`. Projeye hiçbir dosya yazılmaz, proje kodu / testleri çalışmaz, ağ yok;
   önbellek `~/.yolharitasi/onbellek/<proje>/`. Bu tek istisnada projenin CLAUDE.md / AGENTS.md kurallarını bir kez oku.
   Yarım projede `yh kur --kesif --yarim <yol>`: + son commit, açık dallar, commit'lenmemiş iş, STATE / JOURNAL defterleri,
   anlık görüntü (MOT-BAS-2a) + amaç adayı ve sapma sayıları (MOT-BAS-2b).
2. **Kurulum planı** ("planın planı", önce sohbette göster; kaydetmeyi ayrıca sor):
   1. amaç cümlesi (kişiye doğrulat);
   2. kasa yeri, şablon (`yazilim | donanim-3b`; keşifteki **Şablon önerisi** satırı: 3B dosya + bpy / trimesh / cadquery
      kullanan kod çoğunluktaysa `donanim-3b`), kategori ve kilometre taşı taslağı;
   3. kaynak tablosu: kaynak → bağdaştırıcı → tahmini madde sayısı (biten iş alan başına tek satır);
   4. var olan takipçiyle ilişki (yerine geçmez; içe aktarılır ya da yan yana);
   5. `.yolharitasi.toml` taslağı, korunan yollar, bitti tanımı (bulunan test / lint komutları), `[arastirma] ag`;
   6. CLAUDE.md farkı (`yh uyarla`) ve çift kural taraması (`yh saglik --cift`);
   7. adımlar: her biri geri alınabilir, ayrı onaylı, geri alma yolu yazılı;
   8. en çok 5 soru, seçenekli ve önerili.
3. **Onaydan sonra:** `yh init` (`--sablon` verilmezse klasörden seçer) → içe aktarma → `yh kapsam` boş → `yh anlik kurulum` → `yh uret` → `yh devir`. `yh init`
   `<harita>/hafiza/` (ders klasörü, `00_INDEX.md`) açar ve ayara `[baglayicilar] hafiza` yazar; var olan klasöre dokunmaz,
   var olan ayara yalnız eksik satırı ekler (planın 7. maddesinde bu adım ayrıca yazılır).
   Plan yürütücü: `/yh-kos` kullanıcı düzeyinde varsa (`kur_kullanici.py`) projeye bir şey yazılmaz. Proje bazlı istenirse
   (kişi onayı; `.claude/` korunan yol) depodaki `commands/yh-kos.md` projenin `.claude/commands/` klasörüne kopyalanır; var olan
   dosyaya dokunulmaz.
   Ağaç görünümü eklentisi (Obsidian isteğe bağlı, K-0071; varsayılan kurulumda yok, yeni özellik almaz): `yh kur --eklenti` ne yazılacağını gösterir; kişi onaylarsa `yh kur --eklenti --onay`
   `eklenti/yh-agac` dosyalarını `<kasa>/.obsidian/plugins/yh-agac/` altına kopyalar. Var olan dosyaya dokunmaz, ikinci
   kurulum boştur; eklentiyi Obsidian'da açmak kişinin işidir.
4. **Yarım proje:** açık dallar ve commit'lenmemiş işler `[/]` maddelere bağlanır; ilk kart kaldığımız yerden başlar.
5. **Taban:** `yh yarim taban` çalışacak komutları gösterir; kişi onaylarsa `yh yarim taban --onay --uygula --dugum <ID>`
   build + test + lint + tip bir kez çalışır, kırmızılar ilk sorun kayıtları olur (MOT-BAS-2c). Yeniden: `--yeniden`.
6. **Boşluk:** ağaç ve denetimden sonra `yh yarim bosluk` hat aşamalarını var olanla karşılaştırır; yalnız kişi gereken
   eksikler `yh yarim bosluk --sor --dugum <ID>` ile tek turda sorulur, çelişkide varsayılan mevcut (MOT-BAS-2e).
7. **Ayıklama:** `yh yarim ayikla` açık dal / commit'lenmemiş iş / TODO / yarım madde için bitir · dondur · at önerir;
   `--uygula --dugum <ID>` borçları sorun yapar (bloklamaz) ve listeyi tek soruda sorar, `--onay` cevabı uygular (MOT-BAS-2f).
8. **Yeni sıra:** `yh yarim sira` önce kırık (P0), sonra en çok iş açan yarım (P1), en son yeni dal (P3) sırasını gösterir;
   `--uygula --dugum <ID>` yalnız önceliksiz maddeye yazar, kişinin önceliğine dokunmaz (MOT-BAS-2g).

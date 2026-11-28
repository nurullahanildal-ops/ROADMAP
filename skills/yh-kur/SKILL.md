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
4. **Yarım proje:** açık dallar ve commit'lenmemiş işler `[/]` maddelere bağlanır; ilk kart kaldığımız yerden başlar.
5. **Yarım hat sırası** (tek kaynak: motor `yarim.SIRA`; test eşler, MOT-BAS-24). Her adım öncekinin çıktısını ister, sırayı atlama:
   1. **Keşif** `yh kur --kesif --yarim <yol>` (MOT-BAS-2a, salt okuma).
   2. **Amaç** `yh yarim amac --sor --tur --dugum <ID>`: amaç adayı; kişi doğrulaması onay turuna ertelenir (MOT-BAS-2b).
   3. **Ağaç** `yh yarim agac --uygula`: koddan alan ve madde (MOT-BAS-2d).
   4. **Taban** `yh yarim taban --tur --uygula --dugum <ID>`: ağaçtan sonra, çünkü alan düğümü ister; build + test + lint +
      tip kişi onayından (onay turu) sonra bir kez çalışır, kırmızılar ilk sorun kayıtları olur; yeniden: `--yeniden` (MOT-BAS-2c).
   5. **Mimari** `yh yarim mimari`: amaç ↔ mimari, `--fikir` kart (MOT-BAS-10a).
   6. **Backend** `yh yarim backend` (MOT-BAS-10b).
   7. **Yapı** `yh yarim yapi`: dosya yapısı (MOT-BAS-10c).
   8. **Bulgular** `yh yarim bulgular --uygula --tur --dugum <ID>`: denetim bulguları haritaya (MOT-BAS-10d).
   9. **Sorgu tarama** `yh sorgula tara --tur`: motor taraması + yarım modu, kişi `/yh-sorgula` yazmaz (MOT-SRG-1b).
   10. **Sorgu paketi** `yh sorgula paket --ajan --tur`: ajan istemi `_durum/sorgu_paket.md` (MOT-SRG-1c).
   11. **Sorgu bulguları** `yh sorgula bulgu --tur`: istemi yanıtla, JSON çıktıyı `_durum/sorgu_ajan.md`ye yaz; kanıtsız
       bulgu düşer (MOT-BAS-26d).
   12. **Sorgu düzeltmesi** `yh sorgula uygula --tur --dugum <ID>`: mekanik yama; anlam soruları onay turuna, açık KRİTİK
       varken kod kapısı kapalı (MOT-SRG-1e).
   13. **Araç denetimi** `yh arac denetle --tur --dugum <ID>`: projenin araçları (eklenti, MCP) kendi yazısında anılıyor mu; kapat /
       koru / ekle önerisi, kapatma onay turunda sorulur, onaysız ayara yazılmaz (MOT-BAS-26e).
   14. **Boşluk** `yh yarim bosluk --sor --tur --dugum <ID>`: hat aşamalarını var olanla karşılaştırır; yalnız kişi gereken
       eksikler sorulur, çelişkide varsayılan mevcut (MOT-BAS-2e).
   15. **Ayıklama** `yh yarim ayikla --uygula --tur --dugum <ID>`: açık dal / commit'lenmemiş iş / TODO / yarım madde için
       bitir · dondur · at önerir, borçlar sorun olur, liste onay turunda sorulur (MOT-BAS-2f).
   16. **Yeni sıra** `yh yarim sira --uygula --dugum <ID>`: önce kırık (P0), sonra en çok iş açan yarım (P1), en son yeni dal (P3);
       kişinin önceliğine dokunmaz (MOT-BAS-2g).
   17. **Onay turu** `yh yarim tur --dugum <ID>`: `--tur` ile ertelenen kişi onaylarının hepsi (amaç, taban komutları, bulgular,
       sorgu, boşluk, ayıklama, araç) tek soruda; cevapsızken kod kapısı kapalı, cevap gelince zincir sürer (MOT-BAS-26c).
   18. **Kod kapısı** `yh hat durum`: dal başına kod kapısı (MOT-BAS-2h).

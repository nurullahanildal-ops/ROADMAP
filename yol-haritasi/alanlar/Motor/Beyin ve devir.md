---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BEY
---
# Beyin ve devir

Amaç: sorgulama beyni, devir kartı, dosya yeri ve fikir hattı (§8–§10, §21; Y2).

- [x] **1** Y2 Beyin + devir + dosya + fikir hattı [id:: mot-bey-1] [dependsOn:: mot-cek-1] ^mot-bey-1
  - kabul:: §16 Y2 kabul sütunu
  - [x] **1a** `yh sor`: 13 niyet (nedir / nasil Y3, etki Y4) [id:: mot-bey-1a] ^mot-bey-1a
    - kabul:: her niyet için test
    - kanit:: test 81/81; test_beyin (13 niyet + serbest metin)
  - [x] **1b** Soru süzgeci + karar notları (otonom_kapsam / her_zaman_sor) [id:: mot-bey-1b] ^mot-bey-1b
    - kabul:: süzgeç kuralları test
    - kanit:: test 81/81; test_suzgec (CEVAP / OTONOM / SOR, cevap)
  - [x] **1c** Küçük / yapısal yeniden planlama (`planlar/<ID>-yeniden-<tarih>.md`, `yh uygula`) [id:: mot-bey-1c] ^mot-bey-1c
    - kanit:: test 81/81; test_suzgec.YenidenTesti
  - [x] **1d** `yh devir` kartı + karar kuralları (§9), `_durum/devir.md` [id:: mot-bey-1d] ^mot-bey-1d
    - kabul:: kart Y1'deki gerçek olaylardan üretilir; her kural test
    - kanit:: test 81/81; test_devir (kurallar + gerçek Y1 olayları)
  - [x] **1e** `yer` / `yayinla` + katalog (yerleşik) + ikinci proje adaptörü arayüzü (§10) [id:: mot-bey-1e] ^mot-bey-1e
    - kanit:: test 81/81; test_fikir.DosyaTesti (yer / yayinla / katalog)
  - [x] **1f** `plan` / `karar` / `rapor` bilgi dosyaları [id:: mot-bey-1f] ^mot-bey-1f
    - kanit:: test 81/81; test_fikir.DosyaTesti.test_plan_rapor
  - [x] **1g** Fikir hattı (§21): kart, merdiven alanları, `dogrula` + GitHub doğrulaması, `yerlestir` [id:: mot-bey-1g] ^mot-bey-1g
    - kabul:: uydurma depo adı dogrula'da yakalanır
    - kanit:: test 81/81; test_fikir (aşamalar, uydurma depo, yerleştirme)
- [x] **2** Ürün hafızası: dersler depo içinde, BEYİN isteğe bağlı (F-0002) [id:: mot-bey-2] ^mot-bey-2
  - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
  - [x] **2a** `ders_baglari` / `sor benzer`: `[baglayicilar] hafiza` ve `beyin` proje köküne göre çözülür; hafiza dizini `sor benzer`'e girer (test) [id:: mot-bey-2a] ^mot-bey-2a
    - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
    - kanit:: test 136/136; ruff + mypy temiz; test_cizim.test_hafiza_goreli_yol_ve_benzer; commit yok (kişi onayı bekliyor)
  - [x] **2b** `yh ders ekle` (BEYİN'siz): not + `00_INDEX.md` satırı, LF; BEYİN'e yazmaz (K-0012) (test) [id:: mot-bey-2b] ^mot-bey-2b
    - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
    - kanit:: test 137/137; ruff + mypy temiz; test_cizim.test_ders_ekle_beyinsiz (LF, dizin satırı, BEYIN'e yazmaz); commit yok
  - [x] **2c** Bu depoya `[baglayicilar] hafiza` + ilk dersler: heredoc ters bölü yarılanması, Write CRLF, `--kanit "dosya: …"` yolu, ikinci projenin R-109 tuzakları, süzgeç `--konu fikir` [id:: mot-bey-2c] ^mot-bey-2c
    - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
    - kanit:: test 137/137; ders bağı 4; dosya: yol-haritasi/hafiza/00_INDEX.md; 5 ders LF, hafiza ayarı .yolharitasi.toml'da
  - [x] **2d** `yh-kur`: her projede `hafiza/` + ayar satırı; var olan klasöre dokunmaz (test) [id:: mot-bey-2d] ^mot-bey-2d
    - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
    - kanit:: test 140/140; ruff + mypy temiz; test_dogrula.InitTesti (yeni kurulum hafiza + 00_INDEX + ders yaz, var olan ayara satır, var olan klasöre dokunmaz, baglayicisiz ayara bölüm); commit yok
  - [x] **2e** TASARIM §21 + ders bağları satırı güncellenir; CLAUDE.md hafıza kuralı farkı kişiye (onaya) [id:: mot-bey-2e] ^mot-bey-2e
    - kaynak:: [[F-0002 Ürün hafızası dersler depo içinde, BEYİN isteğe ba]]
    - soru:: Depo CLAUDE.md'ye hafıza kuralı satırı eklensin mi: 'Hafıza: dersler yol-haritasi/hafiza/ (yh ders ekle); BEYİN yalnız okunur, yazılmaz (K-0012). Hata çözülünce ya da yöntem oturunca ders yazılır.'
    - secenek:: ekle
    - secenek:: ekleme
    - oneri:: ekle
    - karar:: [[K-0016 Depo CLAUDE.md'ye hafıza kuralı satırı eklensin mi]]
    - kanit:: test 140/140; dosya: CLAUDE.md (Hafıza satırı, LF); TASARIM §3 ayar + §7 + §14 + §23 ders bağları satırı; kişi: ekle (K-0016); commit yok
- [x] **3** test_devir.test_kendi_haritasi gerçek olay günlüğüne bağlı: son Biten kanıtı 'test|commit|ölçüm|kişi' ile başlamazsa kırılır (YAY-HER-2i 'motor/…' kanıtı kırdı); kanıt sınıfından denetle [id:: mot-bey-3] ^mot-bey-3
  - dosyalar:: tests/test_devir.py
  - bulundu:: [[Herkese açık sürüm 2#^yay-her-2a|YAY-HER-2a]]
  - kanit:: test 378/378 tam takım OK; ruff temiz; test_kendi_haritasi kanıt sınıfına değil son bitti kaydının kanıt metnine bağlandı
- [ ] **4** Fikir süreci: plan mode'da araştır, sor, onaydan sonra dallara ve maddelere böl (F-0007) [id:: mot-bey-4] ^mot-bey-4
  - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
  - [x] **4a** /yh-fikir plan mode'a girer: benzer, merdiven ve soru turu salt okuma; yazım onaydan sonra (commands/yh-fikir.md, reference/fikir.md, TASARIM §21) [id:: mot-bey-4a] ^mot-bey-4a
    - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
    - kanit:: test: tests.test_eklenti + tests.test_fikir 30 test OK; commands/yh-fikir.md plan mode akışı, reference/fikir.md ve TASARIM §21.1 güncellendi
  - [ ] **4b** Çok işli not bölünür: her iş ayrı fikir ya da var olan maddeye ek; bölme kişiye tek soru [id:: mot-bey-4b] ^mot-bey-4b
    - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
  - [ ] **4c** Yapı taslağı zorunlu: alan › madde › alt madde; fikir dogrula alt maddesiz taslağı reddeder (test) [id:: mot-bey-4c] ^mot-bey-4c
    - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
  - [ ] **4d** Araştırmadan sonra son soru turu: bulgular seçenek olur (kullan / uyarla / kendimiz), en çok 4 soru [id:: mot-bey-4d] ^mot-bey-4d
    - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
  - [ ] **4e** Görünürlük: yh sor fikirler yerleştiği maddeleri ve ilerlemeyi (k/n bitti) basar; /yh-fikir sonu da (test) [id:: mot-bey-4e] ^mot-bey-4e
    - kaynak:: [[F-0007 Fikir süreci plan mode'da araştır, sor, dallara bö]]
- [ ] **5** test_devir.test_kendi_haritasi kırmızı: MOT-GOR-2g kanıtı 'kanıt test|commit|ölçüm|kişi' biçiminde değil (gerçek olay günlüğü) [id:: mot-bey-5] ^mot-bey-5
  - bulundu:: [[Herkese açık sürüm 3#^yay-her-3|YAY-HER-3]]

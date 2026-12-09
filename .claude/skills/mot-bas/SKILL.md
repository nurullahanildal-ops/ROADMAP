---
name: mot-bas
description: >
  yol-haritasi deposunda `MOT-BAS-NN` kodlu paket geldiğinde kullanılacak rehber: başlangıç hattı motor işlerinde
  yer bulma tablosu, madde türüne göre yol, soru soran kod, test ve kanıt kuralları. Yalnız paket kodu `MOT-BAS-`
  ile başlıyorsa devreye girer; başka paket kodlu işlerde, aynı kodlara dokunsalar da yüklenmez.
---

# mot-bas: başlangıç hattı motor işleri

Başlangıç hattı (F-0001, TASARIM §25): kod yazılmadan önceki her adımı sırayla soran motor. Kişi onu `yh hat …` ve
`yh yarim …` ile kullanır; MOT-BAS maddesi bu motoru ya da onun belgesini değiştirir. Bu rehberin amacı keşfi ve
jetonu kısaltmak: nereye bakılacağı, madde türüne göre yol, test ve kanıt tuzakları.

## 1. Yer bul (keşif yerine)

Tabloda yeri olan konu için depoyu taramaya başlama; doğrudan o dosyada `grep -n "def \|^class "` ile işlevi bul.

| Konu | Kod | Örnek test |
|---|---|---|
| Aşama sırası, onay turu, kod kapısı, paket `skill:` satırı | `motor/yolharitasi/hat.py` (~3000 satır) | `tests/test_hat*.py` |
| Aşama listesi | şablonun `[[asama]]` tablosu (`ayar.py` `sablon_oku`); koda sabit yazılmaz, son aşama `kapanis` | `test_hat.py` |
| Planlar aşaması / fazlı prompt | `hat_plan.py` / `faz.py` | `test_hat_plan.py`, `test_faz.py` |
| Şerit simülasyonu (dal başına ajan) | `serit.py` | `test_serit.py` |
| Dosya tahmini, plan isabeti | `dosya_tahmin.py` | `test_dosya_tahmin_68a.py` |
| Fikir yerleştirme | `fikir.py` | `test_fikir*.py` |
| Yarım proje hattı | `yarim.py` (`SIRA`), `yarim_hepsi.py`, `zincir.py` (`_durum/yarim.json`), `bak`, `amac`, `taban`, `bosluk`, `ayikla`, `yenisira`, `mimari`, `yapi` | `test_yarim_sira.py` |
| Araç denetimi (kanca, MCP, skill, ajan) | `arac_sinyal.py`, `arac_envanter.py`, `arac_karar.py`, `arac_uygula.py` | `test_arac_sinyal_71a.py` |
| Komut yüzeyi | `cli.py` (~2400 satır; `grep -n "hat\b\|yarim"`) | maddenin kendi testi |

Kişiye görünen talimat (aşama aşama ne sorulur) kodda değil `skills/yh/reference/hat.md`'dedir. Bütününü okuma:
`yh hat bolum <aşama>` yalnız o bölümü verir. Tasarım: `docs/TASARIM.md` §25 (hat), §22 (yarım proje), §21 (fikir hattı);
önce `grep -n "^## 25" docs/TASARIM.md`, sonra yalnız gereken alt başlık. Paketteki `bağlam` satırı yetiyorsa TASARIM'ı hiç açma.

## 2. Madde türüne göre yol

- **Aşama / özellik** (ör. "Maddeler aşamasında dosya kapısı", "Şerit simülasyonu"): `kabul:` satırı tek ölçüttür.
  Davranış koda girer, kişiye görünen değişiklik (yeni soru, yeni çıktı satırı) hat.md'nin ilgili bölümüne de girer;
  bazı maddeler yalnız hat.md'yi değiştirir ve testi o bölümün metnini denetler (ör. 75a: "tur başına en çok 4 soru").
- **Komut bağlantısı** ("… için yh komutu (cli bağlantısı)"): yalnız `cli.py`; iş mantığı modülde kalır, cli onu çağırır.
- **Sorgu düzeltmesi: …**: denetim bulgusudur. Önce bulguyu yeniden gör (`yh goster` ile kaynak madde). Bulgu yalnız
  metinse (yanıltıcı sade özet) kod değişmez: `yh sade yaz <ID> "…"`, `yh dogrula` 0 hata, kanıt `dosya: <not yolu>`.
  Kod bulgusuysa düzelt ve aynı bulgunun dönmediğini testle göster.
- **Önlem: <ders adı>**: ders `yol-haritasi/hafiza/<ad>.md`'dedir; "Nasıl yakalanır" satırı önlemin tarifidir. Önlem
  koda koruma ya da regresyon testi olarak girer; kanıt `test N/N` + yeni test dosyası.
- **Çözüm: …**: bir sorundan doğar (`sorun::` alanı). Seçilen seçenek `karar::` alanındadır; onu yap, yeniden sorma.

## 3. Soru soran kod

Hat "sorarak" kurulur; soru üreten kod yazarken:
- Seçenekler sorunun gerçek cevaplarıdır, öneri gerekçelidir; kalıp "Şimdi yap / Bekle" yazma.
- Soru `suzgec.suz(...)` üzerinden geçer: kişinin önceki kararı aynı soruyu ikinci kez sordurmaz.
- Tur başına en çok 4 soru; kalanı sonraki tura kalır.

## 4. Test

- Yeni dosya aç: `tests/test_<modül>_<kod>.py` (ör. `test_hat_amac_kisit_75a.py`). İşçi var olan test dosyasına yazmaz
  (yazma sınırı ihlali, madde kapanmaz). Geçici kasa için `tests/ornek.py` içindeki `KasaTesti`.
- Koşulan: kendi test dosyan + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra paketteki lint ve tip
  komutu. Tam takımı işçi koşmaz; sürücü ayrı kopyada koşar.
- Tuzaklar (dersler, aynısına ikinci kez düşme):
  - Miras alınan test sınıfına eklenen test alt sınıfta da koşar: yeni testi ayrı sınıfa koy.
  - Mock'lanan modül özniteliği korumayı deler: tarayıcı / dış süreç açan yolu testte en alt katmandan kapat.
  - Paralel iş ağacında ana kök denetimi işi görmez: "şimdiki ağaç" farkına bakan denetim için gerçek git ile uçtan uca test.
- Testler tarayıcı sekmesi açmaz, gerçek `yol-haritasi/` kasasına yazmaz.

## 5. Kanıt (`yh bitti`)

Tanınan biçimler: `test N/N` (iki sayı eşit), `dosya: <var olan yol>`, depoda olan commit SHA, `ölçüm … <sayı>`, `kişi: …`.

- "testler geçti", "yeşil" tanınmaz; sayı yaz.
- Dokunduğun modülün testinde önceden kırık test varsa `yh kos onceki-test` ile önceden var olduğunu göster, kanıta
  yalnız maddenin kendi testini yaz.
- Harf ve rakam karışık 7+ karakterlik onaltılık sözcük commit SHA sayılır ve depoda aranır; bulunmazsa ret. Kanıta
  rastgele kısaltma, karma, kimlik koyma.
- Örnek: `yh bitti MOT-BAS-120 --kanit "test 6/6 · dosya: tests/test_hat_kapi_120.py · ruff temiz"`

## 6. Kapanmadan önce

`kabul:` maddesinin her parçası karşılandı mı; karşılanmayan varsa yarım diye yaz, kapatma.

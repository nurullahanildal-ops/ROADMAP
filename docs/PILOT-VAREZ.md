# Köken ve VAREZ pilotu (R-109)

Bu dosya, VAREZ'deki `docs/plans/R-109-yol-haritasi-otomasyonu.md`'den 2026-11-26'da buraya taşındı (kişi isteği: ana plan motor
deposunda dursun). Tasarımın tek kaynağı yine `docs/TASARIM.md`; burada yalnız köken istek, VAREZ ölçümleri, VAREZ'e düşen adımlar
ve kurulum promptu var. VAREZ tarafında yalnız işaretçi ve defter (`docs/PROGRESS.md` R-109) kaldı.

## Köken istek (kişi, 2026-11-26, üç adımda)

1. Node ses yolunun taşınması ve `docs/plans/` içindeki bütün planlar tek yol haritasında toplansın. Yapı: kategori › başlık › 1 /
   1a. İş sırasıyla ilerlesin; sorun çıkınca sorun kaydedilsin ve sıra yeniden kurulsun. Obsidian'da görünsün. Otomasyon haritanın
   tamamını okumadan, bağlı notlar üzerinden ilerlesin.
2. Sistem her projede kullanılabilecek bir skill olsun, ilk pilot VAREZ.
3. Dosya düzeni (R-104) skill'e girsin, karar tek yerden çıksın. GitHub araştırması yapılsın. "En son nerede kaldık?" gibi
   soruları kayıtlardan cevaplayan ve doğru soruyu soran bir sorgulama beyni olsun. Sonraki oturum kararı da skill'den gelsin.
   Kişinin çabası en az olsun, proje baştan sona görünsün.

Sonradan eklenen (kişi, 2026-11-26): yh her projeye kurulabilir bir GitHub Claude skill'i olacak; bu yüzden kendi hafızası ve kendi
ilerleme haritası olmalı, kendi yol haritasını kendisi çıkarmış olmalı (harita: `yol-haritasi/`, hafıza: MOT-BEY-2c).

**Kararlar:** TASARIM §19 (motor ayrı depo; süzgeç kapsamlı otonom; CLAUDE.md ↔ skill ortak çalışır ve çift okuma olmaz; öteki 7
öneri kabul).

## VAREZ ölçümleri (2026-11-26)

- **"Sıradaki iş" sekiz yerde:** FINAL_ROADMAP 5278 satır, PHASE_STATE donuk (PHASE-59), 45 plan 736 KB, PROGRESS, R-091 F0–F9,
  R-103, operatör, dev-inbox.
- **Oturum açılışında okunan:** CLAUDE.md 13 802 B + genel CLAUDE.md 2 999 B + MEMORY.md 14 883 B + `progress_open` 8 360 B ≈ **40 KB**.
  Hedef ≤ 25 KB (TASARIM §17). Y6 sonrası: 23,4 KB (K-0002).

## VAREZ'e düşen adımlar (TASARIM §16)

| Adım | İş | Not | Durum |
|---|---|---|---|
| Y5 | `.yolharitasi.toml` + `yh init` (kasa `docs/`) + içe aktarma (v2.3: her şey sıraya girer) | Önce pilot alanları ayrıntılı: Node (Jarvis) ses yolunun ağ geçidine taşınması envanteri (`apps/jarvis/server/src` modülleri: taşı / baştan yaz / at), R-108 açıkları (7c-b sonrası, 2e-b gölge, 9 alkış, ses kaydı), R-102 V5c "eski arayüzden taşınacaklar" madde 13 (mikrofon) ve ilgili maddeler. 7-soğuk (açılışta ses motorlarını ağ geçidinde ısıtma) `[?]` olarak girer, onay bekliyor. Ardından kalan her şey: 45 plan, PROGRESS (açık / CANLI / KOD-ADAY / KİŞİYE SORULACAK), F0–F9, R-103, FINAL_ROADMAP (havuz), dev-inbox, operatör SORULAR; `yh kapsam` boş | bitti: 313 madde, kapsam boş |
| Y6 | CLAUDE.md ↔ skill uyarlaması | §2b, §2d, §2f ve §4'ün ilgili kısmı skill'e taşınır; CLAUDE.md farkı kişiye gösterilir; açılış yeniden ölçülür | bitti: CLAUDE.md 13,8 → 4,3 KB (K-0002) |
| Y7 | Kullanım + ölçüm | ilk 30 madde kişiyle, `anlik "onay"`, iki hafta, TASARIM §17 ölçütleri | açık: PIL-VZ-3 |

Y1–Y4 motor deposunda yapılır; VAREZ'e o sırada yazılmaz.

**Fikir hattı ve "projeme kur" (kişi isteği 2026-11-26, TASARIM §21–§22).** VAREZ'e düşenler:
- `.yolharitasi.toml`'a `[arastirma] ag = "izinli"` (VAREZ CLAUDE.md §10). `[tersine]` ayarına kurulu REA ve Ghidra 12.1 yazılır.
  Her inceleme yine kişiye sorulur.
- İç tarama kaynakları: BEYİN `Araclar/`, R-096 (Torvis), R-097 (FatihMakes), R-103 envanter. Aynı araştırma yeniden yapılmaz.
- DEV-NNNN ("kendini geliştir") fikir hattına bağlanır: Y8, ayrı onay (sesli geliştirme döngüsünün davranışı değişir).
- Keşif (`yh kur --kesif`) Y4'te ilk kez VAREZ'de salt okuma çalışır; VAREZ hem pilot hem keşif sınavıdır.

## Geçmiş

- VAREZ'deki pilot kaydının v1'i (2026-11-26 öğle–akşam, §1–§16) tasarımın tamamını orada tutuyordu. Sona eklenen bölümler
  eskileriyle çelişti (`bag::` / Tasks biçimi, SIRA / ROADMAP üretimi, iki Y tablosu). Tasarım tek belgeye toplanıp bu depoya
  taşındı (v1 → v2 farkı: TASARIM §20).
- 2026-11-26 akşam: köken istek, ölçümler ve kurulum promptu da VAREZ'den buraya taşındı (bu dosya).

## Kurulum promptu (tarihsel; Y4'ten sonra yerine `/yh`)

Tek kurulum promptu (TASARIM §24). Y1–Y6 bu promptla yapıldı. Eklenti kurulduğundan beri yalnız `/yh` yazılır; bu depo için
bu depoyu açan VS Code penceresinde `/yh`.

```
R-109 kurulum — yol haritası yeteneğini (yh) yaz ve VAREZ'e kur. Kaldığın yerden devam et.

Oku, yalnız bunları:
1. C:\Projeler\yol-haritasi\CLAUDE.md
2. C:\Projeler\yol-haritasi\docs\TASARIM.md §2, §16, §19, §24. Adımın bölümünü o adıma gelince aç:
   Y1 §3–§7 + §23.2 + §23.5 · Y2 §8–§10 + §21 · Y3 §11 + §23.1 · Y4 §12 + §22 · Y5 §13 + §17 · Y6 §12.
3. Motorun kendi haritası C:\Projeler\yol-haritasi\yol-haritasi\ varsa hangi adımın bittiğine bak, oradan sür; yoksa Y1'den başla.

Yap: §24 sırasıyla Y1 → Y6. Her adım bitince: testler; motor haritasında maddeyi kanıtla kapat; VAREZ docs/PROGRESS.md
R-109 satırını işaretle; TASARIM §9 biçiminde kısa kart; bağlam izin veriyorsa durmadan sonraki adıma geç.
Y5 içe aktarma: önce Node (Jarvis) ses yolu taşıma + R-108 açıkları + R-102 mikrofon, sonra docs/plans, PROGRESS, F0–F9,
R-103, FINAL_ROADMAP (havuz), dev-inbox, operatör SORULAR. Her şey sıraya girsin, `yh kapsam` boş kalsın.
Görünüm: Roadmap.md içindekiler gibi (çizili = bitti, -- = yarım, ★ = yeni, ▶ = şimdi), Harita.canvas soy ağacı (§11).
Yalnız şu noktalarda dur, bana seçenekli ve önerili sor: eklenti kurulumu (komutları ben yazarım), Obsidian'da kasa açma,
ilk 30 maddenin sırası, CLAUDE.md farkı, commit.
Sınır: push, ağdan indirme / paket kurulumu, CORE_PATHS, .env, silme bana sorulur. Motor yalnız standart Python kitaplığı.
Kabul: §16 Y1–Y6 kabul sütunları ve §24.3.
Oturum biterse son kartın "Yaz" satırı: bu prompt (Y4'ten sonra /yh).
```

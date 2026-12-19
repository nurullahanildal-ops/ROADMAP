---
name: yh
description: Yol haritası (yh). Projede `.yolharitasi.toml` varsa sıradaki iş, kaldığımız yer ("nerede kaldık?"), sorun / engel, kişiye soru, yanlış karar / yanıltıcı belge sorgusu ("kararı sorgula"), ters giden konu teşhisi ("neden hep yavaş", "aynı hata tekrar"; /yh-soru), yeni fikir ("şunu ekleyelim"), dosya yeri ve oturum sonu SONRAKİ ADIM kartı için kullan. /yh komutu bunu çağırır.
---

# yh — yol haritası

Komut: `python3 <bu skill'in iki üst klasörü>/yh.py <komut>` (Windows: `py -3`) (aşağıda kısaca `yh`). Cevabı kod bulur; notları sen ayrıştırma.

## Kurallar

1. Oturum açılışında önce `yh kur --tespit --json` ile harita/plan/amaç durumunu kontrol et; eksikse proje türüne (yeni/yarım) göre amaç sorularını sorup `yh kur --otomatik --amac "…" --onay` ile amaca göre kur. Hazırsa `yh sor kaldigimiz_yer` (≤ 1 KB) ile kaldığımız yeri tek satırla söyle.
2. Yarım iş varsa onu sürdür; yoksa `yh basla` (imleç). Oturum başına tek `[/]`; başka oturumun işi ya da onunla aynı alan / dosya
   reddedilir, sahibi kapanınca devralınır (`--devral`: kişi söylerse).
3. Model (K-0024): `yh kos yurut <ID> --oturum <bu sohbetin modeli>`. `bu sohbet` → burada yap; `alt ajan` → o model +
   eforla alt ajan (`/yh-kos` döngüsü, `reference/kos.md`). Ayrı model komutu yok.
   Maddeyi `yh goster <ID>` ile oku (dosyalar, ilgili en çok 3 ders); bağlı plan bölümü gerekirse yalnız `yh kaynak <ID>`. Bütün
   planı okuma.
4. `boyut:: L`, `kisi::` ya da korunan yol: önce `yh plan <ID>` ile uygulama planını yaz.
5. Kanıtsız bitti yok: `yh bitti <ID> --kanit "commit <sha> / test N/N / ölçüm … / kişi: …"`. Doğrulama komutu geçmezse madde
   kapanmaz; sorunu `yh sorun` ile aç.
6. İş sırasında bulunan yeni iş: `yh ekle <alan> "başlık" --bulundu <ID> --sade "<kod bilmeyenin anlayacağı tek cümle>"` (`--sade` zorunlu; yoksa ret, `yh dogrula` eksik sayısını uyarır). Madde eklerken (`yh ekle`, `hat maddeler`, `fikir yerlestir`) zorluğu sen değerlendir, `efor:: <model>-<efor>` yaz (K-0024); anahtar sözcük tablosu yalnız yedek, `efor::` yoksa `yh dogrula` uyarır. Engel: `yh sorun <ID> --baslik … --tur engel --cozum yeni`. Yolda görülen güvenlik açığı (maddeyle ilgisiz olsa da) geçilmez, hemen kaydedilir: `yh sorun <ID> --tur guvenlik --ciddiyet kritik|yuksek|orta|dusuk --baslik … --belirti "<yer: nasıl>"`; gizli değer kayda yazılmaz; `kritik` maddeyi durdurur, öteki yalnız kayıt (MOT-BAS-37c).
7. Kişiye soru sormadan (AskUserQuestion dahil) önce vekil gibi düşün (`reference/beyin.md`), sonra süzgeç: `yh sor --kisiye "<soru>" --dugum <ID> --secenek a --secenek b --oneri a [--tur <etiket>]`.
   CEVAP / OTONOM gelirse sorma; SOR gelirse madde `[?]` olur, iş başka maddeyle sürer. Sorular toplu sorulur (`yh sor bekleyen_sorular`). Sohbette de süzgeçsiz sorma. Kişi haritadan cevaplarsa kanca sonraki istemde `haritadan cevap: …` bağlamı verir (bir kez); onu kişinin cevabı say, aynı soruyu yeniden sorma.
8. Kişinin cevabı: `yh cevap <ID> "<cevap>" [--kapsam alan|proje|hepsi]`. Aynı soru bir daha sorulmaz.
9. Yeni fikir (`/yh-fikir <not>`): eksikler için soru turu (süzgeç `--konu fikir`) → `yh fikir "başlık"` → araştır (merdiven: reference/fikir.md) → `yh fikir dogrula F-NNNN` → `yh fikir yerlestir F-NNNN`.
10. Kod yazmadan önce karar ya da belgeden şüphe varsa (`yanlış karar`, `yanıltıcı belge`, `çelişen karar`): `yh sorgula tara`; ayrıntı `reference/sorgula.md`. Cevapsız KRİTİK bulgu varken kapanış / kos durur.
11. Hedef motor (F-0062): istek başka bir motor projeye aitse ("X motoruna şunu ekle"), önce `yh proje coz "<metin>"`.
    `hedef:` → fikir `yh fikir "<başlık>" --motor <ad>` (hedefin haritasına, kaynak izi sürücüde), madde
    `yh --kok <hedef kök> ekle …`; sürücünün haritasına yazılmaz, geliştirme hedefin kendi kurallarıyla. `yazılmaz` (yh kurulu
    değil) → hiçbir şey yazma, `/yh-kur` öner. `belirsiz` / `bulunamadı` → süzgeçli soru, seçenekler çıktıdaki motorlar.
    Hedef yoksa ya da istek sürücünün kendisine aitse olağan akış. Motorlar: `yh proje liste`. Listede olmayan proje:
    `yh proje tara [klasör]` (salt okur), kişi seçerse `yh proje ekle <yol> [--ad …] [--takma …]` (yalnız sürücü ayarı).
12. Oturum sonunda `yh devir` çıktısını **olduğu gibi** cevabın sonuna koy. Kartı kendin yazma.
13. Angarya önce yerelde: `yh yerel calistir ozetle|bilgi_cikar <dosya>`; `üst motora` derse sen yap.

CLAUDE.md'deki kurallar (§8 onay, push, gizli dosya, korunan yollar) geçerlidir; burada tekrar edilmez.

## Niyetler (`yh sor <niyet> [arg]` ya da serbest Türkçe metin)

`kaldigimiz_yer` · `siradaki` · `neden_bekliyor <ID>` · `ne_bitti <dün|bugün|hafta|N gün|tarih>` · `sorunlar` · `bekleyen_sorular` ·
`dosya_nerede <ad>` · `ilerleme [kategori]` · `ne_karar_verildi <konu>` · `ne_degisti [anlık]` · `sahipsiz` · `fikirler` ·
`benzer <metin>` · `sorgula` · `varsayimlar` · `nedir <terim>` · `nasil <eylem>` · `etki <dosya|ID>`

## Komutlar

`simdi` · `sira` · `goster <ID>` · `basla [ID]` · `bitti <ID> --kanit` · `iptal <ID> --neden` · `ekle` · `sorun` · `kapat <S-ID>` ·
`cevap` · `bagla` · `oncelik` · `yeniden` / `uygula` · `hat kur|durum|bolum|skill|benzer|indirme` (başlangıç hattı, kod kapısı) · `kos sonraki|kaydet|durum|sur|devret|yurut|olcum` (plan yürütücü, `/yh-kos`, `reference/kos.md`) · `kilometre` · `faz ayir|uygula` (fazlı prompt, `reference/hat.md`) · `devir` · `yer <katman> <ID>` · `yayinla` · `plan` · `karar` · `rapor` ·
`anlik` · `fikir …` · `proje liste|coz|tara|ekle` (kural 11) · `kur --tespit|--otomatik|--kesif` · `uret` · `ac` · `katman` · `saglik [--cift]` · `dogrula`

Ayrıntı yalnız gerekince: `reference/bicim.md`, `siralama.md`, `beyin.md`, `devir.md`, `dosya.md`, `fikir.md`, `hat.md` (`hat bolum [aşama]`, ≤ 4 KB), `kos.md`, `saglayicilar.md`, `sorgula.md`, `topla.md`.

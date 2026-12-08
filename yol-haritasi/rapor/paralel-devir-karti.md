PARALEL GELİŞTİRME AÇIK — MASAÜSTÜ VE LAPTOP AYNI DEPODAN, AYNI GÖREV AĞACINDAN AYRI İŞ ALIR.

Kapı: `yh eko kapi laptop` GEÇTİ 9/9, 2026-12-08 23:25 (`rapor/eko-kapi-laptop.md`). Kapı geçmeden paralel başlamazdı;
bu kart kapıdan sonraki çalışma düzenidir.

## İki makine

| | Masaüstü | Laptop |
|---|---|---|
| Ekip rolü (`yh.ekip`) | `ana` | `uye` |
| Makine adı (`yh.makine`) | `ana` | `laptop` |
| Klon | `C:\Projeler\yol-haritasi` | `C:\Projeler\yol-haritasi` (taşınmadı, K-0342) |
| Aldığı iş (`.yolharitasi.toml`) | bütün proje; EKO yalnız burada | MOT, EKL, YAY; boşta kalırsa bütün projeden ödünç (`bosta_hepsi`), `makine:: ana` maddesi hariç |
| Gitea | sunucu burada (10.77.0.1) | istemci |
| Başlatma | `/yh-kos` | `/yh-kos` |

Ortak: `origin` = `git@gitea:varez/yol-haritasi.git` (fetch); push iki adrese (Gitea + GitHub yansısı). Eski GitHub
adresi `github` uzak adıyla durur.

## Nasıl birlikte yürürler

1. **Sahiplik:** madde `[/]` olunca o makinenin. Aynı maddeyi iki makine alamaz (kapı 6. madde: alan 1, reddedilen 1).
   Aynı alan notunda ya da ortak `dosyalar` yolunda iki `[/]` olmaz (TASARIM §26).
2. **Dal:** laptop her işi `yh/laptop/<kod>` dalında yapar ve Gitea'ya iter. Ana dala laptop doğrudan yazmaz.
3. **Birleşim:** masaüstü `ekip al` ile laptop dallarını sınar; geçeni ana dala birleştirip iter (`[ekip] oto_al`).
   Çakışmalı birleşim geri alınır, ana dal bozulmaz (kapı 8. madde); dal korunur, iş sonra seri yürür.
4. **Eşitleme:** iki makinede `yh-ekip-dinle` görevi dakikada bir: geride kalan ana dal ileri sarılır, laptop birleşmiş
   dalından ana dala döner, bekçi durmuş koşuyu diriltir (`[ekip] oto_esitle`).
5. **Numara:** K / S numaraları makineye göre ayrık (ana tek, üye çift; MOT-EKP-11); iki makine aynı numarayı yazmaz.
6. **Kişi sorusu:** kapı sorusunu yalnız ana yazar (MOT-KOS-131).

## Her gün başlarken (iki makinede)

    cd C:\Projeler\yol-haritasi
    git status --short
    git fetch origin
    py -3 -m yolharitasi ekip esitle
    py -3 -m yolharitasi kos durum

`git status` boş değilse önce ne olduğuna bak; commit'siz dosya silinmez, ayrı dala alınır.
Sonra Claude Code'da `/yh-kos`.

## Laptop durdu / birleşmedi

1. Masaüstünde olay günlüğünde `ekip_oto_al_red` nedenine bak.
2. Laptopta `git status`: kirli üretilen görünüm (SIMDI, Roadmap, Bitiş, Tanıtım) ise eşitleme kendisi geri alır.
3. `py -3 -m yolharitasi kos durum` iki makinede.

## Açık kalanlar

- Laptopta Claude Code sürümü eski olabilir (denetimde 2.1.191); kişi `claude update` ile günceller.
- Masaüstünde vekil kapalı; kişi kendisi `yh vekil ac` der (izin sınıflandırıcısı engelliyor).
- Genel kısıt `[kos] yalniz = ["EKO"]` iki makinede de kendi tablosuyla aşılıyor; Ekosistem bitince satır silinir.

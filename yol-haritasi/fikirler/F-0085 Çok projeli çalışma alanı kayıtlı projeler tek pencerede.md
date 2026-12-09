---
tur: fikir
id: F-0085
durum: reddedildi
kaynak: kisi
tarih: 2026-12-09
boyut: M
karar: K-0671
---
# F-0085 Çok projeli çalışma alanı: kayıtlı projeler tek pencerede, izin engeli olmadan

## Amaç

Kayıtlı projeler VS Code'da tek çok köklü çalışma alanında açılır, Claude Code additionalDirectories ile izin engeli olmadan gezer; yh-kur VS Code'da açılan proje klasörlerini kayda toplar; kokpitten proje geçişi; proje takibi skill'leri (/yh-proje).

## Kabul

- `yh eko alan uret` kayıtlı projelerden VS Code çok köklü çalışma alanı üretir; tek pencerede bütün projeler açılır.
- Claude Code erişimi: kayıttan `permissions.additionalDirectories` farkı; kullanıcı ayarına yazma `--uygula` + kişi onayı.
- `yh-kur` VS Code'un son açılan klasörlerinden kayıtta olmayanları önerir; onaylananlar kaydolur.
- Kokpitten proje geçişi; `/yh-proje` skill'i (geç, durum, bağlı projeler) eval'li.

## Boyut gerekçesi

M: yeni `eko/alan.py` (çalışma alanı + izin farkı + VS Code klasör toplama), kokpit proje geçişi ve bir skill. Proje kaydı (EKO-CKR-1b) ve kaydol (7a) hazır olunca küçük kalır.

## İç tarama

- EKO-CKR-1b proje kaydı, 3b geçiş kartı, 7a `yh proje kaydol`: bu kart onların üstüne kurulur.
- Hiçbir ayarda `permissions.additionalDirectories` yok (kullanıcı, proje, yerel settings.json taraması 2026-12-09).
- Kokpit Projeler paneli (EKO-KPT-4a) proje kartları ve seçici var; geçiş eylemi yok.
- `skills/yh-kur/SKILL.md` keşif + kurulum yapıyor, VS Code'da açık klasörleri okumuyor.

## Dış tarama

Merdiven 1. basamakta durdu: Claude Code `permissions.additionalDirectories` / `--add-dir` ve VS Code çok köklü `.code-workspace` platformun kendisi; dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "proje geçişi"`: EKO-CKR-3b, EKO-DSK-5. `"yh-kur kaydol"`: EKO-CKR-7. `"additionalDirectories"`: yok.

## Seçilen yol

Taşımadan mantıksal toplama: proje kaydı tek kaynak; ondan VS Code çalışma alanı ve Claude ek klasör listesi üretilir. Fiziksel düzen F-0087'de ayrıca yürür.

## Neden hazırı değil

Platform özelliği hazır (kullan); eksik olan kayıttan üretim ve fark yönetimi.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-CKR

- 8 Mantıksal çalışma alanı
  - 8a Çalışma alanı üret | sade: `yh eko alan uret` proje kaydından VS Code çok köklü `eko/calisma.code-workspace`; makineye özel kökler makineler.toml'dan | dosyalar: motor/yolharitasi/eko/alan.py, tests/test_eko_alan.py
  - 8b Claude ek klasörleri | sade: kayıttan `permissions.additionalDirectories` farkı; kullanıcı ayarına yazma yalnız `--uygula` ve kişi onayıyla; kayıttan çıkan proje listeden düşer | sonra: 8a | dosyalar: motor/yolharitasi/eko/alan.py, tests/test_eko_alan.py
  - 8c yh-kur klasör toplama | sade: VS Code son açılan klasörleri (globalStorage storage.json) okunur, kayıtta olmayanlar öneri; onaylanan `yh proje kaydol` | sonra: 8a | dosyalar: motor/yolharitasi/eko/alan.py, skills/yh-kur/SKILL.md, tests/test_eko_alan.py
  - 8d Kokpit proje geçişi | sade: Projeler panelinde çalışma alanında aç ve geçiş kartı | sonra: 8a | dosyalar: eklenti/yh-harita/src/, harita/kokpit.js
- 9 Proje takibi skill'leri
  - 9a /yh-proje skill'i | sade: geç, durum, bağlı projeler, çalışma alanı; skill-creator ile, eval'li | dosyalar: skills/yh-proje/SKILL.md, commands/yh-proje.md, tests/test_eklenti.py
  - 9b Varez proje yönet skill taslağı | sade: `yh eko proje sec` + geçiş kartı kullanımı; Varez deposuna yazma kişi onayıyla | sonra: 9a | dosyalar: yol-haritasi/rapor/

## Etki

VS Code tek pencere + Claude ek klasörler: projeler arası okuma/yazma izin engeli olmadan. Kullanıcı ayarına yazma kişi onayına bağlı. Bağ: 8a ← EKO-CKR-1b, 8c ← EKO-CKR-7a, 8d ← EKO-CKR-3b.

---
tur: fikir
id: F-0043
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 3
dogrulandi: evet
maddeler: mot-ag-2, mot-ag-2a, mot-ag-2b, mot-ag-2c
ilerleme: 4/4
uygulandi: 2026-12-03
---
# F-0043 Kilometre kapısı: bitti tanımı sınanmadan kilometre bitmez

## Amaç

Kilometre taşı son maddesi kapanınca bitti tanımı sınansın; sonuç geç, koşullu ya da kal olsun

## Kabul

- Kilometre notunda `dogrulama:` komutu varsa son madde kapanınca kilometre `durum: dogrulama` olur, `bitti` değil (test).
- `yh kilometre dogrula <ad>`: komut + açık kritik sorun + cevapsız KRİTİK sorgu → `gec` (bitti) / `kosullu` (kritik olmayan
  eksik; koşul listesi, kişiye tek soru) / `kal` (eksik için `--bulundu` madde açılır) (test).
- Komutu olmayan kilometre bugünkü gibi kapanır; devire tek satır "bitti tanımı sınanmadı" (çalışan davranış bozulmaz) (test).
- Bayraklı kapanış (F-0044) varsa kapı bütünsel sınama önerir.
- Standart kitaplık; unittest, ruff, mypy temiz.

## Boyut gerekçesi

M: kapanış zinciri + yeni alt komut + kapı değerlendirme saf fonksiyonu + devir satırı; kilometre notuna tek alan, yeni dosya biçimi yok.

## İç tarama

- `kapanis.kilometreler`: son madde kapanınca `durum: bitti` yazar; bitti tanımı hiç sınanmaz.
- `islem.kilometre_ac`: `--bitti` metni ve `kapi: sirali` var; sınama komutu alanı yok.
- `evre.py`: son evre kapısı yalnız elle açılır (MOT-KOS-60a); kilometre kapısı yok.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 3 | ilham | evre bitince bütünsel doğrulama (Stage Verification); bayrak ve takip istemleri tetikler |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 3 | ilham | kapı: kritik / kritik olmayan ölçüt → pass / conditional / fail + koşul listesi; AGPL, kod alınmaz |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | rapor sonrası onayla ya da işe geri döndür |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | kilometre / evre kapısı yok |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | kanban durumları; kapı yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- agent project management stage verification
- stage gate pass conditional fail criteria

## Seçilen yol

İlham (K-0207): evre sonu doğrulama + üç sonuçlu kapı kendi kapanış zincirimize girer; kod alınmaz.

## Neden hazırı değil

skogai istem metni (MPL-2.0, İngilizce); ma-pmo veritabanlı ve AGPL. İkisi de Markdown haritaya ve kanıt kuralına bağlanmaz.

## Lisans

Yalnız yöntem; kod ve metin alınmaz. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-AG

- 1 Kilometre kapısı: bitti tanımı sınanmadan kilometre bitmez | sade: Bir ara hedefin bütün işleri bitince hedefin gerçekten tuttuğu sınanır; sınanmadan bitti sayılmaz.
  - 1a Sınama komutlu kilometre son maddede doğrulamaya geçer; kapı geç, koşullu ya da kal der, test | sade: Ara hedefin sınama komutu varsa son iş bitince komut çalışır, sonuç geçti, şartlı ya da kaldı olur.
  - 1b Komutsuz kilometre eskisi gibi kapanır, devirde sınanmadı uyarısı, test | sade: Sınama komutu olmayan ara hedef bugünkü gibi kapanır, yalnız oturum sonu kartında uyarı çıkar.
  - 1c Koşullu sonuç kişiye tek soru; bayraklı kapanışta bütünsel sınama önerisi, test | sade: Şartlı geçişte kişiye tek soru gider; önemli bulgu bildirildiyse hedefin tamamı yeniden denenir.

## Etki

Ara hedef bitti dendiğinde gerçekten çalışıyor; eksik iş yayından önce yakalanır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2a|MOT-AG-2a]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2b|MOT-AG-2b]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2c|MOT-AG-2c]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2|MOT-AG-2]]
<!-- /yh:baglar -->

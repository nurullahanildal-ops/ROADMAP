---
tur: fikir
id: F-0082
durum: taslak
kaynak: kisi
tarih: 2026-12-07
---
# F-0082 yh-kur hâlâ projeye tam yh kuruyor (yh init: harita, hafıza, kilometre projede);

## Amaç

yh-kur ekosistem akışı: proje kaydı (yh proje ekle, motor) + projede yalnız hafif .yolharitasi.toml kimliği

Kurulum (yeni makine ya da yeni proje) TASARIM §32'nin ürettiği düzeni kurar: yh her projeye kurulmaz, proje yh'ye kaydolur;
makine katılımı §32 klasör düzenine (K-0342); kullanıcı düzeyine yalnız çekirdek (K-0343). Kaynak: /yh-soru 2026-12-07, kişinin
ekosistem istemi ("Yol haritası her projeye kurulmaz, her proje yol haritasına kurularak … yönetilir").

## Kabul

- "projeme kur" dendiğinde projeye yalnız hafif `.yolharitasi.toml` (kimlik + bağlantı) yazılır; harita, hafıza, kilometre
  ROADMAP deposunda o projenin motor kaydı altında durur (`yh proje ekle`, `[[motor]]`).
- Yeni makine katılımı depoyu `C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP\`'e kurar; var olan klon taşınmaz (FAZ 6'ya kalır).
- `kur_kullanici.py` kullanıcı düzeyine yalnız çekirdeği (/yh, yh-kur, kancalar) kurar; iş türü skill'leri ROADMAP deposunda kalır.
- Eski düzenle kurulmuş projeler bozulmaz (geçiş yolu ya da uyarı).

## Boyut gerekçesi

## İç tarama

Sorgu bulgusu S-6314fd (geçiş ?, önem YÜKSEK, karar K-0341):

- özet: yh-kur hâlâ projeye tam yh kuruyor (yh init: harita, hafıza, kilometre projede); ekosistem ilkesi 'proje yh'ye kaydolur' ile çelişiyor
- kanıt: skills/yh-kur/SKILL.md:42
- mercek: teshis

Aynı kök nedenin öteki bulguları (bu kartın kapsamı):

- S-3859b2 (YÜKSEK): §32 "yh her projeye kurulmaz" ilkesi var ama FAZ 0–9'da yh-kur / kur_kullanici'yı ona çeviren madde yok.
  Kanıt: docs/TASARIM.md:1646.
- S-1a71fe (ORTA): laptop katılımı (EKO-KTL-2a) klon yerini söylemiyor. Kanıt: F-0074 satır 75. Karar K-0342.
- S-dc2215 (ORTA): kur_kullanici bütün yh skill / komut / kancalarını kullanıcı düzeyine kuruyor; FAZ 4 yalnız envanter
  (EKO-BYN-2a). Kanıt: kur_kullanici.py:99. Karar K-0343.
- Kök neden: ekosistem planı (F-0072–F-0081) kurulumu yalnız "makine katılımı" (Git, SSH, rol) olarak ele aldı; "proje kurulumu"
  (yh-kur) ve "kullanıcı düzeyi kurulum kapsamı" hiçbir faza bağlanmadı.
- Yeniden kullanılacak: `yh proje ekle` / `[[motor]]` (F-0062), `yh kur --kesif` (salt okuma keşif), F-0073 7a / F-0074 2a
  katılım paketi, EKO-BYN-2c ajan → beceri eşlemesi.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

## Seçilen yol

## Neden hazırı değil

## Lisans

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

## Etki


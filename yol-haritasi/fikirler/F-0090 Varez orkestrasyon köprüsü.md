---
tur: fikir
id: F-0090
durum: yerlesti
kaynak: kisi
tarih: 2026-12-09
merdiven: 1
boyut: L
dogrulandi: evet
maddeler: eko-vrz-7, eko-vrz-7a, eko-vrz-7b, eko-vrz-7c, eko-vrz-7d
ilerleme: 5/5
uygulandi: 2026-12-11
---
# F-0090 Varez orkestrasyon köprüsü

## Amaç

Tek ana Varez (Jarvis) işi YH üstünden yürütür: niyet, katalog sorgusu, plan (DAG), dağıtım, doğrulama, harita güncelleme. Proje başına ayrı Jarvis ya da scheduler kurulmaz. Cümleden doğru projeye yönlendirme (F-0086) bu fikre birleşir.

## Kabul

- `yh sor durum --json` ve `yh eko yetenek ara --json` Varez ToolExecutor'unun salt okuma aracı olarak çağrılabilir biçimde.
- Üst iş DAG'ı: şirket haritasındaki üst iş, alt işleri proje haritalarında açar; bağımsız dallar paralel, her alt işin tek sahibi.
- Proje yönlendirici: cümle → aday proje + yetenek; belirsizse tek soru.
- Arduino senaryosu ("bir Arduino tasarla") ve çok departman senaryosu (Devre + Biçim + Ses) kurgu veriyle uçtan uca geçer; motor deposuna yazılmaz.
- VAREZ tarafındaki değişiklik VAREZ haritasına motor fikri olarak gider (kişi onayı).

## Boyut gerekçesi

L: JSON uçları, DAG, yönlendirici, iki senaryo testi.

## İç tarama

- EKO-VRZ-5a "Jarvis → yh" planlı, kodu yok; VAREZ yh'yi hiç çağırmıyor.
- VAREZ `tools/registry.py` zinciri: doğrula, guard, PermissionEngine, çalıştır, denetim; `CompanyService.route` departman yönlendirmesi var.
- F-0086 proje yönlendirici kartı yerleşmedi; bu fikre birleşir.

## Dış tarama

Merdiven 1. basamakta durdu: VAREZ ToolExecutor ve yh komutları yetiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "Jarvis yönlendirme"`: EKO-VRZ-5a, F-0086.

## Seçilen yol

YH yalnız JSON uç ve DAG kaydı verir; orkestrasyon kararı Varez'de, dağıtım koordinatörde (EKO-CKR-3a). İkinci scheduler yok.

## Neden hazırı değil

Orkestratör çerçeveleri ikinci bir kuyruk kurar; ilke tek scheduler.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-VRZ

- 7 Orkestrasyon köprüsü
  - 7a Durum ucu JSON | sade: durum sorgusu Varez'in okuyacağı sabit biçimde döner | dosyalar: motor/yolharitasi/cli.py, tests/test_eko_json.py
  - 7b Üst iş DAG'ı | sade: şirket üst işi alt işleri proje haritalarında açar, bağımsız dallar paralel | dosyalar: motor/yolharitasi/eko/dag.py, tests/test_eko_dag.py
  - 7c Proje yönlendirici | sade: cümleden aday proje ve yetenek bulunur, belirsizse tek soru | dosyalar: motor/yolharitasi/eko/yonlendir.py, tests/test_eko_yonlendir.py
  - 7d Senaryo testleri | sade: Arduino ve çok departman senaryosu kurgu veriyle uçtan uca geçer, motor deposu yazılmaz | dosyalar: tests/test_eko_senaryo.py

## Etki

EKO-VRZ-5a bu uçları kullanır; EKO-DOG-2a kabulüne senaryolar eklenir. Bağ: 7b ← EKO-CKR-11a; 7c ← EKO-BYN-5b.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7a|EKO-VRZ-7a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7b|EKO-VRZ-7b]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7c|EKO-VRZ-7c]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7d|EKO-VRZ-7d]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7|EKO-VRZ-7]]
<!-- /yh:baglar -->

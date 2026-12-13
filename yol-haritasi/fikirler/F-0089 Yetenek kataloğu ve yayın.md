---
tur: fikir
id: F-0089
durum: yerlesti
kaynak: kisi
tarih: 2026-12-09
merdiven: 2
boyut: M
dogrulandi: hayir
maddeler: eko-byn-5, eko-byn-5a, eko-byn-5b, eko-byn-6, eko-byn-6a, eko-byn-6b
ilerleme: 6/6
uygulandi: 2026-12-11
---
# F-0089 Yetenek kataloğu ve yayın

## Amaç

Uzmanlık motorları sürümlü, test edilmiş yetenek yayımlar; tek katalogda aranır. Varez ve ajanlar yalnız hazır ve uyumlu yeteneği otomatik çağırır.

## Kabul

- Yetenek kaydı: id, proje, modül, tür (skill, mcp, araç, iş akışı), sürüm (semver), sha256, girdi / çıktı, gerek, bağımlılık (id + sürüm aralığı), donanım, izin (okuma / yazma kapsamı, ağ, dış eylem), doğrulama (durum, kanıt, SHA, tarih), lisans, durum.
- Yaşam döngüsü: taslak, deneysel, hazır, eskimiş, devre dışı.
- `yh eko yetenek ara "<metin>" [--json]` yalnız kimlik + özet döner.
- `yh eko yetenek yayimla <id> --surum X`: sabit SHA'da test PASS kanıtı, lisans, izin, sha256 pin yoksa reddeder; ilk yayın kişi onayı ister.
- Hazır olmayan ya da sürümü uymayan yetenek eşlemede (EKO-BYN-2c) seçilmez.

## Boyut gerekçesi

M: kayıt + arama + yayın kapısı; mevcut envanter (`arac_envanter.py`) ve katalog altyapısı üstünde.

## İç tarama

- `arac_envanter.py` skill / MCP / hook envanteri çıkarıyor; EKO-BYN-2a/2b/2c envanter ve ajan → beceri eşlemesi planlı.
- Sürüm, pin ve yayın kavramı hiçbir fazda yok.
- VAREZ `agents/registry.py` departmanları ve `company/calisanlar` (tur: uzman) var; kataloğa `yetenekler = [id]` ile bağlanacak.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| backstage/backstage | — | 2026 | Apache-2.0 | TypeScript | 1 | ilham | providesApi / consumesApi, lifecycle; liste kaynağı: serbest |
| frozer/factory | — | 2026 | Apache-2.0 | — | 1 | ilham | içerik sha pin; liste kaynağı: serbest |

## Sorgular

- `yh sor benzer "yetenek kataloğu"`: EKO-BYN-2, EKO-BYN-2c.

## Seçilen yol

Kayıt `yol-haritasi/eko/` toml'unda; kanonik kaynak motor deposu, tüketen pin'lenmiş sürümü salt okur.

## Neden hazırı değil

Paket yöneticileri (pip, npm) skill / MCP / iş akışı türlerini ve kişi onaylı yayın kapısını kapsamıyor.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-BYN

- 5 Yetenek kaydı
  - 5a Yetenek şeması | sade: yetenek kimliği, sürümü, izinleri ve doğrulama kanıtı tek kayıtta tutulur | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
  - 5b Yetenek arama | sade: yetenek araması kısa özet döner, istenince makine okur biçimde | dosyalar: motor/yolharitasi/eko/yetenek.py, motor/yolharitasi/cli.py, tests/test_eko_yetenek.py
- 6 Yayın kapısı
  - 6a Yayımla komutu | sade: test kanıtı, lisans, izin ve özet olmadan yetenek hazır sayılmaz; ilk yayın kişiye sorulur | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek_yayin.py
  - 6b Hazır olmayan çağrılmaz | sade: eşleme yalnız hazır ve sürümü uyan yeteneği seçer | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek_yayin.py

## Etki

EKO-BYN-2c (ajan → beceri) bu kayda dayanır; Fikir D (Varez köprüsü) aramayı kullanır. Bağ: 5a ← EKO-CKR-10a; 2c ← 5b.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5a|EKO-BYN-5a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|EKO-BYN-5b]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5|EKO-BYN-5]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6a|EKO-BYN-6a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6b|EKO-BYN-6b]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6|EKO-BYN-6]]
<!-- /yh:baglar -->

---
tur: fikir
id: F-0030
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-37, mot-bas-37a, mot-bas-37b, mot-bas-37c, mot-bas-38, mot-bas-38a, mot-bas-38b, mot-bas-38c, mot-bas-39, mot-bas-39a, mot-bas-39b, mot-bas-39c, mot-bas-39d
ilerleme: 13/13
uygulandi: 2026-11-30
---
# F-0030 Güvenlik baştan sona: kurulumda tara, yolda kaydet, sonda security-audit

## Amaç

Açıklar kurulumda bulunsun, yolda kaybolmasın, sonda hepsi Cloudflare security-audit-skill ile doğrulansın.

## Kabul

`yh sorun <ID> --tur guvenlik --ciddiyet kritik|yuksek|orta|dusuk` (kritik = engel + P0, öteki kayıt);
hat `guvenlik` aşaması `yh guvenlik tara` (backend.py taraması + kuruluysa gitleaks / osv-scanner, kurulum süzgeçten kişiye);
kos işçi paketinde "açık görürsen kaydet" kuralı; şablondan son evre maddesi "Genel güvenlik denetimi": başlarken her zaman
kişiye sorar (kapsam: kayıtlı N açık + tam denetim / yalnız kayıtlılar / atla), skill yoksa
`npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit` onayı; `yh guvenlik paket` istemi
(kayıtlı açıklar = önceki kanıt, repo dışı çıktı dizini, yalnız kişinin kendi kodu); `yh guvenlik al <findings.json>`
confirmed kaydı yeni sorun yapar, kayıtlı açığı doğrulandı / çürütüldü diye eşler, madde ölçüm kanıtıyla kapanır. Örnek
findings.json ile test.

## Boyut gerekçesi

L: üç dal (kayıt, kurulum taraması, son denetim), on alt madde; dış araç (gitleaks / osv-scanner) ve skill kurulum onayı,
findings.json eşleme ve yarım proje zincirine bağlama.

## İç tarama

- `yh sor benzer`: aynı iş yok.
- Yeniden kullanılacak: `backend.py` gizli bilgi / git / SQL taraması, `gizlilik.py`, `islem.SORUN_TURLERI`.
- `yh sor ne_karar_verildi` (güvenlik, indirme): aynı konuda karar yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| cloudflare/security-audit-skill | 79575 | 2026-09-14 | MIT | ? | ? | kullan | 6 aşama (keşif → avlama → doğrulama → findings.json şema → bağımsız doğrulama → rapor); önceki kanıtı okur; çıktı repo dışı ~/security-audit-skill/REPO/run-N; yalnız yetkili kod |
| gitleaks/gitleaks | 31404 | 2026-11-25 | MIT | ? | ? | kullan | kuruluysa: gizli bilgi taraması |
| google/osv-scanner | 11651 | 2026-11-28 | Apache-2.0 | ? | ? | kullan | kuruluysa: bağımlılık açığı (CVE) |
| semgrep/semgrep | 18042 | 2026-11-27 | LGPL-2.1 | ? | ? | ilham | ağır, isteğe bağlı öneri |
| trailofbits/skills | 8479 | 2026-11-27 | CC-BY-SA-4.0 | ? | ? | ilham | paylaşım-aynı lisans, kopya yok |
| OWASP/ASVS | 3827 | 2026-11-27 | CC-BY-SA-4.0 | ? | ? | ilham | denetim başlıkları |

Tarama 2026-11-28, GitHub API (yıldız / son push / lisans). Dil ve uyum taramada kaydedilmedi.

## Sorgular

- `yh sor benzer`: güvenlik taraması, açık kaydı, genel denetim
- `yh sor ne_karar_verildi`: güvenlik, indirme
- GitHub API depo bilgisi: cloudflare/security-audit-skill, gitleaks/gitleaks, google/osv-scanner, semgrep/semgrep,
  trailofbits/skills, OWASP/ASVS

## Seçilen yol

Kendimiz + kuruluysa hazır (K-0143): yh taraması her kurulumda; gitleaks / osv-scanner kuruluysa çalışır, kurmak kişiye.
Sondaki genel denetim Cloudflare security-audit-skill ile: kişi adıyla istedi, tek yönlü karar, soru açılmadı; başlarken
kapsam her zaman kişiye sorulur.

## Neden hazırı değil

Hazır araçlar tarar ve denetler; yh onların işini yeniden yapmaz. Eksik olan katman: açığı haritaya bağlamak (sorun türü,
ciddiyet, engel), yol boyunca kaydetmek ve sondaki denetim sonucunu kayıtlı açıklarla eşlemek.

## Lisans

security-audit-skill MIT, gitleaks MIT, osv-scanner Apache-2.0: kişinin makinesinde ayrı skill / program olarak çalışır, depoya
kod girmez; findings.json şema alanı yalnız lisans notuyla. Kurulum ve indirme kişiye sorulur (CLAUDE.md sınırı). semgrep
(LGPL), trailofbits/skills ve ASVS (CC-BY-SA) yalnız ilham, kopya yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Güvenlik kaydı | sade: Görülen güvenlik açıkları haritaya kaydedilir, kaybolmaz.
  - 1a Sorun türü guvenlik + ciddiyet (kritik, yüksek, orta, düşük); kritik engel + P0, öteki kayıt | sade: Açık ciddiyetiyle kaydedilir; kritik olan işi durdurur ve öne geçer.
  - 1b yh guvenlik liste: açık, düzeldi, doğrulandı | sade: Kayıtlı açıklar durumlarıyla tek listede görülür.
  - 1c Kos işçi paketi ve skill kuralı: yolda görülen açık kaydedilir | sade: Çalışırken açık gören ajan onu hemen kaydeder.
- 2 Kurulumda tarama | sade: Kurulumda proje güvenlik açısından taranır.
  - 2a Hat guvenlik aşaması (şablonda aşama, testten sonra) + yh guvenlik tara | sade: Başlangıç hattına test adımından sonra güvenlik taraması eklenir.
  - 2b gitleaks / osv-scanner kuruluysa çalışır, çıktı bulguya döner; kurulum kişiye | sade: Hazır tarama araçları kuruluysa kullanılır; kurmak kişiye sorulur.
  - 2c Yarım proje zincirine tarama adımı | sade: Yarım projede de güvenlik taraması sıradaki adım olur.
- 3 Sonda genel denetim | sade: Proje sonunda bütün açıklar genel denetimle doğrulanır.
  - 3a Son evre maddesi şablondan; kapsam sorusu her zaman kişiye (kayıtlı açıklar + tam denetim, yalnız kayıtlılar, atla) | sade: Son denetimin kapsamı başlamadan önce her zaman kişiye sorulur.
  - 3b Skill kurulu mu bak; değilse kurulum onayı (proje ya da global) | sade: Denetim aracı kurulu değilse kurmak için kişiden onay alınır.
  - 3c yh guvenlik paket: kayıtlı açıklar + kapsam + repo dışı çıktı dizini istemi, yalnız kişinin kendi kodu | sade: Denetime kayıtlı açıklar ve kapsam tek istemde verilir.
  - 3d yh guvenlik al: findings.json eşle, yeni sorun aç, kanıtla kapat; örnek findings.json ile testler | sade: Denetim sonucu okunur; yeni açık kaydedilir, eskiler eşlenir.

## Etki

`islem.SORUN_TURLERI` (yeni tür ve ciddiyet), `backend.py` ve `gizlilik.py` taraması, yeni `yh guvenlik` komutları, hat şablonuna
`guvenlik` aşaması, kos işçi paketi ve skill kuralı, yarım proje zinciri; testler. 3. dal F-0028'in son evre kapısına bağlı.
Karar K-0143.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-37|MOT-BAS-37]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37a|MOT-BAS-37a]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37b|MOT-BAS-37b]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37c|MOT-BAS-37c]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38a|MOT-BAS-38a]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38b|MOT-BAS-38b]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38c|MOT-BAS-38c]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38|MOT-BAS-38]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39a|MOT-BAS-39a]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39b|MOT-BAS-39b]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39c|MOT-BAS-39c]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39d|MOT-BAS-39d]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39|MOT-BAS-39]]
<!-- /yh:baglar -->

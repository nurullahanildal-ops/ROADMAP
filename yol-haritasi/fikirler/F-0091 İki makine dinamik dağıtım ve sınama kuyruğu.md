---
tur: fikir
id: F-0091
durum: yerlesti
kaynak: kisi
tarih: 2026-12-09
merdiven: 3
boyut: XL
dogrulandi: hayir
maddeler: mot-kos-137, mot-kos-137a, mot-kos-137b, mot-kos-137c, mot-kos-137d, mot-kos-138, mot-kos-138a, mot-kos-138b, mot-kos-139, mot-kos-139a, mot-kos-139b, mot-kos-139c, mot-kos-139d, mot-kos-139e
ilerleme: 14/14
uygulandi: 2026-12-09
---
# F-0091 İki makine dinamik dağıtım ve sınama kuyruğu

## Amaç

İki makine hem kod yazar hem test koşar; dağıtım öncelik, bağımlılık ve ölçülen kaynakla dinamik olur. Testler sabit SHA'da, LLM'siz, ortak bir sınama kuyruğundan yürür; boş seçim asla PASS sayılmaz. İkinci scheduler yok: karar koordinatörde (EKO-CKR-3a), her makinenin tek sürücüsü madde arasında çağırır.

## Kabul

- Sınama durumları PASS, FAIL, NOT_RUN, INFRA_ERROR, STALE; sıfır test seçilen koşu NOT_RUN.
- `refs/yh/sina/<sha>` kuyruğu force-with-lease ile atomik sahiplenilir; iki makine aynı SHA'yı iki kez almaz (yarış testi).
- Bekleyen eski SHA'lar en yeniyle birleşir; eski SHA STALE, kapsam son PASS'tan bu yana değişen dosyalar.
- Testler sabit SHA'dan açılan geçici dalda koşar (ayrık HEAD değil).
- main'e gelen her SHA (elle commit dahil) kuyruğa girer.
- L0 ruff / mypy, L1 zincirleme etkilenen (ters import) + her_zaman, L2 alt sistem, L3 tam takım (gece, hepsi_degisince dosyaları, seçici hata verince).
- Makine profili ölçümle kayda girer (işçi sayısı, süre, CPU, RAM); `sinama = once|bosta|hayir` politikası.
- `test_kos` test kimliği düzeyinde parçalanır.
- Sürücü geliştirme ağacı yerine son PASS SHA'yı koşar (F-0061 birleşir).

## Boyut gerekçesi

XL: kuyruk + durum modeli, seçici, seviyeler, profil, politika, bölme, sürücü SHA'sı; üç dal.

## İç tarama

- `ekip_kos.sina` dalı geçici dalda sınar; `oto_al` "test koşulmadı"yı geçti sayıyor (ekip_kos.py ~661, sorun açıldı).
- `kos.etkilenen_testler` yalnız doğrudan import; `kesif.etki` ters import zincirini izliyor (yeniden kullanılır).
- `uzak.py` sabit HEAD'i laptopta worktree'de koşturur, `yuk_engeli` yük koruması var.
- `ekip.py` `refs/yh/sahip/*` force-with-lease deseni kuyruk için örnek.
- Ölçüm (masaüstü, 3852 test): 8 işçi 389 sn, 6 → 461, 4 → 590, 2 → 994; `test_kos` tek başına 345 sn. İki makineye bölme en çok %11 kazanç (LPT modeli), v1'de yok.
- Ayrık HEAD worktree'de `test_kur` klonları düşüyor (ölçüldü).
- Laptop ölçümü (2026-12-09, aynı SHA bccf31c3, 16 mantıksal, 15,7 GB): 8 işçi 991 sn, 6 → 1115, 4 → 1616, 2 → 3052; masaüstünden 2,5–3,1 kat yavaş (MOT-KOS-122'deki ×1,45 varsayımı tutmadı). Laptop'ta `test_kos` tek başına 966 sn; laptop'ta `test_kur` düşmedi, ayrık HEAD düşüşü yalnız masaüstünde görüldü.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| frozer/factory | — | 2026 | Apache-2.0 | — | 2 | uyarla | dış test kapısı, error ≠ failure, max_attempts → engel; kod alınmaz; liste kaynağı: serbest |
| cgeene/commandcenter | — | 2026 | MIT | — | 1 | ilham | doğrulama seri, durum geçişleri; liste kaynağı: serbest |
| alexpasmantier/snob | — | 2026 | MIT | Rust | 2 | uyarla | always-run, run-all-on-change kuralları; liste kaynağı: serbest |
| promptromp/pytest-impacted | — | 2026 | MIT | Python | 2 | uyarla | AST zincirleme graf, boş liste ≠ çıplak koşu; liste kaynağı: serbest |
| tarpas/pytest-testmon | — | 2026 | MIT | Python | 1 | reddet | pytest + coverage gerekir; ileride stdlib sys.monitoring |
| go-gitea/gitea | — | 2026 | MIT | Go | 0 | reddet | Actions runner 6.x Gitea ≥ 1.26.2 ister, 1.22.6'da runs API yok |
| woodpecker-ci/woodpecker | — | 2026 | Apache-2.0 | Go | 0 | reddet | ikinci kuyruk + sunucu |

## Sorgular

- `yh sor benzer "sınama kuyruğu"`: MOT-EKP-17, MOT-KOS-119, MOT-KOS-122.
- `yh sor benzer "etkilenen test"`: MOT-KOS etkilenen_testler.

## Seçilen yol

YH genişler: kuyruk git ref'inde, karar koordinatörde, yürütme var olan sürücüde. Kod kopyalanmaz, yeni bağımlılık yok.

## Neden hazırı değil

CI sistemleri ikinci scheduler ve sunucu ister; Gitea runner sürümü uymuyor; seçiciler pytest'e bağlı (proje unittest).

## Lisans

Dış kod yok; uyarlananlar yalnız fikir.

## Yapı taslağı

alan: MOT-KOS

- 137 Sınama kuyruğu
  - 137a Sınama durum modeli | sade: test sonucu beş durumdan biri olur; hiç test seçilmemesi geçti sayılmaz | dosyalar: motor/yolharitasi/sinama.py, tests/test_sinama.py
  - 137b Ref kuyruğu | sade: her SHA bir kuyruk kaydı; iki makine aynı SHA'yı iki kez almaz; eski SHA bayat sayılır | dosyalar: motor/yolharitasi/sinama.py, tests/test_sinama_kuyruk.py
  - 137c Geçici dalda koşu | sade: testler sabit SHA'dan açılan geçici dalda koşar, sonra temizlenir | dosyalar: motor/yolharitasi/sinama.py, tests/test_sinama_kuyruk.py
  - 137d Elle commit kuyruğa | sade: ana dala gelen her commit, elle olsa da, test kuyruğuna girer | dosyalar: motor/yolharitasi/kos.py, tests/test_sinama_kuyruk.py
- 138 Test seviyeleri
  - 138a Zincirleme seçici | sade: değişen dosyayı dolaylı kullanan testler de seçilir; her zaman koşan testler eklenir | dosyalar: motor/yolharitasi/kos.py, motor/yolharitasi/kesif.py, tests/test_kos_etkilenen.py
  - 138b L0–L3 seviyeleri | sade: hızlı denetim, etkilenen testler, alt sistem, tam takım ayrı seviyeler olur | dosyalar: motor/yolharitasi/sinama.py, tests/test_sinama.py
- 139 Makine profili ve politika
  - 139a Ölçülen profil | sade: her makinenin işçi sayısına göre test süresi, CPU ve RAM'i ölçülüp kayda yazılır | dosyalar: motor/yolharitasi/olcum.py, tests/test_olcum.py
  - 139b Sınama politikası | sade: makine başına sınama seçimi (önce, boşta, hayır) ve yük eşiği koordinatöre girer | dosyalar: motor/yolharitasi/sinama.py, tests/test_sinama.py
  - 139c test_kos bölme | sade: en uzun test dosyası (345 sn) test kimliği düzeyinde parçalanır | dosyalar: tests/test_kos.py
  - 139d Sürücü son PASS SHA'sı | sade: koşu sürücüsü geliştirme ağacı yerine son geçen SHA'yı çalıştırır | dosyalar: motor/yolharitasi/kos.py, tests/test_kos_surucu.py
  - 139e Gitea gece tek koşu | sade: masaüstündeki iki saatte bir tam test gece bire iner; tam takım boştaki makinede koşar | dosyalar: .gitea/workflows/ci.yml

## Etki

Koordinatör (EKO-CKR-3a) bu kuyruğu girdi alır; EKO-DOG-1a kabulüne yarış testi eklenir. P0 sorun çözümleri önce gelir: 137a ← MOT-EKP-21 (boş seçim), 138a ← MOT-EKP-22 (bekçi testleri), 137d ← MOT-EKP-23 (elle commit). MOT-KOS alanında olduğu için laptop yürütür, masaüstü EKO alanlarıyla paralel kalır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137|MOT-KOS-137]], [[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138|MOT-KOS-138]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137a|MOT-KOS-137a]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137b|MOT-KOS-137b]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137c|MOT-KOS-137c]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137d|MOT-KOS-137d]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138a|MOT-KOS-138a]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138b|MOT-KOS-138b]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139a|MOT-KOS-139a]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139b|MOT-KOS-139b]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139c|MOT-KOS-139c]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139d|MOT-KOS-139d]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139e|MOT-KOS-139e]], [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139|MOT-KOS-139]]
<!-- /yh:baglar -->

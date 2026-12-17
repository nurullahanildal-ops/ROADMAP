# Faz 4.1C.1 — Multi-Worker ve Sandbox sözleşmeleri

## Durum

Bu faz, ortak Python veri sözleşmelerini ve mock testlerini ekler. Ağ servisi,
Controller API'si, SQLite şeması, WSL/Hyper-V çalıştırıcısı veya ajan başlatıcısı
uygulamaz. `FakeProvider` yalnızca orkestrasyon davranışını sınar; OS izolasyon
kanıtı değildir. `WslRestrictedProvider` ve `HyperVProvider` capability
sonucunu `blocked` verir ve süreç başlatmaz.

## Katmanlar

- **Controller:** görev sahipliği, lease/fencing, Worker kayıtları ve merkezi
  durumun tek otoritesi. Merkezi SQLite varsa yalnız Controller erişir.
- **Worker:** makine profilini bildirir, yetkili Controller'dan görev alır ve
  allowlist kanıtlarını API ile geri yollar. Yerel dosya sistemi paylaşmaz.
- **SandboxProvider:** çalışma alanı, politika doğrulama, başlatma, timeout/
  iptal, kanıt toplama, temizleme ve sınır testi sözleşmesi.
- **YurutmeProfili:** model/motor/araç/izin kimliği; Worker ve sandbox kimliğinden
  ayrı tutulur.

Henüz uzak API yoktur. `worker.py` içindeki `InMemoryController` yalnız test
double'ıdır ve bellekte çalışır.

## Güvenlik sınıfları

`host_process`, `restricted_wsl`, `hypervisor_vm`, `unknown` sınıfları
`sandbox.py` capability sözleşmesinde bulunur. Riskler `low_risk`,
`medium_risk`, `high_risk`, `untrusted_code`, `sensitive_data` olarak
adlandırılır. Yüksek risk ve güvenilmeyen kod yalnız sınır testi geçmiş,
`hypervisor_vm` sağlayıcısında kabul edilir. WSL bu sınıfta değildir.
Doğrulanmamış veya bilinmeyen backend fail-closed biçimde reddedilir. Hassas
veri için açık onay ve `hypervisor_vm` gerekir; `host_process` ve WSL hassas veri için
güvenli sayılmaz. Düşük/orta risk yalnız `restricted_wsl` ya da `hypervisor_vm`.

`ProviderCapabilities` sağlayıcının kendi beyanıdır; `passed` ya da
`boundary_verified=True` taşıyamaz. Yetki yalnız `SinirDogrulayici`'nin kabul
ettiği `SinirKaniti` ile verilir: test kimliği, provider kimliği/sürümü, Worker
kimliği, güvenlik profili, izolasyon sınıfı, zorunlu negatif sınır senaryoları
(`ZORUNLU_SINIR_SENARYOLARI`, hepsi `passed`), opak kanıt referansı ve test
zamanı (30 gün geçerli). Sahte/mock sağlayıcı ve `host_process` kanıt olarak
kaydedilemez. Doğrulayıcı şimdilik bellekte tutulur; kalıcı kayıt ayrı aşamadır.

## Provider sözleşmesi

`SandboxProvider` aşağıdaki çağrıları tanımlar: `detect_capabilities`,
`prepare_workspace`, `create`, `verify_policy`, `launch`, `timeout_cancel`,
`collect_artifacts`, `destroy`, `verify_boundary`. Capability kaydı sürüm,
izolasyon sınıfı, güvenlik profili, makine uyumu, kaynak gereksinimi, ağ/dosya
paylaşım politikası, GPU görünürlüğü, ajan yetenekleri ve test durumunu taşır.

WSL `wsl.conf` dağıtım ayarları ve `.wslconfig` WSL2 geneli VM ayarları
karıştırılmamalıdır. `.wslconfig` görev başına kaynak sınırı değildir ve başka
WSL2 dağıtımlarını da etkileyebilir. Interop, otomount ve GPU sınırı doğrulanana
dek WSL provider `blocked` kalır.

## Worker/Controller mesaj tipleri

`worker.py` registration, health/heartbeat, task request/claim/lease, progress,
checkpoint, pause/resume/cancel ve terminal result tiplerini içerir. Lease,
Worker kimliği, expiry, fencing token, idempotency key, izinli işlemler, timeout
ve yürütme profili referansı taşır. Eski fencing token veya sona ermiş lease
işlemi reddedilir. Görev durumları açık geçiş tablosuyla (`GOREV_GECISLERI`) ilerler;
`completed`, `failed`, `cancelled` birbirini dışlayan terminal durumlardır ve
terminalden sonra hiçbir sonuç kabul edilmez. `complete` yalnız en az bir opak
kanıt referansıyla kabul edilir. Lease denetimi ve geçiş tek kilit altında yapılır.
`revoke` Worker'ın lease ve idempotency bağlarını düşürür; yeniden kayıt bayat
lease'i canlandırmaz, görev yeni fencing token ile başka Worker'a verilebilir.
Aynı idempotency anahtarı farklı istek gövdesine bağlanamaz. Artifact yolları workspace-relative olmalı ve üst dizin
kaçışı kabul edilmemelidir (`artifact_yolu_dogrula`: sürücü harfi, `C:x`, UNC,
kök, ters bölü, `..`, ADS, aygıt adı reddi; `workspace_artifact_coz`: symlink/
junction ve çözüm sonrası kök dışı reddi); sonuçlarda içerik yerine opak artifact/evidence
referansları kullanılır.

Worker kimliği opak olmalıdır; üretim Worker kurulumunda kararlı biçimde saklanan
kimlik sağlanmalıdır. Örnek controller bunun üretim kimlik kasası veya
kimlik doğrulaması olduğunu iddia etmez. Laptop Worker için hedef, inbound port
açmadan Controller'a dışarı doğru kimliği doğrulanmış ve şifrelenmiş bağlantıdır.

## Profil gizliliği ve geriye uyumluluk

`WorkerProfili` önceki alanları korur ve opak Worker ID, rol, motor sürümleri,
Python sürümü/yorumlayıcı etiketi, provider/sürüm, izolasyon/güvenlik sınıfı,
test yetenekleri ve güvenli skaler kaynak durumu alanlarını opsiyonel ekler.
Makine seri numarası/MAC gibi alanlar eklenmedi. JSONL kayıt okuyucusu yalnız
bilinen alanları alır; eski model kayıtları ve önceki profil nesneleri korunur.

## Mock testleri

`tests/test_worker_sandbox_41c1.py` provider yaşam döngüsü, artifact allowlist,
risk engeli, Worker registration/heartbeat/revoke, lease ve idempotency,
fencing/expiry, kontrol mesajları, eski JSONL ve profil alanlarını sınar. Bu
testler platform izolasyonu, ağ kısıtı veya Hyper-V/WSL davranışı kanıtlamaz.

## Sonraki gerçek kurulum aşaması

1. Worker kurulum kimliğini güvenli biçimde kalıcılaştır ve controller API
   kimlik doğrulama/lease depolamasını tasarla.
2. WSL2 ve Hyper-V yetenek tespitini yalnız okuma modunda tamamla.
3. Kullanıcı onayı alındıktan sonra gerekli Windows bileşenleri ve imajları
   kur; mevcut kullanıcı dağıtımlarına dokunma.
4. Gerçek dosya, süreç, ağ, GPU, kaynak ve cleanup sınır testleri geçmeden
   provider'ı `passed` yapma veya gerçek ajan başlatma.
5. Worker API, iptal/checkpoint/sonuç teslimi ve allowlist artifact aktarımını
   ayrı test et.

WSL/Hyper-V etkinleştirme, Linux indirme, VM oluşturma, Tailscale, firewall,
SSH veya kaynak ayarı değişiklikleri bu kod fazında yapılmadı; bunlar için
kullanıcı onayı ve makineye özel uygulama planı gerekir.

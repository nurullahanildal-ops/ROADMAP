# Faz 4.1B — Ortak ajan test harness'i

## Komutlar

- `yh eko ajan-test --json`: YH deposundan ayrı geçici Git deposunda harness dry-run'ı. Yalnız fixture, Git diff doğrulaması, fixture testlerinin önce kırmızı (2 başarısız) sonra yeşil (2 geçti) olması, zaman aşımlı yerel MCP stdio round-trip'i ve sözleşmedeki hook betiğinin alt süreçte gerçekten yazdığı, koşu kimliği ve meydan okumadan türeyen kanıtla doğrulanan olay günlüğünü denetler (sabit/hep doğru kontrol yok). **Ajan/model başarısı sayılmaz**; 10 ajan senaryosu `blocked` kalır.
- `yh eko ajan-test --canli --motor <motor> --model <model-id> --rota <rota> [--worker-id <32-hex>] [--makine-etiketi <etiket>]`: Canlı test niyetini ve profilini kaydeder. Motoru başlatmadan önce komut yolu, makine kaynak özeti ve güvenlik kapısını kontrol eder. Şu an Windows işletim sistemi sandbox adapter'ı olmadığı için `blocked` döner; model çağrısı yapmaz.

Mevcut geçici depo `TemporaryDirectory` içinde `yh-agent-harness-*` önekiyle oluşturulur ve koşu bitince silinir. Geçici kök YH deposunun içindeyse çalışma reddedilir. Git ortamı yalnız gerekli sistem değişkenlerini alır; kullanıcı global/system Git ayarları ve credential helper kullanılmaz. MCP probe tek `record_probe` aracına, koşu challenge'ına ve geçici depo içindeki event günlüğüne sınırlandırılmıştır.

## Kanıt ve kalıcı kayıt

`WorkerProfili`, makine kimliği, işletim sistemi, YH sürümü, CPU/RAM, GPU/VRAM, PATH'te bulunan motorlar ve etiketlenmiş yerel model/MCP servislerini yürütme profilinden ayrı tutar. Donanım kimliği kaynak anlık görüntüsünü içermez; her kayıtta RAM/VRAM boş alanı ve zaman damgası ayrıca bulunur. `--worker-id` = `WorkerProfili.worker_id`; verilmezse bu makinenin `_durum/eko/worker-id` dosyasındaki kalıcı, rastgele opak kimliği kullanılır (git dışı; seri no, MAC, hostname kullanılmaz). Makine etiketi opak bir etikettir. Kimliği olmayan eski worker kayıtları etiketten deterministik kimlik alır.

Yürütme yetenekleri, worker snapshot'ları ve ajan koşu sonuçları mevcut `_durum/eko/model-degerlendirme.jsonl` dosyasına farklı `kayit_tipi` değerleriyle eklenir. Eski model API kayıtlarında `kayit_tipi` olmadığı için eski özet okuyucusu onları işlemeye devam eder; yeni worker/ajan kayıtlarını model kategorisi sanmaz. Yanıt içeriği, hata metni, API anahtarı ve proje dosya yolları kanıta eklenmez. Kanıt referansları opak kimliklerdir. Yazıcı her kaydı şemaya göre yeniden kurar: zaman alanları saat dilimli ISO-8601 olmalı, hassas kalıp (token, anahtar, parola, özel anahtar) içeren kayıt yazılmaz, kanıt referansı olmayan `passed` reddedilir. Bir yeteneğin `passed` sayılması yalnız bu kayıtlardan (`YetenekDefteri`) gelir; `YurutmeProfili` kurucusu `passed` kabul etmez.

## Güvenlik ve canlı test kapısı

Geçici çalışma dizini, motorun başka konumlara yazmasını kendi başına engellemez. Bu nedenle canlı komut fail-closed'dur. Çalışan bir Windows Sandbox/izolasyon entegrasyonu ve motor adapter'ı eklenmeden canlı ajan testi `passed` olamaz. `--canli` çağrısında yalnızca blok kaydı yazılır; model API, Claude oturumu, yerel model servisi veya ücretli rota çağrılmaz.

## WorkerProfili kararı

WorkerProfili önerilir ve `YurutmeProfili` ile ayrı kimlik taşır. Aynı model-motor kombinasyonu farklı masaüstü/laptop Worker profillerinde ayrı test sonucu oluşturabilir. Bu aşamada profil kaydı dışında Controller/Worker ağı, görev API'si, heartbeat veya uzaktan yürütme yoktur.

## 4.1C Controller/Worker teknik gereksinimleri

1. Worker kimliği ve sürümlü yetenek/izin profili; sır ve hostname taşımayan kimlik.
2. Controller'ın görev kimliği, lease/heartbeat, iptal ve tekil sahiplik sözleşmesi.
3. Worker'ın yalnızca izinli proje worktree'sine eriştiğini işletim sistemi izolasyonuyla kanıtlama.
4. Yürütme profili + Worker snapshot + kanıt referanslarını ortak JSONL/olay günlükleriyle ilişkilendirme.
5. Worker kaynak uygunluğu, yerel servis durumu ve görev kategori yeterliliğinin ayrı kontrolleri.
6. Ağ kesintisinde lease süresi, tekrar teslim, idempotency ve yarım kalan iş kurtarma kuralları.
7. Ücretli rotalar kapalı, bilinmeyen yetenekler reddedilmiş ve alt ajan izinleri ayrı olarak başlatma kapısı.
8. İki bilgisayarlı testte önce gözlem/health, sonra tek kontrollü read-only görev; ardından geçici worktree'de yazma testi.

Otomatik model yönlendirme ve fallback bu fazda uygulanmaz.

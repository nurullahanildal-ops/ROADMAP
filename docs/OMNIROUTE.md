# OmniRoute geçiş notu

Son doğrulama: 2026-12-12. Bu not, önceki kurulumun durumunu ve doğrulanamayan noktaları kaydeder.

## Yerel kurulum

- OmniRoute 3.8.55, global npm kurulumu; veri dizini `%APPDATA%\omniroute`.
- Sunucu `127.0.0.1:20128` üzerinde çalışıyor. Dashboard: <http://127.0.0.1:20128/>.
- Sağlık: `omniroute health`; model kataloğu: `omniroute models` (API anahtarı gerekir).
- YH API anahtarı Windows Kimlik Bilgisi Yöneticisi'nde `OmniRoute/yh` hedefinde. Değeri dosyaya veya komut satırına kopyalamayın. Depodaki `motor/yolharitasi/eko/kasa.py` bu hedefi güvenli okumak/yazmak için hazırlanmış.
- Adresler makineye özeldir (D12, 2026-12-13): `~/.yolharitasi/kisi.toml` `[yerel_servis]` içinde `omniroute_adres`, `lm_studio_adres` (bu makinedeki LM Studio, `llmster` `127.0.0.1:1234`) ve `degerlendirme_modelleri`. Ortak `.yolharitasi.toml` `[eko]` içinde `omniroute_adres` artık reddedilir; laptop masaüstünün localhost'unu kullanmaz.

## Önceki doğrulama sonuçları

- Dashboard ve `/api/health`: HTTP 200; `omniroute health`: healthy.
- YH kasasındaki anahtarla `/v1/models`: HTTP 200; katalog anlık değişir (önceki ölçüm: 384 model).
- Gemma dosyaları mevcut (6,66 GB). GPU tahmini 7,49 GiB iken mevcut Qwen servisi açıkken GPU yüklemesi `bad allocation` verdi. Qwen kapatılmadan Gemma CPU'da 8K bağlamla yüklendi (8K RAM tahmini 8,11 GiB).
- Gemma ve diğer servisler açıkken son önceki ölçümde yaklaşık 2,5 GiB RAM boştu; daha büyük bağlam veya ikinci CPU modeli yüklenmedi.
- Eski `lm-studio` kaydı pasif ve URL'siz bırakıldı. `lm-studio-local` adıyla etkin bağlantı `http://127.0.0.1:1234/v1` adresine kuruldu. LM Studio API loopback üzerinde ve anahtar doğrulaması kapalı olduğundan OmniRoute bağlantısında sır olmayan yerel belirteç kullanılıyor.
- Gemma Türkçe yanıta, Python `sum_even` fonksiyonuna, istemle üretilen geçerli JSON'a ve gerçek `multiply(7, 6)` araç turuna yanıt verdi. `response_format: json_object` biçimi LM Studio tarafından HTTP 400 ile reddedildi.
- YH'de `yh eko omniroute durum|modeller` salt-okunur komutu canlı kataloğu, OmniRoute sağlık durumunu ve LM Studio yükleme durumlarını gösteriyor. Claude Code ayarları değiştirilmedi.
- Claude Code bağımsız çağrı denemesi haftalık kota sınırında durdu (önceki sıfırlanma bildirimi: 14 Aralık 03:00, Europe/Istanbul); kurulum/abonelik bağlantısı o aşamada doğrulanamadı.
- OmniRoute durdurulup yeniden başlatıldı. Servis kapalıyken YH ayar yüklemesi ve kasa okuması başarılı kaldı; servis yeniden başladı ve sağlık kontrolü geçti.

## Güvenli sonraki adımlar

1. OpenCode 2.0.21 compaction/socket hatasını giderip gerçek CLI/VS Code sohbetini doğrula.
2. Gemma'nın GPU'da yüklenmesi için Qwen servisiyle kaynak paylaşımını planla; çalışan Qwen servisini kapatmadan Gemma şu an CPU'da çalışıyor.
3. Görev kategorileri, planlama ve MCP değerlendirmeleri yapılana kadar Gemma'yı YH'nin kodlama/planlama varsayılanına yükseltme.

## Geri alma

- YH adresini devre dışı bırakmak için `~/.yolharitasi/kisi.toml` `[yerel_servis] omniroute_adres` satırını kaldır. Kasa girdisini silmek gerekmez.
- Gemma'yı bellekten çıkarmak için `lms unload gemma-4-12b-it-qat` kullan; model dosyaları silinmez.
- OmniRoute yerel bağlantısını kaldırmak için `omniroute providers remove lm-studio-local`; eklenen model kaydını kaldırmak için `omniroute models remove lm-studio gemma-4-12b-it-qat` kullan.
- OpenCode tarafında yalnızca `%USERPROFILE%\.config\opencode\opencode.jsonc` içindeki `omniroute` sağlayıcısını kaldır. Ayrı `opencode.json` içindeki mevcut caveman eklentisi değiştirilmedi.
- OmniRoute sunucusunu `omniroute stop` ile durdur, `omniroute serve --daemon` ile başlat. Dashboard ve sağlık kontrolüyle durumu doğrula.
- Anahtarı veya SQLite veritabanını elle değiştirme. Anahtar yenileme/iptal işlemini OmniRoute dashboard'undan yap; gerekiyorsa Windows kasa hedefi de bilinçli biçimde güncellenmeli.

## Faz 3.1 — OpenCode akışı ve model değerlendirmesi (2026-12-12)

### OpenCode

- OpenCode 2.0.21 yapılandırması V2 şemasına taşındı; seçili sağlayıcı OmniRoute'un OpenAI uyumlu API'sini kullanıyor. Üç kontrollü deneme yapıldı: V1→V2 geçişi, akış/akıl yürütme uyumluluk seçenekleri ve yerel V2 sağlayıcı paketi/yetenek tanımları.
- Doğrudan LM Studio ve OmniRoute SSE yanıtları HTTP 200, `text/event-stream`, delta ve bitiş işareti üretti. OpenCode isteği ise 512 çıktı tokeninde 509 akıl yürütme tokeni tüketip `finish_reason=length` ile içeriksiz kaldı. Bir araç denemesinde gerçek `tool_calls` yerine modelin `<|tool_call|>` metni döndü. Sorun genel SSE çerçeveleme değil; Gemma'nın OpenCode'un araç/akıl yürütme protokolüyle uyumsuz yanıtı ve çıktı bütçesini tüketmesi. OpenCode sohbeti ve aracı **BLOCKED**; UI üzerinden başarılı kullanım iddia edilmiyor.
- Alternatif olarak YH'nin standart kütüphaneyle çalışan OmniRoute Chat Completions istemcisi gerçek model isteklerini yapabiliyor. Continue anahtarı VS Code'un okuyabildiği güvenli kaynakta olmadığı için düz metin anahtar dosyası yaratılmadı ve Continue yapılandırılmadı.

### Yerel ve bulut modelleri

- Gemma `lm-studio/gemma-4-12b-it-qat`: Türkçe, JSON, Python kodu, planlama ve gerçek araç turu testleri geçti. Kod testi üretilen kodu çalıştırmadı; sözdizimi ve istenen yapı doğrulandı.
- Ücretsiz/no-auth Cloudflare Playground üzerinden `cfp/openai/gpt-oss-120b`: Türkçe, kod, JSON ve planlama geçti; gerçek tool calling başarısız.
- `cfp/meta-llama/llama-3.3-70b-instruct-fp8-fast`: Türkçe, kod, JSON ve planlama geçti; gerçek tool calling başarısız.
- Hata/timeout kontrolleri: 1 saniyelik çağrı timeout olarak kaydedildi; DDG/Tinfoil adayı HTTP 503 verdi, ek tarayıcı havuzu gerektirdiğinden etkin tutulmadı. Katalogda bulunmak tek başına başarı sayılmadı.
- Cloudflare Playground anahtarsız uç noktasının kullanılabilirliği, kapasitesi ve kotaları garanti edilmez. İstek metni sağlayıcıya gider; gizli veri göndermeyin. Testler sentetik içerikle yapıldı. Ücretli API anahtarı/hesabı etkinleştirilmedi; Qwen servisi değiştirilmedi.

### YH değerlendirme ve görevler

- `motor/yolharitasi/eko/model_degerlendirme.py` kategori başına canlı API testi ve kalıcı JSONL sonuç özeti sağlar. Kategoriler: kodlama, planlama, araştırma, Türkçe, araç, JSON, görsel, diğer. Canlı katalog önkoşulu ve dönen model kimliği kontrol edilir; anahtar, başlık ve yanıt gövdesi kaydedilmez.
- Komutlar: `yh eko omniroute test <model-id> --kategori <kategori>`, `yh eko omniroute degerlendirme`, `yh eko omniroute gorevler`. Sonuçlar `yol-haritasi/_durum/eko/model-degerlendirme.jsonl` dosyasındadır. `gorevler` salt okurdur (D13): bekleyen testleri listeler, dosya yazmaz; aday modeller `kisi.toml [yerel_servis] degerlendirme_modelleri`'nden gelir. Eski `model-agent-gorevleri.jsonl` artık yazılmaz (varsa dokunulmaz). YH zamanlayıcısının işleri otomatik yürüttüğü doğrulanmadı.
- Model başına kategori durumu ayrıdır; test edilmemiş kategoriler `not_tested`, başarısızlıklar ve son test zamanları özette görünür. Görsel model testi yapılmadı. Otomatik görev yönlendirme ve kota yedeği henüz uygulanmadı.

### Kaynak, güvenlik ve geri alma

- Gemma CPU'da çalıştı; son ölçümde 3.25 GiB boş RAM ve GPU'da 8.69 GiB boş VRAM vardı. Qwen servisi çalışır bırakıldı. Modelleri otomatik sırayla yükleyip kapatma mekanizması eklenmedi.
- YH sırrı Windows Kimlik Bilgisi Yöneticisi'ndeki `OmniRoute/yh` girdisinden okunur. OpenCode anahtarı `OMNIROUTE_API_KEY` ortam adıyla tanımlanır; sır depoya eklenmez. Ücretli sağlayıcı veya otomatik ücretli fallback etkin değil.
- Yeni YH değerlendirme modülünü geri almak için yalnızca `motor/yolharitasi/eko/model_degerlendirme.py` ve ona eklenen CLI seçenekleri kaldırılır; JSONL kayıtları ayrıca korunabilir. OpenCode geri alma için yalnızca `%USERPROFILE%\.config\opencode\opencode.jsonc` dosyasında bu çalışma sırasında değişen OmniRoute sağlayıcı/ajan bölümünü önceki yedekten geri yükleyin. Mevcut Claude Code ayarlarına dokunulmadı.

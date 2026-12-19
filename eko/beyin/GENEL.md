# VAREZ çalışma merkezi

Bu klasörün altındaki bütün projeler tek genel beyni kullanır (`01-VAREZ-MOTORU/CLAUDE.md` ve bu dosya). VAREZ motorlarında 2. `CLAUDE.md` / `AGENTS.md` tutulmaz; yalnızca ≤25 satırlık teknik `MOTOR.md` kartı bulunur.

## Genel beyin

Bütün projelerin, motorların ve modellerin ortak kuralları. Motorlara özel ikinci beyin yazılmaz: her motorun kökünde yalnız teknik kimlik taşıyan `MOTOR.md` bulunur; tüm iş akışı merkezi `01-VAREZ-MOTORU/skills/` altındaki tek `SKILL.md` dosyalarından okunur. Güvenlik sınırları hiçbir projede gevşetilmez.
- **Dönüş Hatırlatması (Zorunlu):** Bir motora veya ertelenmiş projeye girildiğinde önce kendi `MOTOR.md` kartındaki `Plan / Hatırlatma` satırı ve `01-VAREZ-MOTORU/docs/MOTOR_HATIRLATMALARI.md` içindeki ilgili başlık kontrol edilir; bekleyen birleştirme/düzeltme/arşiv işi kullanıcıya ilk yanıtta kısaca hatırlatılır.

### Katmanlar

- **Yol Haritası = beyin:** kayıt, plan, karar, grafik, indeks, koordinasyon, kokpit.
- **VAREZ = yürütme:** ajanlar, modeller, kaynak paylaşımı, skill, MCP, hook.
- Her proje kendi git deposunu korur. Projede yalnız hafif `.yolharitasi.toml` kimlik ve bağlantı dosyası durur.
- Makineye özel yol, makine adı, adres ve port ayardan okunur; koda ve ortak belgeye sabit yazılmaz.

### Çalışma biçimi

- Dil: belgeler ve kullanıcıya görünen metin Türkçe, düz ve kısa.
- **Tüm projelerde otomatik harita/plan tespiti ve amaca göre `yh-kur`:** Herhangi bir proje açıldığında (kullanıcıdan `/yh-kur` beklemeden) önce salt okuma `py -3 C:/VAREZ-SIRKET/00-YOL-HARITASI/ROADMAP/yh.py kur --tespit <proje> --json` çalıştırılır. Harita, plan veya amaç eksikse proje türüne (yeni/yarım) göre amaç soruları sorulur; onaydan sonra `yh kur --otomatik <proje> --amac "<asıl amaç>" --onay` (ve yarım projede `yh yarim --hepsi`) ile amaca uygun yol haritası ve plan otomatik kurulur.
- Önce amaç ve analiz: yeni ya da devralınan işte ürün amacını çıkar, önceki durum ve günlük kayıtlarını oku, sonra planla.
- Seçenek listesi yerine çıkarım ve gerekçeli öneri ver.
- Sıradaki iş projenin yol haritasından gelir. Bütün planı okuma; maddeyi ve gerektirdiği bölümü oku.
- Yolda bulunan yeni iş ve güvenlik açığı hemen haritaya kaydedilir; güvenlik açığının kaydına gizli değer yazılmaz.

### Kanıt ve kalite

- Test sonucu, commit, ölçüm uydurulmaz. Yarım iş yarım diye yazılır.
- İş testiyle birlikte biter; madde kanıtla kapatılır.
- Özgün şekil, veri ve dosya bozulmaz. Silmeden ve üstüne yazmadan önce hedefe bak.

### Sınırlar

- Gizli anahtar, token ve şifre hiçbir depoya yazılmaz.
- Paket ya da eklenti kurulumu, ağdan indirme, başka projenin deposuna yazma ve geri alınması zor işler kişiye sorulur.
- Force push, `--mirror` ve uzak dal silme yok.
- Commit ve push yetkisi projenin kendi kuralından gelir; kural yoksa sorulur.
- Korunan yollar (`.claude/`, CLAUDE.md, ayar ve hook dosyaları): önce fark gösterilir, kişi onayından sonra yazılır.

### Hafıza ve beceriler

- Hata çözülünce ya da yöntem oturunca ders yazılır (belirti, sebep, çözüm, nasıl yakalanır). Aynı hataya iki kez düşülmez.
- Ortak ders kasası (BEYİN) yalnız okunur; yeni ders projenin kendi hafızasına yazılır.
- Ajan veya motor başına ayrı `CLAUDE.md` / `AGENTS.md` yok: bütün motorlar bu tek beyni, kendi `MOTOR.md` teknik kartını, merkezi `01-VAREZ-MOTORU/skills/` altındaki `SKILL.md` dosyasını ve yol haritasını kullanır.

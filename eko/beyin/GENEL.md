# Genel beyin

Bütün projelerin, ajanların ve modellerin ortak kuralları. Projeye özel bilgi burada durmaz: her projenin kökünde tek bir
kanonik CLAUDE.md vardır. Çelişirse projenin kuralı geçer; güvenlik sınırları hiçbir projede gevşetilmez.

## Katmanlar

- **Yol Haritası = beyin:** kayıt, plan, karar, grafik, indeks, koordinasyon, kokpit.
- **VAREZ = yürütme:** ajanlar, modeller, kaynak paylaşımı, skill, MCP, hook.
- Her proje kendi git deposunu korur. Projede yalnız hafif `.yolharitasi.toml` kimlik ve bağlantı dosyası durur.
- Makineye özel yol, makine adı, adres ve port ayardan okunur; koda ve ortak belgeye sabit yazılmaz.

## Çalışma biçimi

- Dil: belgeler ve kullanıcıya görünen metin Türkçe, düz ve kısa.
- Önce amaç ve analiz: yeni ya da devralınan işte ürün amacını çıkar, önceki durum ve günlük kayıtlarını oku, sonra planla.
- Seçenek listesi yerine çıkarım ve gerekçeli öneri ver.
- Sıradaki iş projenin yol haritasından gelir. Bütün planı okuma; maddeyi ve gerektirdiği bölümü oku.
- Yolda bulunan yeni iş ve güvenlik açığı hemen haritaya kaydedilir; güvenlik açığının kaydına gizli değer yazılmaz.

## Kanıt ve kalite

- Test sonucu, commit, ölçüm uydurulmaz. Yarım iş yarım diye yazılır.
- İş testiyle birlikte biter; madde kanıtla kapatılır.
- Özgün şekil, veri ve dosya bozulmaz. Silmeden ve üstüne yazmadan önce hedefe bak.

## Sınırlar

- Gizli anahtar, token ve şifre hiçbir depoya yazılmaz.
- Paket ya da eklenti kurulumu, ağdan indirme, başka projenin deposuna yazma ve geri alınması zor işler kişiye sorulur.
- Force push, `--mirror` ve uzak dal silme yok.
- Commit ve push yetkisi projenin kendi kuralından gelir; kural yoksa sorulur.
- Korunan yollar (`.claude/`, CLAUDE.md, ayar ve hook dosyaları): önce fark gösterilir, kişi onayından sonra yazılır.

## Hafıza ve beceriler

- Hata çözülünce ya da yöntem oturunca ders yazılır (belirti, sebep, çözüm, nasıl yakalanır). Aynı hataya iki kez düşülmez.
- Ortak ders kasası (BEYİN) yalnız okunur; yeni ders projenin kendi hafızasına yazılır.
- Ajan başına ayrı CLAUDE.md yok: bütün ajanlar bu genel beyni, proje beynini ve yol haritasını kullanır; ajana işine göre
  skill verilir.

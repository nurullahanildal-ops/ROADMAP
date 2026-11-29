# Yapılanlar

## Sade anlatım

<!-- yh:sade -->
### Harita paneli: işi kaydetme ve gönderme düğmeleri

- **Ne yapıldı:** Harita panelindeki dört düğmeye basınca artık önce bir onay penceresi açılıyor; kişi onaylamadan hiçbir şey yapılmıyor.
- **Neden:** İşi kaydetmek, ana dala birleştirmek ya da dışarı göndermek geri alınması zor adımlar. Yanlışlıkla basılan bir düğme kişiye sorulmadan bunları yapmamalı.
- **Ne kazandırdı:** Kişi pencerede ne olacağını okuyup onaylıyor ya da vazgeçiyor. Vazgeçerse hiçbir şey değişmiyor. Koşu sürerken düğmeler çalışmıyor; bu sayede yarım iş kaydedilmiyor.
- **Ne kaldı:** Bu düğmelerin arkasındaki asıl kaydetme ve gönderme işleri ayrı maddelerde; onlar bitene kadar düğme bir uyarı gösteriyor. Hepsini birlikte sınayan testler de sırada.
<!-- /yh:sade -->

## Olgular (kod yazar, elle değiştirme)

<!-- yh:olgu -->
# yapilanlar (son koşu; 8 olay)

## Amaç: Harita (9. parça)
- MOT-HRT-34b Düğmeye basınca ne olacağı sorulur, onaysız hiçbir şey yapılmaz.
  kanıt: test 8/8 yeni test_harita_kosislem (beyaz liste, öneri->onay penceresi->uygula, vazgeçte yazma yok, öneri hatasında pencere yok, sürücü canlıyken ret); tam takım 1120 koşuldu, 2 hata önceden var (test_bekci, test_kasa_temiz); ruff + mypy temiz; dosya: eklenti/yh-harita/extension.js, harita/harita.html, tests/test_harita_kosislem.py; not: commit/push/depo motor komutları 33a/b/d/e'de, onlarsız öneri hatası gösterilir

- İlerleme: 389 bitti · 6 iptal · 73 açık
<!-- /yh:olgu -->

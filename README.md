# yol-haritasi (`yh`)

[English](README.en.md)

Kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar, doğru analizi yapar,
doğru soruyu sorar. Dosyaları düzenler, projenin ana haritasını gösterir; kişi uyurken plan ilerler. Bir konuda ayrıntılı plan
çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol gösterir ve token tasarrufu sağlar.
Projeyle ilgili araştırma yaparak fikri geliştirir. Bir dış ajan da yh'yi sürebilir; sorular kişinin telefonuna gider.

Claude Code için bir skill ve motor. Yeni sohbette `/yh` yaz; Claude kaldığın yeri söyler, sıradaki işi alır, kanıtla kapatır
ve sonunda ne yapacağını yazan SONRAKİ ADIM kartını verir. Harita düz md notlarında durur; durumu motor tutar, Claude notları
ayrıştırmaz.

## Ne işe yarar

- **Yeni proje:** başlangıç hattı fikirden plana götürür: amaç ve kapsam, benzer yazılım, kararlar, dallar, maddeler, dosya
  düzeni. Plan bitmeden kod başlamaz (kod kapısı).
- **Yarım proje:** "projeme kur" dersin; önce salt okuma keşif, var olan planlar maddeye çevrilir. Onaysız dosya yazılmaz.
- **Kişi uyurken:** gece koşusu maddeleri alt ajan zinciriyle sırayla yürütür; her madde için model ve eforu kendisi seçer,
  limitte bekler, sabaha rapor ve toplu soru bırakır.
- **Token tasarrufu:** her oturum kalınan yerden, en az okumayla başlar; madde paketi küçük, tasarımın yalnız gereken bölümü
  okunur.
- **Kaldığın yer:** oturum açılınca son iş, sıradaki iş ve yarım iş kendiliğinden gelir.
- **Roadmap notu:** projenin içindekiler sayfası. Biten üstü çizili, yarım `--`, yeni ★, şimdi ▶. Ayrıca soy ağacı
  (harita panelinde) ve bitiş tahmini (`Bitiş`).
- **Kanıtsız bitti yok:** madde commit, test ya da ölçümle kapanır; doğrulama geçmezse sorun açılır.
- **Toplu soru:** kişiye soru seçenekli ve önerili gelir, bir kez cevaplanır, bir daha sorulmaz.
- **Dış ajan:** başka bir ajan `yh fikir baslat "<not>" --json` ve `yh fikir surdur <kimlik> --json` ile fikri adım adım
  sürer; sorular `yh kutu` içinde toplanır, `yh cevap` ile döner. Sözleşme (komutlar, JSON alanları, hata kodları):
  [surucu.md](skills/yh/reference/surucu.md); telefona gönderim: [kanal.md](skills/yh/reference/kanal.md).
- **Fikir hattı:** "şunu ekleyelim" dersin; fikir araştırılır (projede var mı, hazır açık kaynak var mı), kanıtıyla haritada
  doğru yere konur.

## Kısa yollar

<!-- komut-tablosu:basla -->
| Komut | Ne yapar |
|---|---|
| `/yh-fikir` | Yeni fikir: soru turu, araştırma, haritaya yerleştirme |
| `/yh-gece` | Gece koşusu: limitte bekler, sabaha rapor bırakır |
| `/yh-ikinci` | İkinci ajan: koşu sürerken seçtiğin madde, çakışma denetimiyle |
| `/yh-kos` | Gündüz koşusu: alt ajan zinciri, sen yazınca durur |
| `/yh-sorgula` | Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala |
| `/yh-soru` | Ters giden konuyu teşhis et: kanıt, kök neden, soru turu, fikre devir |
| `/yh-tumyapilanlar` | Başından beri yapılanların tamamı |
| `/yh-yapilanlar` | Son koşuda yapılanlar, sade dille |
| `/yh` | Kaldığın yerden sür (boş = devam) |
| `/yh <ID>` | O maddeyi başlat |
| `/yh sorular` | Bekleyen soruları tek turda sor |
| `/yh pano` | İlerleme + harita paneli |
| `/yh <not>` | Önceki çıktıya ek not |
| "projeme kur" | `yh-kur` skill'i: keşif + kurulum planı |
<!-- komut-tablosu:son -->

Sık kullanılan motor komutları: `yh sor kaldigimiz_yer` · `yh sira` · `yh basla` · `yh bitti <ID> --kanit "…"` · `yh ekle` ·
`yh sorun` · `yh devir` · `yh hat durum` · `yh kos durum` · `yh dogrula` · `yh saglik` · `yh gizlilik`

## Kurulum

Gerekli: Python 3.11+ (yalnız standart kitaplık, ek paket yok), git, Claude Code. Harita için VS Code (yoksa tarayıcı).

Eklenti olarak (Claude Code):

    /plugin marketplace add https://github.com/nurullahanildal-ops/ROADMAP
    /plugin install yh@yol-haritasi

Kullanıcı düzeyi kurulum (VS Code eklentisi dahil; tek komut, proje bağımsız; repo `~/.yol-haritasi` klasörüne iner):

    # Linux / macOS
    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME/.yol-haritasi" && python3 "$HOME/.yol-haritasi/kur.py"

    # Windows (PowerShell)
    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME/.yol-haritasi"; py -3 "$HOME/.yol-haritasi/kur.py"

Güncelleme: aynı `kur.py` komutuna `--guncelle` ekle. Kurulum var olan dosyanın üstüne sormadan yazmaz.
Biçim yükseldiyse kurulum söyler: her projede `yh goc` (bakar), sonra `yh goc --uygula`.

Kaldırma: `python3 "$HOME/.yol-haritasi/kur_kullanici.py" --kaldir` (Windows `py -3`). Yalnız kurulumun eklediği
silinir (kayıt `~/.claude/yh-kurulum.json`); `~/.claude` kurulum öncesine döner. Sonra `~/.yol-haritasi` elle silinir.

İlk adım: projende Claude Code'u aç, "projeme kur" yaz (yarım proje) ya da `/yh-fikir <fikrin>` ile başla (yeni proje).

## Uzak makine (F-0060)

Ağır komutu ikinci bir Windows makinesinde koşturmak için `~/.yolharitasi/makineler.toml` dosyasına `[[makine]]` yaz, projede `[kos] makineler` ile aç; kapalıyken hiçbir şey değişmez. `yh uzak <makine> -- <komut>`: HEAD ayrı dala itilir, uzakta ayrı iş ağacında koşar, çıkış kodu ve günlük döner. Yalnız SSH anahtarı (parola yok); gizli bilgi bulunursa kişiye sorulmadan gitmez. Harita ve kayıt yalnız ana makinede kalır. Ayrıntı: `docs/TASARIM.md` §30.

## Sürümler

Değişiklikler ve sürüm düzeni: [CHANGELOG.md](CHANGELOG.md). Sürümler `vX.Y.Z` etiketiyle çıkar.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).

Yapay görünümlü arayüz iz listesi (`motor/yolharitasi/arayuz_iz.py`) şuradan uyarlandı:
[heydamir/unslop, CC BY 4.0](https://github.com/heydamir/unslop). Kod alınmadı.

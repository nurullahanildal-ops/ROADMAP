# yol-haritasi (`yh`)

[English](README.en.md)

Kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar, doğru analizi yapar,
doğru soruyu sorar. Dosyaları düzenler, projenin ana haritasını gösterir; kişi uyurken plan ilerler. Bir konuda ayrıntılı plan
çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol gösterir ve token tasarrufu sağlar.
Projeyle ilgili araştırma yaparak fikri geliştirir. Bir dış ajan da yh'yi sürebilir; sorular kişinin telefonuna gider. Birden çok projeyi tek çalışma alanında toplar: kayıtlı projeler izin engeli olmadan gezilir, kokpitten seçilir; bir asistan (ör. Varez) bu kayıtla işi doğru projeye, o projenin kuralları ve skill'leriyle yönlendirir.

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
| `/yh-ikinci` | İkinci ajan: koşu sürerken seçtiğin madde, çakışma denetimiyle |
| `/yh-kos` | Koşu: işler sırayla yürür, sen durdurana kadar sürer (dur, durum) |
| `/yh-sorgula` | Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala |
| `/yh-soru` | Ters giden konuyu teşhis et: kanıt, kök neden, soru turu, fikre devir |
| `/yh-yapilanlar` | Son koşuda yapılanlar, sade dille (tum = başından beri) |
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

Codex, Gemini (Antigravity + Gemini CLI) ve OpenCode için aynı komutlar:

    py -3 "$HOME/.yol-haritasi/kur_kullanici.py" --saglayici hepsi   # ya da codex | gemini | opencode

Güncelleme: aynı `kur.py` komutuna `--guncelle` ekle. Kurulum var olan dosyanın üstüne sormadan yazmaz.
Biçim yükseldiyse kurulum söyler: her projede `yh goc` (bakar), sonra `yh goc --uygula`.

Kaldırma: `python3 "$HOME/.yol-haritasi/kur_kullanici.py" --kaldir` (Windows `py -3`). Yalnız kurulumun eklediği
silinir (kayıt `~/.claude/yh-kurulum.json`); `~/.claude` kurulum öncesine döner. Sonra `~/.yol-haritasi` elle silinir.

## Kullanım sırası

Yeni ya da yarım, her projede aynı üç adım. Projende Claude Code'u aç:

1. `/yh-kur` (ya da "projeme kur"): salt okuma keşif, onayınla kayıt. Yarım projede kayıt onayı devralma zincirini
   kendiliğinden başlatır (amaç, ağaç, test tabanı, karar sorgusu, güvenlik, toplama, yeni sıra). Yeni projede plan hattı
   açılır; plan bitmeden kod başlamaz.
2. `/yh sorular`: zincirin biriktirdiği onaylar ve plan soruları tek turda. Cevap gelince zincir sürer.
3. `/yh-kos`: kalan işler sırayla yürür, sen `/yh-kos dur` diyene kadar. İzleme `/yh-kos durum`. Yeni soru çıkarsa 2'ye dön.

`/yh-sorgula` bu sıraya girmez: yarım projede zincir sorguyu kendisi yapar, koşu açık kritik bulguda kendisi durur.
Sonradan şüphe olursa elle çalıştırılır. Gün içinde: `/yh` (kaldığın yer), `/yh-fikir <not>` (yeni iş), `/yh-soru
<şikâyet>` (ters giden), `/yh-yapilanlar [tum]` (ne yapıldı), `/yh-ikinci KOD` (koşu sürerken ek iş).

## Uzak makine (F-0060)

Ağır komutu ikinci bir Windows makinesinde koşturmak için `~/.yolharitasi/makineler.toml` dosyasına `[[makine]]` yaz, projede `[kos] makineler` ile aç; kapalıyken hiçbir şey değişmez. `yh uzak <makine> -- <komut>`: HEAD ayrı dala itilir, uzakta ayrı iş ağacında koşar, çıkış kodu ve günlük döner. Yalnız SSH anahtarı (parola yok); gizli bilgi bulunursa kişiye sorulmadan gitmez. Harita ve kayıt yalnız ana makinede kalır. Ayrıntı: `docs/TASARIM.md` §30.

## İkinci makine: ekip kipi (F-0067)

Laptop ya da başka geliştirici aynı haritada, ana makineyi beklemeden ve çakışmadan çalışır. Her makine kendi klonu,
kendi Claude hesabı ve kendi işlemcisiyle koşar; uyum git ile olur (K-0321).

1. yh'yi kur (yukarıdaki Kurulum), sonra makineyi denetle:
   `py -3 "$HOME/.yol-haritasi/kur_kullanici.py" --eksikleri-kur` (Linux / macOS `python3`). git, Python, uv, gh ve girişi,
   Claude Code, skill-creator eklentisi, VS Code paneli denetlenir; eksikler tek tek sorulup kurulur. İkinci Claude
   hesabıyla çalışılacaksa `--hesap <dizin>` ekle.
2. Projeyi GitHub'dan klonla.
3. Makine adı ve rol: `git config yh.makine laptop`, `yh ekip kip uye`. Ana makinede bir kez `yh ekip kip ana`.
4. Koş: `/yh-kos`. Her seçimde `git fetch`; madde `refs/yh/sahip/<id>` ile sahiplenilir (iki makine aynı maddeyi
   alamaz). Üye makine işi `yh/<makine>/<id>` dalında yürütür; madde kapanınca commit, dal itilir, `gh pr create`.
5. Ana makinede `yh ekip al`: bekleyen dallar ve çakışma durumu; `yh ekip al sina <dal>`: birleşik hâli geçici ağaçta
   test; `yh ekip al birlestir <dal>`: ana dala alır, üretilen notları yeniler. Push kişiye sorulur. Sahiplik, madde ana
   dalda `[x]` görününce kalkar.

Harita notları birleşmede çakışmaz: `.gitattributes` üretilen notları ve alan notlarını yh birleştirme sürücüsüne bağlar
(`yh ekip kip` sürücüyü klonun git ayarına yazar). `_durum/`, `.yolharitasi/`, `.yh-is/` makineye özeldir, git izlemez.

Depo LAN'daki Gitea'dan klonlanacaksa laptop için devir kartı şablonu `motor/yolharitasi/eko/katilim.py` içindedir
(`katilim_karti`): Gitea adresi, SSH anahtarı, kurulumlar, klon, rol, test komutları ve ilk görevler tek kartta.
Gerçek değerli, bu laptopa göre doldurulmuş kart: `yol-haritasi/rapor/laptop-katilim-karti.md`.
Katılım adımlarını klonun içinde `py -3 kur_kullanici.py --katilim` salt okuyarak denetler.

## Sürümler

Değişiklikler ve sürüm düzeni: [CHANGELOG.md](CHANGELOG.md). Sürümler `vX.Y.Z` etiketiyle çıkar.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).

Yapay görünümlü arayüz iz listesi (`motor/yolharitasi/arayuz_iz.py`) şuradan uyarlandı:
[heydamir/unslop, CC BY 4.0](https://github.com/heydamir/unslop). Kod alınmadı.

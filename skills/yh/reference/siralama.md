# Sıralama ve kapılar

Sıraya giremez: bağımlılığı bitmemiş; `[?]` `[!]` `[-]`; havuzda (`onay:: havuz`); üstü kişi kararı / engel bekleyen; döngüde;
kapı arkasında: `kisi::` alanı, korunan yola dokunan `dosyalar::` (onay yoksa), otomatik sürücüde kişi kategorisi.

Hazırlar sırası: P0 (açık sorunu çözen) → P1 (canlıyı bozan) → önünü açtığı iş sayısı → elle öncelik (P2 > yok > P3) → aynı alan
(bağlam değişmez) → numara sırası.

Alt-dal kilit modu (`[kos] yurutme_kipi = "alt_dal"`): Başlanmış aktif alt dal (`[/]` veya kısmen bitmiş) sıranın en
önünde kilitlenir; araya giren yeni fikir/cevap/P1 aktif alt dalı bölmez, yalnız aktif alt dalı kıran P0 bloker araya
girebilir. Alt dal ideal boyutu 3–6 iç adımdır (`teslimat_kapisi:: <komut>`, tek sıcak dal `yh/dal/<ALT-DAL>`).

Dal güvenliği: `yh dal-bekci tara|cakisma|tasi|temizle-agac` birleşmemiş dalları tarar, tekrar kod yazmayı önler ve testi
geçen dalları `yh/arsiv/` etiketiyle yerel ana dala taşır (push yok, `-D` yok).

Kapıyı yalnız kişi açar: maddeye `- onay:: kişi <tarih>` yazılır ya da kişi `yh basla <ID> --zorla` der (günlüğe yazılır).

Yeniden planlama: küçük olanı (`yh bagla`, `yh oncelik`, çözüm maddesi) kendin yap, nedenini `--neden` ile yaz. Yapısal olanı
(`yh yeniden <ID> --islem iptal|kategori|tasi|elle`) öneri notu açar, madde `[?]` olur; kişi onaylarsa `yh uygula <not>`.

---
tur: plan
dugum: mot-kos-50
tarih: 2026-11-28
---
# MOT-KOS-50 Kayıp: 22:25'te çalışma ağacı 19:45 stash hâline döndü; 19:45–22:25 commit'lenmemiş iş (Durdur düğmesi kodu, MOT-KOS-41…45, F-0022/23/24 maddeleri, olaylar) silindi; kurtarma ve önleme

- Madde: [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50|MOT-KOS-50]]
- Kabul: kişi kurtarma yolunu seçer (oturum dökümü / dosya yedeği / yeniden yap); kaybolan maddeler ve kod geri gelir ya da bilerek bırakılır; işçinin geri yükleme yolu başka işin değişikliğine dokunamaz (test)

## Ne oldu (oturum dökümü `acd5ed3b`, MOT-KOS-46 işçisi)

1. 22:22:54 `git stash -q && unittest …`: önceden var olan test hatasına bakmak için bütün ağaç stash'e girdi
   (stash commit `c87a275`, 22:24:44, ebeveyn 5312b7a).
2. 22:24:50 `git stash pop`: sırada kalan eski stash (19:45, 0ddc2878 oturumunun, hiç geri alınmamış) açıldı; yarım kaldı.
3. 22:25:00 `git checkout stash@{0} -- . && git reset -q`: 19:45 hâli bütün izlenen dosyaların üstüne yazıldı.
4. 22:25:18 `git checkout c87a275 -- .` izin sınıflandırıcısınca reddedildi; işçi "kişi kararı gerek" dedi.
Aynı "stash → test → pop" deseni bugün en az 5 işçi oturumunda var (paylaşılan çalışma ağacında).

## Uygulama planı

Kurtarma (kişi seçerse):
1. Şimdiki hâlin yedeği: izlenen dosyaların ağacı commit nesnesi olarak `refs/yh-kurtarma/oncesi` adıyla saklanır (çalışma
   ağacına dokunmaz). Geri dönüş: `git restore --source=refs/yh-kurtarma/oncesi --worktree -- .`
2. Üç yollu birleştirme yalnız git nesneleriyle (deneme yapıldı): taban = 19:45 stash ağacı, şimdi = 22:25 sonrası, kayıp =
   `c87a275`. 64 kayıp dosyanın 49'u temiz birleşir. 15 çakışma:
   - sona ekleme (olay günlüğü, Plan yürütücü 8, Harita 9, Başlangıç hattı 5): iki taraf da alınır, önce kayıp sonra şimdi;
   - anlamı aynı (MOT-HRT-16f bitti; YAY-HER-1n-1 bloğu): kayıp taraf alınır (panel cevapları zaten içinde);
   - `cevap_iletildi.json`: iki listenin birleşimi; `gece_raporu.md`, `limit.json`, `sen_yokken_gorulen`: şimdiki (daha yeni);
   - üretilmiş görünümler (Roadmap, SIMDI, Bitiş, Harita.html, devir.md): sonra `yh uret`.
3. Sonuç ağacı çalışma ağacına yazılır (`git restore --source=<sonuç> --worktree -- <değişen yollar>`); index'e dokunulmaz.
4. Denetim: Durdur kodu geri, MOT-KOS-40…45, MOT-HRT-30/31 haritada, olay günlüğünde 19:40–22:25 kayıtları, `yh dogrula`
   kayıp kaynaklı iki HATA'yı vermez, F-0025/26/27 maddeleri duruyor, test takımı çalışır (MOT-KOS-46'nın yarım kodu da
   geri gelir: o madde `[/]` yarım iş olarak kalır).
5. Kişi isterse kurtarılan hâl hemen commit'lenir (bir daha kaybolmasın).

Önleme (ayrı alt maddeler):
- İşçi kancası `git stash`, `git checkout -- …`, `git restore`, `git reset --hard`, `git clean` komutlarını işçi oturumunda reddeder;
  paket "Yasak" satırına da yazılır. Önceden var olan test hatası için stash yerine geçici `git worktree` ya da koşu tabanı.
- Test: geçici depoda işçi kancası bu komutları reddeder; izin verilen git okuma komutları geçer.
- Ders: "Paylaşılan ağaçta stash ile önceki hâle bakmak başka işi siler".

## Riskler

- Kayıp hâlde MOT-KOS-46 işçisinin bitmemiş kodu da var; testler kırmızı olabilir (o madde zaten kapanmamıştı).
- Kayıp hâl 22:24:44'te alındı; 22:24:44–22:25:00 arası yazılan olursa gelmez (döküm: o arada yazı yok).
- Başka oturum şu an yazıyorsa birleştirme onun yazısını ezebilir: uygulamadan önce sürücü durmuş olmalı, açık işçi yok.


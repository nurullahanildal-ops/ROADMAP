# EKO-DOG-1a: gerçek iki makine kabulü (ara rapor, 2026-12-11)

Durum: **kapanmadı**. 7 koşuldan 4'ü gerçek iki makinenin kaydıyla kanıtlı, 3'ü eksik.
Kaynak: yerel git geçmişi, uzak izleme ref'leri, `_durum/olaylar.jsonl`. Bu adımda push / PR / uzaktan başlatma yapılmadı.
Not: ilk bakışta bir kez `git fetch -n` çalıştı (yalnız okuma, Gitea'dan `yh/laptop/eko-byn-1b` ref'i geldi).

Makineler: ana (masaüstü, bu rapor), laptop (uye). Ortak uzak GitHub, Gitea ayna.

## Kanıtlı

| koşul | kanıt |
|---|---|
| push / pull | `git reflog show refs/remotes/github/main`: 197 `update by push`; `fetch --quiet --prune github: fast-forward` (306a5475, 2026-12-10 22:56). `origin/main` (Gitea) = `github/main` = 7fab9e14 |
| bağımsız dallar + birleştirme | `github/yh/laptop/*` dalları; ana makine `yh ekip al` ile birleştiriyor: 11c2dac2 (`yh/laptop/eko-byn-2b`, uç be672bba, main'de), db65d4a9 (`mot-kos-144`). Olay: 37 `ekip_oto_al` |
| eşzamanlı sahiplik | `yh ekip liste`: EKO-DOG-1A ana (dal main) ile EKO-BYN-1B / 7 / 8 laptop aynı anda sahipli. Olay `kos_ekip_bekle`: "EKO-BYN-1b başka makinede sahipli (makine laptop, 2026-12-11T01:06:29+03:00)" |
| çakışma | `ekip_oto_al_red` 2026-12-10T21:22:13: `yh/laptop/mot-kos-143` (uç c72064ba) çakıştı, dal birleştirilmedi; laptop tarafında `origin/main` içeri alındı (d154fa94, 9e0c9d4b). Ayrıca 2026-12-08T05:20:35 itmede gerçek `non-fast-forward` reddi |

Yerel testler (2026-12-11): `test_ekip_sahip`, `test_ekip_uzak`, `test_ekip_al`, `test_sinama_kuyruk`, `test_ekip_kos`,
`test_ekip_esit`, `test_ekip_terk`: 159 test, OK. Sahiplik / istek ref yarışı ve "iki makine aynı SHA'yı almaz" burada
yerel sahte uzakla sınanır; gerçek iki makine kanıtı sayılmadı.

## Eksik

| koşul | neden | canlı sınama adımı (laptop açıkken, yetkili oturum) |
|---|---|---|
| PR + merge | Birleştirme `yh ekip al` ile yapılıyor; geçmişte PR izi yok | Laptop deneme dalı iter; `gh pr create`, `gh pr merge --merge`; PR numarası ve merge SHA buraya |
| iki yönlü başlatma | Olay kaydında uzaktan başlatma izi bulunamadı | Ana: `yh ekip baslat laptop`; sonra laptop: `yh ekip baslat <ana adı>`; iki yönde nabızda koşu görülür |
| bağlantı kesintisi | Yalnız yerel test (`test_ulasilamayan_uzak_sahipli_sayilmaz`) | Laptop ağı kesilir, `yh ekip liste` ve bir sahiplenme denenir; ağ açılır, eşitleme görülür; çıktılar buraya |

F-0081'deki öteki kabul grupları (Ekosistem, Bilgi, Dosya, Kokpit) bu maddenin değil, EKO-DOG-2a..5b'nin işi.

## Karar ve engel (2026-12-11)

K-0879 (kişi, panel): üç eksik koşul laptop açıkken birlikte denenecek.
Alt ajan oturumunda denenmedi: üçü de push, ağ, PR ya da öteki makinede iş başlatma ister; alt ajan sözleşmesi bunları yasaklar.
Gereken: yetkili ana oturum (kişi laptop başındayken) yukarıdaki "canlı sınama adımı" sütununu uygular, çıktıları buraya yazar.

## Deneme 3 (ana oturum, 2026-12-11 02:26)

- `ssh laptop`: `Permission denied (publickey)`. Laptop tarafı (laptop→ana başlatma, ağ kesintisi) buradan yürütülemez.
- `yh ekip baslat laptop`: oturumun izin denetimi reddetti (öteki makinede iş başlatma kişi onayı ister).
- İki makine de o an gece koşusundaydı (nabız: ana EKO-DOG-1a, laptop EKO-BYN-8).
- Var olan uzaktan denetim izi: laptop nabzında `kontrol_son` = ana'dan `dur` isteği, 2026-12-10T04:13:06, `ok: true`.
  Bu ana→laptop kanalının çalıştığını gösterir; başlatma kanıtı sayılmadı.
- PR + merge kişi yokken denenmedi.

Gereken (K-0881): kişi laptop başındayken; laptopa ssh anahtarı eklenir ya da laptopta elle oturum açılır, üç canlı sınama yapılır.

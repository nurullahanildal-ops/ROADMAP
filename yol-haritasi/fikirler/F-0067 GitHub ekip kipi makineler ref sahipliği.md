---
tur: fikir
id: F-0067
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
merdiven: 2
boyut: L
dogrulandi: evet
maddeler: mot-ekp-1, mot-ekp-1a, mot-ekp-1b, mot-ekp-2, mot-ekp-2a, mot-ekp-2b, mot-ekp-3, mot-ekp-3a, mot-ekp-3b, mot-ekp-4, mot-ekp-4a, mot-ekp-5, mot-ekp-5a, mot-ekp-5b, mot-ekp-6, mot-ekp-6a, mot-ekp-6b
ilerleme: 17/17
uygulandi: 2026-12-08
---
# F-0067 GitHub ekip kipi: makineler ref sahipliği, iş dalı ve PR ile çakışmasız çalışır; ssh uzak yuva silinir

## Amaç

Laptop ya da başka geliştirici depoyu GitHub'dan klonlar, yh kos --ekip ile iş alır; refs/yh/sahip/<id> atomik sahiplikle iki makine aynı işi almaz; iş kendi dalında itilir, PR açılır, ana makine test edip birleştirir; yarım ssh uzak yuva yolu kaldırılır

## Kabul

- İkinci makine depoyu GitHub'dan klonlar, `kur_kullanici` ile kurar, `yh kos --ekip` ile kendi koşusunu sürer; ana makinenin ssh'ına ihtiyaç yok.
- Madde seçmeden önce `refs/yh/sahip/<id>` `git push --force-with-lease=<ref>: origin` ile oluşturulur; ref varsa itme reddedilir: iki makine aynı maddeyi alamaz (çıplak depo üzerinde iki klonla yarış testi).
- Aynı alan / ortak `dosyalar` çakışma kuralı (sahiplik.py) uzak sahiplikleri de sayar.
- İş `yh/<makine>/<id>` dalında yürür, itilir, `gh pr create` açılır (gh yoksa dal adı ve elle PR yolu yazılır); kapanışta sahiplik ref'i silinir.
- `_durum/` makineye özel (git izlemez); üretilen Roadmap.md / SIMDI.md / Harita.html birleştirmede `yh uret` ile yeniden yazılır, çakışma çıkarmaz.
- Ana makinede `yh ekip al`: açık PR'lar, test sonucu, birleştir önerisi; push / merge kişiye sorulur.
- 24 sa güncellenmeyen sahiplik `yh ekip devral <id>` ile alınır.
- SSH uzak yuva yolu silinir; testler ve harita temiz.

## Boyut gerekçesi

L: yeni modül ekip.py + kos entegrasyonu + _durum izleme değişikliği + ~1500 satır ölü kod silme + 17 test dosyası.

## İç tarama

- SSH uzak yuva (F-0060): motor/yolharitasi/uzak_yuva.py 373, uzak_ssh.py 177, uzak.py 281, uzak_kapi.py 57, makine.py (ssh kısmı), 17 test (test_uzak_*, test_makine_*), panel "Laptopta başlat" (extension.js `uzakKomutu`, harita.html `uzakSon`), `.yolharitasi.toml [kos] makineler = ["laptop"]`, `git remote laptop`.
- Kullanım: olay günlüğünde yalnız 2 laptop başlatması; açık maddelerin hepsi ssh stdin yaması (MOT-KOS-117a-d, 120, MOT-BAS-157/158). K-0299 ile ölü kod.
- Sahiplik (motor/yolharitasi/sahiplik.py) makine-yerel olay günlüğüne bakar: iki makine aynı `[/]` maddeyi alabilir.
- `_durum/` git'te izleniyor (Harita.html, olaylar.jsonl, limit.json değişiklikleri git status'ta): iki makine her koşuda çakışır.
- Yeniden kullanılır: iş ağacı / yuva (yuva.py, denetci.py `canli_cakisma`), kos sonu commit / birleştir / push düğmeleri (push.py, depo.py), `kur_git.git_durumu`.

## Dış tarama

GitHub Issues ataması ve Claude Code bulut oturumu seçenekleri değerlendirildi, kişi git ref yolunu seçti (K-0298). Ref ile atomik kilit git'in kendi `--force-with-lease` davranışı; dış depo gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- yh sor benzer: 'laptop uzak ajan ssh', 'github klon uzak geliştirici dal' → MOT-KOS-104, 105f, 117c, MOT-BAS-157; kod: uzak*.py, makine.py, sahiplik.py; olaylar.jsonl laptop başlatma sayımı (2); git push --force-with-lease boş beklenen değer = yalnız yoksa oluştur

## Seçilen yol

kendimiz: git ref sahiplik + iş dalı + PR (K-0298); ssh yolu tümüyle silinir (K-0299).

## Neden hazırı değil

GitHub Issues her seçimde ağ + gh ister ve haritayı GitHub'a bağlar; bulut oturumu yh kos döngüsünü sürmez.

## Lisans

Kod alınmıyor.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-EKP

- 1 Ref sahipliği | dosyalar: motor/yolharitasi/ekip.py, motor/yolharitasi/sahiplik.py, tests/test_ekip_sahip.py
  - 1a Al / bırak / listele | sade: `ekip.al(id)` kök commit'li ref'i `--force-with-lease=refs/yh/sahip/<id>:` ile iter (varsa red), `birak` siler, `liste` `git ls-remote origin refs/yh/sahip/*`; içerik makine, zaman, dal; test: çıplak depo + iki klon yarışı
  - 1b Çakışma kuralına bağla | sade: sahiplik.py aynı alan / ortak `dosyalar` denetimi uzak sahiplikleri de sayar; 24 sa güncellenmeyen sahiplik bayat, `yh ekip devral` | sonra: 1a
- 2 Paylaşılan durum ayrımı | sonra: 1 | dosyalar: .gitignore, .gitattributes, motor/yolharitasi/kalip.py, tests/test_ekip_durum.py
  - 2a `_durum/` izlenmez | sade: `_durum/` gitignore'a; izlenen dosyalar `git rm --cached` (kişiye sorulur); kurulum kalıbı yeni projelerde de böyle açar
  - 2b Üretilen notlar | sade: Roadmap.md / SIMDI.md / Bitiş.md birleştirmede `merge=ours` + birleştirme sonrası `yh uret`; alan notlarında `[x]` satır birleşmesi testle doğrulanır | sonra: 2a
- 3 `yh kos --ekip` | sonra: 2 | dosyalar: motor/yolharitasi/kos.py, motor/yolharitasi/ekip.py, motor/yolharitasi/cli.py, tests/test_ekip_kos.py
  - 3a Seç-sahiplen-dal | sade: `git fetch` → sıradaki madde → `ekip.al` (red: sonrakine geç) → `origin/main`'den `yh/<makine>/<id>` iş ağacı
  - 3b Kapanış | sade: madde kapanınca dal itilir, `gh pr create` (yoksa elle yol yazılır), sahiplik bırakılır; dönen madde de bırakır | sonra: 3a
- 4 `yh ekip al` | sonra: 3 | dosyalar: motor/yolharitasi/ekip.py, eklenti/yh-harita/extension.js, tests/test_ekip_al.py
  - 4a PR listesi ve birleştirme önerisi | sade: `gh pr list` ya da `refs/heads/yh/*/*` uzak dalları; her biri için yerel iş ağacında tam test; birleştir önerisi, kişi onayıyla (kos sonu düğmeleriyle aynı onay yolu)
- 5 SSH uzak yuva ölü kodunu sil | sonra: 3 | dosyalar: motor/yolharitasi/uzak_yuva.py, motor/yolharitasi/uzak_ssh.py, motor/yolharitasi/uzak.py, motor/yolharitasi/uzak_kapi.py, motor/yolharitasi/makine.py, motor/yolharitasi/kos.py, motor/yolharitasi/cli.py, eklenti/yh-harita/extension.js, harita/harita.html, tests/, docs/TASARIM.md
  - 5a Kod ve testler | sade: uzak modülleri, makine.py ssh kısmı, kos.py uzak dalları, cli `uzak`, panel "Laptopta başlat", 17 test silinir; tam takım + ruff + mypy temiz
  - 5b Harita ve belge | sade: MOT-KOS-117a-d, 120, MOT-BAS-157/158 K-0299 ile `[-]`; F-0060 kartına "yerini F-0067 aldı"; TASARIM uzak bölümü ekip kipine; `[kos] makineler` ayarı ve `git remote laptop` kişiye sorulup kaldırılır | sonra: 5a
- 6 Laptop tarifi ve gerçek deneme | sonra: 4, 5 | dosyalar: README.md, docs/TASARIM.md
  - 6a Tarif | sade: klonla → `kur_kullanici` → `yh kos --ekip`; gh girişi; makine adı
  - 6b Gerçek deneme | sade: ana makine ve laptop aynı anda koşar; iki farklı madde alınır, aynı madde ikinci makineye verilmez, iki PR birleşir; rapor | sonra: 6a

## Etki

Laptop ve başka geliştiriciler ana makineyi beklemeden ve çakışmadan aynı haritada iş alır; ssh bakım yükü kalkar.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-1a|MOT-EKP-1a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-1b|MOT-EKP-1b]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-1|MOT-EKP-1]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-2a|MOT-EKP-2a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-2b|MOT-EKP-2b]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-2|MOT-EKP-2]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-3a|MOT-EKP-3a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-3b|MOT-EKP-3b]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-3|MOT-EKP-3]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-4a|MOT-EKP-4a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-4|MOT-EKP-4]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5a|MOT-EKP-5a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5b|MOT-EKP-5b]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5|MOT-EKP-5]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6a|MOT-EKP-6a]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6b|MOT-EKP-6b]], [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6|MOT-EKP-6]]
<!-- /yh:baglar -->

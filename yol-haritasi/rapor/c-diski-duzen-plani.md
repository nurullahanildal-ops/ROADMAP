# C diski düzen planı: sınıflama, hedef, silme, birleştirme (EKO-DSK-6b)

Tarih: 2026-12-10. Madde: EKO-DSK-6b. Girdi: [masaustu-envanteri-yeniden.md](masaustu-envanteri-yeniden.md) (EKO-DSK-6a).
Hedef kök: `C:\VAREZ-SIRKET\` (TASARIM §32, git deposu değil). Kişi isteği (2026-12-10): gereksizi sil, aynı işi yapıp
ikisi de gerekli olanları birleştir, düzen için not düş.

## 1. Sınıflama ve hedef yer

| Şu an | Sınıf | Hedef | Dalga |
|---|---|---|---|
| `C:\Projeler\varez-atolye` | küçük depo, temiz | `02-PROJELER\varez-atolye` | 3b |
| `C:\Projeler\Varez Robotics` | küçük depo, temiz | `02-PROJELER\Varez Robotics` | 3b |
| `C:\Projeler\Quest3-Workspace` | küçük depo, temiz | `02-PROJELER\Quest3-Workspace` | 3b |
| `C:\Projeler\VarezVoiceControl` | depo, temiz | `02-PROJELER\VarezVoiceControl` | 3b |
| `C:\Projeler\varez-spatial-interface` | depo, temiz | `02-PROJELER\varez-spatial-interface` | 3b |
| `C:\Projeler\VarezEternalcom` + `ETERNALCOM` | aynı proje, iki yer | `02-PROJELER\VarezEternalcom` (birleşik) | 3b, önce B1 |
| `C:\Projeler\Doublepc` | yh motoru, kirli (47) | `02-PROJELER\Doublepc` | 3b, önce commit |
| `C:\Projeler\Onur BukalemunColors` | yh motoru, kirli (26) | `02-PROJELER\Onur BukalemunColors` | 3b, önce commit |
| `C:\Projeler\Varez Modelleme Agent` | depo, kirli (10) | `02-PROJELER\Varez Modelleme Agent` | 3b, önce commit |
| `C:\Projeler\VarezIntercomApp` | depo, kirli (26), 10 GB | `02-PROJELER\VarezIntercomApp` | 3b, önce commit |
| `C:\FiveM-Dev` | depo, kirli (40), 3,7 GB | `02-PROJELER\FiveM-Dev` | 3b, önce commit |
| `C:\Projeler\GTA 5 FİVEM CLOTHİNG` | git yok, 41 KB | `02-PROJELER\FiveM-Dev\clothing` (B4) | 3b |
| `C:\Projeler\Video editör` | git yok (Remotion) | `02-PROJELER\Video editör` | 3b |
| `C:\Projeler\kayseri lojistik web site` | git yok, 1,5 GB | `02-PROJELER\kayseri lojistik web site` | 3b |
| `C:\Projeler\Varez Şirket` | VAREZ motoru, 36 GB, kirli (68) | `01-VAREZ-MOTORU` | 3c (servisler durur) |
| `C:\Projeler\yol-haritasi` + `yh-op` (worktree) | bu depo | `00-YOL-HARITASI\ROADMAP` (+ worktree) | 3d (koşu durmuşken, ayrı oturum) |
| `C:\VAREZ-SIRKET-REVIEW-EXPORT` | inceleme kopyası (uzak depo var) | `90-YEDEKLER\review-export` | 3e |
| `~\.lmstudio\models` (kalan Gemma) | model | `80-SERVIS\llm\models` (B2) | 3e |
| `~\.cache\huggingface` | ses modelleri | yerinde kalır; yolu `80-SERVIS\llm\README` yazar | — |

Kirli ağaç taşınmadan önce sahibi commit eder ya da stash'ler; manifest kirli işareti koyar (eko-dsk kuralı).

## 2. Silme listesi (kişi onayı 2026-12-10: hepsini sil; SİLİNDİ)

Her satırın kanıtı yanında. Hiçbiri başka bir yerden çağrılmıyor (grep: `Varez Şirket` ayarları, zamanlanmış görevler, yh kaydı).

| # | Yol | Boyut | Kanıt |
|---|---|---|---|
| S1 | `~\.lmstudio\models\lmstudio-community\Qwen3.5-9B-GGUF` | 6,5 GB | varez.toml'da yok; Qwen4 yerini aldı (2026-12-10) |
| S2 | `~\.lmstudio\models\mistralai\Ministral-3-14B-Instruct-2512-GGUF` | 9,1 GB | hiçbir ayarda yok |
| S3 | `C:\tmp\varez-perf-api36-*` (3 kopya) | 6,0 GB | aynı işin 3 kopyası, `.git` bozuk, 2026-08 |
| S4 | `C:\tmp\*.apk` (5 adet) | 1,2 GB | test için çekilmiş apk kopyaları |
| S5 | `C:\tmp\varez-studio-*-build`, `C:\tmp\android-cli-*` | 0,8 GB | geçici derleme |
| S6 | `80-SERVIS\llm\runtime\llama.cpp\_indirilen\*.zip` | 0,6 GB | açılmış ve kurulmuş; SHA256 INSTALL-REPORT'ta |
| S7 | `C:\Projeler\RoadMapSkill` | 4,5 MB | yol-haritasi'nın 2026-11-27 tek commit'lik eski kopyası, uzak yok |
| S8 | `C:\Projeler\Agent` | 14 MB | yalnız pip içeren boş venv |
| S9 | `C:\Projeler\CLİNE NVİDİA`, `C:\Projeler\varez-kopya-onbellek` | ~0 | boş / tek önbellek dosyası |
| S10 | `~\Downloads` birebir aynı dosyalar (`(1)`, `(2)` kopyaları) | 0,4 GB | SHA256 eşit; ilk kopya kalır |
| S11 | `~\Downloads` eski kurulum dosyaları (Bambu 02.09.01.70, LM-Studio-0.4.25, OllamaSetup, python-3.11.9) | 2,7 GB | Bambu yenisi var; LM Studio kurulu; Ollama boş (`~\.ollama` 10 KB) |
| S12 | `~\AppData\Local\Temp\claude\s\052993227830\scratchpad\wt-*` (9 worktree) | — | eski oturum; `git worktree prune`; dallar kalır |

Toplam ≈ 27 GB. Uygulandı 2026-12-10: 33 yol silindi, 9 worktree kaldırıldı (dallar duruyor); boş alan ölçümü
silmeden hemen önce 92 GB, sonra 118 GB. `wt-lap`'taki 2 dosyalık kaydedilmemiş fark önce yedeklendi:
`C:\VAREZ_BACKUPS\temizlik\2026-12-10\wt-lap-kaydedilmemis.patch`. Başka oturumların worktree'lerine dokunulmadı.

Silinmeyenler (karar kişide, listeye bilerek alınmadı): `C:\tmp\varez-valhalla-mobile-build` (7,3 GB, Android harita derlemesi
olabilir), `C:\tmp\turkey-260701.osm.pbf` ve `varez-android12-valhalla-tiles.tar` (harita verisi), `C:\tmp\msys64`,
`~\Downloads`'taki kişisel dosyalar, `~\Documents`.

## 3. Birleştirme notları (ikisi de gerekli)

- **B1 ETERNALCOM + VarezEternalcom:** aynı proje. `VarezEternalcom` git'li (uzak var); `ETERNALCOM` git'siz ama
  `.claude/` (agents, commands, hooks, rules, skills) ve `node_modules` taşıyor. Birleşik: `VarezEternalcom` kalır,
  `ETERNALCOM/.claude` içeriği farkla aktarılır, `node_modules` `npm ci` ile yeniden kurulur, sonra `ETERNALCOM` karantinaya.
- **B2 İki yerel LLM sunucusu:** LM Studio (`127.0.0.1:1234`: Gemma görüntü + nomic embed) ve llama.cpp
  (`127.0.0.1:8091`: Qwen4 sohbet). İkisi de gerekli. Hedef: tek servis klasörü `80-SERVIS\llm`; Gemma ve embed modeli de
  oraya, LM Studio model klasörü ayarı oraya çevrilir. Tek başlatma betiği iki portu da açar.
- **B3 yol-haritasi + yh-op:** `yh-op` ayrı klon değil, aynı deponun worktree'si (`ozel/canli-operasyon`). 3d dalgasında
  birlikte taşınır; worktree yolu `git worktree move` ile güncellenir.
- **B4 FiveM-Dev + GTA 5 FİVEM CLOTHİNG:** ikisi FiveM işi; giyim klasörü 41 KB, git'siz. FiveM-Dev içine alt klasör
  olarak alınır.
- **B5 Doublepc uzak adı:** `origin` dizüstündeki `C:/Projeler/Doublepc`'yi gösteriyor; Gitea'ya çevrilmeli (EKO-GIT kapsamı).

## 4. Taşıma sırası

1. Silme listesi onayı ve silme (S1–S12).
2. B1 birleştirme.
3. 3a: her proje için `yh eko etki` ile mutlak yol taraması.
4. 3b: küçük temiz depolar (varez-atolye, Varez Robotics, Quest3-Workspace) → kopya, hash, git log eşit, eski yerinde.
5. 3e: ortak varlıklar ve B2.
6. 3c: Varez Şirket (servisler ve zamanlanmış görevler durur).
7. 3d: ROADMAP, en son, koşu durmuşken.
8. 4a: eski kaynaklar için tek tek onaylı temizlik.

## 5. Durum 2026-12-10 akşam

- Kopyalanan 14 proje `C:\VAREZ-SIRKET\02-PROJELER\` altında. Eski yerlerden 12'si karantinada:
  `C:\VAREZ_BACKUPS\karantina\2026-12-10\` (kayıt: `karantina-kaydi.json`). Geri alma: `tasima.karantinadan_geri_al`.
  **Karantina süresi 7 gün (2026-12-17)**; sonra silme yine ayrı kişi onayı (EKO-DSK-4a).
- Claude hafıza klasörleri 7 projede yeni yol adıyla kopyalandı (iki hesap).
- Kopyada bilerek düzeltilen dosyalar: Varez Robotics `.memory/*.md`, Onur `.claude/settings.local.json`, `.netlify/netlify.toml`,
  Modelleme Agent `.mcp.json` (MCP sunucuları yeni yerden başladı), VarezIntercomApp `.git/config` (`core.longpaths`).
- Yerinde kalanlar: Doublepc (S-0191, dizüstü), ETERNALCOM (B1), GTA 5 FİVEM CLOTHİNG (B4), Varez Şirket (3c planı:
  `yol-haritasi/planlar/EKO-DSK-3c-…`), yol-haritasi + yh-op (3d).

## 6. İkinci silme listesi (kişi onayı bekliyor)

Ölçüm 2026-12-10. Asıl yer kaplayan projeler değil: projelerdeki derleme klasörleri toplam yalnız 3,1 GB.

| # | Ne | Boyut | Kanıt | Geri gelir mi |
|---|---|---|---|---|
| S13 | VAREZ günlük yedekleri: son 7 gün + her ayın ilki kalır (10 zip), 54 zip silinir | 22,7 GB | `backup.py`'de silme kuralı yok, günde +1,4 GB | hayır (kalan 10 yeter) |
| S14 | Android emülatörü `VarezApi33Profile` + yalnız onun kullandığı `aosp_atd` sistem görüntüsü | 7,3 GB | son kullanım 2026-09-03, hiçbir betikte adı yok | SDK'dan yeniden indirilir |
| S15 | npm önbelleği (`npm cache clean --force`) | 3,1 GB | yalnız önbellek | gerektikçe iner |
| S16 | Projelerdeki `__pycache__`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache` | ~0,1 GB | araç önbelleği | kendiliğinden |
| S17 | `C:\tmp` küçükler: `commandlinetools-win-*.zip` (SDK kurulu), `valhalla-aar-inspect`, `valhalla-mobile-unstripped-*.so`, `varez-cph2125-release.apks` | 0,5 GB | inceleme / ara çıktı | yeniden üretilir |

Toplam ≈ 33 GB.

Listeye bilerek alınmayanlar (karar sende): `node_modules` / `dist` / `.gradle` / `build` (2,9 GB; yeniden kurulum ağ ister),
`VarezApi33PlayRecipient` emülatörü (5,2 GB; iki cihazlı arama testi için olabilir), `~\.cache\codex-runtimes` (2,2 GB),
`C:\tmp\varez-valhalla-mobile-build` + harita verisi (9 GB), VarezIntercomApp `artifacts\runs` (1,3 GB),
`~\.cache\huggingface` (11 GB, ses modelleri kullanılıyor), başlangıçta açılan Ollama (model yok, kaldırılabilir).

Kalıcı düzeltme (madde): VAREZ yedeğine döndürme kuralı ve yedek yeri `C:\VAREZ_BACKUPS\varez`.

Uygulandı 2026-12-10 (kişi: hepsini sil): 213 yol, 31,2 GB silindi; boş alan 111 GB. VAREZ yedeklerinden 10 zip kaldı.
S15 yarım: `npm cache clean` önbelleği boşalttı ama 3,0 GB'ın asıl sahibi `_npx` (npx ile çalışan MCP sunucularının paketleri,
şu an kullanımda); silinmedi, silinirse sunucular bir sonraki açılışta ağdan yeniden indirir.

## 7. Üç kopya kalıyor (sonraki karar)

Taşınan her proje şu an üç yerde: yeni yer (02-PROJELER), karantina (19 GB) ve taşıma yedeği
`C:\VAREZ_BACKUPS\tasima\2026-12-10\` (19 GB). Karantina ve yedek birebir aynı içerik. Öneri: yedek kopyalar şimdi
silinsin (manifestler kalsın), karantina 2026-12-17'de (EKO-DSK-18). Kişi onayı bekliyor.

## 8. Kalan iş sırası (2026-12-10, kişi isteği: önce sırala, sonra plan)

Sıra ilkesi: önce geri dönüşü olmayan riski kapat (yedeksiz geçmiş), sonra diski dolduran kaynağı durdur, sonra büyük
taşıma, en son temizlik ve kapanış. Her `kisi:: onay` maddesi başlamadan sorulur.

| Sıra | Madde | Ne | Neden bu sırada | Bekler |
|---|---|---|---|---|
| 1 | EKO-DSK-20 | Yedeksiz depolar Gitea'ya + `git bundle` | 205 + 101 + 60 commit tek diskte; disk giderse geri gelmez | kişi onayı (dışarıya yazma) |
| 2 | EKO-DSK-21 | Taşıma yedeği kopyaları silinir (19 GB) | karantinayla aynı; uzak yedekten sonra güvenli | 1 + kişi onayı |
| 3 | EKO-DSK-19 | VAREZ yedek döndürme + yedek yeri | günde +1,4 GB; taşınacak klasörü küçültür | — |
| 4 | EKO-DSK-3c | Varez Şirket → `01-VAREZ-MOTORU` (yerinde taşıma, ~30 dk kesinti) | en büyük ve canlı proje; 1 ve 3 olmadan riskli | 1, 3 + kişinin seçtiği pencere |
| 5 | EKO-DSK-16 → 5b → 15 | Doublepc: dizüstünde kaydet, haritayı ROADMAP'e geçir, uzak adres Gitea | asıl kaynak dizüstü | dizüstü |
| 6 | EKO-DSK-13, 12 | Birleştirme: ETERNALCOM → VarezEternalcom, GTA giyim → FiveM-Dev | aynı işin iki klasörü | 1 + kişi onayı (13) |
| 7 | EKO-DSK-3e → 14 | Ortak varlıklar; iki LLM sunucusu tek `80-SERVIS\llm` | 4'ten sonra VAREZ ayarı yeni yerde | 3b |
| 8 | EKO-DSK-18 → 4a | Karantina silme, eski kaynak temizliği | 7 günlük bekleme 2026-12-17'de dolar | tarih + kişi onayı |
| 9 | EKO-DSK-3d | ROADMAP → `00-YOL-HARITASI\ROADMAP` | sürücü bu depo; koşu durmuşken ayrı oturum | 3c, 5b, 3e, 12, 13 |
| 10 | EKO-DSK-22 | Kapanış denetimi: geri alma denemesi, eski yol taraması, kökte `.git` yok | kilometre "Bitti" ölçütü | hepsi |

Kişinin elle yapacağı: VS Code ve Claude'da eski yoldan açık proje pencerelerini kapatıp yeni yerden açmak.

## 9. Taşıma yedeği silme (EKO-DSK-21, 2026-12-10, yarım)

- 12 yedek klasörü karantinadaki eşiyle dosya dosya (yol, boyut, sha256) karşılaştırıldı: 12'si birebir aynı.
- Silinen 8: Onur BukalemunColors, Quest3-Workspace, Varez Modelleme Agent, Varez Robotics, varez-atolye,
  varez-spatial-interface, VarezEternalcom, VarezVoiceControl. Boş alan 99 GB'dan 102 GB'a çıktı.
- Bağlantı (junction / symlink) bulunduğu için duran 4: FiveM-Dev, kayseri lojistik web site, VarezIntercomApp,
  Video editör. Kişiye soruldu.
- `Varez Şirket` yedeğine dokunulmadı (karantinada eşi yok). Manifestlerin hepsi duruyor.
- Kişi onayı (K-0831: sil, hedeflere dokunma): kalan 4 yedek karantinayla yeniden dosya dosya (yol, boyut, sha256)
  karşılaştırıldı (31465, 162818, 14929, 31255 dosya; fark 0), 29 bağlantı kaldırıldı, 4 klasör silindi. Yedek dışındaki
  bağlantı hedeflerinden kaybolan yok. Boş alan 113 GB. 12 yedeğin hepsi silindi.

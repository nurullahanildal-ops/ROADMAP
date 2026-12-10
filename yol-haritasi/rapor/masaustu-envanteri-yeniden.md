# Masaüstü envanteri yeniden (EKO-DSK-6a)

Tarih: 2026-12-10. Madde: EKO-DSK-6a. Kaynak: F-0087. Makine: masaüstü (ana).
Önceki deneme (2026-12-09) dizüstünde koştuğu için yarım kalmıştı (S-0170); bu tarama masaüstünün kendi diskinde.

## Disk

C: 931 GB, 829 GB dolu, 102 GB boş (%90).

## `yh eko tara C:/` (yalnız metadata, salt okur)

23 proje kökü; 3 klasör atlandı (junction / erişim engeli; `C:\Documents and Settings` → `C:\Users` junction).

| Yol | İşaret | Git kirli | Son değişim | Boyut |
|---|---|---|---|---|
| `C:\FiveM-Dev` | .git · CLAUDE.md | 40 | 2026-10-30 | 3,7 GB |
| `C:\Projeler\Doublepc` | .git · .yolharitasi.toml | 47 | 2026-12-04 | 5,4 MB |
| `C:\Projeler\ETERNALCOM` | CLAUDE.md (git yok) | — | 2026-11-04 | 1,5 GB |
| `C:\Projeler\GTA 5 FİVEM CLOTHİNG` | CLAUDE.md (git yok) | — | 2026-10-29 | 41 KB |
| `C:\Projeler\Onur BukalemunColors` | .git · .yolharitasi.toml | 26 | 2026-12-04 | 221 MB |
| `C:\Projeler\Quest3-Workspace` | .git · CLAUDE.md | 0 | 2026-11-16 | 72 MB |
| `C:\Projeler\RoadMapSkill` | .git · .yolharitasi.toml · CLAUDE.md | 0 | 2026-11-27 | 4,5 MB |
| `C:\Projeler\Varez Modelleme Agent` | .git · CLAUDE.md | 10 | 2026-11-22 | 2,1 GB |
| `C:\Projeler\Varez Robotics` | .git · CLAUDE.md | 0 | 2026-11-23 | 21 MB |
| `C:\Projeler\Varez Şirket` | .git · .yolharitasi.toml · CLAUDE.md | 68 | 2026-12-05 | 36 GB |
| `C:\Projeler\varez-atolye` | .git | 0 | 2026-11-21 | 82 KB |
| `C:\Projeler\varez-spatial-interface` | .git | 0 | 2026-11-25 | 450 MB |
| `C:\Projeler\VarezEternalcom` | .git · CLAUDE.md | 0 | 2026-11-04 | 4,4 MB |
| `C:\Projeler\VarezIntercomApp` | .git · CLAUDE.md | 26 | 2026-09-17 | 10 GB |
| `C:\Projeler\VarezVoiceControl` | .git | 0 | 2026-10-31 | 147 MB |
| `C:\Projeler\yh-op` | .git (yol-haritasi worktree'si) | 0 | 2026-12-09 | 30 MB |
| `C:\Projeler\yh-ornek` | .yolharitasi.toml (commit yok) | 8 | 2026-11-27 | 326 KB |
| `C:\Projeler\yol-haritasi` | .git · .yolharitasi.toml · CLAUDE.md | 0 | 2026-12-10 | 128 MB |
| `C:\tmp\varez-perf-api36-82b5299d` | .git bozuk | — | 2026-08-10 | 2,0 GB |
| `C:\tmp\varez-perf-api36-cbfb8329` | .git bozuk | — | 2026-08-10 | 1,8 GB |
| `C:\tmp\varez-perf-api36-eb59d593` | .git bozuk | — | 2026-08-10 | 2,2 GB |
| `C:\tmp\varez-valhalla-mobile-build` | .git (üçüncü taraf) | 2 | 2026-07-26 | 7,3 GB |
| `C:\VAREZ-SIRKET-REVIEW-EXPORT` | .git · .yolharitasi.toml · CLAUDE.md | 0 | 2026-12-10 | 28 MB |

Taramaya girmeyen `C:\Projeler` klasörleri (proje işareti yok): `Agent` (boş venv, 14 MB), `CLİNE NVİDİA` (boş),
`Video editör` (Remotion, 482 MB), `artifacts` (ekran görüntüleri, 11 MB), `kayseri lojistik web site` (1,5 GB),
`varez-kopya-onbellek` (tek `profil.json`).

## Modeller ve büyük önbellekler

| Yer | Boyut | Ne | Kullanım (kanıt) |
|---|---|---|---|
| `C:\VAREZ-SIRKET\80-SERVIS\llm` | 33 GB | llama.cpp b13132 + Qwen4-35B-A3B Q4_K_M | `Varez Şirket/config/varez.toml`: fast_chat, reasoning, voice_chat, compact_chat |
| `~\.lmstudio\models\…\gemma-4-12B-it-QAT` | 7,2 GB | Gemma 4 12B QAT + mmproj | varez.toml: vision profili; Qwen4 kapalıyken geri dönüş |
| `~\.lmstudio\models\…\Qwen3.5-9B-GGUF` | 6,5 GB | Qwen 3.5 9B Q4_K_M + mmproj | hiçbir ayarda yok; R-048 denemesiydi, 2026-12-10'da Qwen4 yerini aldı |
| `~\.lmstudio\models\mistralai\Ministral-3-14B-Instruct-2512` | 9,1 GB | Ministral 14B + mmproj | hiçbir ayarda yok (yalnız eski bir görev JSON'u başka bir sürümü anıyor) |
| `~\.cache\huggingface` | 11 GB | chatterbox (TTS), faster-whisper | jarvis `tts.ts`, `varez/voice/engines.py` |
| `~\.ollama` | 10 KB | boş | Ollama kullanılmıyor |
| `C:\tmp` | 19 GB | geçici derlemeler, apk kopyaları, OSM verisi | ayrıntı: `c-diski-duzen-plani.md` |
| `~\Downloads` | 8 GB | kurulum dosyaları, kişisel dosyalar | birebir aynı dosyalar: 423 MB |
| `~\AppData\Local\Temp` | 2,2 GB | geçici; eski oturumun 9 git worktree'si dahil | — |

Aynı modelin iki kopyası yok. Kullanılmayan iki model var: Qwen3.5-9B ve Ministral-14B (toplam 15,6 GB).

## Zamanlanmış görevler (taşımada yolu değişecekler)

`VAREZ Operator Runner`, `VAREZ R-028 sabah devam`, `VAREZ Supervisor`, `yh-ekip-dinle`, `yh-kos-0511`, `yh-kos-bekci`.

Sınıflama, hedef yer, silme ve birleştirme listesi: [c-diski-duzen-plani.md](c-diski-duzen-plani.md) (EKO-DSK-6b).

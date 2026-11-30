---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (5. parça)

- [x] **6b-1** Sağlayıcı modülü ve kayıt yeri: Claude ayar dizini, oturum kaydı yolu, hesap etiketi tek yerde [id:: mot-vrm-6b-1] ^mot-vrm-6b-1
  - ust:: mot-vrm-6b
  - kabul:: önce Claude'a bağlı yerlerin envanteri madde notuna yazılır (kos/devir/kanca satırları); saglayici.py ayar dizini + oturum kaydı yolu + hesap etiketini verir; devir.py ona sorar; CLAUDE_CONFIG_DIR ve ~/.claude* davranışı aynı; yeni bağımlılık yok; testli
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/devir.py,tests/test_saglayici.py
  - sade:: Claude'un dosyalarını nerede tuttuğunu bilen tek bir yer kurulur; devir kartı oradan okur.
  - kanit:: test 5/5 tests/test_saglayici.py; test 30/30 test_devir+test_gizlilik; ruff temiz; mypy temiz; dosya: motor/yolharitasi/saglayici.py
  - envanter (2026-12-01): `saglayici.py` kuruldu; `devir.transcript_yolu` ona bağlandı. Henüz bağlanmamış Claude'a bağlı yerler:
    - kos.py: `hesap_etiketi` / `_etiket` (`saglayici.hesap_etiketi` ile aynı, 6b-3'te kos ona geçer); `limit_tazele` ve satır ~1773 `Path.home().glob(".claude*/.credentials.json")`; `_limit_sorgu` `claude -p`
    - kanca.py:60 `_karsilandi_yolu` (`CLAUDE_CONFIG_DIR` | `~/.claude`) → 6b-2
    - olcum.py:`kayit_dizinleri` (kendi proje adı + `~/.claude*/projects`) → `saglayici.kayit_tabanlari` / `proje_adi`
    - hat.py:283 skill yerleri (`~/.claude/skills`, `plugins/cache`), saglik.py:111 `plugins/cache/context-mode`, bosluk.py / arac_uygula.py / gizlilik.py proje içi `.claude/` (proje dosyası, sağlayıcı ayarı değil)
- [x] **6b-2** Kanca girdisi sağlayıcıdan: Claude kanca JSON'u okuma, alt oturum ayırma, karşılandı dosyası yeri [id:: mot-vrm-6b-2] [dependsOn:: mot-vrm-6b-1] ^mot-vrm-6b-2
  - ust:: mot-vrm-6b
  - kabul:: kanca.py Claude kanca girdisini ve -p alt oturum ayrımını saglayici.py üzerinden okur; yh-karsilandi.json yeri aynı; kanca davranışı değişmez; testli
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/kanca.py,tests/test_saglayici.py
  - sade:: Claude'un sohbet başında gönderdiği bilgiyi okuma işi de aynı tek yere taşınır.
  - kanit:: test 16/16 test_saglayici+test_kanca, 27/27 kanca testleri; ruff temiz; mypy temiz; dosya: motor/yolharitasi/saglayici.py, motor/yolharitasi/kanca.py, tests/test_saglayici.py
- [ ] **6b-3** Kullanım ayıklama sağlayıcıdan: stream-json ölçümü ve hesap limiti okuma [id:: mot-vrm-6b-3] [dependsOn:: mot-vrm-6b-2] ^mot-vrm-6b-3
  - ust:: mot-vrm-6b
  - kabul:: claude -p stream-json çıktısından madde ölçümü ve limit okuma saglayici.py'de; kos.py çağırır; ölçüm ve limit kaydı biçimi aynı; testli
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/kos.py,tests/test_saglayici.py
  - sade:: Claude'un ne kadar harcadığını okuyan kod da aynı yere taşınır; sayılar değişmez.
- [ ] **6b-4** Oturum başlatma sağlayıcıdan: claude -p komutu, bayraklar, hesap ortamı [id:: mot-vrm-6b-4] [dependsOn:: mot-vrm-6b-3] ^mot-vrm-6b-4
  - ust:: mot-vrm-6b
  - kabul:: claude -p komut/bayrak/CLAUDE_CONFIG_DIR kurulumu saglayici.py'de; YH_CLAUDE ve [kos] claude/hesaplar/hafif eski ayarları okunur; claude -p akışı ve hesap geçişi aynı; ikinci sağlayıcı yok; ruff + mypy temiz; tam takım yeşil
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/kos.py,tests/test_saglayici.py
  - sade:: Gece işinde Claude'u başlatan kod da tek yere taşınır; dört iş artık bir dosyada.

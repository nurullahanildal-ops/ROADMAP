---
name: eko-kpt
description: >
  yol-haritasi deposunda «eko-kpt» iş türü (EKO-KPT-NN kodlu maddeler, FAZ 7 profesyonel kokpit) için çalışma rehberi:
  dockview panel yerleşimi, `harita/kokpit.js` panelleri (Genel Bakış, Bilgisayarlar, Projeler, ekosistem grafiği),
  Dosya Merkezi TreeView'u, `yh eko veri` JSON ucu, iki makine nabzı, gömülü kütüphaneler. Paket `EKO-KPT-` ile
  başlıyorsa ya da `eklenti/yh-harita/src/`, `media/vendor/`, `tests/test_kokpit_*.py`, `test_dock_panel.py`,
  `test_eklenti_dosya.py`, `test_eklenti_panel.py`, `test_eko_json.py` dosyalarına dokunuluyorsa kullan.
---

# eko-kpt: profesyonel kokpit işleri

Amaç (F-0079): 12 sekmeli, panel yerleşimli, iki makineyi gösteren, dosya ve çıktıları tek tıkla açan Türkçe kokpit.

Ortak webview kuralları (CSP, tema değişkeni, `esc`, yeniden çizimde tık kaybı, tarayıcı açmayan test) burada
yinelenmez: `.claude/skills/mot-hrt/SKILL.md` §3 ve §4. Panel ya da eklenti koduna dokunuyorsan o iki bölümü oku.

## 1. Başlamadan: dosya listesi bağlamaya yetiyor mu

Yeni modül tek başına ekranda görünmez. İki işte (K-0459, K-0461) liste yalnız yeni dosyayı veriyordu, bağlama
dosyaları sonradan soruldu. Kod yazmadan önce maddenin `dosyalar` satırını tabloyla karşılaştır:

| Yeni şey | Ayrıca değişmesi gereken |
|---|---|
| `eklenti/yh-harita/src/panel/` betiği | `eklenti/yh-harita/extension.js` (`ayar.*Uri`, `dockBetikleri`), gerekirse `harita/harita.html` |
| TreeView / komut / görünüm | `eklenti/yh-harita/extension.js` (`kaydet(...)` çağrısı), `eklenti/yh-harita/package.json` (`contributes`) |
| Panel (`kokpit.js`) | aynı dosyada `PANELLER`, `yerlesimHtml`, `module.exports`; tık işi varsa `harita/harita.html` |
| Veri bölümü | `motor/yolharitasi/haritaveri.py`, gerekirse `motor/yolharitasi/cli.py` |

Eksik dosya varsa en başta `yh sor --kisiye` ile iste (gerçek seçenekler: listeye eklensin / ayrı iş açılsın).

## 2. Yer bul

| Konu | Kod | Test (`tests/`) |
|---|---|---|
| dockview yerleşimi, kayıt göçü | `eklenti/yh-harita/src/panel/dock.js` | `test_dock_panel.py`, `test_eklenti_panel.py` |
| Paneller | `harita/kokpit.js` (`genelPanel`, `makinelerPanel`, `projelerPanel`) | `test_kokpit_genel.py`, `test_kokpit_makineler.py`, `test_kokpit_projeler.py` |
| Dosya Merkezi | `eklenti/yh-harita/src/dosya/` (`index.js` vscode bağı, `agac.js` saf mantık) | `test_eklenti_dosya.py` |
| `yh eko veri` | `motor/yolharitasi/haritaveri.py` (`eko_veri`, `EKO_BOLUMLER`, `olcum_al`) | `test_eko_json.py` |
| Öteki makinenin nabzı | `motor/yolharitasi/ekip_uzak.py` | `test_ekip_uzak.py` |
| Kütüphaneler (dockview-core, cytoscape) | `eklenti/yh-harita/media/vendor/SURUMLER.md` | `test_dock_panel.py`, `test_vsix.py` |

`kokpit.js` büyük: `grep -n "^function \|^var PANELLER"`, sonra en çok 60 satır `sed -n`.

## 3. Panel ve yerleşim kuralları

- Panel işlevi saf kalır: veri alır, HTML döner (node ile sınanır). Verisi olmayan panel listeye hiç girmez
  (`genel ? [...] : []` örneği); alan eksikse "Commit yok." gibi düz metin yazar, çökmez.
- Yeni panel: `PANELLER` satırı `[id, başlık, genişlik %, açıklama]` + `yerlesimHtml` sırası.
- Yol haritası ilk ekranda kalmalı (K-0247). `yol` panelinin üstüne panel koyma; sırayı değiştirdiysen
  `test_harita_ekran.py` koş (tarayıcı yoksa atlanır, geçti sayma).
- dockview yalnız VS Code panelinde yüklenir; kütüphane yoksa ya da ekran darsa eski akış sürer. İki yol da çalışmalı.
- `#yol`, `#ayrinti`, `#canlibant` belgeden silinmez: gizli panel `#pano`'da durur, `dispose` öncesi geri taşınır.
- Kayıtlı eski yerleşim yeni sürümde açılmalı: yeni sekme eklenir, kalkan atılır (`test_eklenti_panel.py`).
- Dosya Merkezi: mantık `agac.js`'te (vscode'suz sınanır); yol açmadan önce kök dışına çıkmadığı denetlenir.

## 4. Veri ve iki makine

- `yh eko veri` salt okunur. Alan silinir ya da anlamı değişirse `EKO_SEMA` artar; alan eklemek artırmaz.
- Öteki makine yoksa ya da eski sürümse alan boş gelir: panel son bilinen durumu gösterir, hata vermez.
- Veride olmayan ölçümü panelde uydurma; eksikse kanıta yaz ve `yh ekle ... --bulundu <KOD>` ile iş aç.

## 5. Kütüphaneler

Dosyalar değiştirilmez, elle küçültülmez. Yeni kütüphane ya da sürüm indirmek ağ ister: işçiye kapalı,
`yh sor` ile kişiye (K-0449). Güncellemede `SURUMLER.md` (sürüm, kaynak, SHA256) birlikte yenilenir.

## 6. Test ve kapanış

- Paketteki `test` satırı boş olabilir: tablodaki testi ve `grep -l <dosya adı> tests/*.py` çıkanları koş,
  paket olarak (`py -3.12 -m unittest tests.test_kokpit_genel`). Sonra `uvx ruff check .`, `uvx --python 3.12 mypy motor`.
- Kaynak ve test dosyalarını Edit / Write ile yaz. Bash betiğiyle yazılan dosya sürücünün kaydına girmez ve
  kanıt "oto commit'e girmiyor" diye reddedilir; `grep -c $'\r' <yol>` 0 olmalı.
- `yh bitti <KOD> --kanit "test N/N tests/… · dosya: <yol> · ruff/mypy temiz"`. VS Code'da gözle bakılmadıysa
  "canlı denenmedi" yaz; node testi görsel kanıt değildir. Yarım kalan parçayı `eksik: …` diye ekle.

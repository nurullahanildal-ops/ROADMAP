---
tur: fikir
id: F-0002
durum: yerlesti
kaynak: kisi
tarih: 2026-11-26
boyut: M
dogrulandi: evet
maddeler: mot-bey-2, mot-bey-2a, mot-bey-2b, mot-bey-2c, mot-bey-2d, mot-bey-2e
ilerleme: 6/6
uygulandi: 2026-11-27
---
# F-0002 Ürün hafızası: dersler depo içinde, BEYİN isteğe bağlı

## Amaç

yol-haritasi kendi derslerini depo içinde tutsun (yol-haritasi/hafiza/); BEYİN yalnız isteğe bağlı ek kaynak

## Kabul

- `[baglayicilar] hafiza = "yol-haritasi/hafiza"` göreli yazılır, proje köküne göre çözülür (`katman.ders_baglari`); mutlak yol da çalışır (test).
- `yh ders ekle --baslik … --belirti … --sebep … --cozum … --yakala …` BEYİN olmadan not + dizin satırı yazar; LF, Türkçe ad (test).
- BEYİN bağlıysa yalnız okunur, ders oraya yazılmaz (K-0012); `yh goster` iki kaynaktan en çok 3 ders getirir.
- `yh-kur` her projede `hafiza/` açar ve `[baglayicilar] hafiza` yazar; var olan klasöre dokunmaz.
- İlk dört ders bu depoda: heredoc ters bölü yarılanması, Write CRLF, `--kanit "dosya: …"` yolu, öteki projenin plan tuzakları.
- CLAUDE.md hafıza kuralı farkı kişiye gösterilir; onaysız yazılmaz.

## Boyut gerekçesi

M (K-0009): motor kancası hazır (`ders_baglari` `hafiza` anahtarını zaten okuyor); eksik yol çözümü, bir komut, yh-kur adımı, dört
not ve bir kural satırı. Tek oturum.

## İç tarama

- `yh sor benzer`: haritada benzer kayıt yok.
- `motor/yolharitasi/katman.py:381` `ders_baglari`: `beyin` ve `hafiza` anahtarlarını okur ama `Path(str(...))` ile; göreli yol
  çalışma klasörüne göre çözülür, proje köküne göre değil. `dersler` (katman.py:413) → `gorunum.py:75` `goster`.
- `motor/yolharitasi/beyin.py:422` `sor benzer` yalnız BEYİN `00_INDEX.md` okur; hafiza dizini eklenmeli.
- `cli.py:482` `yh katman` ders bağı sayısını gösterir. `yh karar` (K-NNNN) not + dizin kalıbı `yh ders ekle` için örnek.
- TASARIM §21 (araştırma hafızası `hafiza = "beyin"`, satır 114) ve ders bağları tablosu (satır 865) BEYİN'i ana kaynak sayıyor;
  güncellenmeli.
- Dersler: `CLAUDE.md:10` (Write CRLF), `kanit.py:17` `DOSYA_RE = dosya:\s*(\S+)` (yol boşluk içeremez, köke göre aranır),
  öteki projenin plan dosyası §3 (v1'de sona eklenen bölümler eskilerle çelişti; "sıradaki iş" sekiz
  yerde; açılış bağlamı 40 KB, hedef ≤ 25 KB).
- Bu oturumda bulunan hata (düzeltildi): süzgeç `--konu fikir`'i konu sayıyordu, her fikir sorusu K-0004'e eşleşiyordu
  (`suzgec.py` `onceki_karar`; test_suzgec). Beşinci ders adayı.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| basicmachines-co/basic-memory | 4717 | 2026-11-26 | AGPL-3.0 | Python | 2 | ilham | yerel Markdown notlar + MCP; not = gözlem + ilişki; AGPL, kod alınmaz |
| npryce/adr-tools | 5787 | 2024-04-25 | NOASSERTION | Shell | 2 | ilham | depo içinde numaralı karar dosyası + `adr new`; `yh ders ekle` aynı kalıp |
| mem0ai/mem0 | 69504 | 2026-11-25 | Apache-2.0 | Python | 1 | reddet | vektör veritabanı + servis; stdlib kuralına ve Obsidian kasasına uymaz |
| alioshr/memory-bank-mcp | 926 | 2025-08-20 | MIT | TypeScript | 1 | reddet | proje başına memory bank MCP sunucusu; Node bağımlılığı, 2025'ten beri durgun |
| hudrazine/claude-code-memory-bank | 42 | 2025-07-27 | Unlicense | - | 1 | ilham | CLAUDE.md + memory bank dosyaları; ders yerine bağlam özeti tutar |

## Sorgular

- GitHub API (`gh api repos/<sahip>/<ad>`): yıldız, son push, lisans, dil; kod indirilmedi.
- `gh search repos`: "lessons learned agent", "memory bank cline".

## Seçilen yol

Kendi küçük yapımız: hafıza notları kararlarla aynı kalıpta (`hafiza/<başlık>.md` + `hafiza/00_INDEX.md`), `ders_baglari` iki
kökü proje köküne göre çözer. adr-tools'tan "depo içinde numarasız/numaralı not + tek komut" fikri, basic-memory'den Markdown'ı
tek kaynak tutma fikri (ilham). BEYİN okunur, yazılmaz (K-0012).

## Neden hazırı değil

Hazırlar ya servis / veritabanı (mem0), ya MCP sunucusu (basic-memory, memory-bank-mcp) ister; yh yalnız stdlib ve Obsidian
kasasında düz Markdown. Kanca (`ders_baglari` → `goster`) zaten var; eksik olan yol çözümü ve yazma komutu.

## Lisans

Kod alınmıyor. basic-memory AGPL-3.0: yalnız fikir. adr-tools lisansı GitHub'da NOASSERTION; kullanılmıyor, yalnız kalıp.

## Yapı taslağı

alan: MOT-BEY
- 2 Ürün hafızası: dersler depo içinde, BEYİN isteğe bağlı (F-0002)
  - 2a `ders_baglari` / `sor benzer`: `[baglayicilar] hafiza` ve `beyin` proje köküne göre çözülür; hafiza dizini `sor benzer`'e girer (test)
  - 2b `yh ders ekle` (BEYİN'siz): not + `00_INDEX.md` satırı, LF; BEYİN'e yazmaz (K-0012) (test)
  - 2c Bu depoya `[baglayicilar] hafiza` + ilk dersler: heredoc ters bölü yarılanması, Write CRLF, `--kanit "dosya: …"` yolu, öteki projenin plan tuzakları, süzgeç `--konu fikir`
  - 2d `yh-kur`: her projede `hafiza/` + ayar satırı; var olan klasöre dokunmaz (test)
  - 2e TASARIM §21 + ders bağları satırı güncellenir; CLAUDE.md hafıza kuralı farkı kişiye (onaya)

## Etki

- MOT-BEY'e madde 2; MOT-BAS-1b buna bağlanır (K-0011: sıradaki işten önce).
- `yh-kur` (EKL-KUR) davranışı değişir: kurulumda yeni klasör.
- İkinci projeye yazım yok; ikinci proje kendi `hafiza/`'sını ileride yh-kur ile alır (proje deposuna yazma kişiye sorulur).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2a|MOT-BEY-2a]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2b|MOT-BEY-2b]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2c|MOT-BEY-2c]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2d|MOT-BEY-2d]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2e|MOT-BEY-2e]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-2|MOT-BEY-2]]
<!-- /yh:baglar -->

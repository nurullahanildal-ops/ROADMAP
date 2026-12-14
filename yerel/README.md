# Yerel model sınıfları (P38)

`yh yerel` küçük, kalıplı işleri sırayla çözer: **betik** (belirlenimci) > **yerel model** (LM Studio, OpenAI uyumlu,
`temperature: 0`, `json_schema`) > **şema denetimi** (uymazsa bir kez yeniden sorulur) > **üst motor**. Doğruluğu
ölçülmemiş ya da eşiğin altındaki sınıfta yerel atlanır. Sunucu kapalıysa çökmez, iş üste kalır (`yh yerel calistir`
çıkış kodu 3).

| Sınıf | Girdi | Çıktı | Puanlama | Kaynak metin |
| --- | --- | --- | --- | --- |
| `komut_coz` | istek | `{"komut": "yh <ad>"}` | tam eşleşme | `yh` komut yardımları |
| `ozetle` | commit konusu + gövdesi | `{"ozet"}` | madde kodu korunur, ≤ 300 karakter | git geçmişi |
| `sinifla` | madde başlığı | `{"alan"}` (Eklenti, Ekosistem, Motor, Yayın) | tam eşleşme | yol haritası maddeleri |
| `bilgi_cikar` | madde satırı | `{"kutu", "no", "id", "bagimlilar"}` | tam eşleşme | yol haritası maddeleri |
| `durum_anlat` | bölüm sayımı (JSON) | `{"metin"}` | toplam ve biten sayısı rakamla | yol haritası sayımı |
| `metin_donustur` | commit konusu | `{"metin"}` (önek atılmış) | tam eşleşme | git geçmişi |
| `basit_kod` | — | iskelet | — | yerel çağrılmaz |

Her sınıf klasöründe: `ayar.md` (durum, model, eşik, doğruluk, gerekçe), `istem.md`, `sema.json`, `ornekler.jsonl`
(10, isteme örnek olarak girer), `sinav.jsonl` (50). Veriyi `uret.py` deponun gerçek metninden üretir; e-posta, ev yolu
ve kişi adı taşıyan satır alınmaz (`PYTHONPATH=motor py -3.12 yerel/uret.py`).

## Komutlar

- `yh yerel calistir SINIF GİRDİ` (`-` ise girdi stdin'den; `--zorla` eşik altında da yereli dener; `--json`)
- `yh yerel sinav [SINIF...] [--model M] [--sinir N]`: yalnız yerelle; şema uyumu, doğruluk, ortalama süre
- `yh yerel durum [--json]`: sunucu, sınıflar, kaçış oranı
- `yh yerel yokla [--model M]`: json_schema desteği, düşünme kapalı yanıt, ekran kartı belleği (P39)
- `yh yerel tablo`: sınıf × model tablosu; `yh yerel sinav --yaz` sonucu sınıfın `ayar.md`'sine yazar (P39)
- `yh yerel gecmis [N]` ve `yh yerel duzelt NO JSON`: düzeltme sonraki istemlere örnek olarak girer (en çok 5)
- `yh saglik` (ve P31 gelince `yh doktor`): kaçış (üste giden / betikle çözülemeyen) en az 10 kayıtta %20 ve üstündeyse uyarır

## Ayar

Adres makineye özeldir: `YH_YEREL_ADRES` > `~/.yolharitasi/kisi.toml` `[yerel] adres` > aynı dosyada
`[yerel_servis] lm_studio_adres` (+ `/v1`) > `http://127.0.0.1:1234/v1`.
`[yerel]` (kisi.toml, sonra proje ayarı): `kip = "json_schema" | "yalniz_json"` (sunucu şemalı yanıtı desteklemiyorsa
ikincisi), `model` (sınıfta model yazılı değilse), `dusunme_eki` (ör. `/no_think`; kullanıcı iletisinin sonuna eklenir). `dusunme` (`kapali` varsayılan: istekte
`reasoning_effort: "none"`; `acik`: gönderilmez).
Geçmiş, düzeltme ve sınav sonuçları önbellekte: `.yolharitasi/onbellek/yerel/`.

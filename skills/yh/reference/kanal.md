# Kanal bağlayıcısı sözleşmesi

Başka bir ajanı ya da kişinin telefonunu yh'ye bağlamak için gereken her şey bu sayfada. Tasarım: F-0056.

## Akış

1. Kişiye giden her soru ortak kutuya yazılır (`~/.yolharitasi/kutu.jsonl`; testlerde `YH_EV`). `yh kutu` bekleyenleri listeler.
2. Soru kutuya YENİ girince yh `[kanal] motor` komutunu çalıştırır. Aynı bekleyen soru ikinci kez gönderilmez.
3. Kişi cevap verince bağlayıcı `yh cevap` çağırır; madde açılır, kutu kaydı kapanır.

## Ayar

```toml
[kanal]
motor = "py -3.12 C:/yol/baglayici.py"   # boş ya da yoksa: bağlayıcı kapalı
```

Bağlayıcı yoksa ve `[kos] ntfy_konu` doluysa soru ntfy ile gider (öneri, numaralı şıklar ve cevap komutu iletide).
İkisi de yoksa soru yalnız kutuda durur.

## Bağlayıcıya giden: stdin, tek JSON

| alan | anlam |
|---|---|
| `kimlik` | `Q-…` soru kimliği; cevapta bu kullanılır |
| `proje`, `kok` | sorunun projesi (ad, mutlak kök) |
| `ajan` | soruyu soran ajan (boş olabilir) |
| `madde` | bağlı madde kodu (boş olabilir) |
| `soru` | soru metni |
| `oneri` | önerilen şık (şıklardan biri) |
| `secenekler` | tam iki şık, liste |
| `serbest` | `true`: şık dışı serbest metin de kabul |
| `zaman` | ISO saniye |
| `durum` | `bekliyor` |

Komut `shell=True` ile çalışır, UTF-8 okur. Zaman aşımı 30 sn: bağlayıcı hızlı döner (gönderir, çıkar); cevap beklemek
için açık kalmaz. Çıkış kodu 0 = gönderildi. Sıfırdan farklı çıkış, çökme ya da zaman aşımı olay günlüğüne `kanal_hata`
yazar (son stderr / stdout satırı, en çok 120 karakter); soru kutuda durur, hiçbir şey kaybolmaz.

## Bağlayıcıdan dönen: cevap komutu

```
yh cevap <kimlik> "<cevap>" --kanal telefon
```

`<cevap>`: şık numarası (`1`, `2`), şık metni (büyük-küçük harf önemsiz) ya da serbest metin (`serbest` açıksa).
Boş cevap, aralık dışı numara, kapalı ya da bilinmeyen kimlik hata verir (çıkış ≠ 0). Cevap sorunun KENDİ projesine gider;
başka projenin sorusunu da yanıtlar. Çıktı: `Q-… kapandı · cevap: <metin>`. `--kanal` olay günlüğüne yazılır.

## Örnek bağlayıcı (yalnız standart kitaplık, ntfy)

`baglayici.py`: stdin'deki soruyu ntfy konusuna yollar. Konu adı tahmin edilmesi zor olmalı; ağ yalnız kişi bu bağlayıcıyı
ayara yazınca açılır.

```python
import json
import sys
import urllib.request

KONU = "gizli-konu-adi"  # kendi konun
kayit = json.load(sys.stdin)
satirlar = [kayit["soru"], f"Öneri: {kayit['oneri']}"]
satirlar += [f"{i}) {s}" for i, s in enumerate(kayit["secenekler"], 1)]
satirlar.append(f'yh cevap {kayit["kimlik"]} "<numara ya da metin>" --kanal telefon')
istek = urllib.request.Request(
    f"https://ntfy.sh/{KONU}",
    data="\n".join(satirlar).encode("utf-8"),
    headers={"Title": f"yh soru {kayit['kimlik']}".encode("utf-8")},
)
urllib.request.urlopen(istek, timeout=15).close()
```

Cevap yönü bağlayıcının işi: telefondan gelen yanıtı alan küçük süreç (ya da kişi) `yh cevap …` komutunu çalıştırır.

## Yazarken dikkat

- Gizli değer (anahtar, parola) JSON'a girmez, bağlayıcı da günlüğe yazmaz.
- Bağlayıcı yh'nin dosyalarına yazmaz; tek yol `yh cevap`.
- Deneme: `echo '{"kimlik":"Q-0001","soru":"s","oneri":"A","secenekler":["A","B"]}' | <motor komutu>`.

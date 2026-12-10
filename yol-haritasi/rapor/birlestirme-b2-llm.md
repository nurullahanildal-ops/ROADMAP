# B2: iki yerel model sunucusu tek servis klasöründe (EKO-DSK-14)

Tarih: 2026-12-10. Durum: **birleştirildi**. Kişi onayı: panelden 2026-12-10.

## Yapılan

- Gemma ve görüntü eki (`lmstudio-community\gemma-4-12B-it-QAT-GGUF`, 2 dosya) `C:\VAREZ-SIRKET\80-SERVIS\llm\models\`
  altına kopyalandı; iki dosyada da sha256 eşit.
- LM Studio model klasörü ayarı (`~\.lmstudio\settings.json`, `downloadsFolder`) yeni yere çevrildi.
  Eski ayar: `settings.json.yedek-eko-dsk-14`.
- Tek başlatma betiği: `80-SERVIS\llm\scripts\start-all.ps1` (1234 ve 8091). Kısa açıklama: `80-SERVIS\llm\README.md`.

## Ölçüm

Eski `lmstudio-community` klasörünün adı geçici olarak değiştirilip (sonra geri alındı) sınandı:

| Sınama | Sonuç |
|---|---|
| 1234, `gemma-4-12b-it-qat` sohbet | cevap: "Merhaba." |
| 1234, `text-embedding-nomic-embed-text-v1.5` | 768 boyut (VAREZ ayarıyla aynı) |
| 8091, `/v1/models` | `Qwen4-35B-A3B-Q4_K_M` |

`start-all.ps1` LM Studio kapalıyken çalıştırıldı ve 1234'ü açtı. Qwen o sırada çalışıyordu; betik ikinci kopya
başlatmadı. Qwen kapalıyken bu betikle açılışı sınanmadı (işi eski `start-qwen.ps1` yapıyor).

## Yerinde kalanlar

- Eski kopya `~\.lmstudio\models\lmstudio-community` (6,7 GB) silinmedi; silme ayrı onaydır (EKO-DSK-4a).
- nomic embed LM Studio'nun gömülü paketinde duruyor; ikinci kopya aynı adı iki kez gösterebileceği için taşınmadı.
- VAREZ ayarı değişmedi: adresler ve model adları aynı.

## Geri alma

`lms server stop`, `lms daemon down`, yedek ayarı `settings.json` üstüne kopyala, `lms daemon up`, `lms server start`.
Yeni kopya, betik ve README kaldırılabilir.

---
description: Yol haritası — sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala
argument-hint: "[boş = tara + incele | durum]"
---

`yh` skill'ini ve `skills/yh/reference/sorgula.md`'yi izle. Girdi: `$ARGUMENTS` (`durum` ise yalnız `yh sorgula durum`).

**Plan mode:** inceleme salt okunur; yazım (yama, karar, madde) onaydan sonra.

1. `yh sorgula tara`: motor taraması (jeton harcamaz), bulgular `_durum/sorgu.json`'a yazılır.
2. `yh sorgula paket --ajan`: ≤ 4 KB paket ve istem. Alt ajan (bilgi asimetrisi için) yalnız bu istemle bakar; çıktısı JSON liste.
3. `yh sorgula bulgu --dosya <ajan çıktısı>`: kanıtsız bulgu düşer. `YENİDEN BAK` çıktısı varsa bir kez daha incele (`--ikinci`).
4. `yh sorgula uygula`: mekanik bulgu yamalanır, anlam bulgusu en çok 5 soru olur (süzgeçten, önerili seçenek).
   Düzen bulgusu (L yanlış yer / M sıra / N gereklilik) cevabı `tasi[:[proje:]ALAN]` / `sirala` / `havuz` mekanik uygulanır.
5. Kişiye kısa: bulgu sayısı (önem başına), sorulanlar, yamalananlar. KRİTİK açıksa söyle.

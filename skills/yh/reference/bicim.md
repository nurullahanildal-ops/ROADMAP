# Madde biçimi (Obsidian Tasks standardı)

Alan notu `yol-haritasi/alanlar/<Kategori>/<Alan>.md`:

```markdown
---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-AJN
kilometre: "[[M2 Yeni arayüz]]"
efor: sonnet-medium
---
# Ajanlar ekranı

- [ ] **1** Tüm ajanlar kart olarak sıralanır [id:: ui-ajn-1] ^ui-ajn-1
  - [ ] **1b** Kartın üstünde ajan görseli [id:: ui-ajn-1b] [dependsOn:: med-agv-2] ^ui-ajn-1b
    - kabul:: 12 ajanın 12'sinde görsel
    - boyut:: M
```

- Kutucuk: `[ ]` bekliyor · `[/]` yapılıyor · `[x]` bitti · `[-]` iptal · `[!]` engelli · `[?]` kişi kararı.
- Görev satırında yalnız `[id:: …]`, `[dependsOn:: a, b]` ve sonda `^id`.
- Alt satır alanları: `kabul`, `boyut` (S/M/L), `efor`, `kisi` (karar/el/§8), `oncelik` (P0–P3), `soru`, `secenek`, `oneri`,
  `sorun`, `dogrulama` (komut), `dosyalar`, `bulundu`, `onay` (`havuz` = sıraya girmez), `kanit`, `kaynak`.
- Numara: üst `1`, çocuk `1a`, torun `1a-1`. Kimlik değişmez, numara yeniden kullanılmaz. Yeni maddeyi elle değil `yh ekle` ile aç.
- Alan notu ≤ 8 KB: dolan nota (~6 KB) `yh ekle` yeni maddeyi devam notuna yazar (`<ad> 2.md`, aynı kod, başlık
  `(2. parça)`); alt madde orada kök olur, `ust:: <üst id>` onu üstüne bağlar. `ust::` elle değiştirilmez.
- Kişinin metnine dokunma; yalnız kutucuk ve alan satırları değişir. Sonra `yh dogrula`.

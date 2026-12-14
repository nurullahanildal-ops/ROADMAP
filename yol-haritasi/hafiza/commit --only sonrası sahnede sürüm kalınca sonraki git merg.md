# commit --only sonrası sahnede sürüm kalınca sonraki git merge başlamaz

- Tarih: 2026-12-14

## Belirti
Paralel koşuda yükte iş birleşimi 'Your local changes to the following files would be overwritten by merge: _durum/olaylar.jsonl, alanlar/…' ile düşüyor; iş dalı temiz, ana kökte git status MM/AM (test_denetci_93a ara sıra).

## Sebep
git commit --only yolu iki kez okur (gerçek indeks, sonra geçici indeks); öbür yuva arada dosyaya yazınca commit'e girmeyen sürüm sahnede kalır. Ayrıca git add Windows'ta öbür yazar dosyayı açık tutunca Permission denied ile yarıda düşer, yarım sahne kalır.

## Çözüm
add + commit --only sonrası, başarılı da olsa düşse de, yolları git reset -q -- <yollar> ile HEAD'e eşitle (koruma.indeksi_esitle; oto_commit, harita_commit, gonder._commit).

## Nasıl yakalanır
tests/test_commit_indeks_93a.py; yük denemesi: 8 süreç test_ayri_dosyalar_dokunulmaz, düşüşte git status --porcelain'de sahne sütununa bak.

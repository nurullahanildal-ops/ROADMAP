---
etiket: surec
kalip: sorun-engel|dokunulacak dosyada başka oturumun commit'siz değişikliği var
---
# Tekrar eden sorun: dokunulacak dosyada başka oturumun commit'siz deği

- Tarih: 2026-11-30

## Belirti
[soylendi] 3 kez: dokunulacak dosyada başka oturumun commit'siz değişikliği var (ilk 2026-11-30, son 2026-11-30). Örnek maddeler: mot-vrm-5c, mot-vrm-6a, mot-vrm-8a

## Sebep
[soylendi] Başka oturum dosyaları commit'siz bıraktı; oto-commit o değişiklikleri de alacaktı, madde bekletildi

## Çözüm
[soylendi] Kişi değişiklikleri ayrı commit'ledi (K-0182); ağaç temizlenince madde sürer, bitince engel sorunları kapanır


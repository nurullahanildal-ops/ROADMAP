---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan (2. parça)

- [x] **9a** Skill dosyasını doğrula [id:: eko-ksf-9a] ^eko-ksf-9a
  - ust:: eko-ksf-9
  - kabul:: '.claude/skills/eko-ksf/SKILL.md' mevcut, içerik tam; eksik bölüm varsa tamamlanmış
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: .claude/skills/eko-ksf/SKILL.md
  - sade:: Kopyalanan skill dosyasının doğru ve eksiksiz olduğunu kontrol et.
  - soru:: EKO-KSF-9a Kopyalanan skill dosyasının doğru ve eksiksiz olduğunu kontrol et: bu iş korunan dosyaya dokunuyor (.claude/skills/eko-ksf/SKILL.md). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0093
  - secenek:: Evet, yap: '.claude/skills/eko-ksf/SKILL.md' mevcut, içerik tam
  - secenek:: Bekle: .claude/skills/eko-ksf/SKILL.md için önce planı göster
  - secenek:: Hayır: Kopyalanan skill dosyasının doğru ve eksiksiz old… yapılmasın
  - oneri:: Evet, yap: '.claude/skills/eko-ksf/SKILL.md' mevcut, içerik tam
  - karar:: K-0335
  - onay:: kişi 2026-12-06: Evet, yap: '.claude/skills/eko-ksf/SKILL.md' mevcut, içerik tam (K-0335)
  - kanit:: dosya: .claude/skills/eko-ksf/SKILL.md mevcut ve tam; karar K-0334
- [x] **9b** S-0092 kapat, EKO-KSF-9 kanıtla kapat [id:: eko-ksf-9b] ^eko-ksf-9b
  - ust:: eko-ksf-9
  - kabul:: S-0092 durum: kapandi; EKO-KSF-9 'yh bitti' ile kapatılmış
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/sorunlar/S-0092 Skill önerisi «eko-ksf» iş türü tekrarlıyor.md
  - sade:: Skill sorununu çözüldü olarak işaretle ve ana görevi kapat.
  - kanit:: dosya: yol-haritasi/sorunlar/S-0092 Skill önerisi «eko-ksf» iş türü tekrarlıyor.md durum:kapandi
- [x] **10** Önlem: Skill kopyası kişiye uzun PowerShell komutuyla verilmez [id:: eko-ksf-10] ^eko-ksf-10
  - oncelik:: P1
  - ders:: Skill kopyası kişiye uzun PowerShell komutuyla verilmez
  - kaynak:: ders Skill kopyası kişiye uzun PowerShell komutuyla verilmez
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: elle_komut.py: skills_hedefi_mi+kopyala_komutu guard; test_elle_komut_121.py: 2 yeni test; 8/8 OK
- [x] **11** Önlem: uvx mypy exe Uygulama Denetimi'ne takılırsa python -m mypy [id:: eko-ksf-11] ^eko-ksf-11
  - oncelik:: P1
  - ders:: uvx mypy exe Uygulama Denetimi'ne takılırsa python -m mypy
  - kaynak:: ders uvx mypy exe Uygulama Denetimi'ne takılırsa python -m mypy
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: .claude/skills/eko-ksf/SKILL.md; mypy: Success no issues found in 164 source files

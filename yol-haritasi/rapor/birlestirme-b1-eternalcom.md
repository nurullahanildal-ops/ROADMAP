# B1: ETERNALCOM içeriği VarezEternalcom'a (EKO-DSK-13)

Tarih: 2026-12-10. Durum: **yarım** — içerik kopyalandı, `ETERNALCOM` karantinaya **alınmadı**.

## Yapılan

- Kaynak `C:\Projeler\ETERNALCOM`, hedef `C:\VAREZ-SIRKET\02-PROJELER\VarezEternalcom` (git'li olan; eski yeri daha önce
  taşınmıştı).
- 35589 dosya kopyalandı, her biri sha256 ile doğrulandı; var olan dosyanın üstüne yazılmadı. Kaynak ağaç özeti kopyadan
  önce ve sonra aynı.
- Farklı olan 3 dosyada hedefinki kaldı; eskileri `docs\eternalcom-eski\` altında (`CLAUDE.md`, `gitignore.txt`,
  `claude-settings.json`). Eski kancalar (NotebookLM eşitleme, hatırlatıcılar) etkin ayara **eklenmedi**.
- `node_modules` (11666 dosya) kopyalanmadı: `package.json` ve `package-lock.json` geldi, `npm ci` ile kurulur (ağ ister,
  yapılmadı).
- Yeni kopyada eski yol düzeltildi: `.mcp.json` ve `tools\*\.venv` içindeki üç yol dosyası. `artemis`, `artemis_client` ve
  `webwright` yeni yerden içe aktarıldı. MCP sunucusunun Claude içinden başlaması denenmedi.
- `.git\info\exclude` içine eklendi: `tools/artemis/`, `tools/webwright/`, `.mcp.json`, `.claude/settings.local.json`,
  `.notebooklm` durum dosyaları (`tools\artemis\.env` commit'e girmesin).
- Commit yok: yeni dosyalar hedef depoda izlenmiyor (`??`). Otomasyon temiz ağaç bekliyorsa önce karar gerekir.

## Kalan

1. **Karantina.** `ETERNALCOM` klasörünü taşıyan adım Claude Code izin denetiminde reddedildi (yıkıcı işlem). Kişi izin
   verirse ya da elle: klasör `C:\VAREZ_BACKUPS\karantina\2026-12-10\` altına taşınır, `karantina-kaydi.json`'a satır
   eklenir. Silme ayrıca onaylıdır (EKO-DSK-4a).
2. Claude hafızası (`~\.claude\projects\c--Projeler-ETERNALCOM\memory`, 2 dosya) yeni yol adıyla kopyalanmadı; kaynak
   yerinde.

Geri alma: hedefte izlenmeyen yeni dosyaları kaldırmak ve `exclude` satırlarını silmek; kaynak değişmediği için kayıp olmaz.

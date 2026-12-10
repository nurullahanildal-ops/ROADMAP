# VAREZ günlük yedeği: döndürme kuralı ve yedek yeri (EKO-DSK-19)

Durum 2026-12-10: kişi onayladı (K-0813), **VAREZ'e uygulandı, commit edilmedi**.

- Yama, `[backup] dir`, `DISASTER_RECOVERY.md` ve 4 döndürme testi VAREZ ağacında. Test yardımcıları gerçek yedek klasörüne
  yazmayacak biçimde ayrıldı (`tests/core_helpers.py`).
- 10 zip `C:\VAREZ_BACKUPSarez` altına taşındı (SHA-256 eşit), `backup list` hepsini görüyor.
- Test 197 koştu, 1 atlandı, hata yok (yedek, denetçi, ops, güvenlik, izin, tasarım); ruff temiz. mypy VAREZ venv'inde yok, koşulmadı.
- VAREZ durdurulmadı: çalışan süreç eski ayarla sürer. Yeni yer ve kural `ops stop` / `ops start` ya da bilgisayar yeniden
  başlayınca geçerli. O güne dek zamanlı yedek `backups\` içine düşer.

## Kural

- Son 7 gün (en yeni yedekten geriye) ve her ayın ilk yedeği kalır; gerisi silinir.
- Yalnız zamanlanmış yedek, yalnız doğrulaması geçtikten sonra siler. Elle alınan yedek silme yapmaz.
- Yalnız `varez-backup-*.zip` adlı dosyalara dokunur. `backup.keep_days = 0` silmeyi kapatır.

## Yedek yeri (aşağıdaki adımlar uygulandı)

`C:\VAREZ_BACKUPS\varez`. Uygulama adımları (VAREZ duruyorken):

1. Aşağıdaki yama `git apply` ile uygulanır.
2. `config/varez.toml` sonuna `[backup]` + `dir = "C:/VAREZ_BACKUPS/varez"` eklenir (bölüm şu an yok, varsayılan
   `backups`). Dosyada commit'siz değişiklik var: yalnız bu iki satır eklenir.
3. `backups\` içindeki 10 zip yeni klasöre taşınır. Taşınmazsa VAREZ açılışta "yedek yok" sayıp hemen yeni yedek alır.
4. `docs/security/DISASTER_RECOVERY.md` yeni yeri ve kuralı söyler.

## Sınama (geçici kopyada)

- Döndürme için 4 deneme geçti (hafta + ay başı, `0` = hepsi kalır, yabancı / `.partial` dosya, aynı saniye eki).
- Mevcut `tests.test_security_backup` + `tests.test_ops_supervisor`: 55/55.
- Mutlak yedek yolu ayardan yükleniyor; `git apply --check` gerçek depoda temiz.
- Döndürme denemeleri depoya eklenmedi; uygulanırken `tests/test_security_backup.py`'ye taşınır.

## Yama

```diff
diff --git a/varez/config.py b/varez/config.py
index 48c0cab..255e5be 100644
--- a/varez/config.py
+++ b/varez/config.py
@@ -586,6 +586,7 @@ DEFAULTS: dict[str, Any] = {
         "dir": "backups",                     # relative to VAREZ home; git-ignored; never leaves the machine
         "include": ["config", "agents", "prompts", "skills", "brand"],   # home-relative extras besides data_dir
         "max_file_mb": 512,                   # larger files are skipped and listed
+        "keep_days": 7,                       # after a verified scheduled backup: last N days + first of each month stay
     },
     # PHASE-18 (ADR-0038): benchmark runs (<data_dir>/evaluation), human-promoted baselines (git-reviewed files) and the isolated
     # DSPy lab (own venv, loopback only). Nothing here changes how VAREZ behaves: evaluation only measures and proposes.
@@ -1332,6 +1333,7 @@ class BackupSettings:
     dir: Path = Path("backups")
     include: tuple[str, ...] = ()
     max_file_mb: int = 512
+    keep_days: int = 7                  # scheduled backups: days kept besides the first of each month; 0 = keep all
 
 
 @dataclass(frozen=True)
@@ -1754,7 +1756,8 @@ def _backup_settings(m: dict, home: Path) -> BackupSettings:
         # no absolute path, drive (also drive-relative "D:x"), "..", or the home itself
         _require(_relative_dir("backup.include", item).strip("/") not in (".", ""),
                  f"backup.include entries must be home-relative names: {item!r}")
-    return BackupSettings(dir=_resolve(home, str(d)), include=include, max_file_mb=num("max_file_mb", 1, 65536))
+    return BackupSettings(dir=_resolve(home, str(d)), include=include, max_file_mb=num("max_file_mb", 1, 65536),
+                          keep_days=num("keep_days", 0, 3650))
 
 
 def _number(section: str, m: dict) -> Callable[..., Any]:
diff --git a/varez/ops/supervisor.py b/varez/ops/supervisor.py
index 946d176..13163b3 100644
--- a/varez/ops/supervisor.py
+++ b/varez/ops/supervisor.py
@@ -326,9 +326,11 @@ class Supervisor:
     # -- scheduled backup --------------------------------------------------------------------------------------------
     def _default_backup(self) -> dict[str, Any]:
         from varez.security.backup import BackupManager, verify_archive
-        res = BackupManager(self.cfg).create(reason="scheduled")
+        manager = BackupManager(self.cfg)
+        res = manager.create(reason="scheduled")
         rep = verify_archive(res.path)
-        return {"name": res.path.name, "files": res.files, "bytes": res.bytes, "verified": rep.ok,
+        removed = manager.prune(self.cfg.backup.keep_days) if rep.ok else []      # never delete after a bad backup
+        return {"removed": len(removed), "name": res.path.name, "files": res.files, "bytes": res.bytes, "verified": rep.ok,
                 "problems": rep.problems[:3], "warnings": res.warnings[:3]}
 
     def _init_backup_schedule(self) -> None:
diff --git a/varez/security/backup.py b/varez/security/backup.py
index 3dd856b..c544d59 100644
--- a/varez/security/backup.py
+++ b/varez/security/backup.py
@@ -29,7 +29,7 @@ import tempfile
 import zipfile
 import zlib
 from dataclasses import dataclass, field
-from datetime import UTC, datetime
+from datetime import UTC, datetime, timedelta
 from pathlib import Path, PurePosixPath
 from typing import Any
 
@@ -338,6 +338,35 @@ class BackupManager:
         # newest last by the manifest's UTC time (names carry local time and "-1" suffixes that sort wrongly)
         return sorted(out, key=lambda i: (str(i.get("created_at") or ""), i["name"]))
 
+    def prune(self, keep_days: int) -> list[str]:
+        """Delete old archives: the last ``keep_days`` days (counted back from the newest one) and the first archive of
+        every month stay. ``keep_days <= 0`` deletes nothing. Only names this class writes are ever touched."""
+        if keep_days <= 0 or not self.dir.is_dir():
+            return []
+        found: list[tuple[str, int, str, Path]] = []
+        for p in self.dir.iterdir():
+            if p.is_file() and not _is_link(p) and NAME_RE.fullmatch(p.name):
+                parts = p.stem.split("-")              # varez, backup, date, time[, n]
+                found.append((parts[2] + parts[3], int(parts[4]) if len(parts) > 4 else 0, parts[2], p))
+        if not found:
+            return []
+        found.sort()
+        newest = datetime.strptime(found[-1][2], "%Y%m%d")
+        oldest_kept = (newest - timedelta(days=keep_days - 1)).strftime("%Y%m%d")
+        months: set[str] = set()
+        removed: list[str] = []
+        for _stamp, _n, day, path in found:
+            first_of_month = day[:6] not in months
+            months.add(day[:6])
+            if first_of_month or day >= oldest_kept:
+                continue
+            try:
+                path.unlink()
+            except OSError:
+                continue                               # in use or read-only: the next run tries again
+            removed.append(path.name)
+        return removed
+
     def latest(self) -> dict[str, Any] | None:
         items = [i for i in self.list() if "error" not in i]
         return items[-1] if items else None
```

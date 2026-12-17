---
description: "/yh-ikinci (Codex CLI) — Canlı koşuyu durdurmadan seçilen maddeyi çakışma denetimiyle yürüt"
provider: codex
canonical: commands/yh-ikinci.md
---

# /yh-ikinci — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-ikinci.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh ikinci <KOD> --denetle --json · yh ikinci <KOD> [--onay] · yh bitti <KOD> --kanit`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

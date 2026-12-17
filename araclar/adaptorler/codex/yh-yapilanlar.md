---
description: "/yh-yapilanlar (Codex CLI) — Yapılanları sade Türkçe ile özetle ve teknik terim denetiminden geçir"
provider: codex
canonical: commands/yh-yapilanlar.md
---

# /yh-yapilanlar — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-yapilanlar.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh yapilanlar [--tum] --json · yh yapilanlar --denetle`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

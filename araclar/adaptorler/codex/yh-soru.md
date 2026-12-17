---
description: "/yh-soru (Codex CLI) — Ters giden konuyu kanıtla teşhis et, kök nedeni bul ve fikre devret"
provider: codex
canonical: commands/yh-soru.md
---

# /yh-soru — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-soru.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh teshis · yh sor --kisiye · yh sorgula bulgu --dosya · yh sorgula uygula`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

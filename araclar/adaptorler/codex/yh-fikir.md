---
description: "/yh-fikir (Codex CLI) — Yeni fikri salt-okuma araştır, soru turuyla netleştir ve haritaya yerleştir"
provider: codex
canonical: commands/yh-fikir.md
---

# /yh-fikir — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-fikir.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh proje coz · yh sor benzer · yh sor --kisiye · yh fikir · yh fikir dogrula · yh fikir yerlestir`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

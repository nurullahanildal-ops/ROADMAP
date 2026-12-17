---
description: "/yh (Codex CLI) — Kaldığın yerden sür, harita/plan eksikse amaca göre yh-kur başlat, işi kanıtla kapat"
provider: codex
canonical: commands/yh.md
---

# /yh — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit --json · yh sor durum --json · yh sor kaldigimiz_yer · yh sec <girdi> --basla · yh devir`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

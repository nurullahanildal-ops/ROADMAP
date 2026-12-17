---
description: "/yh-sorgula (Codex CLI) — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan kanıtla yakala"
provider: codex
canonical: commands/yh-sorgula.md
---

# /yh-sorgula — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-sorgula.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh sorgula tara · yh sorgula paket --ajan · yh sorgula bulgu --dosya · yh sorgula uygula`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

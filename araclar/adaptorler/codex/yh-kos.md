---
description: "/yh-kos (Codex CLI) — Koşu yönetimi: başlat, durum izle, durdur veya hız ayarla"
provider: codex
canonical: commands/yh-kos.md
---

# /yh-kos — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-kos.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kos devret --kip gece · yh kos durum · yh kos dur --kisi · yh kos hiz <1|2|3|oto>`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

---
description: "/yh-kur (Codex CLI) — Projeyi salt okuma tespit/keşfet ve amaca göre kişi onayıyla yol haritasına kaydet"
provider: codex
canonical: skills/yh-kur/SKILL.md
---

# /yh-kur — Codex CLI İnce Adaptörü

- **Tek kaynak akış:** `skills/yh-kur/SKILL.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit <yol> --json · yh kur --kesif <yol> · yh kur --otomatik <yol> --amac "<amaç>" --onay · yh yarim --hepsi · yh proje ekle <yol> --grup <grup> · yh proje izin-esitle`.
- **Plan ve onay:** Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.
- **Soru turu:** `yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.
- **Alt ajan:** Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.
- **Yönlendirme:** Varsayılan katman: `k3b_codex`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

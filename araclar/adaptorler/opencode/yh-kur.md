---
description: "/yh-kur (OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)) — Projeyi salt okuma tespit/keşfet ve amaca göre kişi onayıyla yol haritasına kaydet"
provider: opencode
canonical: skills/yh-kur/SKILL.md
---

# /yh-kur — OpenCode (Yerel Qwen4-35B-A3B + OmniRoute) İnce Adaptörü

- **Tek kaynak akış:** `skills/yh-kur/SKILL.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit <yol> --json · yh kur --kesif <yol> · yh kur --otomatik <yol> --amac "<amaç>" --onay · yh yarim --hepsi · yh proje ekle <yol> --grup <grup> · yh proje izin-esitle`.
- **Plan ve onay:** Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.
- **Soru turu:** Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.
- **Alt ajan:** Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.
- **Yönlendirme:** Varsayılan katman: `k0a_yerel` / `k0b_omniroute`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

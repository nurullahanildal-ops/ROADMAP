---
description: "/yh-soru (OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)) — Ters giden konuyu kanıtla teşhis et, kök nedeni bul ve fikre devret"
provider: opencode
canonical: commands/yh-soru.md
---

# /yh-soru — OpenCode (Yerel Qwen4-35B-A3B + OmniRoute) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-soru.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh teshis · yh sor --kisiye · yh sorgula bulgu --dosya · yh sorgula uygula`.
- **Plan ve onay:** Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.
- **Soru turu:** Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.
- **Alt ajan:** Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.
- **Yönlendirme:** Varsayılan katman: `k0a_yerel` / `k0b_omniroute`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

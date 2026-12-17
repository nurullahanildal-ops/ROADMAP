---
description: "/yh-fikir (OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)) — Yeni fikri salt-okuma araştır, soru turuyla netleştir ve haritaya yerleştir"
provider: opencode
canonical: commands/yh-fikir.md
---

# /yh-fikir — OpenCode (Yerel Qwen4-35B-A3B + OmniRoute) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-fikir.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh proje coz · yh sor benzer · yh sor --kisiye · yh fikir · yh fikir dogrula · yh fikir yerlestir`.
- **Plan ve onay:** Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.
- **Soru turu:** Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.
- **Alt ajan:** Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.
- **Yönlendirme:** Varsayılan katman: `k0a_yerel` / `k0b_omniroute`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

---
description: "/yh-ikinci (OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)) — Canlı koşuyu durdurmadan seçilen maddeyi çakışma denetimiyle yürüt"
provider: opencode
canonical: commands/yh-ikinci.md
---

# /yh-ikinci — OpenCode (Yerel Qwen4-35B-A3B + OmniRoute) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-ikinci.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh ikinci <KOD> --denetle --json · yh ikinci <KOD> [--onay] · yh bitti <KOD> --kanit`.
- **Plan ve onay:** Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.
- **Soru turu:** Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.
- **Alt ajan:** Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.
- **Yönlendirme:** Varsayılan katman: `k0a_yerel` / `k0b_omniroute`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

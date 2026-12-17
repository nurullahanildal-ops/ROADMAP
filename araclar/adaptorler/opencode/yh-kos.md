---
description: "/yh-kos (OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)) — Koşu yönetimi: başlat, durum izle, durdur veya hız ayarla"
provider: opencode
canonical: commands/yh-kos.md
---

# /yh-kos — OpenCode (Yerel Qwen4-35B-A3B + OmniRoute) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-kos.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kos devret --kip gece · yh kos durum · yh kos dur --kisi · yh kos hiz <1|2|3|oto>`.
- **Plan ve onay:** Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.
- **Soru turu:** Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.
- **Alt ajan:** Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.
- **Yönlendirme:** Varsayılan katman: `k0a_yerel` / `k0b_omniroute`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

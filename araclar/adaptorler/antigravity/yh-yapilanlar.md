---
description: "/yh-yapilanlar (Antigravity (Gemini 4 Neon / Hydrogen)) — Yapılanları sade Türkçe ile özetle ve teknik terim denetiminden geçir"
provider: antigravity
canonical: commands/yh-yapilanlar.md
---

# /yh-yapilanlar — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-yapilanlar.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh yapilanlar [--tum] --json · yh yapilanlar --denetle`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

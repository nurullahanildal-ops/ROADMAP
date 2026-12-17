---
description: "/yh-fikir (Antigravity (Gemini 4 Neon / Hydrogen)) — Yeni fikri salt-okuma araştır, soru turuyla netleştir ve haritaya yerleştir"
provider: antigravity
canonical: commands/yh-fikir.md
---

# /yh-fikir — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-fikir.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh proje coz · yh sor benzer · yh sor --kisiye · yh fikir · yh fikir dogrula · yh fikir yerlestir`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

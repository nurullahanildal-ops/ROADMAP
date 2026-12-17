---
description: "/yh-ikinci (Antigravity (Gemini 4 Neon / Hydrogen)) — Canlı koşuyu durdurmadan seçilen maddeyi çakışma denetimiyle yürüt"
provider: antigravity
canonical: commands/yh-ikinci.md
---

# /yh-ikinci — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-ikinci.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh ikinci <KOD> --denetle --json · yh ikinci <KOD> [--onay] · yh bitti <KOD> --kanit`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

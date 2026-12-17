---
description: "/yh-sorgula (Antigravity (Gemini 4 Neon / Hydrogen)) — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan kanıtla yakala"
provider: antigravity
canonical: commands/yh-sorgula.md
---

# /yh-sorgula — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-sorgula.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh sorgula tara · yh sorgula paket --ajan · yh sorgula bulgu --dosya · yh sorgula uygula`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

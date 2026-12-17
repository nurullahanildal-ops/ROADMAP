---
description: "/yh (Antigravity (Gemini 4 Neon / Hydrogen)) — Kaldığın yerden sür, harita/plan eksikse amaca göre yh-kur başlat, işi kanıtla kapat"
provider: antigravity
canonical: commands/yh.md
---

# /yh — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit --json · yh sor durum --json · yh sor kaldigimiz_yer · yh sec <girdi> --basla · yh devir`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

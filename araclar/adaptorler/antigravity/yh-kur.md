---
description: "/yh-kur (Antigravity (Gemini 4 Neon / Hydrogen)) — Projeyi salt okuma tespit/keşfet ve amaca göre kişi onayıyla yol haritasına kaydet"
provider: antigravity
canonical: skills/yh-kur/SKILL.md
---

# /yh-kur — Antigravity (Gemini 4 Neon / Hydrogen) İnce Adaptörü

- **Tek kaynak akış:** `skills/yh-kur/SKILL.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit <yol> --json · yh kur --kesif <yol> · yh kur --otomatik <yol> --amac "<amaç>" --onay · yh yarim --hepsi · yh proje ekle <yol> --grup <grup> · yh proje izin-esitle`.
- **Plan ve onay:** Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.
- **Soru turu:** Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.
- **Alt ajan:** Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.
- **Yönlendirme:** Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin). Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

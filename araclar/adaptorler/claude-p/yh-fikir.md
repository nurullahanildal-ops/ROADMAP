---
description: "/yh-fikir (Resmi claude -p (Non-Interactive CLI)) — Yeni fikri salt-okuma araştır, soru turuyla netleştir ve haritaya yerleştir"
provider: claude-p
canonical: commands/yh-fikir.md
---

# /yh-fikir — Resmi claude -p (Non-Interactive CLI) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-fikir.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh proje coz · yh sor benzer · yh sor --kisiye · yh fikir · yh fikir dogrula · yh fikir yerlestir`.
- **Plan ve onay:** Etkileşimsiz modda salt okuma adımları yürüt; onay gerektiren yazımlarda `SOR` üretip dur.
- **Soru turu:** `yh sor --kisiye` → `OTONOM`/`CEVAP` ise devam et, `SOR` ise soruyu kutuya bırak ve dur.
- **Alt ajan:** Sürücü alt oturumu (`YH_KOS_SURUCU=1`) tek maddeyi kanıtla kapatır; alt ajan zinciri açmaz.
- **Yönlendirme:** Varsayılan katman: `k3a_claude`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

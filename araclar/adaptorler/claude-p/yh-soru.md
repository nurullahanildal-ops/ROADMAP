---
description: "/yh-soru (Resmi claude -p (Non-Interactive CLI)) — Ters giden konuyu kanıtla teşhis et, kök nedeni bul ve fikre devret"
provider: claude-p
canonical: commands/yh-soru.md
---

# /yh-soru — Resmi claude -p (Non-Interactive CLI) İnce Adaptörü

- **Tek kaynak akış:** `commands/yh-soru.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh teshis · yh sor --kisiye · yh sorgula bulgu --dosya · yh sorgula uygula`.
- **Plan ve onay:** Etkileşimsiz modda salt okuma adımları yürüt; onay gerektiren yazımlarda `SOR` üretip dur.
- **Soru turu:** `yh sor --kisiye` → `OTONOM`/`CEVAP` ise devam et, `SOR` ise soruyu kutuya bırak ve dur.
- **Alt ajan:** Sürücü alt oturumu (`YH_KOS_SURUCU=1`) tek maddeyi kanıtla kapatır; alt ajan zinciri açmaz.
- **Yönlendirme:** Varsayılan katman: `k3a_claude`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

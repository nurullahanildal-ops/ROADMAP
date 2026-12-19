---
description: "/yh-kur (Resmi claude -p (Non-Interactive CLI)) — Projeyi salt okuma tespit/keşfet ve amaca göre kişi onayıyla yol haritasına kaydet"
provider: claude-p
canonical: skills/yh-kur/SKILL.md
---

# /yh-kur — Resmi claude -p (Non-Interactive CLI) İnce Adaptörü

- **Tek kaynak akış:** `skills/yh-kur/SKILL.md` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).
- **CLI / JSON sözleşmesi:** `py -3 <ROADMAP>/yh.py` → `yh kur --tespit <yol> --json · yh kur --kesif <yol> · yh kur --otomatik <yol> --amac "<amaç>" --onay · yh yarim --hepsi · yh proje ekle <yol> --grup <grup> · yh proje izin-esitle`.
- **Plan ve onay:** Etkileşimsiz modda salt okuma adımları yürüt; onay gerektiren yazımlarda `SOR` üretip dur.
- **Soru turu:** `yh sor --kisiye` → `OTONOM`/`CEVAP` ise devam et, `SOR` ise soruyu kutuya bırak ve dur.
- **Alt ajan:** Sürücü alt oturumu (`YH_KOS_SURUCU=1`) tek maddeyi kanıtla kapatır; alt ajan zinciri açmaz.
- **Yönlendirme:** Varsayılan katman: `k3a_claude`. Yıkıcı git/silme/push işlemleri onaysız çalışmaz.

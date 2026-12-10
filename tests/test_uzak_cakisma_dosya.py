"""2026-12-11 (kişi: "bekleme olmasın"): makineler arası çakışma dosya bilgisiyle; aynı alan tek başına kilit değil.

Olay: laptop EKO-BYN-1b'yi (beyin.py, cli.py) tutuyordu; masaüstü aynı alandaki ayrık dosyalı 5a / 6a / 7'yi "aynı alan"
diye alamadı, `hiz = 1` olduğu için yerel alan kuralı makineler arasında da geçiyordu."""

from __future__ import annotations

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import ekip, sahiplik
from yolharitasi.harita import Harita

ALAN = """---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-DSY
---
# Dosyalı alan

- [ ] **1** Laptop işi [id:: ui-dsy-1] ^ui-dsy-1
  - dosyalar:: motor/a.py, tests/test_a.py
- [ ] **2** Ayrık dosya [id:: ui-dsy-2] ^ui-dsy-2
  - dosyalar:: motor/b.py
- [ ] **3** Ortak dosya [id:: ui-dsy-3] ^ui-dsy-3
  - dosyalar:: motor/a.py
- [ ] **4** Dosya bilgisi yok [id:: ui-dsy-4] ^ui-dsy-4
- [ ] **5** Paralel hayır [id:: ui-dsy-5] ^ui-dsy-5
  - dosyalar:: motor/c.py
  - paralel:: hayir
"""


class UzakDosyaCakismaTesti(EkipKurulum):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "yol-haritasi" / "alanlar" / "UI-UX" / "Dosyali.md").write_text(ALAN, encoding="utf-8")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "dosyali alan")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        ekip.al(self.laptop, "ui-dsy-1")  # laptop alanda bir iş tutuyor

    def engel(self, id_: str) -> str | None:
        h = Harita.yukle(self.ayar)
        return sahiplik.engel(self.ayar, h, h.madde(id_), "ana-oturum", uzak=ekip.liste(self.kok))

    def test_ayni_alan_ayrik_dosya_serbest(self) -> None:
        self.assertIsNone(self.engel("ui-dsy-2"))

    def test_ortak_dosya_kilit(self) -> None:
        self.assertRegex(self.engel("ui-dsy-3") or "", "UI-DSY-1 ile aynı dosya.*başka makinede sahipli")

    def test_dosya_bilgisi_yoksa_eski_alan_kurali(self) -> None:
        self.assertIn("aynı alan", self.engel("ui-dsy-4") or "")

    def test_paralel_hayir_eski_kural(self) -> None:
        self.assertIn("aynı alan", self.engel("ui-dsy-5") or "")

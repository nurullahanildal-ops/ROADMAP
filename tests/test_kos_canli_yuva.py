"""MOT-HRT-48a: yuva adım halkası; CANLI.md yuva başına bölüm; tek madde kipi eskisi gibi."""

from __future__ import annotations

import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, yuva


class YuvaAdimHalkasiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        self.m = [h.madde(k) for k in kimlikler]
        self.a = self.ayar

    def ac(self, k: int, model: str = "sonnet") -> None:
        yuva.ac(self.a, k, self.m[k - 1], model, "medium", "iş ağacı", lambda: 100.0)

    def notu(self) -> str:
        return kos.adim_notu_yolu(self.a).read_text(encoding="utf-8")

    def test_halka_son_sekiz_adimi_tutar(self) -> None:
        self.ac(1)
        for i in range(11):
            yuva.arac(self.a, 1, "Bash", f"adım {i}", lambda i=i: 200.0 + i)
        x = yuva.liste(self.a)[0]
        self.assertEqual(x["adim"], 11)
        self.assertEqual(len(x["adimlar"]), 8)
        self.assertEqual(x["adimlar"][0], {"saat": 203.0, "arac": "Bash", "ayrinti": "adım 3"})
        self.assertEqual(x["adimlar"][-1]["ayrinti"], "adım 10")

    def test_ayni_madde_halkayi_korur_yeni_madde_sifirlar(self) -> None:
        self.ac(1)
        yuva.arac(self.a, 1, "Read")
        self.ac(1)
        self.assertEqual(len(yuva.liste(self.a)[0]["adimlar"]), 1)
        yuva.ac(self.a, 1, self.m[1], "sonnet", "medium", "iş ağacı")
        self.assertEqual(yuva.liste(self.a)[0]["adimlar"], [])

    def test_not_yuva_basina_bolum(self) -> None:
        self.ac(2, "opus")
        self.ac(1)
        yuva.arac(self.a, 1, "Read", "bir.py")
        yuva.arac(self.a, 2, "Bash", "testler")
        n = self.notu()
        bir, iki = f"## Yuva 1: {self.m[0].kod} · sonnet", f"## Yuva 2: {self.m[1].kod} · opus"
        self.assertEqual(n.splitlines()[0], f"# Şimdi yürüyen: {self.m[0].kod} · {self.m[1].kod}")
        self.assertLess(n.index(bir), n.index("**Read** · bir.py"))
        self.assertLess(n.index("**Read** · bir.py"), n.index(iki))
        self.assertLess(n.index(iki), n.index("**Bash** · testler"))

    def test_yeni_paket_oteki_yuvanin_adimlarini_silmez(self) -> None:
        self.ac(1)
        yuva.arac(self.a, 1, "Read", "bir.py")
        kos.canli_madde(self.a, self.m[1], "sonnet", "medium", "alt ajan")
        self.assertIn("**Read** · bir.py", self.notu())

    def test_kapanan_yuva_bolumu_gider_sonuncusu_son_yuruyen_olur(self) -> None:
        self.ac(1)
        self.ac(2)
        yuva.arac(self.a, 2, "Bash", "testler")
        yuva.kapat(self.a, 1)
        self.assertNotIn("## Yuva 1:", self.notu())
        self.assertIn("## Yuva 2:", self.notu())
        yuva.kapat(self.a, 2)
        n = self.notu()
        self.assertRegex(n.splitlines()[0], rf"^# Son yürüyen: {self.m[1].kod} — bitti \d\d:\d\d:\d\d \(yuva boşaldı\)$")
        self.assertIn("**Bash** · testler", n)
        kos.canli_bitir(self.a, "DUR plan bitti")
        self.assertIn("(DUR plan bitti)", self.notu().splitlines()[0])

    def test_tek_madde_kipi_eskisi_gibi(self) -> None:
        kos.canli_madde(self.a, self.m[0], "sonnet", "medium", "alt ajan")
        kos.canli_arac(self.a, "Bash", ayrinti="testler")
        n = self.notu()
        self.assertIn("## Adımlar", n)
        self.assertNotIn("## Yuva", n)
        self.assertNotIn("adimlar", kos.canli_oku(self.a)["madde"])


if __name__ == "__main__":
    unittest.main()

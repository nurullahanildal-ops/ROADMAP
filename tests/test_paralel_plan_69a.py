"""MOT-KOS-69a: kuru dalga ön izleme: N'li dalga, elenen nedeni, sıcak dosya, ortalama genişlik, erken kapı."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import islem, paralel_plan


class ParalelPlanTesti(KasaTesti):
    def ekle(self, **alanlar: str) -> str:
        return islem.ekle(self.ayar, "BE-SES", "Deneme işi", alanlar=dict(alanlar)).lower()

    def hesap(self, n: int = 10) -> dict[str, object]:
        return paralel_plan.hesapla(self.ayar, self.harita(), n)

    @staticmethod
    def dalga(r: dict[str, object]) -> set[str]:
        return {k.lower() for k in r["dalga"]}  # type: ignore[attr-defined]

    @staticmethod
    def elenen(r: dict[str, object]) -> dict[str, str]:
        return {k.lower(): n for k, n in r["elenen"]}  # type: ignore[attr-defined]

    def test_dalga_cakismayani_secer_cakisani_nedenle_eler(self) -> None:
        a = self.ekle(dosyalar="motor/zz_a.py")
        b = self.ekle(dosyalar="motor/zz_a.py")
        c = self.ekle(dosyalar="motor/zz_c.py")
        r = self.hesap()
        self.assertTrue({a, c} <= self.dalga(r))
        self.assertNotIn(b, self.dalga(r))
        self.assertIn("aynı dosya (motor/zz_a.py)", self.elenen(r)[b])
        self.assertIn(("motor/zz_a.py", 2), r["sicak"])  # type: ignore[operator]

    def test_dosya_bilgisiz_madde_elenir(self) -> None:
        a = self.ekle(dosyalar="motor/zz_a.py")
        b = self.ekle()
        r = self.hesap()
        self.assertIn(a, self.dalga(r))
        self.assertIn("dosya bilgisi yok", self.elenen(r)[b])

    def test_dalga_n_ile_sinirli(self) -> None:
        for i in range(3):
            self.ekle(dosyalar=f"motor/zz_x{i}.py")
        r = self.hesap(2)
        self.assertEqual(len(self.dalga(r)), 2)
        self.assertTrue(any("dalga dolu (2)" in n for n in self.elenen(r).values()))

    def test_erken_kapi_ve_kuru_calisma(self) -> None:
        for _ in range(6):
            self.ekle(dosyalar="motor/zz_a.py")
        once = self.ayar.durum_dizini.exists() and sorted(p.name for p in self.ayar.durum_dizini.iterdir())
        t = paralel_plan.calistir(self.ayar, 3, soru_ac=False)
        self.assertIn("ERKEN KAPI", t)
        self.assertIn("ortalama dalga genişliği", t)
        sonra = self.ayar.durum_dizini.exists() and sorted(p.name for p in self.ayar.durum_dizini.iterdir())
        self.assertEqual(once, sonra)  # hiçbir şey başlamadı / yazılmadı
        self.assertTrue(all(x.kutu == " " for x in self.harita().maddeler.values() if x.yaprak and x.kutu != "x"))

    def test_genis_dalgada_kapi_acik(self) -> None:
        for i in range(8):
            self.ekle(dosyalar=f"motor/zz_y{i}.py")
        r = self.hesap(8)
        self.assertGreaterEqual(float(r["ortalama"]), 1.5)  # type: ignore[arg-type]
        self.assertFalse(r["kapi_kapali"])

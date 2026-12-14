"""MOT-KOS-93a: canlı dosya çakışması. Yuva commit'inde dal farkı öteki yuvaların gerçek dosyalarıyla kıyaslanır; kesişen
öteki iş birleştirilmez, seriye döner (gerçek git, sahte işçi)."""

from __future__ import annotations

import threading
import time
import unittest

from tests.test_paralel_guvence_78 import GitKasa, g
from yolharitasi import denetci, is_agaci, islem, kos
from yolharitasi.ayar import Ayar


class CanliDosyaTesti(GitKasa):
    def test_commitli_commitsiz_izlenmeyen(self) -> None:
        wt = is_agaci.ac(self.a.kok, "BE-YUV-1")
        self.assertEqual(denetci.canli_dosyalar(self.a.kok, wt), set(), "dokunulmamış ağaç boş")
        (wt / "b.py").write_text("b\n", encoding="utf-8")
        g(wt, "add", "b.py")
        g(wt, "commit", "-q", "-m", "b")
        (wt / "a.py").write_text("degisti\n", encoding="utf-8")  # izlenen, commit'siz
        (wt / "docs").mkdir()
        (wt / "docs" / "yeni.md").write_text("y\n", encoding="utf-8")  # izlenmeyen
        self.assertEqual(denetci.canli_dosyalar(self.a.kok, wt), {"a.py", "b.py", "docs/yeni.md"})

    def test_ana_dal_ilerlese_de_yalniz_kendi_isi(self) -> None:
        wt = is_agaci.ac(self.a.kok, "BE-YUV-1")
        (self.a.kok / "c.py").write_text("c\n", encoding="utf-8")  # ana dal ağaç açıldıktan sonra ilerledi
        g(self.a.kok, "add", "c.py")
        g(self.a.kok, "commit", "-q", "-m", "c")
        (wt / "d.py").write_text("d\n", encoding="utf-8")
        self.assertEqual(denetci.canli_dosyalar(self.a.kok, wt), {"d.py"})

    def test_okunamazsa_none(self) -> None:
        self.assertIsNone(denetci.canli_dosyalar(self.a.kok, self.a.kok / "yok"))

    def test_kesisim_kasa_ve_ortak_yoksayilir(self) -> None:
        self.a.ham["paralel"] = {"ortak": ["CHANGELOG.md"]}
        kasa = kos._harita_goreli(self.a) + "alanlar/x.md"
        fark = ["a.py", "CHANGELOG.md", kasa, "__pycache__/a.pyc", "b.py"]
        self.assertEqual(denetci.kesisim(self.a, fark, ["a.py", "CHANGELOG.md", kasa, "__pycache__/a.pyc"]), ["a.py"])

    def test_canli_cakisma(self) -> None:
        w1, w2, w3 = (is_agaci.ac(self.a.kok, k) for k in ("BE-YUV-1", "BE-YUV-2", "BE-YUV-3"))
        (w1 / "ortak.py").write_text("1\n", encoding="utf-8")
        (w1 / "bir.py").write_text("1\n", encoding="utf-8")
        g(w1, "add", ".")
        g(w1, "commit", "-q", "-m", "1")
        (w2 / "ortak.py").write_text("2\n", encoding="utf-8")  # commit'siz, izlenmeyen: canlı yazı
        (w3 / "uc.py").write_text("3\n", encoding="utf-8")
        d = [("BE-YUV-2", w2), ("BE-YUV-3", w3), ("BE-YUV-1", w1)]
        self.assertEqual(denetci.canli_cakisma(self.a, "BE-YUV-1", d), {"BE-YUV-2": ["ortak.py"]})
        self.assertEqual(denetci.canli_cakisma(self.a, "BE-YUV-9", d), {}, "dal yoksa kıyas yok")


class SurucuCanliTesti(GitKasa):
    """Uçtan uca: hızlı iş commit'lerken yavaş iş aynı (listede olmayan) dosyaya çoktan yazmış."""

    def setUp(self) -> None:
        super().setUp()
        self.a.ham.setdefault("kos", {})["paralel"] = 2
        self.kilit = threading.Lock()
        self.kosu: dict[str, int] = {}
        self.ek: dict[str, str] = {}  # kod → işe başlar başlamaz yazılacak liste dışı dosya
        self.yavas: set[str] = set()

    def sahte(self, a: Ayar, istem: str, model: str, efor: str) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            self.kosu[m.kod] = self.kosu.get(m.kod, 0) + 1
        yollar = [m.alanlar["dosyalar"][0].split(",")[0].strip()]
        if m.kod in self.ek:
            yollar.insert(0, self.ek[m.kod])
        for n, y in enumerate(yollar):
            (a.kod_kok / y).parent.mkdir(parents=True, exist_ok=True)
            with (a.kod_kok / y).open("a", encoding="utf-8") as f:
                f.write(f"{m.kod}\n")
            if n == 0:
                time.sleep(2.0 if m.kod in self.yavas and a.is_agaci is not None else 0.5)
        islem.bitti(a, m.id, "test 1/1")
        return 0, "durum: bitti\nkanıt: test 1/1"

    def calistir(self) -> str:
        return kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i, m, e), azami=10, iz=lambda: "a", bekle=False)

    def test_kesisen_sonraki_is_birlesmez_seriye_doner(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        kx, ky = self.harita().madde(x).kod, self.harita().madde(y).kod
        self.ek[kx] = self.ek[ky] = "docs/ortak.md"
        self.yavas.add(ky)
        with self.ara_izle() as ekle:
            son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        c = self.olaylar("canli_cakisma")
        self.assertEqual([(e["id"], e["kaynak"], e["dosyalar"]) for e in c], [(y, kx, ["docs/ortak.md"])])
        self.assertEqual([e["id"] for e in self.olaylar("canli_cakisma_seri")], [y])
        self.assertEqual(self.kosu, {kx: 1, ky: 2}, "sonraki iş ana kökte tek başına yeniden koştu")
        self.assertEqual(self.ara_kimlikleri(ekle), [y])
        self.assertEqual((self.a.kok / "docs" / "ortak.md").read_text(encoding="utf-8"), f"{kx}\n{ky}\n")
        self.assertEqual(is_agaci.listele(self.a.kok), [])
        self.assertFalse(g(self.a.kok, "branch", "--list", is_agaci.dal(ky)), "seri kapanınca eski dal silinir")

    def test_ayri_dosyalar_dokunulmaz(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        kx, ky = self.harita().madde(x).kod, self.harita().madde(y).kod
        self.ek[kx], self.ek[ky] = "docs/a.md", "docs/b.md"
        self.yavas.add(ky)
        son = self.calistir()
        self.assertEqual([self.harita().madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertFalse(self.olaylar("canli_cakisma"))
        self.assertEqual(self.kosu, {kx: 1, ky: 1})


if __name__ == "__main__":
    unittest.main()

"""MOT-KOS-71c: eşzamanlı döngü: N yuva aynı anda, biten yuva kaydedilir / birleştirilir / yeniden dolar, çakışan başlamaz."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import is_agaci, islem, kos, yuva
from yolharitasi.ayar import Ayar


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class EsDonguTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 2
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.kilit = threading.Lock()
        self.yurumus: set[str] = set()
        self.ayni_anda = 0
        self.en_cok = 0
        self.birlikte: list[tuple[str, str]] = []
        self.oturumlar: dict[str, str] = {}
        self.seride: set[str] = set()
        self.ortak = False
        self.kosu: dict[str, int] = {}

    def ekle(self, dosya: str) -> str:
        return islem.ekle(self.a, "BE-YUV", f"İş {dosya}", alanlar={"dosyalar": dosya})

    def sahte(self, a: Ayar, istem: str, model: str, efor: str, yuva_no: int) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            for d in self.yurumus:
                self.birlikte.append((d, m.kod))
            self.yurumus.add(m.kod)
            self.ayni_anda += 1
            self.en_cok = max(self.en_cok, self.ayni_anda)
            self.oturumlar[m.kod] = f"yuva {yuva_no}"
        if m.kod not in self.seride:
            self.assertIsNotNone(a.is_agaci)  # iş kendi iş ağacında
        else:
            self.assertIsNone(a.is_agaci)  # çakışmış iş tek başına ana kökte
        self.kosu[m.kod] = self.kosu.get(m.kod, 0) + 1
        self.seride.add(m.kod)
        if self.ortak:
            (a.kod_kok / "ortak.txt").write_text(f"{m.kod}\n", encoding="utf-8")
        time.sleep(0.4)
        dosya = m.alanlar["dosyalar"][0].split(",")[0].strip()
        (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
        with (a.kod_kok / dosya).open("a", encoding="utf-8") as f:
            f.write(f"{m.kod}\n")
        islem.bitti(a, m.id, "test 1/1")
        with self.kilit:
            self.yurumus.discard(m.kod)
            self.ayni_anda -= 1
        return 0, "durum: bitti\nkanıt: test 1/1"

    def calistir(self) -> str:
        return kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i, m, e, 0), azami=10, iz=lambda: "a", bekle=False)

    def test_iki_yuva_ayni_anda_cakisan_beklemede(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_a.py")  # x ile aynı dosya
        kod = {i: self.harita().madde(i).kod for i in (x, y, z)}
        son = self.calistir()
        self.assertTrue(son.startswith("DUR"), son)
        h = self.harita()
        for i in (x, y, z):
            self.assertEqual(h.madde(i).kutu, "x", (kod[i], h.madde(i).kutu, son))
        self.assertEqual(self.en_cok, 2)
        self.assertNotIn(frozenset((kod[x], kod[z])), [frozenset(p) for p in self.birlikte])  # çakışanlar aynı anda yürümedi
        self.assertIn(frozenset((kod[x], kod[y])), [frozenset(p) for p in self.birlikte])
        # biten yuva kaydedildi, birleştirildi, temizlendi
        kok = self.a.kok
        self.assertTrue((kok / "motor" / "zz_a.py").read_text(encoding="utf-8").count("\n") == 2)
        self.assertTrue((kok / "motor" / "zz_b.py").exists())
        self.assertEqual(is_agaci.listele(kok), [])
        self.assertEqual(g(kok, "branch", "--list", "yh/is/*"), "")
        self.assertEqual(yuva.liste(self.a), [])

    def test_birlesim_cakismasi_seri_yeniden_dener(self) -> None:
        self.ortak = True  # iki iş ortak (çakışma sayılmayan) dosyaya farklı yazar: ikinci birleşim çakışır
        self.a.ham["paralel"] = {"ortak": ["ortak.txt"]}
        x = self.ekle("motor/zz_a.py,ortak.txt")
        y = self.ekle("motor/zz_b.py,ortak.txt")
        son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertTrue((self.a.kok / "ortak.txt").exists())
        self.assertEqual(sorted(self.kosu.values()), [1, 2])  # çakışan iş ana kökte seri yeniden koştu
        self.assertEqual(is_agaci.listele(self.a.kok), [])

    def test_paralel_1_eski_yol(self) -> None:
        self.a.ham["kos"]["paralel"] = 1
        self.ekle("motor/zz_a.py")
        cagri: list[int] = []

        def seri(a: Ayar, istem: str, m: str, e: str) -> tuple[int, str]:
            cagri.append(1)
            self.assertIsNone(a.is_agaci)
            return 0, ""

        kos._sur(self.a, calistir=seri, azami=1, iz=lambda: "a", bekle=False)
        self.assertEqual(len(cagri), 1)


if __name__ == "__main__":
    unittest.main()

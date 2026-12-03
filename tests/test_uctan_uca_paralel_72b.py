"""MOT-KOS-72b: uçtan uca paralel koşu: sahte işçiyle 3 madde, biri kasıtlı çakışmalı.

İkisi birleşir, biri dalı korunarak seri sıraya döner; sonunda `yh dogrula` temiz.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import threading
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import dogrula, is_agaci, islem, kos, yuva
from yolharitasi.ayar import Ayar


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class UctanUcaParalelTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 3
        self.a.ham["paralel"] = {"ortak": ["ortak.txt"]}  # ortak dosya çakışma sayılmaz: birleşimde çakışır
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.kilit = threading.Lock()
        self.ayni_anda = 0
        self.en_cok = 0
        # buluşma bariyeri: ilk koşudaki üç iş burada buluşur; uyku yükte yetmiyordu (MOT-KOS-85)
        self.bulusma = threading.Barrier(3)
        self.kosu: dict[str, int] = {}
        self.seri_dal: dict[str, str] = {}

    def sahte(self, a: Ayar, istem: str, model: str, efor: str) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            self.ayni_anda += 1
            self.en_cok = max(self.en_cok, self.ayni_anda)
            self.kosu[m.kod] = self.kosu.get(m.kod, 0) + 1
            ilk = self.kosu[m.kod] == 1
        if not ilk:  # seriye dönen iş ana kökte; dalı korunmuş olmalı
            self.assertIsNone(a.is_agaci)
            self.seri_dal[m.kod] = g(self.a.kok, "branch", "--list", f"yh/is/{m.kod}")
        else:
            self.assertIsNotNone(a.is_agaci)
            # üç iş gerçekten aynı anda yürüyorsa hepsi buluşur; yürümüyorsa süre dolar, en_cok < 3 kalır
            with contextlib.suppress(threading.BrokenBarrierError):
                self.bulusma.wait(timeout=15)
        dosyalar = [d.strip() for d in m.alanlar["dosyalar"][0].split(",")]
        for d in dosyalar:
            p = a.kod_kok / d
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as f:
                f.write(f"{m.kod}\n")
        islem.bitti(a, m.id, "test 1/1")
        with self.kilit:
            self.ayni_anda -= 1
        return 0, "durum: bitti\nkanıt: test 1/1"

    def test_uc_madde_iki_birlesir_biri_seriye_doner(self) -> None:
        x = islem.ekle(self.a, "BE-YUV", "İş a", alanlar={"dosyalar": "motor/zz_a.py,ortak.txt"})
        y = islem.ekle(self.a, "BE-YUV", "İş b", alanlar={"dosyalar": "motor/zz_b.py,ortak.txt"})
        z = islem.ekle(self.a, "BE-YUV", "İş c", alanlar={"dosyalar": "motor/zz_c.py"})
        son = kos._sur(self.a, calistir=self.sahte, azami=10, iz=lambda: "a", bekle=False)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y, z)], ["x", "x", "x"], son)
        self.assertEqual(self.en_cok, 3)  # üçü aynı anda yürüdü
        self.assertEqual(sorted(self.kosu.values()), [1, 1, 2])  # tek iş seriye döndü
        (seri,) = self.seri_dal.keys()
        self.assertNotEqual(self.seri_dal[seri], "")  # seriye dönerken dalı korunmuştu
        kok = self.a.kok
        for d in ("motor/zz_a.py", "motor/zz_b.py", "motor/zz_c.py", "ortak.txt"):
            self.assertTrue((kok / d).exists(), d)
        self.assertEqual((kok / "ortak.txt").read_text(encoding="utf-8").count("\n"), 2)
        # temizlik: iş ağacı, dal, yuva kalmadı
        self.assertEqual(is_agaci.listele(kok), [])
        # birleşen ikisinin dalı silindi; seriye dönen iş yeniden yapılıp kapanınca eski dalı da silinir (K-0229)
        kalan = [b.strip() for b in g(kok, "branch", "--list", "yh/is/*").splitlines()]
        self.assertEqual(kalan, [])
        self.assertEqual(yuva.liste(self.a), [])
        kirli = [r for r in g(kok, "status", "--porcelain", "-uno").splitlines() if "yol-haritasi/" not in r]
        self.assertEqual(kirli, [])  # kasa dışında yarım kalan birleşim / kirli dosya yok
        self.assertEqual([b for b in dogrula.dogrula(self.a) if b.seviye == "hata"], [])


if __name__ == "__main__":
    unittest.main()

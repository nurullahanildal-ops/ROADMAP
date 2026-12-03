"""MOT-KOS-81: paralel koşuda (2-3 yuva, 5-6 iş) her işin kapanışı haritaya ulaşır; arada kaybolmaz."""

from __future__ import annotations

import random
import shutil
import subprocess
import threading
import time
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, yavas
from yolharitasi import islem, kos, yuva
from yolharitasi.ayar import Ayar


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


@yavas
class ParalelKapanisTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.bitenler: list[str] = []
        self.kilit = threading.Lock()

    def sahte(self, a: Ayar, istem: str) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        time.sleep(random.uniform(0.0, 0.3))
        dosya = m.alanlar["dosyalar"][0]
        (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
        (a.kod_kok / dosya).write_text(f"{m.kod}\n", encoding="utf-8")
        islem.bitti(self.a, m.id, "test 1/1")
        with self.kilit:
            self.bitenler.append(m.id)
        return 0, "durum: bitti\nkanıt: test 1/1"

    def kos(self, n: int, yuva_sayi: int) -> str:
        for i in range(n):
            islem.ekle(self.a, "BE-YUV", f"İş {i}", alanlar={"dosyalar": f"motor/zz_{i}.py"})
        self.a.ham.setdefault("kos", {})["paralel"] = yuva_sayi
        son = kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i), azami=n, iz=lambda: "a", bekle=False)
        h = self.harita()
        acik = [m.id for m in h.maddeler.values() if m.kutu != "x"]
        self.assertEqual(len(self.bitenler), n, son)
        self.assertEqual(acik, [], (son, self.bitenler))
        return son

    def test_6_is_3_yuva(self) -> None:
        self.kos(6, 3)

    def test_5_is_2_yuva(self) -> None:
        self.kos(5, 2)

    def test_hiz_secimle_basla_arasinda_iner(self) -> None:
        """Seçim 3 yuvayla yapıldı, `basla` öncesi hız 1'e indi: aynı alan reddi koşuyu düşürmez, işler kaybolmaz."""
        asil = islem.basla
        sayac = [0]

        def basla(ayar, kimlik=None, *a, **kw):  # type: ignore[no-untyped-def]
            sayac[0] += 1
            if sayac[0] == 3:  # üçüncü yuva dolarken kişi `yh kos hiz 1` dedi (ilk dolum yükte yavaşken)
                yuva.hiz_yaz(self.a, "1")
            return asil(ayar, kimlik, *a, **kw)

        with mock.patch.object(islem, "basla", basla):
            son = self.kos(5, 3)
        self.assertTrue(son.startswith("DUR"), son)

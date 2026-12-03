"""MOT-KOS-75b: `yh kos hiz 1|2|3|oto`: ajan sayısı ayarın önüne geçer; koşu sürerken sonraki dolumda geçerli."""

from __future__ import annotations

import io
import shutil
import subprocess
import threading
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, yavas
from yolharitasi import islem, kos, yuva
from yolharitasi.ayar import Ayar
from yolharitasi.cli import main


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class HizAyarTesti(KasaTesti):
    def test_hiz_ayarin_onune_gecer(self) -> None:
        a = self.ayar
        a.ham.setdefault("kos", {})["paralel"] = 3
        self.assertEqual(yuva.genislik(a), 3)
        self.assertIsNone(yuva.hiz_oku(a))
        satir = yuva.hiz_yaz(a, "1")
        self.assertIn("şu an 1 ajan", satir)
        self.assertEqual(yuva.hiz_oku(a), "1")
        self.assertEqual(yuva.genislik(a), 1)
        yuva.hiz_yaz(a, "2")
        self.assertEqual(yuva.genislik(a), 2)

    def test_hiz_oto(self) -> None:
        yuva.hiz_yaz(self.ayar, "OTO")
        self.assertTrue(yuva.oto_mu(self.ayar))
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "geçti")):
            self.assertEqual(yuva.genislik(self.ayar), yuva.OTO_TAVAN)
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(False, "yok")):
            self.assertEqual(yuva.genislik(self.ayar), 1)

    def test_gecersiz_deger(self) -> None:
        with self.assertRaises(ValueError):
            yuva.hiz_yaz(self.ayar, "5")
        self.assertIsNone(yuva.hiz_oku(self.ayar))
        yuva.hiz_yolu(self.ayar).write_text("bozuk", encoding="utf-8")
        self.assertIsNone(yuva.hiz_oku(self.ayar))  # bozuk dosya: ayar geçerli

    def test_cli(self) -> None:
        kok = ["--kok", str(self.ayar.kok)]
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main([*kok, "kos", "hiz", "2"]), 0)
            self.assertEqual(main([*kok, "kos", "hiz"]), 0)
            self.assertEqual(main([*kok, "kos", "hiz", "9"]), 2)
        metin = out.getvalue()
        self.assertIn("hız: 2", metin)
        self.assertIn("şu an 2 ajan", metin)
        self.assertIn("olmalı", metin)


@yavas
class HizKosuTesti(KasaTesti):
    """Koşu sürerken hız değişir: sonraki dolum yeni sayıyla yapılır."""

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
        self.kilit = threading.Lock()
        self.ayni_anda = 0
        self.basta: list[int] = []  # her iş başlarken aynı anda yürüyen sayısı (kendisi dahil)
        self.yeni_hiz = ""
        # MOT-KOS-89: hız ancak ilk dolumun bütün yuvaları açıldıktan sonra değişir. Yükte yuva açmak (iş ağacı)
        # bir işin süresinden uzun sürebilir; erken değişen hız ilk dolumun son yuvasını reddettiriyordu.
        self.ilk = 0
        self.ilk_doldu = threading.Event()

    def sahte(self, a: Ayar, istem: str) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            self.ayni_anda += 1
            self.basta.append(self.ayni_anda)
            if len(self.basta) >= self.ilk:
                self.ilk_doldu.set()
        time.sleep(0.4)
        dosya = m.alanlar["dosyalar"][0]
        (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
        (a.kod_kok / dosya).write_text(f"{m.kod}\n", encoding="utf-8")
        islem.bitti(self.a, m.id, "test 1/1")  # gerçek `yh bitti` gibi kasaya ana kökten
        if self.yeni_hiz:
            self.assertTrue(self.ilk_doldu.wait(120), "ilk dolum açılmadı")
        with self.kilit:
            self.ayni_anda -= 1
            if self.yeni_hiz:  # kişi koşu sürerken `yh kos hiz` dedi (ilk iş bitince)
                yuva.hiz_yaz(self.a, self.yeni_hiz)
                self.yeni_hiz = ""
        return 0, "durum: bitti\nkanıt: test 1/1"

    def kos(self, n: int) -> list[int]:
        """n bağımsız iş koşturur; her dolumda açılan yuvanın numarası, açılış sırasıyla."""
        for i in range(n):
            islem.ekle(self.a, "BE-YUV", f"İş {i}", alanlar={"dosyalar": f"motor/zz_{i}.py"})
        self.ilk = yuva.genislik(self.a)
        acilan: list[int] = []
        asil = yuva.ac

        def ac(ayar: Ayar, k: int, *a: object, **kw: object) -> None:
            acilan.append(k)
            asil(ayar, k, *a, **kw)  # type: ignore[arg-type]

        with mock.patch.object(yuva, "ac", ac):
            son = kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i), azami=n, iz=lambda: "a", bekle=False)
        self.assertTrue(son.startswith("DUR"), son)
        self.assertEqual(len(acilan), n, (acilan, son))
        return acilan

    def test_hiz_artar_sonraki_dolumda(self) -> None:
        self.a.ham.setdefault("kos", {})["paralel"] = 2
        self.yeni_hiz = "3"
        y = self.kos(5)
        self.assertEqual(sorted(y[:2]), [1, 2])  # ilk dolum 2 yuva
        self.assertIn(3, y[2:])  # hız 3 olunca sonraki dolum üçüncü yuvayı da açtı

    def test_hiz_azalir_sonraki_dolumda(self) -> None:
        self.a.ham.setdefault("kos", {})["paralel"] = 3
        self.yeni_hiz = "1"
        y = self.kos(5)
        self.assertEqual(sorted(y[:3]), [1, 2, 3])  # ilk dolum 3 yuva
        self.assertEqual(y[3:], [1, 1])  # hız 1: ilk dalgadan sonra yalnız yuva 1 dolar

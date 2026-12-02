"""MOT-BAS-112b: şerit toplama önerisi ve mimari şablon kalıbı."""

from __future__ import annotations

import tomllib
import unittest
from pathlib import Path

from yolharitasi import serit
from yolharitasi.serit import Is

KOK = Path(__file__).resolve().parent.parent


def _ornek() -> list[Is]:
    """9 iş: her biri kendi modülü + ortak cli.py (komut kaydı); E dalında ilgisiz 1 iş."""
    isler = [Is(f"d{n}", "D", 1.0, [], [f"m{n}.py", "motor/cli.py"]) for n in range(1, 10)]
    return [*isler, Is("e1", "E", 1.0, [], ["e.py"])]


class ToplamaTesti(unittest.TestCase):
    def test_sicak_dosya_ve_oneri(self) -> None:
        s = serit.simule(_ornek(), 3, toplama_esik=3)
        self.assertEqual(len(s.toplama), 1)
        t = s.toplama[0]
        self.assertEqual((t.dal, t.dosyalar, t.kod), ("D", ["motor/cli.py"], "D-toplama"))
        self.assertEqual(t.isler, [f"d{n}" for n in range(1, 10)])
        # ortak dosya hepsini sıraya sokar; toplamayla 3 şerit dolar
        self.assertLess(t.once, 1.2)
        self.assertGreaterEqual(t.sonra, 2.5)
        self.assertGreater(t.sonra, t.once)

    def test_kabul_modul_duzeyi_ve_bagimlilik(self) -> None:
        t = serit.simule(_ornek(), 3, toplama_esik=3).toplama[0]
        self.assertIn("modül düzeyinde", t.is_kabul)
        self.assertIn("komut testi D-toplama", t.is_kabul)
        self.assertIn("bağımlı: d1, d2", t.kabul)
        metin = "\n".join(t.satirlar())
        self.assertIn("dal sonuna D-toplama", metin)
        self.assertIn("kayıt / parça dosyası", metin)

    def test_toplama_dal_sonunda_baglilarin_ardinda(self) -> None:
        """Önerinin simülasyonu: toplama işi bütün dokunanlar bitince başlar; e1 dosya yüzünden beklemez (yalnız şerit)."""
        isler = _ornek()
        t = serit.toplama_onerisi(isler, 3)[0]
        yeni = [Is(i.kod, i.dal, i.agirlik, [], [p for p in i.dosyalar if p != "motor/cli.py"]) for i in isler]
        yeni.append(Is(t.kod, "D", 1.0, t.isler, t.dosyalar))
        s = serit.simule(yeni, 3)
        top = next(y for y in s.yerlesim if y.kod == "D-toplama")
        self.assertEqual(top.basla, max(y.bitis for y in s.yerlesim if y.kod.startswith("d")))
        self.assertLessEqual(next(y for y in s.yerlesim if y.kod == "e1").basla, top.basla)
        self.assertNotIn("motor/cli.py", s.dosya_bekletme)
        self.assertAlmostEqual(s.hizlanma, t.sonra)

    def test_esik_altinda_oneri_yok(self) -> None:
        isler = [Is("a", "D", 1, [], ["a.py", "c.py"]), Is("b", "D", 1, [], ["b.py", "c.py"])]
        self.assertEqual(serit.simule(isler, 3, toplama_esik=3).toplama, [])
        self.assertEqual(len(serit.simule(isler, 3, toplama_esik=2).toplama), 1)

    def test_varsayilan_kapali_ve_dosyasiz_sayilmaz(self) -> None:
        self.assertEqual(serit.simule(_ornek(), 3).toplama, [])
        isler = [Is(k, "D", 1, [], []) for k in "abcd"]
        self.assertEqual(serit.simule(isler, 3, toplama_esik=3).toplama, [])

    def test_yalniz_sicak_dosyali_is_parcaya_duser(self) -> None:
        """Yalnız cli.py'ye dokunan işler toplamadan sonra birbirini beklemez (kendi parça dosyası)."""
        isler = [Is(k, "D", 1, [], ["cli.py"]) for k in "abc"]
        t = serit.toplama_onerisi(isler, 3)[0]
        self.assertAlmostEqual(t.once, 1.0)
        self.assertAlmostEqual(t.sonra, 4 / 2)  # a,b,c paralel (1) + toplama (1)

    def test_dal_basina_ayri(self) -> None:
        isler = [Is(f"{d}{n}", d, 1, [], [f"{d}{n}.py", "x.py"]) for d in "DE" for n in range(3)]
        self.assertEqual([t.dal for t in serit.toplama_onerisi(isler, 3)], ["D", "E"])

    def test_metin_oneriyi_yazar(self) -> None:
        s = serit.simule(_ornek(), 3, toplama_esik=3)
        self.assertIn("toplama önerisi (D)", serit.metin(s))


class SablonTesti(unittest.TestCase):
    def test_mimari_kalip_ve_ust_duzey(self) -> None:
        veri = tomllib.loads((KOK / "sablonlar/yazilim/sablon.toml").read_text(encoding="utf-8"))
        mimari = next(f for f in veri["faktor"] if f["kod"] == "mimari")
        self.assertIn("kayıt / parça dosyası", mimari["sade"])
        self.assertIn("toplama maddesi", mimari["sade"])
        self.assertIn("faktor_bolum", veri)
        self.assertNotIn("faktor_bolum", veri["faktor"][-1])
        self.assertEqual(set(mimari), {"kod", "baslik", "sade"})

    def test_satir_sonu_lf(self) -> None:
        for yol in ("sablonlar/yazilim/sablon.toml", "motor/yolharitasi/serit.py"):
            self.assertNotIn(b"\r\n", (KOK / yol).read_bytes(), yol)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from tests.ornek import KasaTesti, elle_yaz
from tests.test_fikir import IKI_DEPO, kart_doldur, sahte_github
from yolharitasi import fikir, islem, sadesatir
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parent.parent


class SadeSatirTesti(KasaTesti):
    def izinli(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        ek = chr(10) + "[arastirma]" + chr(10) + 'ag = "izinli"' + chr(10)
        yol.write_text(yol.read_text(encoding="utf-8") + ek, encoding="utf-8", newline=chr(10))

    def ilk(self) -> str:
        return next(iter(self.harita().maddeler.values())).id

    def test_kural(self) -> None:
        self.assertEqual(sadesatir.ihlal("Kart canlı durumu gösterir"), "")
        self.assertIn("boş", sadesatir.ihlal("  "))
        self.assertIn("> 90", sadesatir.ihlal("a" * 91))
        self.assertEqual(sadesatir.ihlal("a" * 90), "")
        self.assertIn("tek satır", sadesatir.ihlal("bir\niki"))
        self.assertIn("madde kodu", sadesatir.ihlal("MOT-GOR-5a işi bitti"))
        self.assertIn("dosya yolu", sadesatir.ihlal("motor/yolharitasi/cli.py değişti"))
        self.assertIn("dosya yolu", sadesatir.ihlal("cli.py değişti"))
        self.assertIn("fonksiyon", sadesatir.ihlal("ekle() çağrılır"))

    def test_yaz_oku(self) -> None:
        kimlik = self.ilk()
        self.assertEqual(sadesatir.yaz(self.ayar, kimlik, "  Kartta   durum görünür "), "Kartta durum görünür")
        self.assertEqual(self.harita().madde(kimlik).deger("sade"), "Kartta durum görünür")
        sadesatir.yaz(self.ayar, kimlik, "Yeni söz")  # tek değerli: değiştirir
        self.assertEqual(self.harita().madde(kimlik).alanlar["sade"], ["Yeni söz"])
        with self.assertRaises(YhHata):
            sadesatir.yaz(self.ayar, kimlik, "dosya.py bozuldu")
        self.assertEqual(self.harita().madde(kimlik).deger("sade"), "Yeni söz")
        bulgu = [b for b in dogrula(self.ayar) if "sade:: kurala" in b.mesaj or "bilinmeyen alan" in b.mesaj]
        self.assertFalse(bulgu)

    def test_ekle_sade(self) -> None:
        kimlik = islem.ekle(self.ayar, "UI-AJN", "Yeni iş", alanlar={"sade": "Yeni iş kısaca"})
        self.assertEqual(self.harita().madde(kimlik).deger("sade"), "Yeni iş kısaca")
        with self.assertRaises(YhHata):
            islem.ekle(self.ayar, "UI-AJN", "Kötü", alanlar={"sade": "UI-AJN-1 gibi"})

    def test_dogrula_uyarir(self) -> None:
        kimlik = self.ilk()
        m = self.harita().madde(kimlik)
        satirlar = m.alan.satirlar
        from yolharitasi.bicim import alan_yaz

        alan_yaz(satirlar, m, "sade", "x" * 100)
        elle_yaz(m.alan.yol, satirlar)
        b = [x for x in dogrula(self.ayar) if "sade:: kurala" in x.mesaj]
        self.assertEqual([x.seviye for x in b], ["uyari"])

    def test_eksik_listesi(self) -> None:
        h = self.harita()
        once = {m.id for m in sadesatir.eksik(h)}
        self.assertTrue(once)
        self.assertTrue(all(h.madde(i).yaprak and h.madde(i).kutu != "-" for i in once))
        kimlik = sorted(once)[0]
        sadesatir.yaz(self.ayar, kimlik, "Sade söz")
        sonra = {m.id for m in sadesatir.eksik(self.harita())}
        self.assertEqual(sonra, once - {kimlik})

    def test_cli(self) -> None:
        env = {**os.environ, "PYTHONPATH": str(KOK / "motor")}
        kimlik = sorted(m.id for m in sadesatir.eksik(self.harita()))[0]

        def yh(*arg: str) -> str:
            komut = [sys.executable, "-m", "yolharitasi", *arg]
            r = subprocess.run(komut, cwd=self.kok, env=env, capture_output=True, text=True, encoding="utf-8")
            return r.stdout + r.stderr

        self.assertIn("eksik", yh("sade", "eksik"))
        self.assertIn("sade::", yh("sade", "yaz", kimlik, "Kısa sade söz"))
        self.assertEqual(self.harita().madde(kimlik).deger("sade"), "Kısa sade söz")

    def test_fikir_karttan_alir(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Sade", boyut="S")
        kart_doldur(k.yol, IKI_DEPO)
        metin = k.yol.read_text(encoding="utf-8")
        ust = "- 4 Kartta canlı durum"
        metin = metin.replace(ust + "\n", ust + " | sade: Kartta işin durumu canlı görünür\n")
        metin = metin.replace("  - 4a Durum rengi\n", "  - 4a Durum rengi | sade: MOT-GOR-5a bozuk\n")
        k.yol.write_text(metin, encoding="utf-8", newline="\n")
        fikir.dogrula(self.ayar, k.id, getir=sahte_github)
        r = fikir.yerlestir(self.ayar, k.id)
        h = self.harita()
        self.assertEqual(h.madde(r["maddeler"][0].lower()).deger("sade"), "Kartta işin durumu canlı görünür")
        self.assertIsNone(h.madde(r["maddeler"][1].lower()).deger("sade"))

    def test_cli_ekle_sade_ister(self) -> None:
        import contextlib
        import io

        from yolharitasi.cli import main

        once = len(self.harita().maddeler)
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            self.assertEqual(main(["--kok", str(self.kok), "ekle", "UI-AJN", "Sadesiz"]), 2)
        self.assertIn("--sade", hata.getvalue())
        self.assertIn("90 karakter", hata.getvalue())
        self.assertEqual(len(self.harita().maddeler), once)
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            self.assertEqual(main(["--kok", str(self.kok), "ekle", "UI-AJN", "Kötü", "--sade", "cli.py değişti"]), 2)
        self.assertEqual(len(self.harita().maddeler), once)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "ekle", "UI-AJN", "İyi", "--sade", "İyi iş kısaca"]), 0)
        self.assertEqual(len(self.harita().maddeler), once + 1)

    def test_dogrula_eksik_sayisi(self) -> None:
        def say() -> int:
            b = [x for x in dogrula(self.ayar) if "sade:: eksik" in x.mesaj]
            self.assertEqual([x.seviye for x in b], ["uyari"])
            return int(b[0].mesaj.split("eksik ")[1].split()[0])

        n = say()
        islem.ekle(self.ayar, "UI-AJN", "Sadesiz iş")
        self.assertEqual(say(), n + 1)

    def test_bol_paketi_sade_ister(self) -> None:
        from yolharitasi import kos

        h = self.harita()
        m = next(iter(h.maddeler.values()))
        self.assertIn("--sade", kos.bol_paketi(self.ayar, h, m, "deneme"))

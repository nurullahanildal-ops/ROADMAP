"""MOT-HRT-33a (F-0026): commit önerisi: madde başına grup + ileti, sahipsiz grup, gizli dosya engeli; salt okuma."""

from __future__ import annotations

import contextlib
import io
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import gizlilik, gonder
from yolharitasi.cli import main


class GonderTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # makineye bağlı terimler (çalışma dizini adı vb.) testi etkilemesin; ev yolu denetimi `ev_adi` ile sürer
        yama = mock.patch("yolharitasi.gizlilik.terimler", return_value={"gizlisozcuk"})
        yama.start()
        self.addCleanup(yama.stop)
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("config", "core.autocrlf", "false")
        self.yaz("cekirdek/ilk.txt", "a\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> str:
        r = subprocess.run(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def yaz(self, yol: str, icerik: str) -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def bagla(self, ek: str) -> None:
        """be-ses-3'e ek dosya yolları (`dosyalar::`)."""
        yol = self.kok
        for p in (self.kok / "yol-haritasi").rglob("*.md"):
            if "dosyalar:: çekirdek/ses.py" in p.read_text(encoding="utf-8"):
                yol = p
        t = yol.read_text(encoding="utf-8")
        yeni = t.replace("dosyalar:: çekirdek/ses.py", f"dosyalar:: çekirdek/ses.py, {ek}")
        yol.write_text(yeni, encoding="utf-8", newline="\n")

    def test_madde_grubu_sahipsiz_ve_gizli(self) -> None:
        self.bagla("ses/")
        self.yaz("çekirdek/ses.py", "x = 1\n")
        self.yaz("ses/a.txt", "a\n")
        self.yaz("serbest.txt", "kimsenin\n")
        self.yaz(".env", "ANAHTAR=1\n")
        self.yaz("ses/ev.txt", f"C:\\Users\\{gizlilik._ev_adi()}\\belgeler\n")
        once = self.g("status", "--porcelain", "-uall")
        o = gonder.oner(self.ayar, self.harita())
        self.assertEqual(self.g("status", "--porcelain", "-uall"), once, "salt okuma: depo değişmez")
        kodlar = {g.kod: g for g in o.gruplar}
        g = kodlar["BE-SES-3"] if "BE-SES-3" in kodlar else next(iter(kodlar.values()))
        self.assertIn("çekirdek/ses.py", g.yollar)
        self.assertIn("ses/a.txt", g.yollar)
        self.assertTrue(g.mesaj.startswith(f"yh: {g.kod} "), g.mesaj)
        self.assertIn("Co-Authored-By", g.mesaj)
        self.assertEqual(o.sahipsiz, ["serbest.txt"])
        gizli = dict(o.gizli)
        self.assertIn(".env", gizli)
        self.assertIn("ses/ev.txt", gizli)
        tum = [y for gg in o.gruplar for y in gg.yollar] + o.sahipsiz
        self.assertNotIn(".env", tum)
        self.assertNotIn("ses/ev.txt", tum)

    def test_kasa_ayri_grup(self) -> None:
        self.yaz("yol-haritasi/yeni not.md", "n\n")
        o = gonder.oner(self.ayar, self.harita())
        self.assertIsNotNone(o.kasa)
        assert o.kasa is not None
        self.assertEqual(o.kasa.yollar, ["yol-haritasi/yeni not.md"])
        self.assertEqual(o.sahipsiz, [])

    def test_degisiklik_yok(self) -> None:
        o = gonder.oner(self.ayar, self.harita(), [])
        self.assertTrue(o.bos)
        self.assertIn("yok", gonder.metin(o))

    def test_komut_cikti(self) -> None:
        self.yaz("serbest.txt", "x\n")
        self.yaz(".env", "S=1\n")
        ara = io.StringIO()
        with contextlib.redirect_stdout(ara):
            rc = main(["--kok", str(self.kok), "commit"])
        self.assertEqual(rc, 0)
        s = ara.getvalue()
        self.assertIn("SAHİPSİZ", s)
        self.assertIn("ENGELLENDİ", s)
        self.assertIn(".env", s)
        self.assertEqual(self.g("log", "--oneline").count("\n"), 0, "commit atılmadı")

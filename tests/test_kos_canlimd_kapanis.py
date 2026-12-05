"""MOT-KOS-114a: koşu bitince CANLI.md silinmez, "Son yürüyen: KOD — bitti HH:MM:SS (neden)" olur, adımlar kalır."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay, yuva

EXT = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


class KosCanliMdKapanisTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.isler = [islem.ekle(self.ayar, "BE-KOS", ad, alanlar={"kabul": "çıktı doğru"}) for ad in ("Bir", "İki")]
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def md(self) -> str:
        return kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8")

    def ilk(self) -> str:
        return self.md().splitlines()[0]

    def madde(self, i: int) -> Any:
        return self.harita().madde(self.isler[i])

    def test_surucu_dur_ile_cikinca_son_yuruyen(self) -> None:
        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kos.canli_arac(ayar, "Read", ayrinti="kos.py")
            islem.bitti(ayar, self.isler[0], "test 1/1")
            kos.dur_iste(ayar)
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte, kip="kos", dal_ac=False)
        self.assertIn("dur isteği", son)
        self.assertRegex(self.ilk(), r"^# Son yürüyen: \S+ — bitti \d\d:\d\d:\d\d \(.*dur isteği")
        self.assertNotIn("Şimdi yürüyen", self.md())
        self.assertIn("**Read** · kos.py", self.md(), "adım listesi kalır")
        bitis = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_sur_bitti"]
        neden = " ".join(str(bitis[-1]["neden"]).split())[:160]
        self.assertTrue(self.ilk().endswith(f"({neden})"), self.ilk())
        self.assertFalse(kos.canli_yolu(self.ayar).exists())

    def test_madde_kaydedilince_son_yuruyen(self) -> None:
        m = self.madde(0)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "yer", lambda: 100.0)
        kos.canli_arac(self.ayar, "Bash", lambda: 101.0, ayrinti="test")
        kos.canli_temizle(self.ayar, lambda: 102.0)
        self.assertEqual(self.ilk(), f"# Son yürüyen: {m.kod} — bitti {kos._saat(102.0)} (madde kaydedildi)")
        self.assertIn("**Bash** · test", self.md())

    def iki_yuva(self) -> tuple[Any, Any]:
        a, b = self.madde(0), self.madde(1)
        yuva.ac(self.ayar, 1, a, "sonnet", "medium", "yer", lambda: 100.0)
        yuva.ac(self.ayar, 2, b, "sonnet", "medium", "yer", lambda: 100.0)
        return a, b

    def test_paralel_yuva_biten_madde_notta_ise_kapanir(self) -> None:
        a, b = self.iki_yuva()
        kos._adim_notu_ac(self.ayar, a, "sonnet", "yer", 100.0)  # not yalnız biten yuvanın maddesinde
        kos.canli_temizle(self.ayar, lambda: 102.0, kod=a.kod)
        self.assertTrue(self.ilk().startswith(f"# Son yürüyen: {a.kod} — bitti "), self.ilk())
        self.assertIn(b.kod, [x["kod"] for x in yuva.liste(self.ayar)], "dolu yuva kaydı kalır")

    def test_paralel_yuva_baska_maddenin_notu_acik_kalir(self) -> None:
        a, b = self.iki_yuva()
        kos._adim_notu_ac(self.ayar, b, "sonnet", "yer", 100.0)
        kos.canli_temizle(self.ayar, lambda: 102.0, kod=a.kod)
        self.assertEqual(self.ilk(), f"# Şimdi yürüyen: {b.kod}")

    def test_paralel_yuva_ortak_not_biten_yuva_cikinca_surer(self) -> None:
        a, b = self.iki_yuva()
        kos.canli_temizle(self.ayar, lambda: 102.0, kod=a.kod)
        self.assertEqual(self.ilk(), f"# Şimdi yürüyen: {a.kod} · {b.kod}")
        yuva.kapat(self.ayar, 1, lambda: 103.0)
        self.assertEqual(self.ilk(), f"# Şimdi yürüyen: {b.kod}")


@unittest.skipUnless(NODE, "node yok")
class EklentiBayatNotTesti(unittest.TestCase):
    """MOT-KOS-114b: kos_canli.json yokken ya da bayatken CANLI.md canlı sayılmaz, "son yürüyen" gösterilir."""

    BAYAT = "# Şimdi yürüyen: A-1\n\nBaşlık\n\nyer\n\n## Adımlar\n\n"

    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.d = self.kok / "yol-haritasi" / "_durum"
        self.d.mkdir(parents=True)

    def durum(self, notu: str, kayit: dict[str, Any] | None = None) -> tuple[dict[str, Any], str]:
        (self.d / "CANLI.md").write_text(notu, encoding="utf-8")
        if kayit is not None:
            (self.d / "kos_canli.json").write_text(json.dumps(kayit), encoding="utf-8")
        betik = ("const e=require(process.argv[1]),n=Number(process.argv[3]);const c=e.canliDurum(process.argv[2],n);"
                 "process.stdout.write(JSON.stringify([c,e.kenarCanli(c,{},n)]))")
        r = subprocess.run([NODE or "node", "-e", betik, str(EXT), str(self.kok), str(time.time())],
                           capture_output=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr
        c, kenar = json.loads(r.stdout)
        return c, kenar

    def test_json_yokken_kapanmis_not(self) -> None:
        c, kenar = self.durum("# Son yürüyen: A-1 — bitti 10:05:00 (DUR kapı: kişi)\n\nBaşlık\n")
        self.assertFalse(c["canli"])
        self.assertEqual((c["sonKod"], c["sonSaat"], c["sonNeden"]), ("A-1", "10:05:00", "DUR kapı: kişi"))
        self.assertIn("Son yürüyen: A-1 — bitti 10:05 (kapı: kişi)", kenar)

    def test_bayat_dosya_canli_sayilmaz(self) -> None:
        t = time.time()
        c, kenar = self.durum(self.BAYAT, {"guncelleme": t - 99999, "surucu": {"pid": 999999}, "madde": {"kod": "A-1"}})
        self.assertFalse(c["canli"])
        self.assertEqual(c["sonKod"], "A-1")
        self.assertIn("bayat", c["sonNeden"])
        self.assertIn("Son yürüyen: A-1", kenar)

    def test_paralel_kapanmis_notun_butun_kodlari(self) -> None:
        c, _ = self.durum("# Son yürüyen: A-1 · A-2 — bitti 10:05:00 (yuva boşaldı)\n\nçalışan ajan yok\n")
        self.assertEqual(c["sonKod"], "A-1 · A-2")

    def test_canliyken_son_yuruyen_bos(self) -> None:
        t = time.time()
        kayit = {"guncelleme": t, "surucu": {"pid": os.getpid()}, "madde": {"kod": "A-1", "baslangic": t}}
        c, kenar = self.durum(self.BAYAT, kayit)
        self.assertTrue(c["canli"])
        self.assertEqual(c["sonKod"], "")
        self.assertNotIn("Son yürüyen", kenar)


if __name__ == "__main__":
    unittest.main()

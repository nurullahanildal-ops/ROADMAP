"""MOT-KOS-114a: koşu bitince CANLI.md silinmez, "Son yürüyen: KOD — bitti HH:MM:SS (neden)" olur, adımlar kalır."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay, yuva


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


if __name__ == "__main__":
    unittest.main()

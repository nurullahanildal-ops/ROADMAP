"""MOT-VRM-2c: `yh kos olcum` ölçülmüş olaylardan kademe başına medyan + IQR verir; eski olaylar ayrı grupta okunur."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import cli, kos

OLAYLAR = [
    {"olay": "kos_kaydet", "id": "a", "sonuc": "tamam", "arac": 10, "token": 400},  # eski: kademe yok
    {"olay": "kos_deneme", "id": "b", "olcum": "ölçülemedi"},
    {"olay": "kos_kaydet", "id": "c", "sonuc": "tamam", "kademe": "opus-high", "arac": 4, "token": 30, "girdi": 1,
     "cache_okuma": 20, "cache_yazma": 9, "cikti": 5, "model": "claude-opus-5-5", "sure": 60},
    {"olay": "kos_kaydet", "id": "d", "sonuc": "tamam", "kademe": "opus-high", "arac": 8, "token": 50, "girdi": 3,
     "cache_okuma": 40, "cache_yazma": 7, "cikti": 9, "model": "claude-opus-5-5", "sure": 120},
    {"olay": "kos_deneme", "id": "e", "sonuc": "kapanmadi", "kademe": "opus-high", "arac": 2, "token": 10, "girdi": 1,
     "cache_okuma": 5, "cache_yazma": 4, "cikti": 1},
    {"olay": "bitti", "id": "c"},
]


class OlcumOzetiTesti(KasaTesti):
    def test_kademe_grubu_medyan_iqr_ve_eski_grup(self) -> None:
        o = kos.olcum_ozeti(self.ayar, OLAYLAR)
        satir = o.splitlines()
        self.assertEqual(satir[0], "ölçüm: 4 olay · 1 ölçülemedi · medyan (Q1–Q3)")
        self.assertEqual(satir[1], "- opus-high: 3 olay · tamam 2, kapanmadi 1")
        self.assertIn("girdi 1 (1–2)", satir[2])
        self.assertIn("cache_okuma 20 (12–30)", satir[2])
        self.assertIn("sure 90 (75–105) [n=2]", satir[2])  # süresi olmayan olay sayıya girmez
        self.assertEqual(satir[3], "  model: claude-opus-5-5 2")
        self.assertEqual(satir[4], f"- {kos.ESKI_GRUP}: 1 olay · tamam 1")
        self.assertEqual(satir[5], "  token 400 · arac 10")
        self.assertLessEqual(len(o.encode("utf-8")), 3072)

    def test_olcum_yoksa_soyler(self) -> None:
        self.assertEqual(kos.olcum_ozeti(self.ayar, []), "ölçüm yok")
        self.assertEqual(kos.olcum_ozeti(self.ayar, OLAYLAR[1:2]), "ölçüm yok (1 olay ölçülemedi)")

    def test_cli_eylemi(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            rc = cli.main(["--kok", str(self.kok), "kos", "olcum"])
        self.assertEqual(rc, 0)
        self.assertTrue(cikti.getvalue().startswith("ölçüm yok"))

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ekip, ekip_kos, esdongu, islem, kos


class KosDurBekleSahiplikTesti(KasaTesti):
    """Dur isteği yalnız canlı ajan çalışırken maddeyi bekler; bekleyişte hemen durur ve sahipliği bırakır."""

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-DUR", "Dur ve sahiplik", "BE")
        self.madde_id = islem.ekle(self.ayar, "BE-DUR", "Örnek iş", alanlar={"kabul": "tamam"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def test_tek_makine_limit_beklerken_kisi_durdurur(self) -> None:
        uykular: list[float] = []

        def uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(ekip_kos, "rol", return_value=""):
            bitti = kos._limit_uyku(self.ayar, 7200.0, uyku, lambda: 0.0)

        self.assertFalse(bitti)
        self.assertEqual(uykular, [7200.0])

    def test_limitte_ekip_sahipligi_birakilir(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        birakilan: list[str] = []
        limit_cikti = json.dumps({
            "type": "rate_limit_event",
            "rate_limit_info": {"rateLimitType": "five_hour", "utilization": 1.0, "resetsAt": 4000},
        })

        def sahte_calistir(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            return 1, limit_cikti

        def sahte_limit_bekle(ayar, dolu, uyku, saat):  # type: ignore[no-untyped-def]
            kos.dur_iste(ayar, kisi=True)

        with (
            mock.patch.object(ekip_kos, "rol", return_value="ana"),
            mock.patch.object(ekip_kos, "hazirla", return_value=([], "")),
            mock.patch.object(ekip_kos, "sahiplen", return_value="main"),
            mock.patch.object(ekip_kos, "ana_it", return_value=""),
            mock.patch.object(ekip, "birak", side_effect=lambda kok, mid: birakilan.append(mid) or True),
            mock.patch.object(kos, "_limit_bekle", side_effect=sahte_limit_bekle),
        ):
            sonuc = kos.sur(self.ayar, calistir=sahte_calistir, azami=5, uyku=lambda _: None, saat=lambda: 1000.0, kip="gece")

        self.assertIn("dur isteği", sonuc)
        self.assertIn(self.madde_id, birakilan)

    def test_esdongu_limit_ve_dur_isteginde_beklemeden_durur(self) -> None:
        limit_bekle_cagrildi = False

        def sahte_limit_bekle(*_a, **_kw):  # type: ignore[no-untyped-def]
            nonlocal limit_bekle_cagrildi
            limit_bekle_cagrildi = True

        d = esdongu.Dongu(
            ayar=self.ayar,
            calistir=lambda a, i, m, e, k: (0, "tamam"),
            azami=5,
            uyku=lambda _: None,
            saat=lambda: 1000.0,
            bekle=True,
            oto=False,
            gece=True,
            dur_var=lambda: True,
            bildir=None,
            dosya_ajani=lambda _: None,
            saglik=lambda *_: [],
        )
        d.limit = ("five_hour", 4000.0)
        with mock.patch.object(kos, "_limit_bekle", side_effect=sahte_limit_bekle):
            sonuc = d.calis()

        self.assertIn("dur isteği", sonuc)
        self.assertFalse(limit_bekle_cagrildi)


if __name__ == "__main__":
    unittest.main()

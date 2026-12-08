"""MOT-BEY-15: vekil onay cevabı kişi cevabı gibi görünmemeli; onay adımları vekil cevabıyla ilerlemeli."""

from __future__ import annotations

import os
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, hat, islem, vekil
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.harita import Harita


class _Ev:
    def ev_kur(self) -> None:
        ev = tempfile.TemporaryDirectory(prefix="yh-ev-vekil-")
        self.addCleanup(ev.cleanup)  # type: ignore[attr-defined]
        yama = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        yama.start()
        self.addCleanup(yama.stop)  # type: ignore[attr-defined]


class OnayKaynagTesti(_Ev, KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()

    def _vekil_ayar(self) -> Ayar:
        vekil.ac()
        return yukle(self.kok)

    def test_onay_kaynagi_kisi(self) -> None:
        from yolharitasi.hat import _onay_kaynagi

        kid = bilgi.karar_yaz(self.ayar, "Test sorusu?", "onayla", "proje", konu="test").id
        self.assertEqual(_onay_kaynagi(self.ayar, kid), "kişi")

    def test_onay_kaynagi_vekil(self) -> None:
        from yolharitasi.hat import _onay_kaynagi

        kid = bilgi.karar_yaz(self.ayar, "Test sorusu?", "onayla", "proje", konu="test", kaynak="vekil").id
        self.assertEqual(_onay_kaynagi(self.ayar, kid), "kişi (vekil)")

    def test_onay_kaynagi_bilinmeyen(self) -> None:
        from yolharitasi.hat import _onay_kaynagi

        self.assertEqual(_onay_kaynagi(self.ayar, "K-9999"), "kişi")


class DalVekilTesti(_Ev, KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()

    def _hat_kur(self) -> tuple[Ayar, list[str]]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        hat.dal_sablondan(self.ayar)
        return self.ayar, ids

    def test_dal_vekil_karar_yazilir_kutu_degismez(self) -> None:
        """Vekil cevap verince dallar aşamasının kutusuna [?] düşmemeli, karar:: yazılmalı."""
        ayar, ids = self._hat_kur()
        asama_id = next(i for i in ids[1:] if Harita.yukle(ayar).madde(i).deger("asama") == "dallar")

        vekil.ac()
        taze = yukle(self.kok)
        self.assertTrue(taze.vekil, "vekil açık olmalı")

        hat.dal_sor(taze)

        asama = Harita.yukle(taze).madde(asama_id)
        self.assertNotEqual(asama.kutu, "?", "vekil cevap verince kutu [?] olmamalı")
        self.assertIsNotNone(asama.deger("karar"), "vekil cevap verince karar:: yazılmalı")

    def test_dal_vekil_uygula_ilerler(self) -> None:
        """Vekil cevap verince dal_uygula kişi onayı beklenmeden çalışmalı."""
        ayar, ids = self._hat_kur()

        vekil.ac()
        taze = yukle(self.kok)

        hat.dal_sor(taze)
        cikti = hat.dal_uygula(taze)
        self.assertIn("alan", cikti, "dal_uygula çıktısı alan içermeli")
        self.assertNotIn("onaylı değil", cikti)

    def test_dal_vekil_kanit_vekil_etiketli(self) -> None:
        """Vekil onayıyla açılan alan notunun kaniti 'vekil: onay' içermeli."""
        ayar, ids = self._hat_kur()
        asama_id = next(i for i in ids[1:] if Harita.yukle(ayar).madde(i).deger("asama") == "dallar")

        vekil.ac()
        taze = yukle(self.kok)

        hat.dal_sor(taze)
        hat.dal_uygula(taze)

        h = Harita.yukle(taze)
        asama = h.madde(asama_id)
        for c in asama.cocuklar:
            kanit = str(c.deger("kanit") or "")
            self.assertIn("(vekil)", kanit, f"{c.kod} kaniti '(vekil)' içermeli")
            self.assertNotIn("kişi: onay", kanit, f"{c.kod} kaniti 'kişi: onay' içermemeli")

    def test_dal_kisi_kanit_kisi_etiketli(self) -> None:
        """Kişi onayıyla açılan alan notunun kaniti 'kişi: onay' içermeli (geriye dönük uyumluluk)."""
        from yolharitasi import suzgec

        ayar, ids = self._hat_kur()
        asama_id = next(i for i in ids[1:] if Harita.yukle(ayar).madde(i).deger("asama") == "dallar")

        hat.dal_sor(self.ayar)
        suzgec.cevap(self.ayar, asama_id, "onayla")
        hat.dal_uygula(self.ayar)

        h = Harita.yukle(self.ayar)
        asama = h.madde(asama_id)
        for c in asama.cocuklar:
            kanit = str(c.deger("kanit") or "")
            self.assertIn("kişi: onay", kanit, f"{c.kod} kaniti 'kişi: onay' içermeli")

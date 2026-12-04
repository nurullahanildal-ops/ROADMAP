"""MOT-KOS-98c: bağlayıcı yoksa soru ntfy ile gider (öneri + şıklar metinde); konu yoksa sessiz."""

from __future__ import annotations

import dataclasses
import os
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanal, kos

KAYIT = {"kimlik": "Q-0001", "soru": "Liste kaç gün?", "oneri": "30 gün", "secenekler": ["7 gün", "30 gün"]}


class NtfyYedekTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        p.start()
        self.addCleanup(p.stop)

    def _ayar(self, **kos_ek: object):
        return dataclasses.replace(self.ayar, ham={**self.ayar.ham, "kos": dict(kos_ek)})

    def test_metin_oneri_sikler_cevap_komutu(self) -> None:
        m = kanal.ntfy_metni(KAYIT)
        for parca in ("Liste kaç gün?", "Öneri: 30 gün", "1) 7 gün", "2) 30 gün", "yh cevap Q-0001"):
            self.assertIn(parca, m)

    def test_baglayici_yok_konu_var_ntfy_gider(self) -> None:
        with mock.patch.object(kos, "ntfy_gonder", return_value=True) as g:
            self.assertTrue(kanal.gonder(self._ayar(ntfy_konu="konu-x"), KAYIT))
        baslik, metin = g.call_args.args[1:]
        self.assertIn("Q-0001", baslik)
        self.assertIn("2) 30 gün", metin)

    def test_konu_yok_sessiz(self) -> None:
        with mock.patch.object(kos, "ntfy_gonder") as g:
            self.assertFalse(kanal.gonder(self._ayar(), KAYIT))
        g.assert_not_called()

    def test_ntfy_hatasi_false(self) -> None:
        with mock.patch.object(kos, "ntfy_gonder", return_value=False):
            self.assertFalse(kanal.gonder(self._ayar(ntfy_konu="k"), KAYIT))

    def test_baglayici_varsa_ntfy_kullanilmaz(self) -> None:
        ayar = dataclasses.replace(self.ayar, ham={"kos": {"ntfy_konu": "k"}, "kanal": {"motor": "exit 0"}})
        with mock.patch.object(kos, "ntfy_gonder") as g:
            self.assertTrue(kanal.gonder(ayar, KAYIT))
        g.assert_not_called()


if __name__ == "__main__":
    unittest.main()

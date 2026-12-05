"""MOT-KOS-112: düşen uzak işin temizliği yuva oturumunu kapatır; yeni koşu maddeyi beklemeden devralır."""

from __future__ import annotations

import unittest
from unittest import mock

from tests import test_uzak_yuva_3d as uzak3d
from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import denetci, makine, olay, sahiplik, yuva
from yolharitasi.harita import Harita

OTURUM = "ikinci-yuva-2"


class DusenUzakKilitTesti(GitKasa):
    def setUp(self) -> None:
        super().setUp()
        self.durdurulan: list[int] = []
        self.yoklanan: list[str] = []
        y = mock.patch.object(makine, "yukle", return_value={"ikinci": uzak3d.M})
        y.start()
        self.addCleanup(y.stop)

    basla = uzak3d.UzakSaglikTesti.basla
    tur = uzak3d.UzakSaglikTesti.tur

    def sahiplen(self) -> tuple[str, str]:
        mid, kod = self.basla()
        olay.yaz(self.a.durum_dizini, "basla", id=mid, oturum=OTURUM)
        return mid, kod

    def engel(self, mid: str) -> str | None:
        h = Harita.yukle(self.a)
        return sahiplik.engel(self.a, h, h.madde(mid), oturum="yeni-kosu")

    def kapanislar(self) -> list[dict[str, object]]:
        return [x for x in olay.oku(self.a.durum_dizini) if x.get("olay") == sahiplik.KAPANDI]

    def test_surucunun_yuruttugu_dusen_is_beklemeden_devralinir(self) -> None:
        mid, kod = self.sahiplen()
        self.assertIn("başka oturumda", self.engel(mid) or "")
        self.tur(uzak3d.YOK, (kod,), gecen=denetci.UZAK_SESSIZ + 5)
        self.assertEqual(Harita.yukle(self.a).madde(mid).kutu, "/")
        self.assertEqual([(x["oturum"], x["id"]) for x in self.kapanislar()], [(OTURUM, mid)])
        self.assertIsNone(self.engel(mid))

    def test_surucusuz_dusen_isin_oturumu_da_kapanir(self) -> None:
        mid, _ = self.sahiplen()
        self.tur(uzak3d.YOK, gecen=denetci.UZAK_SESSIZ + 5)
        self.assertEqual(yuva.liste(self.a), [])
        self.assertTrue(sahiplik.kapanmis(self.a, OTURUM, olay.oku(self.a.durum_dizini)))

    def test_saglikli_uzak_isin_oturumu_acik_kalir(self) -> None:
        mid, kod = self.sahiplen()
        self.tur(uzak3d.VAR, (kod,))
        self.assertEqual(self.kapanislar(), [])
        self.assertIn("başka oturumda", self.engel(mid) or "")


if __name__ == "__main__":
    unittest.main()

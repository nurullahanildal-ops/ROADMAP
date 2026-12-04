"""MOT-KOS-104d: sağlık turu uzak yuvayı yoklar; kopan / ölen / takılan uzak iş kaybolmaz."""

from __future__ import annotations

import time
import unittest
from unittest import mock

from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import denetci, islem, makine, olay, sahiplik, uzak_ssh, uzak_yuva, yuva
from yolharitasi.harita import Harita
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
SSH_PID = 999_002
VAR = uzak_ssh.Sonuc(0, "YH|agac|var\nYH|son|ok", "")
YOK = uzak_ssh.Sonuc(0, "YH|agac|yok\nYH|son|ok", "")
KOPUK = uzak_ssh.Sonuc(255, "", "Connection timed out")


class UzakSaglikTesti(GitKasa):
    def setUp(self) -> None:
        super().setUp()
        self.durdurulan: list[int] = []
        self.yoklanan: list[str] = []
        y = mock.patch.object(makine, "yukle", return_value={"ikinci": M})
        y.start()
        self.addCleanup(y.stop)

    def basla(self, uzakta: str = "ikinci", pid: int = SSH_PID) -> tuple[str, str]:
        mid = self.ekle("motor/zz_a.py")
        islem._kutu(self.a, mid, "/")
        m = Harita.yukle(self.a).madde(mid)
        yuva.ac(self.a, 2, m, "sonnet", "medium", "iş ağacı", makine=uzakta)
        if pid:
            yuva.pid_yaz(self.a, 2, pid)
        return mid, m.kod

    def tur(
        self, cevap: uzak_ssh.Sonuc, canli_kod: tuple[str, ...] = (), gecen: float = 0.0
    ) -> list[dict[str, str]]:
        def yokla(m: Makine, bt: str) -> uzak_ssh.Sonuc:
            self.yoklanan.append(bt)
            return cevap

        return denetci.saglik_turu(
            self.a, canli_kod, saat=lambda: time.time() + gecen, pid_canli=lambda p: True,
            durdur=self.durdurulan.append, uzak_yokla=yokla,
        )

    def madde(self, mid: str):  # noqa: ANN201
        return Harita.yukle(self.a).madde(mid)

    def test_saglikli_uzak_is_dokunulmaz(self) -> None:
        mid, kod = self.basla()
        self.assertEqual(self.tur(VAR, (kod,)), [])
        self.assertEqual(self.durdurulan, [])
        self.assertFalse(sahiplik.paralel_hayir(self.madde(mid)))

    def test_tek_kopma_beklenir_ikincide_is_yerele_doner(self) -> None:
        mid, kod = self.basla()
        self.assertEqual(self.tur(KOPUK, (kod,)), [])
        rapor = self.tur(KOPUK, (kod,))
        self.assertEqual([r["tur"] for r in rapor], ["uzak_dustu"])
        self.assertIn("SSH bağlantısı koptu", rapor[0]["neden"])
        self.assertEqual(self.durdurulan, [SSH_PID])
        m = self.madde(mid)
        self.assertEqual(m.kutu, "/")  # sürücünün yürüttüğü iş: yuvayı ve kutuyu kendi bitişi yazar
        self.assertEqual(len(yuva.liste(self.a)), 1)
        self.assertTrue(sahiplik.paralel_hayir(m))
        self.assertIn("paralel:: hayir", uzak_yuva.madde_engeli(Harita.yukle(self.a), m, M))

    def test_araya_giren_yanit_kopma_sayacini_sifirlar(self) -> None:
        _, kod = self.basla()
        for cevap in (KOPUK, VAR, KOPUK):
            self.assertEqual(self.tur(cevap, (kod,)), [])
        self.assertEqual(self.durdurulan, [])

    def test_surucusuz_dusen_is_siraya_doner(self) -> None:
        mid, _ = self.basla()
        rapor = self.tur(YOK, gecen=denetci.UZAK_SESSIZ + 5)
        self.assertEqual([r["tur"] for r in rapor], ["uzak_dustu", "kuyruga"])
        self.assertEqual(self.madde(mid).kutu, " ")
        self.assertTrue(sahiplik.paralel_hayir(self.madde(mid)))
        self.assertEqual(yuva.liste(self.a), [])
        self.assertTrue([x for x in olay.oku(self.a.durum_dizini) if x.get("tur") == "uzak_dustu"])

    def test_agac_yeni_yokken_beklenir(self) -> None:
        _, kod = self.basla()
        self.assertEqual(self.tur(YOK, (kod,), gecen=30), [])

    def test_adim_suresi_asimi(self) -> None:
        _, kod = self.basla()
        rapor = self.tur(VAR, (kod,), gecen=denetci.UZAK_ADIM_SURE + 5)
        self.assertIn("adım yok", rapor[0]["neden"])
        self.assertEqual(self.durdurulan, [SSH_PID])

    def test_yerel_ve_hazirliktaki_yuva_yoklanmaz(self) -> None:
        self.basla(uzakta="")
        self.tur(KOPUK)
        yuva.kapat(self.a, 2)
        _, kod = self.basla(pid=0)
        self.tur(KOPUK, (kod,))
        self.assertEqual(self.yoklanan, [])

    def test_betik_isin_agacini_sorar_ve_sigar(self) -> None:
        bt = denetci.uzak_betigi(M, "MOT-KOS-104d")
        self.assertIn("'D:/cikti/is-mot-kos-104d-*'", bt)
        uzak_ssh.argv(M, bt, dizin=M.cikti)


if __name__ == "__main__":
    unittest.main()

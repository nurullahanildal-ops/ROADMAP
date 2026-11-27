from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, islem, kos, kuyruk, olay


class KuyrukTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", kuyruk.UYGULA_ORTAM):
            os.environ.pop(ad, None)

    def canli(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid())

    def olaylar(self) -> list[str]:
        return [str(o.get("olay")) for o in olay.oku(self.ayar.durum_dizini)]

    def test_kuyruga_girer_yalniz_yazan_komutlar(self) -> None:
        self.assertTrue(kuyruk.kuyruga_girer(["--kok", "x", "ekle", "A-B", "baslik"]))
        self.assertTrue(kuyruk.kuyruga_girer(["bagla", "A", "B"]))
        self.assertTrue(kuyruk.kuyruga_girer(["fikir", "Yeni fikir"]))
        self.assertTrue(kuyruk.kuyruga_girer(["karar", "soru?", "--cevap", "e"]))
        self.assertFalse(kuyruk.kuyruga_girer(["karar"]))
        self.assertFalse(kuyruk.kuyruga_girer(["fikir", "liste"]))
        self.assertFalse(kuyruk.kuyruga_girer(["goster", "X"]))

    def test_surucu_yokken_yazi_dogrudan_gider(self) -> None:
        self.assertFalse(kuyruk.surucu_canli(self.ayar))

    def test_surucu_canliyken_yh_yazisi_kuyruga_girer_agaca_yazilmaz(self) -> None:
        self.canli()
        self.assertTrue(kuyruk.surucu_canli(self.ayar))
        onceki = self.harita().maddeler.keys()
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            rc = cli.calistir(["--kok", str(self.ayar.kok), "ekle", "UI-AJN", "Kuyruktan gelen iş"])
        self.assertEqual(rc, 0)
        self.assertIn("kuyruğa alındı", cikti.getvalue())
        self.assertEqual(len(kuyruk.bekleyen(self.ayar)), 1)
        self.assertEqual(set(self.harita().maddeler.keys()), set(onceki))
        self.assertIn("kos_kuyruk_ekle", self.olaylar())

    def test_uygula_sirayla_calistirir_olay_yazar_ve_kuyrugu_bosaltir(self) -> None:
        self.canli()
        kuyruk.ekle(self.ayar, ["ekle", "UI-AJN", "Bir"], saat=lambda: 1.0)
        kuyruk.ekle(self.ayar, ["ekle", "UI-AJN", "Iki"], saat=lambda: 2.0)
        sira: list[list[str]] = []

        def sahte(argv: list[str]) -> int:
            sira.append(argv)
            self.assertEqual(os.environ.get(kuyruk.UYGULA_ORTAM), "1")
            return 0

        yapilan = kuyruk.uygula(self.ayar, sahte)
        self.assertEqual(len(yapilan), 2)
        self.assertEqual([a[-1] for a in sira], ["Bir", "Iki"])
        self.assertEqual(kuyruk.bekleyen(self.ayar), [])
        self.assertEqual(self.olaylar().count("kos_kuyruk_uygula"), 2)
        self.assertNotIn(kuyruk.UYGULA_ORTAM, os.environ)

    def test_uygula_gercek_komutla_maddeyi_yazar(self) -> None:
        self.canli()
        kuyruk.ekle(self.ayar, ["ekle", "UI-AJN", "Kuyruktan gelen iş", "--sade", "Kuyruktan gelen iş yazılır"])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(len(kuyruk.uygula(self.ayar)), 1)
        self.assertTrue(any(m.baslik == "Kuyruktan gelen iş" for m in self.harita().maddeler.values()))

    def test_hatali_yazi_hataliya_tasinir_kuyruk_surer(self) -> None:
        kuyruk.ekle(self.ayar, ["ekle", "x"], saat=lambda: 1.0)
        kuyruk.ekle(self.ayar, ["ekle", "y"], saat=lambda: 2.0)

        def sahte(argv: list[str]) -> int:
            if argv[-1] == "x":
                raise RuntimeError("patladı")
            return 0

        yapilan = kuyruk.uygula(self.ayar, sahte)
        self.assertEqual(len(yapilan), 1)
        self.assertEqual(kuyruk.bekleyen(self.ayar), [])
        self.assertEqual(len(list((kuyruk.dizin(self.ayar) / kuyruk.HATALI_DIZINI).glob("*.json"))), 1)
        self.assertIn("kos_kuyruk_hata", self.olaylar())

    def test_surucu_madde_arasinda_ve_bitista_kuyrugu_uygular(self) -> None:
        gorulen: list[int] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kuyruk.ekle(ayar, ["ekle", "UI-AJN", "Çalışırken gelen"])
            kod = istem.split("PAKET ", 1)[1].split()[0]
            kim = next(m.id for m in self.harita().maddeler.values() if m.kod == kod)
            islem.bitti(ayar, kim, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        def uygula(ayar, calistir=None):  # type: ignore[no-untyped-def]
            gorulen.append(len(kuyruk.bekleyen(ayar)))
            return []

        with mock.patch.object(kuyruk, "uygula", side_effect=uygula):
            kos.sur(self.ayar, calistir=sahte, dal_ac=False)
        self.assertGreaterEqual(len(gorulen), 2)  # madde arası + bitiş
        self.assertEqual(gorulen[0], 1)

    def test_kuyruk_uygulayici_hatasi_surucuyu_durdurmaz(self) -> None:
        with mock.patch.object(kuyruk, "uygula", side_effect=RuntimeError("x")):
            kos._kuyruk_uygula(self.ayar)
        self.assertIn("kos_kuyruk_hata", self.olaylar())


if __name__ == "__main__":
    unittest.main()

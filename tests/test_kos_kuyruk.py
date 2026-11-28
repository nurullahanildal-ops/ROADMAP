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

    def test_sohbet_kancasi_fikir_karar_gecer_kod_engellenir(self) -> None:
        """MOT-KOS-32c: sürücü canlıyken fikir/karar yazısı engellenmez (sıraya alınır, kişiye söylenir); kod yolu engelli."""
        from yolharitasi import bilgi, kanca

        temel = {"cwd": str(self.kok), "session_id": "bbbb2222-oturum", "tool_name": "Write"}

        def girdi(yol: object) -> dict:
            return {**temel, "tool_input": {"file_path": str(yol)}}

        kos.canli_surucu(self.ayar, 999999)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            fikir = bilgi.klasor(self.ayar, "fikir") / "F-9999 deneme.md"
            r = kanca.yazma(girdi(fikir))
            assert r is not None
            self.assertNotIn("hookSpecificOutput", r, "engel yok")
            self.assertIn("sıraya alındı", r["systemMessage"])
            self.assertIn("gece sürücüsü çalışıyor", r["systemMessage"])
            karar = bilgi.klasor(self.ayar, "karar") / "K-9999 deneme.md"
            r2 = kanca.yazma(girdi(karar))
            assert r2 is not None
            self.assertIn("sıraya alındı", r2["systemMessage"])
            self.assertEqual(self.olaylar().count("kos_kuyruk_ekle"), 2)
            kod = kanca.yazma(girdi(self.kok / "motor" / "x.py"))
            assert kod is not None
            self.assertEqual(kod["hookSpecificOutput"]["permissionDecision"], "deny", "kod dosyasında engel sürer")
            alan = kanca.yazma(girdi(self.kok / "yol-haritasi" / "alanlar" / "A.md"))
            assert alan is not None
            self.assertEqual(alan["hookSpecificOutput"]["permissionDecision"], "deny", "alan notu engelli")

    def test_pano_surucu_yerini_ve_kuyruk_sayisini_gosterir(self) -> None:
        from yolharitasi import haritaveri

        def sur() -> dict:  # type: ignore[type-arg]
            return haritaveri.pano(self.ayar, self.harita())["surucu"]  # type: ignore[no-any-return]

        self.assertEqual(sur(), {
            "canli": False, "kip": "", "son_cikis": None, "madde": "", "adim": 0, "son": "", "bekleyen": 0, "hatali": 0})
        self.canli()
        m = self.harita().madde("be-ses-2")
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "Yer")
        kuyruk.ekle(self.ayar, ["ekle", "UI-AJN", "Bir"], saat=lambda: 1.0)
        self.assertEqual(sur(), {
            "canli": True, "kip": "gece", "son_cikis": None, "madde": "BE-SES-2", "adim": 0, "son": "", "bekleyen": 1,
            "hatali": 0})

    def test_uygulanamayan_yazi_yuruyen_maddeye_sorun_olur(self) -> None:
        self.canli()
        kos.canli_madde(self.ayar, self.harita().madde("be-ses-2"), "sonnet", "medium", "Yer")
        kuyruk.ekle(self.ayar, ["ekle", "x"], saat=lambda: 1.0)
        kuyruk.uygula(self.ayar, lambda argv: 1)
        sorunlar = self.harita().sorunlar
        self.assertEqual(len(sorunlar), 1)
        sn = next(iter(sorunlar.values()))
        self.assertEqual(sn.madde.lower(), "be-ses-2")
        self.assertIn("Kuyruk yazısı uygulanamadı", sn.baslik)
        from yolharitasi import haritaveri

        pano = haritaveri.pano(self.ayar, self.harita())["surucu"]
        self.assertEqual((pano["bekleyen"], pano["hatali"]), (0, 1))
        self.assertIn(self.harita().madde("be-ses-2").kutu, ("/", " ", "-", ""), "madde engellenmedi")

    def test_uygulanamayan_yazi_yuruyen_madde_yokken_yalniz_olay(self) -> None:
        kuyruk.ekle(self.ayar, ["ekle", "x"], saat=lambda: 1.0)
        kuyruk.uygula(self.ayar, lambda argv: 1)
        self.assertEqual(self.harita().sorunlar, {})
        self.assertIn("kos_kuyruk_hata", self.olaylar())


if __name__ == "__main__":
    unittest.main()

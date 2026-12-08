"""MOT-KOS-127: ssh isteyen madde ağsız işçiye verilmez; sohbette ana oturum yapar, gözetimsiz sürücü almaz."""

from __future__ import annotations

import os
import shutil
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, islem, kos
from yolharitasi.harita import Harita


class SshMaddesiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-SH", "Ssh", "BE")
        self.ssh = islem.ekle(
            self.ayar,
            "BE-SH",
            "Gerçek makinede deneme",
            alanlar={"kabul": "Ana oturumda koşulur (ssh gerekir, ağsız işçiye verilmez)", "dosyalar": "motor/a.py"},
        )
        self.duz = islem.ekle(
            self.ayar, "BE-SH", "Ssh isteyen madde işçiye veriliyor", alanlar={"kabul": "test", "dosyalar": "motor/b.py"}
        )
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def madde(self, kimlik: str):  # type: ignore[no-untyped-def]
        return Harita.yukle(self.ayar).madde(kimlik)

    def test_ssh_isteyeni_tanir_konusu_ssh_olani_tanimaz(self) -> None:
        self.assertTrue(kos.ssh_gerekir(self.madde(self.ssh)))
        self.assertFalse(kos.ssh_gerekir(self.madde(self.duz)))

    def test_sohbette_alt_ajana_verilmez(self) -> None:
        kod = str(self.madde(self.ssh).kod)
        self.assertEqual(kos.yurut(self.ayar, self.ssh, "opus"), f"{kod} {kos.ANA_SSH}")
        h = Harita.yukle(self.ayar)
        self.assertNotIn("yürüt: alt ajan", kos.paket(self.ayar, h, h.madde(self.ssh), "opus"))

    def test_surucu_isaretlemesi_yalniz_ssh_maddesini_elle_yapar(self) -> None:
        kos._ssh_elle_isaretle(self.ayar)
        self.assertEqual(self.madde(self.ssh).deger("oturum"), "elle")
        self.assertIsNone(self.madde(self.duz).deger("oturum"))

    def test_gozetimsiz_sirada_isciye_paket_gitmez(self) -> None:
        kod = str(self.madde(self.ssh).kod)
        p = kos.sonraki(self.ayar, gozetimsiz=True, baglam_denetle=False)
        self.assertNotIn(f"PAKET {kod}\n", p)
        self.assertIn(f"PAKET {self.madde(self.duz).kod}\n", p)
        self.assertNotEqual(self.madde(self.ssh).kutu, "/")

    def test_tek_basina_ssh_gerekir_ifadesi_yeter(self) -> None:
        for metin in ("Deneme için ssh gerekir", "SSH gerektirir", "İkinci makine (ana oturum, ssh)"):
            kimlik = islem.ekle(self.ayar, "BE-SH", metin, alanlar={"kabul": "test"})
            self.assertTrue(kos.ssh_gerekir(self.madde(kimlik)), metin)

    def test_karar_cevabi_ana_oturuma_yonlendirir(self) -> None:
        for cevap, beklenen in (
            ("Ana oturum SSH ile laptopta yürütsün (panelden)", True),
            ("Ana oturum yapmasın, alt ajan yazsın", False),
            ("Laptopta /yh-kos'u ben başlatırım", False),
        ):
            kimlik = islem.ekle(self.ayar, "BE-SH", f"İş: {cevap}", alanlar={"kabul": "test", "dosyalar": "motor/c.py"})
            k = bilgi.karar_yaz(self.ayar, "Nasıl ilerlesin?", cevap, "madde", kimlik)
            islem._alan(self.ayar, kimlik, "karar", k.id)
            self.assertEqual(kos.karar_ana_oturum(self.ayar, self.madde(kimlik)), beklenen, cevap)
            self.assertEqual(kos.ana_oturum_gerekir(self.ayar, self.madde(kimlik)), beklenen, cevap)
            kos._ssh_elle_isaretle(self.ayar)
            self.assertEqual(self.madde(kimlik).deger("oturum") == "elle", beklenen, cevap)


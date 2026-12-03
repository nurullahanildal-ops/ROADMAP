"""MOT-KOS-93b: sağlık turu. Ölü işçi, süresi aşan yuva, kilit artığı, bayat iş ağacı ve dal bulunur, temizlenir; madde
yeniden kuyruğa girer, olay yazılır (gerçek git, sahte pid)."""

from __future__ import annotations

import os
import time

from tests.test_paralel_guvence_78 import GitKasa, g
from yolharitasi import denetci, is_agaci, islem, olay, yuva
from yolharitasi.harita import Harita

OLU, CANLI = 999_001, 999_002


def _canli(pid: int) -> bool:
    return pid != OLU


class SaglikTesti(GitKasa):
    def setUp(self) -> None:
        super().setUp()
        self.durdurulan: list[int] = []

    def basla(self, dosya: str) -> tuple[str, str]:
        mid = self.ekle(dosya)
        islem._kutu(self.a, mid, "/")
        return mid, Harita.yukle(self.a).madde(mid).kod

    def kutu(self, mid: str) -> str:
        return Harita.yukle(self.a).madde(mid).kutu

    def tur(self, simdi: float | None = None, canli_kod: tuple[str, ...] = ()) -> list[dict[str, str]]:
        return denetci.saglik_turu(
            self.a, canli_kod, saat=lambda: simdi or time.time(), pid_canli=_canli, durdur=self.durdurulan.append
        )

    def test_olu_isci_yuvasi_bosalir_madde_kuyruga(self) -> None:
        mid, kod = self.basla("a.py")
        yuva.ac(self.a, 1, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "iş ağacı")
        yuva.pid_yaz(self.a, 1, OLU)
        rapor = self.tur()
        self.assertIn(("olu_isci", kod), [(r["tur"], r["kod"]) for r in rapor])
        self.assertEqual(yuva.liste(self.a), [])
        self.assertEqual(self.kutu(mid), " ")
        self.assertTrue(self.olaylar("saglik_temizlendi"))
        self.assertEqual([x["kod"] for x in self.olaylar("saglik_kuyruga")], [kod])

    def test_canli_isci_dokunulmaz(self) -> None:
        mid, _ = self.basla("a.py")
        yuva.ac(self.a, 1, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "iş ağacı")
        yuva.pid_yaz(self.a, 1, CANLI)
        self.assertEqual(self.tur(), [])
        self.assertEqual(len(yuva.liste(self.a)), 1)
        self.assertEqual(self.kutu(mid), "/")

    def test_yuva_surucu_pidi_kaydeder(self) -> None:
        mid, _ = self.basla("a.py")
        yuva.ac(self.a, 2, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "sürücü")
        self.assertEqual(yuva.liste(self.a)[0]["surucu_pid"], os.getpid())

    def test_suresi_asan_yuva_isci_durdurulur(self) -> None:
        mid, kod = self.basla("a.py")
        yuva.ac(self.a, 1, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "iş ağacı", saat=lambda: 1000.0)
        yuva.pid_yaz(self.a, 1, CANLI)
        rapor = self.tur(simdi=1000.0 + denetci.YUVA_SURE + 1)
        self.assertEqual([(r["tur"], r["kod"]) for r in rapor][0], ("suresi_asan", kod))
        self.assertEqual(self.durdurulan, [CANLI])
        self.assertEqual(self.kutu(mid), " ")

    def test_surucunun_canli_isi_yalniz_durdurulur(self) -> None:
        mid, kod = self.basla("a.py")
        yuva.ac(self.a, 1, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "iş ağacı", saat=lambda: 1000.0)
        yuva.pid_yaz(self.a, 1, CANLI)
        rapor = self.tur(simdi=1000.0 + denetci.YUVA_SURE + 1, canli_kod=(kod,))
        self.assertEqual([r["tur"] for r in rapor], ["suresi_asan"])
        self.assertEqual(self.durdurulan, [CANLI])
        self.assertEqual(len(yuva.liste(self.a)), 1, "yuvayı sürücünün kendi bitişi boşaltır")
        self.assertEqual(self.kutu(mid), "/")

    def test_kilit_artigi_silinir_canli_kilit_kalir(self) -> None:
        k = self.a.durum_dizini / olay.KILIT
        k.write_text(str(OLU), encoding="utf-8")
        a = self.a.durum_dizini / olay.ARSIV_KILIT
        a.write_text(str(CANLI), encoding="utf-8")
        rapor = self.tur()
        self.assertEqual([(r["tur"], r["neden"]) for r in rapor], [("kilit_artigi", olay.KILIT)])
        self.assertFalse(k.exists())
        self.assertTrue(a.exists())

    def test_pidsiz_eski_kilit_artik(self) -> None:
        k = self.a.durum_dizini / olay.KILIT
        k.write_text("", encoding="utf-8")
        self.assertEqual(self.tur(), [], "taze pid'siz kilit yazılıyor olabilir")
        self.assertEqual(len(self.tur(simdi=time.time() + denetci.KILIT_BAYAT + 5)), 1)
        self.assertFalse(k.exists())

    def test_bayat_agac_ve_madde_kuyruga(self) -> None:
        mid, kod = self.basla("a.py")
        wt = is_agaci.ac(self.a.kok, kod, simdi=1000.0)
        rapor = self.tur(simdi=1000.0 + is_agaci.BAYAT_SN + 1)
        self.assertIn(("bayat_agac", kod), [(r["tur"], r["kod"]) for r in rapor])
        self.assertFalse(wt.exists())
        self.assertNotIn(is_agaci.dal(kod), g(self.a.kok, "branch", "--list", "yh/is/*"))
        self.assertEqual(self.kutu(mid), " ")

    def test_canli_yuvanin_agaci_korunur(self) -> None:
        mid, kod = self.basla("a.py")
        wt = is_agaci.ac(self.a.kok, kod, simdi=1000.0)
        yuva.ac(self.a, 1, Harita.yukle(self.a).madde(mid), "sonnet", "medium", "iş ağacı")
        yuva.pid_yaz(self.a, 1, CANLI)
        self.assertEqual(self.tur(simdi=time.time()), [])
        self.assertTrue(wt.exists())

    def test_bayat_dal_commitsiz_silinir_commitli_kalir(self) -> None:
        g(self.a.kok, "branch", "yh/is/BE-YUV-7")
        wt = is_agaci.ac(self.a.kok, "BE-YUV-8")
        (wt / "b.py").write_text("b\n", encoding="utf-8")
        g(wt, "add", "b.py")
        g(wt, "commit", "-q", "-m", "b")
        g(self.a.kok, "worktree", "remove", "--force", str(wt))
        rapor = self.tur()
        self.assertEqual([(r["tur"], r["kod"]) for r in rapor], [("bayat_dal", "BE-YUV-7")])
        dallar = g(self.a.kok, "branch", "--list", "yh/is/*")
        self.assertNotIn("BE-YUV-7", dallar)
        self.assertIn("BE-YUV-8", dallar, "commit'li dal seri deneme için kalır")

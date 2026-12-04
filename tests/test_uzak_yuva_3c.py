"""MOT-KOS-104c: makine seçimi ve yük koruması."""

from __future__ import annotations

import unittest
from unittest import mock

from tests import test_uzak_yuva_3b as taban
from yolharitasi import islem, uzak_ssh, uzak_yuva
from yolharitasi.makine import Makine, YukEsigi

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti", yetenek=("GPU", "blender"))
ESIK = YukEsigi(surec=("Blender.exe",), gpu_sicaklik=80, pil_alti=20)
BOS = "YH|surec|explorer\nYH|gpu|55\nYH|pil|90\nYH|son|ok"


class YukTesti(unittest.TestCase):
    def test_bos_makineye_is_gider(self) -> None:
        self.assertEqual(uzak_yuva.yuk_karari(ESIK, BOS), "")

    def test_esik_asilinca_gitmez(self) -> None:
        for eski, yeni, beklenen in (
            ("explorer", "blender", "süreç koşuyor"),
            ("gpu|55", "gpu|81", "GPU sıcaklığı 81"),
            ("pil|90", "pil|19", "pil %19"),
        ):
            with self.subTest(yeni=yeni):
                self.assertIn(beklenen, uzak_yuva.yuk_karari(ESIK, BOS.replace(eski, yeni)))

    def test_sinir_degeri_ve_pilsiz_makine(self) -> None:
        self.assertEqual(uzak_yuva.yuk_karari(ESIK, BOS.replace("gpu|55", "gpu|80").replace("pil|90", "pil|20")), "")
        self.assertEqual(uzak_yuva.yuk_karari(ESIK, BOS.replace("pil|90", "pil|yok")), "")

    def test_okunamayan_olcum_isi_tutar(self) -> None:
        for sil in ("YH|surec|explorer", "YH|gpu|55", "YH|pil|90", "YH|son|ok"):
            with self.subTest(sil=sil):
                self.assertTrue(uzak_yuva.yuk_karari(ESIK, BOS.replace(sil, "")))

    def test_esik_yoksa_uzaga_sorulmaz(self) -> None:
        self.assertEqual(uzak_yuva.yuk_engeli(M, mock.Mock(side_effect=AssertionError("sorulmamalı"))), "")

    def test_ssh_hatasi_isi_tutar(self) -> None:
        m = Makine(ad="ikinci", ssh="a", kok="D:/p", cikti="D:/c", yuk=ESIK)
        self.assertIn("yük ölçülemedi", uzak_yuva.yuk_engeli(m, lambda *a, **k: uzak_ssh.Sonuc(255, "", "kopuk")))
        self.assertEqual(uzak_yuva.yuk_engeli(m, lambda *a, **k: uzak_ssh.Sonuc(0, BOS, "")), "")

    def test_betik_yalniz_istenen_olcumu_okur_ve_sigar(self) -> None:
        bt = uzak_yuva.yuk_betigi(YukEsigi(gpu_sicaklik=80))
        self.assertNotIn("Get-Process", bt)
        self.assertNotIn("Win32_Battery", bt)
        uzak_ssh.argv(M, uzak_yuva.yuk_betigi(ESIK), dizin=M.cikti)


class SecimTesti(taban.KasaTesti):
    def engel(self, **alanlar: str) -> str:
        kimlik = islem.ekle(self.ayar, self.alan, "İş", alanlar={"dosyalar": "motor/zz.py", **alanlar})
        h = self.harita()
        return uzak_yuva.madde_engeli(h, h.madde(kimlik), M)

    def setUp(self) -> None:
        super().setUp()
        islem.alan_ac(self.ayar, "BE-SEC", "Seçim", "BE")
        self.alan = "BE-SEC"

    def test_duz_madde_ve_eslesen_alanlar_gider(self) -> None:
        self.assertEqual(self.engel(), "")
        self.assertEqual(self.engel(makine="ikinci", gerek="gpu, Blender"), "")

    def test_makine_ve_gerek_eslesmezse_gitmez(self) -> None:
        self.assertIn("bu makine değil", self.engel(makine="ucuncu"))
        self.assertIn("yetenek yok: cuda", self.engel(gerek="gpu, cuda"))

    def test_kisi_ve_seri_madde_gitmez(self) -> None:
        self.assertIn("kişi maddesi", self.engel(kisi="onay"))
        self.assertIn("kişi maddesi", self.engel(oturum="elle"))
        self.assertIn("kişi maddesi", self.engel(tur="dis_eylem"))
        self.assertIn("paralel:: hayir", self.engel(paralel="hayir"))


class KosuTesti(taban.UzakKosuTesti):
    def test_yetenegi_olmayan_makineye_giden_is_yerelde_yurur(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = islem.ekle(self.a, "BE-YUV", "İş gpu", alanlar={"dosyalar": "motor/zz_b.py", "gerek": "gpu"})
        son = self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual(sorted(self.yerel), [1, 2])
        self.assertIn("yetenek yok", str(self.olaylar("uzak_yerele")[0]["neden"]))


# Taban sınıfların testleri burada yeniden koşmasın: yalnız bu dosyanınkiler.
for _ad in [a for a in dir(taban.UzakKosuTesti) if a.startswith("test_") and a not in KosuTesti.__dict__]:
    setattr(KosuTesti, _ad, None)


if __name__ == "__main__":
    unittest.main()

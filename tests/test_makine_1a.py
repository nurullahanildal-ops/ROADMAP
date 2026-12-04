"""MOT-KOS-102a: makine ayarı (kullanıcı düzeyi liste, proje anahtarıyla açılır)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import makine
from yolharitasi.hata import YhHata

TAM = """
[[makine]]
ad = "ikinci"
ssh = "u@host"
kok = "D:/p"
cikti = "D:/c"
yuva = 2
yetenek = ["gpu", "blender"]
hesap = "h2"
[makine.yuk]
surec = ["blender.exe"]
gpu_sicaklik = 80
pil_alti = 20

[[makine]]
ad = "yedek"
ssh = "u@yedek"
kok = "E:/p"
"""


class MakineAyar(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.ev = Path(self._t.name)
        self.addCleanup(self._t.cleanup)

    def yaz(self, metin: str) -> None:
        d = self.ev / ".yolharitasi"
        d.mkdir(exist_ok=True)
        (d / makine.DOSYA_ADI).write_text(metin, encoding="utf-8", newline="\n")

    def test_tam_oku(self) -> None:
        self.yaz(TAM)
        m = makine.yukle({"kos": {"makineler": True}}, self.ev)
        self.assertEqual(list(m), ["ikinci", "yedek"])
        i = m["ikinci"]
        self.assertEqual((i.ssh, i.kok, i.cikti, i.yuva, i.hesap), ("u@host", "D:/p", "D:/c", 2, "h2"))
        self.assertEqual(i.yetenek, ("gpu", "blender"))
        self.assertEqual((i.yuk.surec, i.yuk.gpu_sicaklik, i.yuk.pil_alti), (("blender.exe",), 80, 20))
        y = m["yedek"]
        self.assertEqual((y.yuva, y.yetenek, y.hesap, y.yuk), (1, (), "", makine.YukEsigi()))

    def test_yuva_sifir_yalniz_test(self) -> None:
        """yuva = 0: makine açık kalır (`yh uzak` testi gider) ama ajan yuvası almaz."""
        from types import SimpleNamespace

        from yolharitasi import uzak_yuva

        self.yaz("[[makine]]\nad='a'\nssh='x'\nkok='y'\ncikti='c'\nyuva=0\n")
        ham = {"kos": {"makineler": True}}
        self.assertEqual(makine.yukle(ham, self.ev)["a"].yuva, 0)
        self.assertEqual(uzak_yuva.dagit(SimpleNamespace(ham=ham), self.ev), {})  # type: ignore[arg-type]

    def test_kapaliyken_dosya_okunmaz(self) -> None:
        self.yaz("bozuk [[[")
        with mock.patch.object(makine, "oku", side_effect=AssertionError("okundu")):
            for ham in ({}, {"kos": {}}, {"kos": {"makineler": False}}, {"kos": {"makineler": []}}, {"kos": "x"}):
                self.assertEqual(makine.yukle(ham, self.ev), {})

    def test_ad_listesi_secer(self) -> None:
        self.yaz(TAM)
        self.assertEqual(list(makine.yukle({"kos": {"makineler": ["yedek"]}}, self.ev)), ["yedek"])
        self.assertEqual(len(makine.yukle({"kos": {"makineler": ["*"]}}, self.ev)), 2)

    def test_tanimsiz_ad_hata(self) -> None:
        self.yaz(TAM)
        with self.assertRaisesRegex(YhHata, "tanımlı değil: yok"):
            makine.yukle({"kos": {"makineler": ["yok"]}}, self.ev)

    def test_dosya_yoksa_bos_ya_da_hata(self) -> None:
        self.assertEqual(makine.oku(makine.dosya_yolu(self.ev)), {})
        with self.assertRaises(YhHata):
            makine.yukle({"kos": {"makineler": ["a"]}}, self.ev)

    def test_gecersiz_ayar_hata(self) -> None:
        kotu = [
            "[[makine]]\nad='A'\nssh='x'\nkok='y'\n",
            "[[makine]]\nad='a'\nkok='y'\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\nyuva=-1\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\nyuva=17\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\nyuva=true\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\nyetenek='gpu'\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\nbilinmez=1\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\n[makine.yuk]\npil_alti=101\n",
            "[[makine]]\nad='a'\nssh='x'\nkok='y'\n[[makine]]\nad='a'\nssh='x'\nkok='y'\n",
            "makine = 3\n",
        ]
        for metin in kotu:
            with self.subTest(metin=metin):
                self.yaz(metin)
                with self.assertRaises(YhHata):
                    makine.yukle({"kos": {"makineler": True}}, self.ev)

    def test_anahtar_gecersiz(self) -> None:
        with self.assertRaises(YhHata):
            makine.acik_adlar({"kos": {"makineler": "ikinci"}})


if __name__ == "__main__":
    unittest.main()

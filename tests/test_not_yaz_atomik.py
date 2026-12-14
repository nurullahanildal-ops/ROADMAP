"""2026-12-13: CI (windows-latest, Python 3.12) `test_surucu_ozet_yazar` arada `madde yok: BE-YUV-2` ile düştü.

Sebep: `bicim.not_yaz` notu yerinde yazıyordu (`write_text`: önce boşalt, sonra yaz). Paralel koşuda bir yuvanın işçisi
`yh bitti` ile alan notunu yazarken sürücü aynı notu okuyunca boş / yarım dosya gördü, madde yok sandı. Yerel
denemede 3 saniyede 16.942 okumanın 3.503'ü yarım nottu. Not artık geçici dosyaya yazılıp tek adımda yerine konur.
Windows'ta yer değiştirme anında dosyayı açan okuyucu PermissionError alır (aynı denemede 68.830 okumada 281): okuyucu
(`metin_oku`) ve yazıcı (`os.replace`) bunu kısa arayla yeniden dener.
"""

from __future__ import annotations

import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import bicim


class NotYazAtomikTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        # Burada yazımın atomikliği sınanır, kilit değil (kilit denetimi: test_kayip_guncelleme)
        yama = mock.patch.dict(os.environ, {bicim.KILIT_DENETIMI: "0"})
        yama.start()
        self.addCleanup(yama.stop)
        self.yol = Path(self._tmp.name) / "alanlar" / "Alan.md"
        self.satirlar = ["# Alan", *[f"- [ ] İş {i} ^id-{i}" for i in range(200)]]

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def artik(self) -> list[str]:
        return [p.name for p in self.yol.parent.iterdir() if p.name != self.yol.name]

    def test_lf_ile_yazar_artik_birakmaz(self) -> None:
        bicim.not_yaz(self.yol, ["a", "b"])
        self.assertEqual(self.yol.read_bytes(), b"a\nb\n")
        self.assertEqual(self.artik(), [])

    def test_esszamanli_okuyucu_yarim_not_gormez(self) -> None:
        bicim.not_yaz(self.yol, self.satirlar)
        dur = time.monotonic() + 1.0
        bozuk: list[int] = []
        hata: list[BaseException] = []

        def yazar() -> None:
            try:
                while time.monotonic() < dur:
                    bicim.not_yaz(self.yol, self.satirlar)
            except BaseException as e:  # noqa: BLE001 - iş parçacığı hatası ana teste taşınır
                hata.append(e)

        def okur() -> None:  # motorun okuyucusu: Windows'ta yer değiştirme anındaki PermissionError'ı kendisi yeniden dener
            try:
                while time.monotonic() < dur:
                    satirlar, _, _ = bicim.metin_oku(self.yol)
                    if sum("^id-" in s for s in satirlar) != 200:
                        bozuk.append(len(satirlar))
            except BaseException as e:  # noqa: BLE001
                hata.append(e)

        ts = [threading.Thread(target=yazar), threading.Thread(target=okur)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(hata, [])
        self.assertEqual(bozuk, [], "okuyucu yarım not gördü")
        self.assertEqual(self.artik(), [])

    def test_yer_degistirme_anindaki_yok_hatasi_yeniden_denenir(self) -> None:
        """CI windows / Python 3.11 (2026-12-13): `os.replace` anında okuyucu hedefi bir an `FileNotFoundError` ile gördü.
        Yazıcının geçici dosyası duruyorsa okuma yeniden denenir; geçici dosya yoksa (not gerçekten yok) hemen hata."""
        bicim.not_yaz(self.yol, ["a"])
        gercek = Path.read_bytes
        sayac = {"n": 0}

        def bir_kez_yok(p: Path) -> bytes:
            if p == self.yol and sayac["n"] == 0:
                sayac["n"] += 1
                raise FileNotFoundError(2, "No such file or directory")
            return gercek(p)

        gecici = self.yol.with_name(f".{self.yol.name}.1.2.tmp")
        gecici.write_text("yazılıyor", encoding="utf-8")
        with mock.patch.object(Path, "read_bytes", bir_kez_yok):
            self.assertEqual(bicim.metin_oku(self.yol)[0], ["a"])
        gecici.unlink()
        sayac["n"] = 0
        with mock.patch.object(Path, "read_bytes", bir_kez_yok), self.assertRaises(FileNotFoundError):
            bicim.metin_oku(self.yol)  # yazım sürmüyor: bekletmeden hata
        with self.assertRaises(FileNotFoundError):
            bicim.metin_oku(self.yol.with_name("Yok.md"))

    def test_yazim_basarisizsa_eski_not_kalir(self) -> None:
        bicim.not_yaz(self.yol, ["eski"])
        with mock.patch.object(bicim.os, "replace", side_effect=OSError("disk")), self.assertRaises(OSError):
            bicim.not_yaz(self.yol, ["yeni"])
        self.assertEqual(self.yol.read_text(encoding="utf-8"), "eski\n")
        self.assertEqual(self.artik(), [], "geçici dosya kalmaz")

    def test_kilitli_hedefte_yeniden_dener(self) -> None:
        """Windows'ta okuyucu dosyayı açık tutarken `os.replace` PermissionError verir: kısa arayla yeniden denenir."""
        bicim.not_yaz(self.yol, ["eski"])
        gercek = os.replace
        sayac = {"n": 0}

        def kilitli(a: str, b: Path) -> None:
            sayac["n"] += 1
            if sayac["n"] < 3:
                raise PermissionError(13, "kilitli")
            gercek(a, b)

        with mock.patch.object(bicim.os, "replace", side_effect=kilitli):
            bicim.not_yaz(self.yol, ["yeni"])
        self.assertEqual(sayac["n"], 3)
        self.assertEqual(self.yol.read_text(encoding="utf-8"), "yeni\n")

    def test_okuyucu_kilitli_dosyada_yeniden_dener(self) -> None:
        bicim.not_yaz(self.yol, ["a"])
        gercek = Path.read_bytes
        sayac = {"n": 0}

        def kilitli(p: Path) -> bytes:
            sayac["n"] += 1
            if sayac["n"] < 3:
                raise PermissionError(13, "kilitli")
            return gercek(p)

        with mock.patch.object(Path, "read_bytes", kilitli):
            self.assertEqual(bicim.metin_oku(self.yol), (["a"], False, 2))
        self.assertEqual(sayac["n"], 3)


if __name__ == "__main__":
    unittest.main()

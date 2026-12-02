"""MOT-KOS-83: olay.Kilit eşzamanlı al-bırak; Windows'ta okuma sırasında silme (WinError 32) kilidi kalıcı bırakmaz."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import olay


class KilitEszamanliTesti(unittest.TestCase):
    def test_dort_is_parcacigi_300_al_birak(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            dd = Path(d)
            hatalar: list[BaseException] = []
            sayac = [0]
            icerde = [0]
            cakisma = [0]

            def isci() -> None:
                for _ in range(300):
                    try:
                        with olay.Kilit(dd, bekle=30):
                            icerde[0] += 1
                            if icerde[0] != 1:
                                cakisma[0] += 1
                            sayac[0] += 1
                            icerde[0] -= 1
                    except BaseException as e:  # noqa: BLE001 - testte her hata sayılır
                        hatalar.append(e)

            ipler = [threading.Thread(target=isci) for _ in range(4)]
            for t in ipler:
                t.start()
            for t in ipler:
                t.join()
            self.assertEqual(hatalar[:3], [])
            self.assertEqual(cakisma[0], 0)
            self.assertEqual(sayac[0], 1200)
            self.assertFalse((dd / olay.KILIT).exists())

    def test_silme_kilitliyse_yeniden_dener(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            dd = Path(d)
            gercek = Path.unlink
            kalan = [3]

            def mesgul(yol: Path, missing_ok: bool = False) -> None:
                if yol.name == olay.KILIT and kalan[0] > 0:
                    kalan[0] -= 1
                    raise PermissionError(13, "WinError 32: başka işlem kullanıyor")
                gercek(yol, missing_ok=missing_ok)

            with mock.patch.object(Path, "unlink", mesgul), olay.Kilit(dd, bekle=1):
                pass
            self.assertEqual(kalan[0], 0)
            self.assertFalse((dd / olay.KILIT).exists())
            with olay.Kilit(dd, bekle=0.5):
                pass

    def test_silinemeyen_kilit_bayatlar(self) -> None:
        """Silme hiç olmazsa dosya boşaltılıp eskitilir: kilit sahibe bağlı kalmaz, sonraki yazıcı hemen alır."""
        with tempfile.TemporaryDirectory() as d:
            dd = Path(d)
            gercek = Path.unlink

            def hep_mesgul(yol: Path, missing_ok: bool = False) -> None:
                if yol.name == olay.KILIT:
                    raise PermissionError(13, "WinError 32")
                gercek(yol, missing_ok=missing_ok)

            k = olay.Kilit(dd, bekle=1)
            k.silme_suresi = 0.1
            with mock.patch.object(Path, "unlink", hep_mesgul), k:
                pass
            self.assertEqual((dd / olay.KILIT).read_text(encoding="utf-8"), "")
            with olay.Kilit(dd, bekle=1):
                pass
            self.assertFalse((dd / olay.KILIT).exists())

    def test_olusturma_erisim_reddi_beklenir(self) -> None:
        """Silinmeyi bekleyen dosyada O_EXCL açma PermissionError verir: hata değil, meşgul sayılır."""
        with tempfile.TemporaryDirectory() as d:
            dd = Path(d)
            gercek = olay.os.open
            kalan = [3]

            def reddet(yol: object, bayrak: int, *a: object) -> int:
                if str(yol).endswith(olay.KILIT) and kalan[0] > 0:
                    kalan[0] -= 1
                    raise PermissionError(13, "Access is denied")
                return gercek(yol, bayrak, *a)  # type: ignore[arg-type]

            with mock.patch.object(olay.os, "open", reddet), olay.Kilit(dd, bekle=2):
                pass
            self.assertEqual(kalan[0], 0)
            self.assertFalse((dd / olay.KILIT).exists())


if __name__ == "__main__":
    unittest.main()

"""MOT-VRM-21a: Windows TEMP kısa yol (RUNNER~1 vb.) ↔ uzun yol — KasaTesti.kok resolve edilmiş olmalı."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from yolharitasi.ayar import yukle

from .ornek import KasaTesti, kur


def _kisa_yol(uzun: Path) -> Path | None:
    """Windows 8.3 kısa yolunu döner; kısa ad yoksa ya da desteklenmiyorsa None."""
    if sys.platform != "win32":
        return None
    r = subprocess.run(
        ["cmd", "/c", f"for %I in ({uzun}) do @echo %~sI"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    kisa = r.stdout.strip()
    if kisa and Path(kisa) != uzun:
        return Path(kisa)
    return None


class KasaTetiResolvedTesti(KasaTesti):
    """KasaTesti.kok her zaman resolve edilmiş (uzun yol) olmalı."""

    def test_ayar_kok_ile_ornek_kok_eslesir(self) -> None:
        """ayar.kok ile self.kok aynı dizini göstermeli (kısa/uzun yol farkı olmamalı)."""
        self.assertEqual(self.ayar.kok, self.kok)

    def test_kok_resolve_edilmis(self) -> None:
        """self.kok zaten resolve edilmiş olmalı."""
        self.assertEqual(self.kok, self.kok.resolve())


class KisaYolMockTesti(unittest.TestCase):
    """mkdtemp kısa yol döndürse de KasaTesti.kok uzun yol içerir."""

    def _gecici_olustur_ve_kisa_bul(self) -> tuple[Path, Path] | None:
        """Gerçek uzun yollu bir temp dir + 8.3 kısa yol çifti döner; desteklenmiyorsa None."""
        d = Path(tempfile.mkdtemp(prefix="yh-ormnek-")).resolve()  # TEMP kısa yolsa da "uzun" uzun olsun
        kisa = _kisa_yol(d)
        if kisa is None:
            from yolharitasi.dosya import gecici_sil
            gecici_sil(d)
            return None
        return d, kisa

    def test_mkdtemp_kisa_dondurse_kok_resolve_edilir(self) -> None:
        """ornek.py setUp: mkdtemp kısa yol dönse de .resolve() ile uzun form elde edilir."""
        cift = self._gecici_olustur_ve_kisa_bul()
        if cift is None:
            self.skipTest("Bu sistemde 8.3 kısa yol üretilmedi")
        uzun, kisa = cift
        from yolharitasi.dosya import gecici_sil
        try:
            # 8.3 kısa yol resolve() ile uzun forma dönmeli
            self.assertEqual(kisa.resolve(), uzun)
            # ornek.py setUp: Path(mkdtemp(...)).resolve() — kısa yolu açar
            resolved = Path(str(kisa)).resolve()
            self.assertEqual(resolved, uzun)
        finally:
            gecici_sil(uzun)

    def test_kisa_kok_ile_yukle_uyumlu(self) -> None:
        """kısa yollu kok yukle()'a verilse ayar.kok uzun yol olur; resolve edilmiş kok ile eşleşir."""
        cift = self._gecici_olustur_ve_kisa_bul()
        if cift is None:
            self.skipTest("Bu sistemde 8.3 kısa yol üretilmedi")
        uzun, kisa = cift
        from yolharitasi.dosya import gecici_sil
        try:
            kur(uzun / "proje")
            # yukle() kısa yollu kok'u da resolve eder
            ayar_kisa = yukle(kisa / "proje")
            ayar_uzun = yukle(uzun / "proje")
            self.assertEqual(ayar_kisa.kok, ayar_uzun.kok, "kısa veya uzun yoldan yukle → aynı ayar.kok")
            self.assertEqual(ayar_kisa.kok, (uzun / "proje").resolve())
        finally:
            gecici_sil(uzun)


if __name__ == "__main__":
    unittest.main()

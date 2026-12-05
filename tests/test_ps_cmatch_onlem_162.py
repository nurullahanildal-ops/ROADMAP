"""MOT-BAS-162 önlemi: uzak tam takım betiği -cmatch kullanır (PowerShell Türkçe yerelde [A-Za-z] aralığı sorunu).

Ders: tr-TR kültüründe -match büyük/küçük harf duyarsız eşlemesi I/i harfini kaçırır.
Çözüm: harf aralıklı desenlerde -cmatch kullanılmalı.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kos, makine, uzak, uzak_ssh

M = makine.Makine(ad="sunucu", ssh="k@h", kok="D:/p", cikti="D:/c")

# uzak.calistir'ın döndüreceği sahte uzak.Sonuc (tamam=True, log var)
_UZAK_SONUC = uzak.Sonuc(ad="test", dal="yh/is/test", kod=0, log="D:/c/test.log", son=["Ran 10 tests in 1.0s", "OK"])

# sorgu'nun döndüreceği özet satırları (tam_takim_ozeti'nin 'test' sayısını > 0 yapacak)
_SORGU_CIKTI = "Ran 10 tests in 1.000s\nOK\n"


class PsCmatchOnlem(unittest.TestCase):
    def test_uzak_tam_takim_betigi_cmatch_kullanir(self) -> None:
        """Üretilen PowerShell betiği -cmatch içermeli; -match kullanılmamalı."""
        yakalanan: list[str] = []

        def sahte_sorgu(m: makine.Makine, betik: str, **_kw: object) -> uzak_ssh.Sonuc:
            yakalanan.append(betik)
            return uzak_ssh.Sonuc(0, _SORGU_CIKTI, "")

        with tempfile.TemporaryDirectory() as tmp, mock.patch("yolharitasi.uzak.calistir", return_value=_UZAK_SONUC):
            kos.uzak_tam_takim_ciktisi(M, Path(tmp), "py -m unittest", sorgu=sahte_sorgu)

        self.assertEqual(len(yakalanan), 1, "sorgu tam bir kez çağrılmalı")
        betik = yakalanan[0]
        self.assertIn("-cmatch", betik, "betik -cmatch içermeli")
        self.assertNotIn(" -match ", betik, "betik bare -match içermemeli")

    def test_tam_takim_ozeti_buyuk_i_harfi_satiri(self) -> None:
        """FAIL: / FAILED / ERROR: satırları (I harfi içerir) doğru sayılmalı."""
        cikti = (
            "FAIL: test_ornek (tests.test_ornek.Ornek)\n"
            "ERROR: test_diger (tests.test_diger.Diger)\n"
            "Ran 50 tests in 2.000s\n"
            "FAILED (failures=1, errors=1)\n"
        )
        ozet = kos.tam_takim_ozeti(cikti)
        self.assertEqual(ozet["test"], 50)
        self.assertEqual(ozet["basarisiz"], 2)
        self.assertEqual(len(ozet["dusen"]), 2)

    def test_denetim_betigi_match_aralik_yok(self) -> None:
        """DENETIM_BETIGI içindeki -notmatch deseni harf aralığı [A-Za-z] içermemeli."""
        import re
        # -notmatch ya da -match'in ardından [A-Za-z] veya [A-Z] aralığı: Türkçe yerelde sorun çıkarır
        tehlikeli = re.findall(r"-(?:not)?match\s+'[^']*\[A-Z", makine.DENETIM_BETIGI)
        self.assertEqual(tehlikeli, [], f"harf aralıklı -match bulundu: {tehlikeli}")


if __name__ == "__main__":
    unittest.main()

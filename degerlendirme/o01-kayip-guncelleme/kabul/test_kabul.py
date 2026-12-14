import tempfile
import threading
import unittest
from pathlib import Path

import harita

NOT = "# Harita\n\n- [ ] A-1 birinci\n  soru:: var\n- [ ] B-2 ikinci\n"


class Kabul(unittest.TestCase):
    def setUp(self):
        self.yol = Path(tempfile.mkdtemp()) / "not.md"
        self.yol.write_text(NOT, encoding="utf-8")
        harita.ARA_KANCA = None

    def tearDown(self):
        harita.ARA_KANCA = None

    def _araya_bitti(self, kod):
        """Okuma ile yazma arasına başka iş parçacığının `bitti`sini sokar."""
        def kanca():
            harita.ARA_KANCA = None
            t = threading.Thread(target=harita.bitti, args=(self.yol, kod), daemon=True)
            t.start()
            t.join(0.5)  # kilit tutuluyorsa öteki iş parçacığı bekler; bitmesi şart değil
            self.izler.append(t)
        self.izler = []
        harita.ARA_KANCA = kanca

    def _bekle(self):
        for t in self.izler:
            t.join(30)
            self.assertFalse(t.is_alive())

    def test_alan_yaz_x_korunur(self):
        self._araya_bitti("A-1")
        harita.alan_yaz(self.yol, "B-2", "durum", "beklemede")
        self._bekle()
        metin = self.yol.read_text(encoding="utf-8")
        self.assertIn("- [x] A-1 birinci", metin)
        self.assertIn("  durum:: beklemede", metin)

    def test_alan_sil_x_korunur(self):
        self._araya_bitti("B-2")
        harita.alan_sil(self.yol, "A-1", "soru")
        self._bekle()
        metin = self.yol.read_text(encoding="utf-8")
        self.assertIn("- [x] B-2 ikinci", metin)
        self.assertNotIn("soru::", metin)

    def test_etiketle_kilitlenmez(self):
        t = threading.Thread(target=harita.etiketle, args=(self.yol, "A-1", "acil"), daemon=True)
        t.start()
        t.join(10)
        self.assertFalse(t.is_alive(), "etiketle kilitlendi")
        self.assertIn("  etiket:: acil", self.yol.read_text(encoding="utf-8"))

    def test_alan_guncelle(self):
        harita.alan_yaz(self.yol, "A-1", "soru", "yok")
        self.assertEqual(self.yol.read_text(encoding="utf-8").count("soru::"), 1)
        self.assertIn("  soru:: yok", self.yol.read_text(encoding="utf-8"))

    def test_paralel(self):
        kodlar = [f"C-{i}" for i in range(20)]
        self.yol.write_text("".join(f"- [ ] {k} m\n" for k in kodlar), encoding="utf-8")
        isler = []
        for k in kodlar:
            isler.append(threading.Thread(target=harita.bitti, args=(self.yol, k)))
            isler.append(threading.Thread(target=harita.alan_yaz, args=(self.yol, k, "kanit", "ok")))
        for t in isler:
            t.start()
        for t in isler:
            t.join(30)
        metin = self.yol.read_text(encoding="utf-8")
        self.assertEqual(metin.count("- [x] "), 20)
        self.assertEqual(metin.count("kanit:: ok"), 20)

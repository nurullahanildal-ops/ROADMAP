import unittest

from bildirim import bildirimler

WIN = """..F
======================================================================
FAIL: test_esit (tests.test_a.Sinif.test_esit)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\\proje\\tests\\test_a.py", line 12, in test_esit
    self.assertEqual(self.x(), "b")
  File "C:\\Python312\\Lib\\unittest\\case.py", line 885, in assertEqual
    assertion_func(first, second, msg=msg)
AssertionError: 'a' != 'b'
- a
+ b

----------------------------------------------------------------------
Ran 3 tests in 0.010s

FAILED (failures=1)
"""

POSIX = """E
======================================================================
ERROR: test_bol (tests.test_b.T.test_bol)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/ev/proje/tests/test_b.py", line 5, in test_bol
    hesap.bol(1, 0)
  File "/ev/proje/motor/hesap.py", line 9, in bol
    return a / b
           ~~^~~
ZeroDivisionError: division by zero, 100% emin

======================================================================
FAIL: test_dis (tests.test_b.T.test_dis)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/usr/lib/python3/x.py", line 1, in f
    g()
AssertionError: yok

----------------------------------------------------------------------
Ran 2 tests in 0.001s
"""


class Kabul(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(bildirimler(WIN, "C:\\proje"), [
            "::error file=tests/test_a.py,line=12,title=Test düştü::test_esit (tests.test_a.Sinif.test_esit): "
            "AssertionError: 'a' != 'b'"])

    def test_windows_kok_bolu(self):
        self.assertEqual(bildirimler(WIN, "C:/proje/")[0].split(",title")[0], "::error file=tests/test_a.py,line=12")

    def test_posix_son_proje_cercevesi_ve_kacis(self):
        b = bildirimler(POSIX, "/ev/proje")
        self.assertEqual(b[0], "::error file=motor/hesap.py,line=9,title=Test düştü::test_bol (tests.test_b.T.test_bol): "
                               "ZeroDivisionError: division by zero, 100%25 emin")

    def test_proje_disi(self):
        b = bildirimler(POSIX, "/ev/proje")
        self.assertEqual(b[1], "::error title=Test düştü::test_dis (tests.test_b.T.test_dis): AssertionError: yok")

    def test_ozellik_kacis(self):
        cikti = WIN.replace("tests\\test_a.py", "tests\\a,b:c.py")
        self.assertIn("file=tests/a%2Cb%3Ac.py,line=12,", bildirimler(cikti, "C:\\proje")[0])

    def test_bos(self):
        self.assertEqual(bildirimler("Ran 3 tests\n\nOK\n", "/x"), [])

import unittest

from maske import maskele


class Kabul(unittest.TestCase):
    def test_duz(self):
        self.assertEqual(maskele("anahtar sk-123 geçersiz", ["sk-123"]), "anahtar *** geçersiz")

    def test_bos_gizli(self):
        self.assertEqual(maskele("metin aynen", ["", "  "]), "metin aynen")

    def test_ic_ice(self):
        self.assertEqual(maskele("x abcdef y abc", ["abc", "abcdef"]), "x *** y ***")

    def test_adres(self):
        self.assertEqual(maskele("GET https://ali:s3cr3t@host/yol başarısız", []), "GET https://***@host/yol başarısız")

    def test_yetki(self):
        self.assertEqual(maskele("Authorization: Bearer abc.def", []), "Authorization: Bearer ***")
        self.assertEqual(maskele("authorization: basic QWxp", []), "authorization: basic ***")

    def test_parametre(self):
        self.assertEqual(maskele("http://h/v1?model=x&API_KEY=zzz&n=2", []), "http://h/v1?model=x&API_KEY=***&n=2")
        self.assertEqual(maskele("http://h/?token=t1#a", []), "http://h/?token=***#a")
        self.assertEqual(maskele("http://h/?monkey=1", []), "http://h/?monkey=1")

    def test_iki_kez(self):
        m = maskele("https://u:p@h/?secret=s Authorization: Bearer q gizli", ["gizli"])
        self.assertEqual(maskele(m, ["gizli"]), m)
        self.assertNotIn("gizli", m)
        self.assertNotIn("u:p", m)

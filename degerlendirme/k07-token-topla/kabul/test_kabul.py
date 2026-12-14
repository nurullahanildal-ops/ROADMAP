import json
import unittest

from kullanim import topla


def adim(**t):
    return json.dumps({"type": "step_finish", "part": {"type": "step-finish", "tokens": t}})


class Kabul(unittest.TestCase):
    def test_toplam(self):
        cikti = "\n".join([
            "uyarı: yapılandırma bulunamadı",
            "",
            json.dumps({"type": "text", "part": {"type": "text", "text": "merhaba"}}),
            adim(input=10, output=2, reasoning=1, cache={"read": 5, "write": 3}),
            json.dumps({"type": "part", "part": {"type": "step-finish",
                                                  "tokens": {"input": 7, "output": 4, "cache": {"read": 1}}}}),
            adim(input=1),
        ])
        self.assertEqual(topla(cikti), {"girdi": 18, "cikti": 7, "cache_okuma": 6, "cache_yazma": 3})

    def test_bos(self):
        self.assertEqual(topla(""), {"girdi": 0, "cikti": 0, "cache_okuma": 0, "cache_yazma": 0})

    def test_bozuk_json(self):
        self.assertEqual(topla("{bozuk\n[1,2]\n" + adim(output=5)),
                         {"girdi": 0, "cikti": 5, "cache_okuma": 0, "cache_yazma": 0})

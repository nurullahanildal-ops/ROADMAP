"""Alt sürüm (3.11) koruması: 3.12+ ile gelen API kullanılmasın (MOT-BAS-101).

requires-python >=3.11; testler çoğunlukla 3.12 ile koştuğu için 3.12+ API
fark edilmeden girer. Bu test kaynakta bu API'leri arar; ayrıca 3.11'de
koşulursa asıl sınama yapılmış olur (CI matrisi 3.11 + 3.12).
"""
from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

# Desenler parçalı yazıldı: bu dosya kendini yakalamasın.
YASAK_AD = {
    "batched": "itertools." + "batched 3.12+",
    "onexc": "rmtree " + "onexc= 3.12+",
}
YASAK_REGEX = [
    (re.compile(r"^\s*type\s+\w+\s*=", re.M), "type " + "deyimi 3.12+"),
    (re.compile(r"^\s*(?:def|class)\s+\w+\[", re.M), "genel tip " + "sözdizimi 3.12+"),
]


def _korumali_satirlar(agac: ast.AST) -> set[int]:
    """`if sys.version_info >= (3, 12):` gövdesindeki satırlar: 3.11'de koşmaz, serbest (else kolu taranır)."""
    satir: set[int] = set()
    for d in ast.walk(agac):
        if not (isinstance(d, ast.If) and isinstance(d.test, ast.Compare) and len(d.test.ops) == 1):
            continue
        sol, op, sag = d.test.left, d.test.ops[0], d.test.comparators[0]
        if not (isinstance(op, ast.GtE) and ast.unparse(sol) == "sys.version_info" and isinstance(sag, ast.Tuple)):
            continue
        try:
            surum = tuple(ast.literal_eval(sag))
        except ValueError:
            continue
        if surum >= (3, 12):
            for g in d.body:
                satir.update(range(g.lineno, (g.end_lineno or g.lineno) + 1))
    return satir


def _dosyalar() -> list[Path]:
    out: list[Path] = []
    for ad in ("motor", "tests"):
        out += [p for p in (KOK / ad).rglob("*.py") if p != Path(__file__).resolve()]
    return out


class SurumTabanTest(unittest.TestCase):
    def test_312_api_yok(self) -> None:
        bulunan: list[str] = []
        for p in _dosyalar():
            metin = p.read_text(encoding="utf-8")
            try:
                agac = ast.parse(metin)
            except SyntaxError as e:  # 3.11'de 3.12 sözdizimi burada çıkar
                bulunan.append(f"{p.name}: sözdizimi {e.msg}")
                continue
            korumali = _korumali_satirlar(agac)
            for d in ast.walk(agac):
                if getattr(d, "lineno", None) in korumali or isinstance(d, ast.keyword) and d.value.lineno in korumali:
                    continue
                if isinstance(d, ast.keyword) and d.arg in YASAK_AD:
                    bulunan.append(f"{p.name}:{d.value.lineno}: {YASAK_AD[d.arg]}")
                elif isinstance(d, ast.Attribute) and d.attr == "batched":
                    bulunan.append(f"{p.name}:{d.lineno}: {YASAK_AD['batched']}")
            for rx, ad in YASAK_REGEX:
                for m in rx.finditer(metin):
                    satir = metin.count("\n", 0, m.start()) + 1
                    bulunan.append(f"{p.name}:{satir}: {ad}")
        self.assertEqual(bulunan, [], "3.12+ API alt sürümü kırar:\n" + "\n".join(bulunan))

    def test_surum_korumasi_serbest(self) -> None:
        kaynak = "import sys\nif sys.version_info >= (3, 12):\n    f(onexc=g)\nelse:\n    f(onerror=g)\n"
        self.assertEqual(_korumali_satirlar(ast.parse(kaynak)), {3})
        self.assertEqual(_korumali_satirlar(ast.parse("if sys.version_info >= (3, 11):\n    f(onexc=g)\n")), set())


if __name__ == "__main__":
    unittest.main()

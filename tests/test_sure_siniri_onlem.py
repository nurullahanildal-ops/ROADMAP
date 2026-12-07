"""EKO-KSF-20 önlemi: testte süreye mutlak üst sınır yazılmaz (ders: zamanlamaya bağlı test yavaş makinede kırılır).

Sınır aynı makinede ölçülen bir süreye bağıl olur (`ek_oto < ek_seri * 1.5 + 1`). Sınırın kendisi sınanan davranışsa
satıra `# süre-sınırı: <neden>` yazılır. Alt sınır (`en az şu kadar sürdü`) yavaş makinede kırılmaz, serbest.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

SAATLER = {"time", "monotonic", "perf_counter", "process_time", "monotonic_ns", "perf_counter_ns"}
ISARET = "# süre-sınırı:"
KUCUK = {"assertLess", "assertLessEqual"}
BUYUK = {"assertGreater", "assertGreaterEqual"}


def _saat(d: ast.AST) -> bool:
    return (
        isinstance(d, ast.Call)
        and isinstance(d.func, ast.Attribute)
        and d.func.attr in SAATLER
        and isinstance(d.func.value, ast.Name)
        and d.func.value.id == "time"
    )


def _sure_mu(d: ast.AST, sureler: set[str]) -> bool:
    """İfade ölçülen bir süre içeriyor mu: `saat() - x` ya da böyle atanmış ad."""
    return any(
        (isinstance(a, ast.BinOp) and isinstance(a.op, ast.Sub) and _saat(a.left))
        or (isinstance(a, ast.Name) and a.id in sureler)
        for a in ast.walk(d)
    )


def _ust_sinir(d: ast.AST) -> tuple[ast.expr, ast.expr] | None:
    """(küçük olması istenen, sınır)."""
    if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.args:
        if d.func.attr in KUCUK and len(d.args) > 1:
            return d.args[0], d.args[1]
        if d.func.attr in BUYUK and len(d.args) > 1:
            return d.args[1], d.args[0]
        if d.func.attr == "assertTrue":
            return _ust_sinir(d.args[0])
    if isinstance(d, ast.Assert):
        return _ust_sinir(d.test)
    if isinstance(d, ast.Compare):
        if isinstance(d.ops[0], (ast.Lt, ast.LtE)):
            return d.left, d.comparators[0]
        if isinstance(d.ops[0], (ast.Gt, ast.GtE)):
            return d.comparators[0], d.left
    return None


def mutlak_sinirlar(kaynak: str) -> list[int]:
    satirlar = kaynak.splitlines()
    bulunan: set[int] = set()
    for islev in ast.walk(ast.parse(kaynak)):
        if not isinstance(islev, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        sureler: set[str] = set()
        for d in ast.walk(islev):
            if isinstance(d, ast.Assign) and _sure_mu(d.value, set()):
                sureler.update(h.id for h in d.targets if isinstance(h, ast.Name))
        for d in ast.walk(islev):
            if not isinstance(d, (ast.Call, ast.Assert)):
                continue
            cift = _ust_sinir(d)
            if cift is None or not _sure_mu(cift[0], sureler) or _sure_mu(cift[1], sureler):
                continue
            if not any(ISARET in s for s in satirlar[d.lineno - 1 : d.end_lineno]):
                bulunan.add(d.lineno)
    return sorted(bulunan)


class SureSiniriOnlemi(unittest.TestCase):
    def test_testlerde_mutlak_sure_siniri_yok(self) -> None:
        bulunan = [
            f"{y.name}:{n}"
            for y in sorted(Path(__file__).parent.rglob("*.py"))
            for n in mutlak_sinirlar(y.read_text(encoding="utf-8"))
        ]
        self.assertEqual(bulunan, [], f"süre sınırını ölçülen süreye bağıl yaz ya da `{ISARET} <neden>` ekle")

    def test_denetim_yakalar_ve_gecirir(self) -> None:
        bas = "def f(self):\n    t = time.perf_counter()\n    s = time.perf_counter() - t\n    "
        for kotu in (
            "self.assertLess(s, 2)",
            "self.assertLessEqual(time.monotonic() - t, SINIR)",
            "self.assertGreater(5.0, s)",
            "self.assertTrue(s < 2)",
            "assert s <= 2",
        ):
            self.assertEqual(mutlak_sinirlar(bas + kotu), [4], kotu)
        for iyi in (
            "self.assertGreaterEqual(s, 0.5)",
            "u = time.perf_counter() - t\n    self.assertLess(u, s * 1.5 + 1)",
            "self.assertLess(s, 2)  # süre-sınırı: zaman aşımı sınanıyor",
            "self.assertLess(len(x), 2)",
        ):
            self.assertEqual(mutlak_sinirlar(bas + iyi), [], iyi)


if __name__ == "__main__":
    unittest.main()

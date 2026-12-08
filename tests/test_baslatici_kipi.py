"""EKO-KSF-30: hiçbir koşu başlatıcısı `kos` kipi vermez.

`kos` kipindeki sürücü, kişi herhangi bir sohbete yazınca durur (ders: Panelden açılan koşu kişi yazınca duruyordu).
Bu test başlatıcıları tek tek saymaz, kaynağı tarar: sonradan eklenen başlatıcı da yakalanır.
"""

from __future__ import annotations

import ast
import inspect
import re
import unittest
from pathlib import Path

from yolharitasi import kos

KOK = Path(__file__).resolve().parents[1]


def _sabit(dugum: ast.AST | None) -> object:
    return dugum.value if isinstance(dugum, ast.Constant) else None


def py_ihlalleri(kaynak: str) -> list[int]:
    """`devret(..., kip="kos")` çağrısı ya da `"--kip", "kos"` argv dizisi geçen satırlar."""
    satirlar: list[int] = []
    for d in ast.walk(ast.parse(kaynak)):
        if isinstance(d, ast.Call):
            ad = getattr(d.func, "attr", getattr(d.func, "id", ""))
            if ad == "devret" and any(k.arg == "kip" and _sabit(k.value) == "kos" for k in d.keywords):
                satirlar.append(d.lineno)
        elif isinstance(d, (ast.List, ast.Tuple)):
            ogeler = [_sabit(o) for o in d.elts]
            if ("--kip", "kos") in zip(ogeler, ogeler[1:], strict=False):
                satirlar.append(d.lineno)
    return satirlar


def js_ihlalleri(kaynak: str) -> list[int]:
    """`kos devret` / `kos sur` argv'si `--kip gece` taşımayan ya da `kos` kipi geçen satırlar (yorumlar dahil)."""
    satirlar: list[int] = []
    for no, satir in enumerate(kaynak.splitlines(), 1):
        argv = re.search(r"""["']kos["']\s*,\s*["'](devret|sur)["']""", satir)
        gece = re.search(r"""["']--kip["']\s*,\s*["']gece["']""", satir)
        if (argv and not gece) or re.search(r"""--kip(["']\s*,\s*["']|[ =])kos\b""", satir):
            satirlar.append(no)
    return satirlar


class BaslaticiKipiTesti(unittest.TestCase):
    def test_motor_baslaticilari_kos_kipi_vermez(self) -> None:
        ihlal = [
            f"{y.relative_to(KOK).as_posix()}:{no}"
            for y in sorted((KOK / "motor").rglob("*.py"))
            for no in py_ihlalleri(y.read_text(encoding="utf-8"))
        ]
        self.assertEqual(ihlal, [])

    def test_eklenti_baslaticilari_gece_kipi_verir(self) -> None:
        dosyalar = sorted((KOK / "eklenti" / "yh-harita").rglob("*.js"))
        self.assertTrue(dosyalar)
        ihlal = [
            f"{y.relative_to(KOK).as_posix()}:{no}"
            for y in dosyalar
            for no in js_ihlalleri(y.read_text(encoding="utf-8"))
        ]
        self.assertEqual(ihlal, [])

    def test_kip_verilmezse_gece(self) -> None:
        self.assertEqual(inspect.signature(kos.devret).parameters["kip"].default, "gece")

    def test_tarama_ihlali_yakalar(self) -> None:
        self.assertEqual(py_ihlalleri('kos.devret(ayar, kip="kos")'), [1])
        self.assertEqual(py_ihlalleri('komut = ["kos", "sur", "--kip", "kos"]'), [1])
        self.assertEqual(py_ihlalleri('kos.devret(ayar, kip="gece")\nkos.devret(ayar, kip=a.kip)'), [])
        self.assertEqual(js_ihlalleri('return ["kos", "devret"];'), [1])
        self.assertEqual(js_ihlalleri('return ["kos", "devret", "--kip", "kos"];'), [1])
        self.assertEqual(js_ihlalleri("// `kos devret --kip kos`"), [1])
        self.assertEqual(js_ihlalleri('return ["kos", "devret", "--kip", "gece"];'), [])


if __name__ == "__main__":
    unittest.main()

"""MOT-BAS-115: ders "Mock'lanan modül özniteliği tarayıcı korumasını deler" için kalıcı önlem.

Ders: koruma bir nesneyi `in (modul.f, …)` ile çağrı anında tanıyordu; varsayılan argümanda içe aktarma anındaki
`webbrowser.open` duruyordu; test `webbrowser.open`'ı mock'layınca gerçek fonksiyon tanınmadı ve tarayıcı açıldı.
Bu testler aynı deliğin motora yeniden girmesini kaynak düzeyinde yakalar ve en alt katmanın kapalı olduğunu sınar.
"""

from __future__ import annotations

import ast
import os
import unittest
import webbrowser
from pathlib import Path
from unittest import mock

MOTOR = Path(__file__).resolve().parent.parent / "motor" / "yolharitasi"
# Tarayıcı / dış açıcıya giden modül öznitelikleri: varsayılan argümanda ya da tanıma demetinde durmamalı.
TEHLIKELI = {("webbrowser", "open"), ("webbrowser", "open_new"), ("webbrowser", "open_new_tab"), ("os", "startfile")}


def _ad(dugum: ast.AST) -> tuple[str, str] | None:
    if isinstance(dugum, ast.Attribute) and isinstance(dugum.value, ast.Name):
        return (dugum.value.id, dugum.attr)
    return None


def _kaynaklar() -> list[tuple[Path, ast.Module]]:
    return [(p, ast.parse(p.read_text(encoding="utf-8"), filename=str(p))) for p in sorted(MOTOR.rglob("*.py"))]


class KaynakTaramasi(unittest.TestCase):
    def test_varsayilan_argumanda_gercek_acici_yok(self) -> None:
        """Varsayılan argüman tanım anında bağlanır; mock sonrası koruma onu tanımaz. Varsayılan `None` olmalı."""
        bulgular = []
        for yol, agac in _kaynaklar():
            for d in ast.walk(agac):
                if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    a = d.args
                    for v in [*a.defaults, *(k for k in a.kw_defaults if k is not None)]:
                        if _ad(v) in TEHLIKELI:
                            bulgular.append(f"{yol.name}:{v.lineno} {ast.unparse(v)}")
        self.assertEqual(bulgular, [], "gerçek açıcı varsayılan argümanda: None ver, gövdede çöz")

    def test_webbrowser_yalniz_harita_sayfada(self) -> None:
        """Tarayıcı açan tek yol `harita_sayfa.ac`; koruma orada. Başka modül `webbrowser` alırsa korumasız yol açılır."""
        alanlar = []
        for yol, agac in _kaynaklar():
            for d in ast.walk(agac):
                adlar = []
                if isinstance(d, ast.Import):
                    adlar = [x.name for x in d.names]
                elif isinstance(d, ast.ImportFrom) and d.module:
                    adlar = [d.module]
                if "webbrowser" in adlar:
                    alanlar.append(yol.name)
        self.assertEqual(sorted(set(alanlar)), ["harita_sayfa.py"])

    def test_os_startfile_motorda_cagrilmaz(self) -> None:
        bulgular = [
            f"{yol.name}:{d.lineno}"
            for yol, agac in _kaynaklar()
            for d in ast.walk(agac)
            if _ad(d) == ("os", "startfile")
        ]
        self.assertEqual(bulgular, [])


class AltKatman(unittest.TestCase):
    def test_mock_sonrasi_gercek_acici_taninir(self) -> None:
        """İçe aktarma anındaki gerçek `webbrowser.open`, modül özniteliği mock'lansa da gerçek sayılır."""
        from yolharitasi import harita_sayfa

        with mock.patch.object(webbrowser, "open"):
            self.assertTrue(harita_sayfa._gercek_mi(harita_sayfa._GERCEK))
            self.assertTrue(harita_sayfa._gercek_mi(None))
            self.assertTrue(harita_sayfa._gercek_mi(webbrowser.open_new_tab))

    def test_testte_tarayici_ve_startfile_kapali(self) -> None:
        """Ortam değişkenine güvenilmez: en alt katman (tarayıcı bulucu, Windows açıcısı) testte etkisiz."""
        self.assertEqual(os.environ.get("YH_TARAYICI"), "0")
        self.assertFalse(webbrowser.get().open("file:///yok.html"))
        if hasattr(os, "startfile"):
            self.assertIsNone(os.startfile("yok.html"))


if __name__ == "__main__":
    unittest.main()

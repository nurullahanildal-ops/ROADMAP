"""CLI dağıtıcısı: komut → işlev eşlemesi (MOT-VRM-9d, R-19).

Bölme davranışı değiştirmemeli: her `yh` komutu bir dala bağlı kalır, ayarsız komutlar proje ayarı
yüklemeden çalışır, komut bitince sonrası (bitiş kartı + ağ yayımı) yine bir kez çalışır.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli
from yolharitasi.hata import YhHata

_KAYNAK = Path(cli.__file__)


def _komutlar() -> set[str]:
    p = cli._ayristirici()
    alt = next(x for x in p._actions if isinstance(x, argparse._SubParsersAction))
    return set(alt.choices)


def _dallanan_komutlar() -> set[str]:
    """cli.py'de `a.komut == "…"` / `a.komut in (…)` ile dala bağlanan komut adları."""
    agac = ast.parse(_KAYNAK.read_text(encoding="utf-8"))
    bulunan: set[str] = set()
    for dugum in ast.walk(agac):
        if not isinstance(dugum, ast.Compare):
            continue
        sol = dugum.left
        if not (isinstance(sol, ast.Attribute) and sol.attr == "komut"):
            continue
        for karsi in dugum.comparators:
            for x in ast.walk(karsi):
                if isinstance(x, ast.Constant) and isinstance(x.value, str):
                    bulunan.add(x.value)
    return bulunan


class KomutEslemesiTesti(unittest.TestCase):
    def test_her_komut_bir_dala_bagli(self) -> None:
        eksik = _komutlar() - _dallanan_komutlar() - set(cli.AYARSIZ_KOMUTLAR)
        self.assertEqual(eksik, set(), "dalı olmayan komut: bölme sırasında kaybolmuş olabilir")

    def test_dallarda_bilinmeyen_komut_yok(self) -> None:
        # `yarim_` iç komut: `yarim` kendini bu ada çevirip yeniden dağıtır
        fazla = _dallanan_komutlar() - _komutlar() - {"yarim_"}
        self.assertEqual(fazla, set())

    def test_ayarsiz_komutlar_ayristiricida_var(self) -> None:
        self.assertEqual(set(cli.AYARSIZ_KOMUTLAR), {"kanca", "kur", "init", "goc", "gizlilik", "kutu"})
        self.assertLessEqual(set(cli.AYARSIZ_KOMUTLAR), _komutlar())
        for ad, islev in cli.AYARSIZ_KOMUTLAR.items():
            self.assertTrue(callable(islev), ad)

    def test_ayarsiz_komut_ayar_yuklemez_ve_sonrasi_calismaz(self) -> None:
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(cli, "_ayar", side_effect=AssertionError("ayar yüklendi")) as ayar, \
                mock.patch.object(cli, "_sonrasi") as sonrasi:
            cikti = io.StringIO()
            with contextlib.redirect_stdout(cikti):
                kod = cli.calistir(["--kok", d, "gizlilik"])
            self.assertEqual(kod, 0)
            self.assertIn("gizlilik: 0 bulgu", cikti.getvalue())
            ayar.assert_not_called()
            sonrasi.assert_not_called()

    def test_kur_kesifsiz_ayni_hata(self) -> None:
        with mock.patch.object(cli, "_ayar", side_effect=AssertionError("ayar yüklendi")), \
                self.assertRaisesRegex(YhHata, "yh kur: --kesif ver"):
            cli.calistir(["kur"])

    def test_kur_vsix_dali_ayarsiz_tablodan_gider(self) -> None:
        with mock.patch.object(cli, "_kur_vsix", return_value=0) as vsix:
            self.assertEqual(cli.calistir(["kur", "--vsix"]), 0)
            vsix.assert_called_once()

    def test_ayarli_komut_calisir_sonra_sonrasi_bir_kez(self) -> None:
        sira: list[str] = []
        sahte_ayar = object()
        with mock.patch.object(cli, "_ayar", return_value=sahte_ayar), \
                mock.patch("yolharitasi.kuyruk.surucu_canli", return_value=False), \
                mock.patch.object(cli, "_calistir", side_effect=lambda a, y: sira.append("calistir") or 3), \
                mock.patch.object(cli, "_sonrasi", side_effect=lambda a, y: sira.append("sonrasi")) as sonrasi:
            self.assertEqual(cli.calistir(["dogrula"]), 3)
        self.assertEqual(sira, ["calistir", "sonrasi"])
        self.assertIs(sonrasi.call_args.args[1], sahte_ayar)

    def test_kuyruga_giren_komut_calismaz(self) -> None:
        with mock.patch.object(cli, "_ayar", return_value=object()), \
                mock.patch("yolharitasi.kuyruk.kuyruga_girer", return_value=True), \
                mock.patch("yolharitasi.kuyruk.surucu_canli", return_value=True), \
                mock.patch("yolharitasi.kuyruk.ekle") as ekle, \
                mock.patch.object(cli, "_calistir") as calistir, \
                mock.patch.object(cli, "_sonrasi") as sonrasi:
            cikti = io.StringIO()
            with contextlib.redirect_stdout(cikti):
                self.assertEqual(cli.calistir(["ekle", "Motor", "başlık"]), 0)
        ekle.assert_called_once()
        calistir.assert_not_called()
        sonrasi.assert_not_called()
        self.assertIn("kuyruğa alındı", cikti.getvalue())


class YardimCiktisiTesti(unittest.TestCase):
    def test_her_komutun_yardimi_calisir(self) -> None:
        for ad in sorted(_komutlar()):
            with self.subTest(komut=ad):
                cikti = io.StringIO()
                with contextlib.redirect_stdout(cikti), self.assertRaises(SystemExit) as son:
                    cli._ayristirici().parse_args([ad, "--help"])
                self.assertEqual(son.exception.code, 0)
                self.assertIn(f"yh {ad}", cikti.getvalue())

    def test_ust_yardim_butun_komutlari_listeler(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), self.assertRaises(SystemExit):
            cli._ayristirici().parse_args(["--help"])
        metin = cikti.getvalue()
        for ad in _komutlar():
            self.assertIn(ad, metin)


if __name__ == "__main__":
    unittest.main()

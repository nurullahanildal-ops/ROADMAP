"""2026-12-10: ana dalda zaten düşen test laptop dalını KIRIK saydırmaz; koşu sürerken commit'ten sonra dal sınanmaz."""

from __future__ import annotations

import contextlib
import inspect
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import ekip_kos, kos

KOMUT = "py -3.12 -m unittest discover -s tests -t ."
DUSEN = "test_a (tests.test_x.T.test_a)"


def _cikti(adlar: list[str]) -> str:
    satir = [f"FAIL: {a}" for a in adlar]
    return "\n".join([*satir, f"Ran {max(1, len(adlar))} tests in 0.1s", "", f"FAILED (failures={len(adlar)})"])


@contextlib.contextmanager
def _agac(*_a: object, **_k: object):  # type: ignore[no-untyped-def]
    yield Path(".")


class AnadaDaDuserTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.ayar = mock.Mock()
        p = mock.patch.object(ekip_kos, "_gecici_agac", _agac)
        p.start()
        self.addCleanup(p.stop)
        q = mock.patch.object(ekip_kos, "ana_dal", return_value="main")
        q.start()
        self.addCleanup(q.stop)

    def test_ana_dalda_da_duserse_dalin_sucu_degil(self) -> None:
        cagri: list[str] = []

        def calistir(k: str, _d: Path) -> tuple[int, str]:
            cagri.append(k)
            return 1, _cikti([DUSEN])

        oz = {"dusen": [DUSEN], "basarisiz": 1}
        self.assertTrue(ekip_kos.anada_da_duser(self.ayar, KOMUT, oz, calistir))
        self.assertEqual(cagri, ["py -3.12 -m unittest tests.test_x.T.test_a"])  # yalnız düşen test koşar

    def test_ana_dalda_geciyorsa_kirik_kalir(self) -> None:
        oz = {"dusen": [DUSEN], "basarisiz": 1}
        self.assertFalse(ekip_kos.anada_da_duser(self.ayar, KOMUT, oz, lambda *_a: (0, "Ran 1 test in 0.1s\n\nOK\n")))

    def test_dusen_adlarin_hepsi_bilinmiyorsa_kirik_kalir(self) -> None:
        oz = {"dusen": [DUSEN], "basarisiz": 3}
        self.assertFalse(ekip_kos.anada_da_duser(self.ayar, KOMUT, oz, lambda *_a: (1, _cikti([DUSEN]))))

    def test_unittest_disi_komutta_kirik_kalir(self) -> None:
        oz = {"dusen": [DUSEN], "basarisiz": 1}
        self.assertFalse(ekip_kos.anada_da_duser(self.ayar, "pytest", oz, lambda *_a: (1, _cikti([DUSEN]))))


class CommittenSonraSinamaYokTesti(unittest.TestCase):
    def test_sur_commitden_sonra_oto_al_cagirmaz(self) -> None:
        kaynak = inspect.getsource(kos._sur)  # noqa: SLF001
        self.assertNotIn("ekip_kos.oto_al(", kaynak)


if __name__ == "__main__":
    unittest.main()

"""Seçenekten sonra gelen `?` / `*` konumlu her alt komutta ayrışır (EKO-KSF-13; 3.11 argparse farkı)."""

import argparse
import contextlib
import io
import unittest

from yolharitasi import cli


def _durumlar():
    """(alt komut, argv, konumlu adı, beklenen): zorunlular + bir değerli seçenek + isteğe bağlı konumlu."""
    p = cli._ayristirici()
    alt = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
    for ad, k in alt.choices.items():
        secenek = next((a for a in k._actions if a.option_strings and a.nargs is None), None)
        if secenek is None:
            continue
        deger = str(next(iter(secenek.choices))) if secenek.choices else "1"
        onde: list[str] = []
        for a in (a for a in k._actions if not a.option_strings):
            ornek = str([c for c in a.choices if c][0]) if a.choices else "x"
            if a.nargs in ("?", "*"):
                argv = [ad, *onde, secenek.option_strings[0], deger, ornek]
                yield ad, argv, a.dest, [ornek] if a.nargs == "*" else ornek
            onde.append(ornek)
            if a.nargs in ("?", "*"):
                break  # yalnız ilk isteğe bağlı konumlu


class SecenektenSonraKonumlu(unittest.TestCase):
    def test_her_alt_komut(self):
        durumlar = list(_durumlar())
        self.assertGreater(len(durumlar), 10)
        for ad, argv, dest, beklenen in durumlar:
            with self.subTest(ad=ad, argv=argv):
                hata = io.StringIO()
                try:
                    with contextlib.redirect_stderr(hata):
                        a = cli._ayristir(argv)
                except SystemExit:
                    self.fail(hata.getvalue())
                self.assertEqual(getattr(a, dest), beklenen)

    def test_konumlu_verilmezse_varsayilan(self):
        a = cli._ayristir(["kos", "plan", "--tavan", "2"])
        self.assertEqual((a.eylem, a.tavan), ("plan", 2))
        self.assertFalse(a.id)

    def test_fazla_arguman_yine_hata(self):
        for argv in (["kos", "plan", "UI-1", "fazla"], ["ekip", "liste", "--yok-boyle-secenek"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli._ayristir(argv)


if __name__ == "__main__":
    unittest.main()

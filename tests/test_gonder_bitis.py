"""Commit önerisi: aynı yolu birden çok kapanmış madde istiyorsa en son biten madde sahiptir.

Eskiden eşitlikte haritadaki ilk (en eski) madde kazanıyordu; yeni biten işin `docs/TASARIM.md` / README değişikliği,
aynı dosyayı listeleyen ve çoktan kapanmış eski maddenin commit iletisine gidiyordu.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import gonder, olay


class SahipTesti(KasaTesti):
    def test_en_son_biten_kazanir(self) -> None:
        eski = SimpleNamespace(id="a-b-1", kod="A-B-1")
        yeni = SimpleNamespace(id="a-b-2", kod="A-B-2")
        adaylar: list[tuple[Any, list[str]]] = [(eski, ["docs/T.md"]), (yeni, ["docs/T.md"])]
        with mock.patch.object(gonder, "_oncelik", return_value=2):
            self.assertIs(gonder._sahip(mock.Mock(), "docs/T.md", adaylar), eski, "bitiş bilgisi yoksa harita sırası")
            bitis = {"a-b-1": "2026-12-01T10:00:00+03:00", "a-b-2": "2026-12-04T12:00:00+03:00"}
            self.assertIs(gonder._sahip(mock.Mock(), "docs/T.md", adaylar, bitis), yeni)

    def test_oncelik_bitisten_once(self) -> None:
        """Bitiş zamanı kapanmış / yapılan önceliğinin altında: yapılan madde kapanmış maddeyi geçemez."""
        kapali = SimpleNamespace(id="k", kod="K-K-1")
        yapilan = SimpleNamespace(id="y", kod="Y-Y-1")
        adaylar: list[tuple[Any, list[str]]] = [(kapali, ["docs/"]), (yapilan, ["docs/T.md"])]
        with mock.patch.object(gonder, "_oncelik", side_effect=lambda h, m: 2 if m is kapali else 1):
            self.assertIs(gonder._sahip(mock.Mock(), "docs/T.md", adaylar, {"y": "2026-12-05"}), kapali)

    def test_bitis_zamanlari_son_olay(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "bitti", id="a-b-1")
        olay.yaz(d, "basla", id="a-b-2")
        son = gonder._bitis_zamanlari(self.ayar)
        self.assertIn("a-b-1", son)
        self.assertNotIn("a-b-2", son)

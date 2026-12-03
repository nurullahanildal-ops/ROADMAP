"""MOT-VRM-20b: eski soru açılışta hatırlatılır, gece raporunda toplam bekleme görünür."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca, kos, olay, soruyas

T0 = datetime.fromisoformat("2026-12-01T10:00:00+03:00")


def _o(olay_: str, mid: str, gun: float) -> dict[str, object]:
    return {"zaman": (T0 + timedelta(days=gun)).isoformat(), "olay": olay_, "id": mid}


class HesapTesti(unittest.TestCase):
    def test_hatirlatma_esik_ve_sira(self) -> None:
        s = soruyas.hesapla([_o("soru", "a", 0), _o("soru", "b", 2), _o("soru", "c", 3.5)])
        simdi = T0 + timedelta(days=4)
        kodlar = {"a": "A-1", "b": "B-1", "c": "C-1", "d": "D-1"}  # d: olayı yok, yaş uydurulmaz
        self.assertEqual([k for k, _ in soruyas.bekleyenler(s, kodlar, simdi)], ["A-1", "B-1", "C-1"])
        self.assertEqual(soruyas.hatirlatma(s, kodlar, simdi), "Eski soru: A-1 4 gün bekliyor (+1 eski soru)")
        self.assertEqual(soruyas.hatirlatma(s, {"c": "C-1"}, simdi), "", "iki günden genç soru hatırlatılmaz")
        self.assertEqual(soruyas.hatirlatma(s, {}, simdi), "")

    def test_toplam_bekleme(self) -> None:
        s = soruyas.hesapla([_o("soru", "a", 0), _o("soru", "b", 1), _o("cevap", "b", 1.5)])
        simdi = T0 + timedelta(days=3)
        self.assertEqual(soruyas.toplam_metni(s, {"a": "A-1", "b": "B-1"}, simdi), "toplam bekleme 3 gün · en eski A-1 3 gün")
        self.assertEqual(soruyas.toplam_metni(s, {"b": "B-1"}, simdi), "", "cevaplanan soru beklemez")


class AcilisVeRaporTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        ac = mock.patch("yolharitasi.harita_sayfa.ac")  # test tarayıcı sekmesi açmaz
        ac.start()
        self.addCleanup(ac.stop)
        self.mid = self.harita().madde("ui-ajn-2a").id

    def _soru_yaz(self, gun: float) -> None:
        gunluk = self.ayar.durum_dizini / olay.GUNLUK
        gunluk.parent.mkdir(parents=True, exist_ok=True)
        zaman = (datetime.now().astimezone() - timedelta(days=gun)).isoformat()
        with gunluk.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"zaman": zaman, "olay": "soru", "id": self.mid}, ensure_ascii=False) + "\n")

    def _acilis(self) -> tuple[str, str]:
        c = kanca._baslangic({"cwd": str(self.kok)})
        assert c is not None
        return c["systemMessage"], c["hookSpecificOutput"]["additionalContext"]

    def test_acilista_eski_soru(self) -> None:
        gorunen, baglam = self._acilis()
        self.assertNotIn("Eski soru", baglam, "olay yoksa hatırlatma uydurulmaz")
        self._soru_yaz(1)
        self.assertNotIn("Eski soru", self._acilis()[1], "bir günlük soru eski değil")
        self.assertNotIn("Eski soru", gorunen)

    def test_acilista_eski_soru_gorunur(self) -> None:
        self._soru_yaz(3)
        gorunen, baglam = self._acilis()
        self.assertIn("Eski soru: UI-AJN-2a 3 gün bekliyor", baglam)
        self.assertIn("yh: Eski soru: UI-AJN-2a 3 gün bekliyor", gorunen)

    def test_raporda_toplam_bekleme(self) -> None:
        self.assertNotIn("toplam bekleme", kos.rapor_yaz(self.ayar, 0, "x"))
        self._soru_yaz(4)
        r = kos.rapor_yaz(self.ayar, 0, "x")
        self.assertIn("Bekleyen soru: 1 · toplam bekleme 4 gün · en eski UI-AJN-2a 4 gün", r)
        self.assertIn("bekliyor: 4 gün", r)


if __name__ == "__main__":
    unittest.main()

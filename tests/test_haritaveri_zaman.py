"""MOT-HRT-1c: harita veri dosyası `kararlar` ve `zaman` bölümleri."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import bilgi, haritaveri


class KararZamanTesti(KasaTesti):
    def veri(self) -> dict:  # type: ignore[type-arg]
        return haritaveri.veri(self.ayar, self.harita())

    def test_bos(self) -> None:
        v = self.veri()
        self.assertEqual(v["kararlar"], [])

    def test_karar_soru_cevap_bagli_madde(self) -> None:
        bilgi.karar_yaz(self.ayar, "Hangi ses?", "yeni", kapsam="madde", dugum="be-ses-2")
        bilgi.karar_yaz(self.ayar, "Genel soru?", "evet", kapsam="proje")
        k = {x["soru"]: x for x in self.veri()["kararlar"]}
        a = k["Hangi ses?"]
        self.assertEqual((a["cevap"], a["madde"]["kod"]), ("yeni", "BE-SES-2"))
        self.assertIsNone(k["Genel soru?"]["madde"])

    def test_zaman_gunlere_gore(self) -> None:
        h = self.harita()
        ol = [
            {"zaman": "2026-11-26T10:00:00+03:00", "olay": "bitti", "id": "be-ses-2"},
            {"zaman": "2026-11-26T11:00:00+03:00", "olay": "bitti", "id": "be-ses-2"},
            {"zaman": "2026-11-27T09:00:00+03:00", "olay": "ekle", "id": "be-ses-2"},
            {"zaman": "2026-11-27T09:30:00+03:00", "olay": "bitti_reddi", "id": "be-ses-2", "neden": "test yok"},
            {"zaman": "2026-11-27T09:40:00+03:00", "olay": "basla", "id": "be-ses-2"},
        ]
        z = haritaveri.zaman_cizelgesi(h, ol)
        self.assertEqual([g["gun"] for g in z], ["2026-11-27", "2026-11-26"])
        self.assertEqual(len(z[1]["biten"]), 1)
        self.assertEqual(len(z[0]["acilan"]), 1)
        self.assertEqual(z[0]["reddedilen"][0]["neden"], "test yok")
        self.assertEqual(z[0]["biten"], [])

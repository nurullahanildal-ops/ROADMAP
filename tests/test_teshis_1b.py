"""MOT-SRG-13b: teşhis metin özeti (4 KB, kanıt satırı, konuya göre sıra) ve `yh teshis` komutu."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime

from tests.ornek import KasaTesti
from tests.test_teshis_1a import OLAYLAR
from yolharitasi import cli, teshis

SIMDI = datetime.fromisoformat("2026-12-03T00:00:00+03:00")


def _olcu_basliklari(metin: str) -> list[str]:
    return [s for s in metin.splitlines() if s.startswith("- ")]


class MetinTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.r = teshis.olc(OLAYLAR, simdi=SIMDI)

    def test_her_olcu_kanitli(self) -> None:
        m = teshis.metin(self.r)
        satir = m.splitlines()
        kanit = [i for i, s in enumerate(satir) if s.startswith("  kanıt: olaylar.jsonl ")]
        self.assertEqual(len(kanit), len(teshis._bloklar(self.r, 5)))  # her ölçü bloğuna bir kanıt satırı
        self.assertGreaterEqual(len(kanit), 6)
        self.assertEqual(kanit[-1], len(satir) - 1)  # son satır kanıt: kanıtsız ölçü kalmaz
        basliklar = [i for i, s in enumerate(satir) if s.startswith("- ")]
        for k in kanit[:-1]:  # her kanıt satırından sonra yeni ölçü başlar
            self.assertIn(k + 1, basliklar)

    def test_kanit_dogru_olaylari_sayar(self) -> None:
        k = self.r["kanit"]
        self.assertEqual(k["is"]["sayi"], {"kos_kaydet": 4})  # yalnız başarılı koşu
        self.assertEqual(k["bosa"]["sayi"], {"kos_deneme": 2, "bitti_reddi": 2})
        self.assertEqual(k["durma"]["sayi"]["kos_sur_bitti"], 2)
        self.assertEqual(k["toplam"]["sayi"], {"ekle": 3, "bitti": 1, "otomatik_bitti": 1})
        self.assertEqual(k["bosa"]["ornek"], ["mot-kos-2", "mot-bas-3"])  # en yeni önce
        self.assertTrue(k["is"]["ilk"].startswith("2026-12-01T11:00"))

    def test_konu_ilgili_olcuyu_one_alir(self) -> None:
        self.assertTrue(_olcu_basliklari(teshis.metin(self.r))[0].startswith("- eklenen"))
        self.assertTrue(_olcu_basliklari(teshis.metin(self.r, konu="işler yavaşladı"))[0].startswith("- iş başına sn"))
        self.assertTrue(_olcu_basliklari(teshis.metin(self.r, konu="dosya okuma"))[0].startswith("- dosya isabeti"))
        self.assertTrue(_olcu_basliklari(teshis.metin(self.r, konu="bayrak bulgu"))[0].startswith("- tekrar eden bayrak"))
        ilk = _olcu_basliklari(teshis.metin(self.r, konu="ret tekrar ediyor"))[0]
        self.assertTrue(ilk.startswith(("- boşa deneme", "- durma")), ilk)

    def test_konu_satir_metniyle_eslesir(self) -> None:
        # anahtar kökü değil, durma nedeni metnindeki sözcük
        ilk = _olcu_basliklari(teshis.metin(self.r, konu="motor"))[0]
        self.assertTrue(ilk.startswith("- durma"), ilk)

    def test_dort_kb_siniri(self) -> None:
        cok = list(OLAYLAR)
        for n in range(300):
            neden = f"neden {chr(0x0100 + n)}{'ş' * 60} {n}"
            cok.append({"zaman": "2026-12-02T15:00:00+03:00", "olay": "kos_sur_bitti", "neden": neden})
        r = teshis.olc(cok, simdi=SIMDI)
        m = teshis.metin(r, en_cok=200)
        self.assertLessEqual(len(m.encode("utf-8")), teshis.SINIR)
        self.assertIn("4 KB sınırına sığmadı", m)
        kucuk = teshis.metin(self.r, sinir=300)
        self.assertLessEqual(len(kucuk.encode("utf-8")), 300)
        self.assertIn("sığmadı", kucuk)

    def test_bos_gunluk(self) -> None:
        m = teshis.metin(teshis.olc([]), konu="yavaş")
        self.assertIn("kanıt: günlükte olay yok", m)
        self.assertLessEqual(len(m.encode("utf-8")), teshis.SINIR)


class KomutTesti(KasaTesti):
    def _kos(self, *arg: str) -> str:
        durum = self.ayar.durum_dizini
        durum.mkdir(parents=True, exist_ok=True)
        for p in durum.glob("olaylar*.jsonl"):  # kurulum olayları ve arşiv ölçüme karışmasın
            p.unlink()
        (durum / "olaylar.jsonl").write_text(
            "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in OLAYLAR), encoding="utf-8", newline="\n"
        )
        out = io.StringIO()
        with redirect_stdout(out):
            kod = cli.main(["--kok", str(self.kok), "teshis", *arg])
        self.assertEqual(kod, 0)
        return out.getvalue()

    def test_komut_konu_ve_gun(self) -> None:
        m = self._kos("yavaşladı", "--gun", "0")
        self.assertTrue(m.startswith("Ölçüm (tüm günlük"), m[:80])
        self.assertIn("konu: yavaşladı", m)
        self.assertTrue(_olcu_basliklari(m)[0].startswith("- iş başına sn"))
        self.assertLessEqual(len(m.encode("utf-8")), teshis.SINIR + 1)

    def test_komut_json(self) -> None:
        r = json.loads(self._kos("--gun", "0", "--json"))
        self.assertEqual(r["toplam"], {"ekle": 3, "bitti": 2})
        self.assertIn("kanit", r)

    def test_komut_kanit_satir_no(self) -> None:  # MOT-SRG-21: komut satır no taşıyan teshis.oku'yu kullanır
        r = json.loads(self._kos("--gun", "0", "--json"))
        satirlar = [n for k in r["kanit"].values() if isinstance(k, dict) for n in k.get("satir", [])]
        self.assertTrue(satirlar, r["kanit"])
        self.assertTrue(all(1 <= n <= len(OLAYLAR) for n in satirlar), satirlar)


if __name__ == "__main__":
    unittest.main()

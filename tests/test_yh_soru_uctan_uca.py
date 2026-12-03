"""MOT-SRG-16a: 2026-12-03 yavaşlık vakası uçtan uca (F-0055): küçültülmüş olay günlüğü → `yh teshis` → teşhis bulgusu
(`sorgula bulgu`) → `=fikir` cevabı → açık fikir kartı ve `/yh-fikir` devri. Hepsi komutla, `commands/yh-soru.md` sırasıyla."""

from __future__ import annotations

import io
import json
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import bilgi, cli, fikir, sorgu, sorgu_uygula, teshis


def _o(saat: str, olay: str, **k: object) -> dict[str, object]:
    return {"zaman": f"2026-12-03T{saat}+03:00", "olay": olay, **k}


def _kos(saat: str, kod: str, sure: int, token: int, okunan: int, ortak: int, sonuc: str = "tamam") -> dict[str, object]:
    olay = "kos_kaydet" if sonuc == "tamam" else "kos_deneme"
    isabet = {"onerilen": 3, "okunan": okunan, "ortak": ortak, "eksik_ornek": ["motor/yolharitasi/kos.py"]}
    ozet = "durum: bitti" if sonuc == "tamam" else "durum: kapanmadı · testler geçmedi"
    return _o(saat, olay, id=kod, sonuc=sonuc, sure=sure, token=token, arac=20, ozet=ozet, isabet=isabet)


# Vakanın dört belirtisi: iş başına süre artıyor, ekleme ≈ bitirme (plan erimiyor), boşa deneme, düşük dosya isabeti.
VAKA = [
    _o("08:00:00", "ekle", id="mot-a-1"),
    _o("08:00:01", "ekle", id="mot-a-2"),
    _o("08:00:02", "ekle", id="mot-a-3"),
    _kos("09:00:00", "mot-a-1", 120, 20000, 4, 2),
    _o("09:00:01", "bitti", id="mot-a-1"),
    _kos("09:30:00", "mot-a-2", 140, 22000, 4, 2),
    _o("09:30:01", "bitti", id="mot-a-2"),
    _o("10:00:00", "ekle", id="mot-a-4"),
    _o("10:00:01", "ekle", id="mot-a-5"),
    _kos("11:00:00", "mot-a-3", 900, 90000, 6, 1, sonuc="kapanmadi"),
    _o("11:10:00", "bitti_reddi", id="mot-a-3", neden="testler geçmemiş: 1990/1991"),
    _kos("11:30:00", "mot-a-3", 950, 95000, 6, 1, sonuc="kapanmadi"),
    _kos("12:30:00", "mot-a-3", 700, 80000, 5, 1),
    _o("12:30:01", "bitti", id="mot-a-3"),
    _o("13:00:00", "ekle", id="mot-a-6"),
    _kos("14:00:00", "mot-a-4", 800, 85000, 6, 1),
    _o("14:00:01", "bitti", id="mot-a-4"),
    _kos("15:00:00", "mot-a-5", 1000, 99000, 7, 1, sonuc="kapanmadi"),
    _kos("16:00:00", "mot-a-5", 900, 92000, 6, 1),
    _o("16:00:01", "bitti", id="mot-a-5"),
]
DENEME_SATIRI = 1 + next(i for i, o in enumerate(VAKA) if o["olay"] == "kos_deneme")  # olaylar.jsonl'de 1'den sayılır
SIKAYET = "işler yavaşladı"


def bulgu(kanit: str) -> dict[str, object]:
    """Komut belgesindeki kök neden bulgusu biçimi (`mercek: teshis`, kanıt olaylar.jsonl satırı)."""
    return {
        "mercek": "teshis",
        "onem": "YÜKSEK",
        "baslik": "Kapanmayan denemeler iş başına süreyi şişiriyor",
        "ozet": "Kapanmayan denemeler iş başına süreyi şişiriyor; plan erimiyor",
        "kanit": kanit,
        "oneri": "Kapanmayan denemenin nedenini koşudan önce yakala",
    }


class YhSoruUctanUcaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        durum = self.ayar.durum_dizini
        durum.mkdir(parents=True, exist_ok=True)
        for p in durum.glob("olaylar*.jsonl"):  # kurulum olayları vakaya karışmasın
            p.unlink()
        self.gunluk = durum / "olaylar.jsonl"
        self.gunluk.write_text(
            "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in VAKA), encoding="utf-8", newline="\n"
        )

    def yh(self, *arg: str) -> str:
        out = io.StringIO()
        with redirect_stdout(out):
            kod = cli.main(["--kok", str(self.kok), *arg])
        self.assertEqual(kod, 0, out.getvalue())
        return out.getvalue()

    def gunluk_kaniti(self) -> str:
        return f"{self.gunluk.relative_to(self.kok).as_posix()}:{DENEME_SATIRI}"

    # 1. adım: teşhis özeti vakanın dört belirtisini kanıtla gösterir
    def test_teshis_vakanin_belirtilerini_bulur(self) -> None:
        metin = self.yh("teshis", *SIKAYET.split(), "--gun", "0")
        self.assertLessEqual(len(metin.encode("utf-8")), teshis.SINIR + 1)
        olculer = [s for s in metin.splitlines() if s.startswith("- ")]
        self.assertTrue(olculer[0].startswith("- iş başına sn"), olculer[0])  # şikâyetle ilgili ölçü önde
        satir = metin.rstrip("\n").splitlines()
        kanit = [i for i, s in enumerate(satir) if s.startswith("  kanıt: olaylar.jsonl ")]
        self.assertEqual(len(kanit), 6)  # iş, toplam, boşa, isabet, durma, alan: her ölçü bloğu kanıtlı
        self.assertEqual(kanit[-1], len(satir) - 1)  # son satır kanıt: kanıtsız ölçü kalmaz
        for k in kanit[:-1]:
            self.assertTrue(satir[k + 1].startswith("- "), satir[k + 1])

        r = json.loads(self.yh("teshis", "--gun", "0", "--json"))
        self.assertEqual(r["is"]["sure"]["egilim"]["yon"], "artıyor")  # süre artışı
        self.assertLessEqual(abs(r["toplam"]["ekle"] - r["toplam"]["bitti"]), 1)  # ekleme ≈ bitirme
        self.assertEqual(r["bosa"]["deneme"], 3)  # boşa deneme
        self.assertEqual(r["bosa"]["tekrar_eden"][0], ["mot-a-3", 3])
        self.assertLess(r["isabet"]["isabet"], 0.5)  # dosya isabeti düşük
        self.assertEqual(r["isabet"]["sik_eksik"][0][0], "motor/yolharitasi/kos.py")

    # 2. adım: komut belgesinin bulgu biçimi `sorgula bulgu --dosya` ile kayda girer
    # MOT-SRG-20: teşhis özeti kanıt satır numarası verir; bulgu o satırla kayda girer
    def test_teshis_ozeti_satir_numarasi_verir(self) -> None:
        r = teshis.olc(teshis.oku(self.ayar.durum_dizini))
        son_deneme = 1 + max(i for i, o in enumerate(VAKA) if o["olay"] == "kos_deneme")
        self.assertEqual(r["kanit"]["bosa"]["satir"][-1], son_deneme)  # en yeni kanıt satırı
        self.assertLessEqual(len(r["kanit"]["bosa"]["satir"]), teshis.SATIR_ORNEK)
        satir = [s for s in teshis.metin(r).splitlines() if s.startswith("  kanıt: olaylar.jsonl ")]
        self.assertTrue(all(" · satır " in s for s in satir), satir)
        sayilar = [int(n) for s in satir for n in s.split(" · satır ")[1].split(", ")]
        for n in sayilar:  # verilen her satır günlükte gerçekten o olay
            self.assertTrue(json.loads(self.gunluk.read_text(encoding="utf-8").splitlines()[n - 1]))

    def test_ciplak_gunluk_kaniti_gecerli(self) -> None:
        from yolharitasi import sorgu_paket

        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, f"olaylar.jsonl:{DENEME_SATIRI}"))
        self.assertFalse(sorgu_paket.kanit_gecerli(self.ayar, f"olaylar.jsonl:{len(VAKA) + 1}"))
        self.assertFalse(sorgu_paket.kanit_gecerli(self.ayar, "olaylar.jsonl"))

    def test_teshis_bulgusu_kayda_girer(self) -> None:
        dosya = Path(self._gecici) / "bulgular.json"
        dosya.write_text(json.dumps([bulgu(self.gunluk_kaniti()), bulgu("")], ensure_ascii=False), encoding="utf-8")
        cikti = self.yh("sorgula", "bulgu", "--dosya", str(dosya))
        self.assertTrue(cikti.startswith("kabul 1 · düşen 1"), cikti)  # kanıtsız aday düşer
        kayit = sorgu.oku(self.ayar)["bulgular"]
        self.assertEqual([b["mercek"] for b in kayit], ["teshis"])
        dosya.write_text(json.dumps([bulgu(f"olaylar.jsonl:{DENEME_SATIRI}")], ensure_ascii=False), encoding="utf-8")
        self.assertTrue(self.yh("sorgula", "bulgu", "--dosya", str(dosya)).startswith("kabul 1"))  # belgedeki kısa biçim

    # 3-4. adım: kayıtlı teşhis bulgusuna `=fikir` cevabı karar yazar, açık fikir kartı ve `/yh-fikir` devri verir
    def test_fikir_cevabi_acik_kart_zinciri(self) -> None:
        b = bulgu(self.gunluk_kaniti())
        sorgu.yaz(self.ayar, {"bulgular": [b]})  # 2. adımın varacağı kayıt (süzgeç kırığından bağımsız)
        no = sorgu_uygula.bulgu_no(b)
        self.assertIn(no, self.yh("sorgula", "uygula"))  # bulgu soru turunda
        cikti = self.yh("sorgula", "uygula", "--cevap", f"{no}=fikir")

        kararlar = bilgi.kararlar(self.ayar)
        self.assertEqual(len(kararlar), 1)
        self.assertEqual(kararlar[0].kaynak, "kisi")
        kartlar = fikir.kartlar(self.ayar)
        self.assertEqual(len(kartlar), 1)
        kart = kartlar[0]
        self.assertEqual(kart.durum, "taslak")  # kart açık: araştır / doğrula / yerleştir bekliyor
        self.assertIn(f"/yh-fikir {kart.id}", cikti)
        self.assertIn("Kapanmayan denemenin nedenini", "\n".join(kart.bolumler["Amaç"]))
        ic = "\n".join(kart.bolumler["İç tarama"])
        self.assertIn(self.gunluk_kaniti(), ic)
        self.assertIn(kararlar[0].id, ic)
        kayit = sorgu.oku(self.ayar)["bulgular"][0]
        self.assertEqual((kayit["durum"], kayit["karar"], kayit["fikir"]), ("karar", kararlar[0].id, kart.id))
        self.assertFalse(
            [m for m in self.harita().maddeler.values() if m.baslik.startswith("Sorgu düzeltmesi")]
        )  # düzeltme maddesi açılmaz: çözüm fikir hattında planlanır
        self.assertEqual(re.findall(r"/yh-fikir (F-\d+)", cikti), [kart.id])


if __name__ == "__main__":
    unittest.main()

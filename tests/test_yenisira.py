"""Yeni sıra (MOT-BAS-2g): önce kırığı onar, sonra en çok iş açan yarımı bitir, en son yeni dallar."""

from __future__ import annotations

import contextlib
import io
import re

from tests.ornek import KasaTesti
from yolharitasi import islem, olay, sira, yenisira
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

MOTOR = """---
tur: alan
kategori: "[[Backend-Çekirdek]]"
kod: BE-MOT
kaynak_tur: yarim
yol: motor
---
# Motor

- [x] **1** Biten iş [id:: be-mot-1] ^be-mot-1
  - kanit:: commit abc
- [ ] **2** Commit'lenmemiş iş [id:: be-mot-2] [dependsOn:: be-mot-7] ^be-mot-2
  - ice:: yarim:degisen:motor
- [ ] **3** TODO: önbellek [id:: be-mot-3] ^be-mot-3
  - ice:: yarim:todo:motor/ana.py:3
- [ ] **4** Bitir denen madde [id:: be-mot-4] ^be-mot-4
  - not:: ayıklama: bitir (kişi K-0001 2026-11-27; son olay 2 gün önce)
- [ ] **5** Borç çözümü [id:: be-mot-5] ^be-mot-5
  - oncelik:: P2
  - ice:: ayikla:borc:python
- [ ] **6** Denetim bulgusu [id:: be-mot-6] [dependsOn:: be-mot-3] ^be-mot-6
  - bulundu:: guv-ony-1
- [ ] **7** Çözüm: test kırmızı [id:: be-mot-7] ^be-mot-7
  - oncelik:: P0
- [ ] **8** Kişinin ertelediği yarım [id:: be-mot-8] ^be-mot-8
  - ice:: yarim:gitdal:eski
  - oncelik:: P3
- [ ] **9** Hat aşaması [id:: be-mot-9] ^be-mot-9
  - asama:: amac
- [ ] **10** Başka bulgu [id:: be-mot-10] ^be-mot-10
"""

YOL = "alanlar/Backend-Çekirdek/Motor.md"
ONAY = "alanlar/Güvenlik ve onay/Onay akışı.md"


class YeniSiraTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(YOL, MOTOR)
        islem._alan(self.ayar, "ui-ajn-2b", "oncelik", "P1")  # yeni dalda kişinin P1'i
        onay = self.not_metni(ONAY)
        self.not_yaz(ONAY, onay + "- [ ] **2** Yeni dal işi [id:: guv-ony-2] ^guv-ony-2\n")

    def katman(self) -> dict[str, yenisira.Satir]:
        return {s.id: s for s in yenisira.siniflar(self.harita(), "guv-ony-1")}

    def cli(self, *argv: str) -> tuple[int, str]:
        c = io.StringIO()
        with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *argv])
        return kod, c.getvalue()

    def test_katmanlar(self) -> None:
        k = self.katman()
        beklenen = {
            "be-mot-7": "kirik",
            "be-mot-2": "yarim",
            "be-mot-3": "yarim",
            "be-mot-4": "yarim",
            "be-mot-8": "yarim",
            "be-mot-5": "var",
            "be-mot-6": "var",
            "be-mot-10": "var",
            "be-ses-2": "yeni",
            "be-ses-3": "yeni",
            "ui-ajn-1b": "yeni",
            "ui-ajn-2b": "yeni",
            "guv-ony-2": "yeni",
        }
        self.assertEqual({i: s.katman for i, s in k.items()}, beklenen)
        # sıraya girmeyenler: hat aşaması, havuz, kişi eli, [?] altı, düğüm, biten
        for yok in ("be-mot-9", "be-ses-4", "be-ses-5", "ui-ajn-2a-1", "guv-ony-1", "be-mot-1"):
            self.assertNotIn(yok, k)
        self.assertEqual(k["be-mot-2"].yazilacak, "P1")
        self.assertEqual(k["be-ses-2"].yazilacak, "P3")
        self.assertIsNone(k["be-mot-7"].yazilacak)  # zaten P0
        self.assertIsNone(k["be-mot-5"].yazilacak)  # var olan dal: dokunulmaz
        self.assertIsNone(k["be-mot-10"].yazilacak)
        self.assertIn("P3 (dokunulmadı)", k["be-mot-8"].celiski)
        self.assertIn("P1 (dokunulmadı)", k["ui-ajn-2b"].celiski)

    def test_sira_kirik_yarim_yeni(self) -> None:
        liste = yenisira.siniflar(self.harita(), "guv-ony-1")
        katman = [s.katman for s in liste]
        self.assertEqual(katman, sorted(katman, key=yenisira.KATMANLAR.index))
        yarimlar = [s.id for s in liste if s.katman == "yarim"]
        self.assertEqual(yarimlar[0], "be-mot-3")  # en çok iş açan yarım önce (be-mot-6 onu bekliyor)
        self.assertEqual(liste[0].id, "be-mot-7")

    def test_katman_icinde_evre(self) -> None:
        """Aynı katmanda temel evre, çok iş açan çekirdek yarımdan önce gelir; katmanlar arası sıra bozulmaz."""
        m = self.not_metni(YOL).replace(
            "- [ ] **4** Bitir denen madde [id:: be-mot-4] ^be-mot-4\n",
            "- [ ] **4** Bitir denen madde [id:: be-mot-4] ^be-mot-4\n  - evre:: temel\n",
        )
        self.not_yaz(YOL, m)
        liste = yenisira.siniflar(self.harita(), "guv-ony-1")
        yarimlar = [s.id for s in liste if s.katman == "yarim"]
        self.assertEqual(yarimlar[0], "be-mot-4")
        self.assertEqual(yarimlar[1], "be-mot-3")
        katman = [s.katman for s in liste]
        self.assertEqual(katman, sorted(katman, key=yenisira.KATMANLAR.index))

    def test_goster_yazmaz(self) -> None:
        once = self.not_metni(YOL), self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md")
        kod, cikti = self.cli("yarim", "sira", "--dugum", "guv-ony-1")
        self.assertEqual(kod, 0)
        self.assertIn("BE-MOT-7 Çözüm: test kırmızı · 1 iş açar · öncelik P0 · sıra 1", cikti)
        self.assertIn("BE-MOT-3 TODO: önbellek · 1 iş açar · öncelik — → P1 · sıra 2", cikti)  # uygulanınca olacak sıra
        self.assertIn("Yeni sıra (MOT-BAS-2g)", cikti)
        self.assertIn("kırık 1", cikti)
        self.assertIn("Yazılacak: 7 öncelik", cikti)  # yarım be-mot-2/3/4 P1; yeni be-ses-2/3, ui-ajn-1b, guv-ony-2 P3
        self.assertEqual((self.not_metni(YOL), self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md")), once)

    def test_uygula_ve_motor_sirasi(self) -> None:
        _, onizleme = self.cli("yarim", "sira", "--dugum", "guv-ony-1")
        on_sira = dict(re.findall(r"\] (\S+) .*· sıra (\d+)$", onizleme, re.M))
        kod, cikti = self.cli("yarim", "sira", "--uygula", "--dugum", "guv-ony-1")
        self.assertEqual(kod, 0, cikti)
        h = self.harita()
        p = {i: h.maddeler[i].deger("oncelik") for i in h.maddeler}
        for i in ("be-mot-2", "be-mot-3", "be-mot-4"):
            self.assertEqual(p[i], "P1", i)
        for i in ("be-ses-2", "be-ses-3", "ui-ajn-1b", "guv-ony-2"):
            self.assertEqual(p[i], "P3", i)
        self.assertEqual(p["be-mot-7"], "P0")
        self.assertEqual(p["be-mot-5"], "P2")
        self.assertEqual(p["be-mot-8"], "P3")
        self.assertEqual(p["ui-ajn-2b"], "P1")
        self.assertIsNone(p["be-mot-6"])
        self.assertIsNone(p["be-mot-10"])
        self.assertIsNone(p["be-mot-9"])
        self.assertIsNone(p["be-ses-4"])
        self.assertIn("Yazıldı: 7 öncelik", cikti)
        # motorun kendi sırası: kırık → yarım (en çok iş açan önce) → var olan → yeni dal
        tam = sira.tam_sira(h)
        self.assertEqual({k: int(v) for k, v in on_sira.items()}, {h.maddeler[k.lower()].kod: tam[k.lower()] for k in on_sira})
        self.assertGreater(len(on_sira), 10)
        self.assertEqual(sira.imlec(h).id, "be-mot-7")  # type: ignore[union-attr]
        self.assertLess(tam["be-mot-7"], tam["be-mot-3"])
        self.assertLess(tam["be-mot-3"], tam["be-mot-4"])
        self.assertLess(tam["be-mot-4"], tam["be-mot-10"])
        self.assertLess(tam["be-mot-2"], tam["be-mot-10"])  # kırık bitince yarım, var olandan önce
        self.assertLess(tam["be-mot-10"], tam["guv-ony-2"])  # önü açılan iş eşitse yeni dal en son
        self.assertLess(tam["be-mot-5"], tam["guv-ony-2"])
        self.assertLess(tam["ui-ajn-2b"], tam["be-mot-10"])  # kişinin P1'i korunur (çelişki listede)
        # günlük: yeniden_kucuk nedenli, yarim_sira özeti
        kayit = olay.oku(self.ayar.durum_dizini)
        self.assertEqual(sum(1 for x in kayit if x.get("olay") == "yeniden_kucuk"), 7)
        ozet = [x for x in kayit if x.get("olay") == "yarim_sira"][-1]
        self.assertEqual((ozet["kirik"], ozet["yarim"], ozet["yazilan"]), (1, 4, 7))
        self.assertTrue(all("MOT-BAS-2g" in x["neden"] for x in kayit if x.get("olay") == "yeniden_kucuk"))
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        # yeniden çalışınca yazacak bir şey kalmaz
        metin = self.not_metni(YOL)
        kod, cikti = self.cli("yarim", "sira", "--uygula", "--dugum", "guv-ony-1")
        self.assertIn("Yazıldı: 0 öncelik", cikti)
        self.assertEqual(self.not_metni(YOL), metin)

    def test_yarim_proje_degil(self) -> None:
        self.not_yaz(YOL, MOTOR.replace("kaynak_tur: yarim\n", ""))
        k = self.katman()
        self.assertNotIn("yeni", {s.katman for s in k.values()})
        self.assertIsNone(k["be-ses-2"].yazilacak)
        self.assertEqual(k["be-mot-3"].katman, "yarim")
        with self.assertRaises(YhHata):
            yenisira.uygula(self.ayar, "guv-ony-1")
        kod, cikti = self.cli("yarim", "sira")
        self.assertIn("Yarım proje dalı yok", cikti)

    def _testsiz_kur(self) -> None:
        """be-mot-5 (borç) ve be-mot-2 (yarım, düzeltme değil) testsiz modüle, be-mot-6 testli modüle dokunur."""
        for yol, metin in (
            ("motor/yalin.py", "x = 1\n"),
            ("motor/testli.py", "x = 1\n"),
            ("tests/test_testli.py", "from motor import testli\n"),
        ):
            p = self.kok / yol
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(metin, encoding="utf-8", newline="\n")
        m = MOTOR
        for no, dosya in ((5, "motor/yalin.py"), (6, "motor/testli.py"), (2, "motor/yalin.py")):
            m = m.replace(f"^be-mot-{no}\n", f"^be-mot-{no}\n  - dosyalar:: {dosya}\n")
        self.not_yaz(YOL, m)

    def test_davranis_testi_once(self) -> None:
        self._testsiz_kur()
        once = self.not_metni(YOL)
        _, onizleme = self.cli("yarim", "sira", "--dugum", "guv-ony-1")
        self.assertIn("Davranış testi eklenecek: BE-MOT-5 (testsiz: motor/yalin.py)", onizleme)
        self.assertEqual(onizleme.count("Davranış testi eklenecek"), 1)
        self.assertEqual(self.not_metni(YOL), once)
        kod, cikti = self.cli("yarim", "sira", "--uygula", "--dugum", "guv-ony-1")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("Davranış testi alt maddesi eklendi: 1 düzeltme", cikti)
        h = self.harita()
        test, duzeltme = h.maddeler["be-mot-5"].cocuklar
        self.assertTrue(test.baslik.startswith("Davranış testi önce"))
        self.assertEqual(test.deger("dosyalar"), "tests/test_yalin.py")
        self.assertEqual(test.deger("oncelik"), "P2")
        self.assertEqual(duzeltme.bagimli, [test.id])
        self.assertEqual(duzeltme.deger("dosyalar"), "motor/yalin.py")
        self.assertIsNone(sira.bekleme_nedeni(h, test))
        self.assertIn("bekliyor", str(sira.bekleme_nedeni(h, duzeltme)))
        self.assertFalse(h.maddeler["be-mot-6"].cocuklar)
        self.assertFalse(h.maddeler["be-mot-2"].cocuklar)
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        metin = self.not_metni(YOL)
        self.cli("yarim", "sira", "--uygula", "--dugum", "guv-ony-1")
        self.assertEqual(self.not_metni(YOL), metin)

    def test_davranis_testi_taninmayan_komut(self) -> None:
        self._testsiz_kur()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[tarif]\ntest = "npm test"\n', encoding="utf-8", newline="\n")
        r = yenisira.uygula(self.ayar, "guv-ony-1")
        self.assertEqual(r["testli"], [])
        self.assertFalse(self.harita().maddeler["be-mot-5"].cocuklar)

    def test_dugum_gerekli(self) -> None:
        with self.assertRaises(YhHata):
            yenisira.calistir(self.ayar, None, True)

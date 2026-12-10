"""K-0323: ekip kipinde makineden makineye koşu başlatma (GitHub isteği + nabız) ve iş alma sırası (sıra zinciri,
bağımlılık, kendi zincirini sürdürme), ana makinenin biten işi itmesi, panel düğmesi."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import cli, ekip, ekip_kos, ekip_uzak, haritaveri, kos, olay, sahiplik
from yolharitasi.harita import Harita

KOKPIT = Path(__file__).resolve().parent.parent / "harita" / "kokpit.js"
NODE = shutil.which("node")

ZINCIR = """---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-ZNC
---
# Zincir

- [ ] **1** Birinci zincir [id:: ui-znc-1] ^ui-znc-1
  - [ ] **1a** A işi [id:: ui-znc-1a] ^ui-znc-1a
  - [ ] **1b** B işi [id:: ui-znc-1b] ^ui-znc-1b
"""
BASKA = """---
tur: alan
kategori: "[[Güvenlik ve onay]]"
kod: GUV-ZNC
---
# Başka alan

- [ ] **1c** Zincirin devamı başka notta [id:: ui-znc-1c] ^ui-znc-1c
  - ust:: ui-znc-1
- [ ] **5** Bağımsız iş [id:: guv-znc-5] ^guv-znc-5
  - oncelik:: P1
- [ ] **6** A işine bağlı [id:: guv-znc-6] [dependsOn:: ui-znc-1a] ^guv-znc-6
"""


def ref_var(uzak: Path, ref: str) -> bool:
    return ref in git(uzak, "for-each-ref", "--format=%(refname)")


class UzakBaslatTesti(EkipKurulum):
    def test_istek_gider_ikincisi_ustune_yazmaz(self) -> None:
        tamam, metin = ekip_uzak.istek_gonder(self.kok, "laptop", "gece")
        self.assertTrue(tamam, metin)
        self.assertTrue(ref_var(self.uzak, "refs/yh/istek/laptop"))
        tamam, metin = ekip_uzak.istek_gonder(self.kok, "laptop", "kos")
        self.assertFalse(tamam)
        self.assertIn("bekleyen istek var", metin)

    def test_kendine_istek_olmaz(self) -> None:
        tamam, metin = ekip_uzak.istek_gonder(self.kok, "ana")
        self.assertFalse(tamam)
        self.assertIn("bu makine", metin)

    def test_dinle_istegi_tuketir_kosuyu_baslatir_nabiz_iter(self) -> None:
        ekip_uzak.istek_gonder(self.kok, "laptop", "kos")
        cagri: list[str] = []
        satir = ekip_uzak.dinle(self.lap, baslat=lambda a, k: cagri.append(k) or "DEVREDİLDİ pid 1", canli=lambda p: False)
        self.assertEqual(cagri, ["kos"])
        self.assertIn("istek (ana): DEVREDİLDİ", satir)
        self.assertFalse(ref_var(self.uzak, "refs/yh/istek/laptop"))
        self.assertTrue(ref_var(self.uzak, "refs/yh/nabiz/laptop"))
        self.assertTrue(any(o.get("olay") == "ekip_uzak_istek" for o in olay.oku(self.lap.durum_dizini)))
        # ana dinleyince laptop açık eş olarak önbelleğe düşer; panel verisi oradan
        ekip_uzak.dinle(self.ayar, baslat=lambda a, k: "", canli=lambda p: False)
        es = ekip_uzak.esler(self.kok)
        self.assertTrue(es["laptop"]["acik"])
        self.assertFalse(es["laptop"]["kosu"])
        v = haritaveri._ekip(self.ayar)
        self.assertEqual((v["rol"], v["makine"]), ("ana", "ana"))
        self.assertEqual([e["makine"] for e in v["esler"]], ["laptop"])

    def test_kosu_suruyorsa_ikinci_kez_baslatmaz(self) -> None:
        olay.yaz(self.lap.durum_dizini, "kos_devret", pid=4242, kip="gece")
        ekip_uzak.istek_gonder(self.kok, "laptop")
        cagri: list[str] = []
        satir = ekip_uzak.dinle(self.lap, baslat=lambda a, k: cagri.append(k) or "", canli=lambda p: p == 4242)
        self.assertEqual(cagri, [])
        self.assertIn("koşu zaten sürüyor", satir)
        self.assertFalse(ref_var(self.uzak, "refs/yh/istek/laptop"))

    def test_surucu_yoksa_bekci_cagrilir_suruyorsa_cagrilmaz(self) -> None:
        cagri: list[str] = []
        yanit = "BAŞLATILDI DEVREDİLDİ pid 9"
        satir = ekip_uzak.dinle(self.lap, canli=lambda p: False, bekci=lambda a: cagri.append("b") or yanit)
        self.assertEqual(cagri, ["b"])
        self.assertIn("bekçi: BAŞLATILDI", satir)
        olay.yaz(self.lap.durum_dizini, "kos_devret", pid=4242, kip="gece")
        ekip_uzak.dinle(self.lap, canli=lambda p: p == 4242, bekci=lambda a: cagri.append("c") or "")
        self.assertEqual(cagri, ["b"], "canlı sürücü varken bekçi çağrılmaz")

    def test_bekci_ayari_kapaliysa_cagrilmaz(self) -> None:
        lap = self.lap  # özellik her çağrıda yeni Ayar verir
        lap.ham.setdefault("kos", {})["bekci"] = False
        cagri: list[str] = []
        satir = ekip_uzak.dinle(lap, canli=lambda p: False, bekci=lambda a: cagri.append("b") or "BAŞLATILDI x")
        self.assertEqual(cagri, [])
        self.assertNotIn("bekçi", satir)

    def test_gercek_bekci_kisinin_durdurdugu_kosuyu_baslatmaz(self) -> None:
        olay.yaz(self.lap.durum_dizini, "kos_devret", pid=4242, kip="gece")
        olay.yaz(self.lap.durum_dizini, "kos_sur_bitti", neden="DUR dur isteği (kişi döndü)")
        satir = ekip_uzak.dinle(self.lap, canli=lambda p: False)
        self.assertNotIn("bekçi", satir)
        self.assertEqual(olay.oku(self.lap.durum_dizini)[-1].get("olay") != "kos_devret", True)

    def test_nabiz_degismeden_tekrar_itilmez(self) -> None:
        ekip_uzak.dinle(self.lap, canli=lambda p: False)
        self.assertNotIn("nabız", ekip_uzak.dinle(self.lap, canli=lambda p: False).split(" · "))

    def test_nabiz_olcumu_ese_ulasir(self) -> None:
        olcum = {"cpu_yuzde": 12, "ram": {"toplam_mb": 16000, "kullanilan_mb": 8000}, "gpu": []}
        with mock.patch("yolharitasi.haritaveri.olcum_al", return_value=olcum) as al:
            ekip_uzak.dinle(self.lap, canli=lambda p: False)
            ekip_uzak.dinle(self.lap, canli=lambda p: False)  # durum aynı: ne ölçer ne iter
            self.assertEqual(al.call_count, 1)
            ekip_uzak.dinle(self.ayar, canli=lambda p: False)
        self.assertEqual(ekip_uzak.esler(self.kok)["laptop"]["olcum"], olcum)

    def test_olcumsuz_eski_nabiz_none(self) -> None:
        sha = ekip_uzak._commit(self.laptop, {"makine": "laptop", "zaman": ekip_uzak._zaman()})
        git(self.laptop, "push", "--quiet", "origin", f"{sha}:{ekip_uzak.NABIZ}laptop")
        ekip_uzak.dinle(self.ayar, canli=lambda p: False)
        self.assertIsNone(ekip_uzak.esler(self.kok)["laptop"]["olcum"])

    def test_gorev_onaysiz_kurulmaz(self) -> None:
        kayit: list[list[str]] = []
        with mock.patch("yolharitasi.ekip_uzak.os.name", "nt"):
            self.assertIn("--onay", ekip_uzak.gorev_kur(self.ayar, False, lambda k: kayit.append(k) or 0))
            self.assertEqual(kayit, [])
            self.assertIn("kuruldu", ekip_uzak.gorev_kur(self.ayar, True, lambda k: kayit.append(k) or 0))
        self.assertEqual(kayit[0][:6], ["schtasks", "/Create", "/F", "/TN", ekip_uzak.GOREV, "/SC"])
        self.assertTrue(kayit[0][-1].endswith("ekip dinle"))

    @unittest.skipUnless(os.name == "nt", "yalnız Windows")
    def test_gorev_gizli_konsolla_calisir(self) -> None:
        """pythonw konsolsuzdur, her git çocuğu pencere açar: görev conhost --headless + python.exe ile koşar."""
        komut = ekip_uzak.gorev_komutu(self.ayar.kok)
        self.assertEqual(Path(komut[0]).name.lower(), "conhost.exe")
        self.assertEqual(komut[1], "--headless")
        self.assertNotEqual(Path(komut[2]).name.lower(), "pythonw.exe")
        self.assertEqual(komut[-2:], ["ekip", "dinle"])

    def test_panel_dugmesi_cli_json_ekipte_istek_gonderir(self) -> None:
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.laptop), "kos", "uzak", "--makine", "ana", "--json"])
        r = json.loads(cikti.getvalue().strip().splitlines()[-1])
        self.assertEqual((kod, r["cikis"], r["makine"]), (0, 0, "ana"))
        self.assertTrue(ref_var(self.uzak, "refs/yh/istek/ana"))

    def test_kokpit_dugmesi(self) -> None:
        if not NODE:
            self.skipTest("node yok")
        betik = ("const k=require(process.argv[1]);const v=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                 "process.stdout.write(k.uzakDugme(v))")
        esler = [{"makine": "laptop", "acik": True, "kosu": False, "zaman": "2026-12-05T18:00:00+03:00"},
                 {"makine": "ana", "acik": False, "kosu": True, "zaman": ""}]
        r = subprocess.run([NODE, "-e", betik, str(KOKPIT)], input=json.dumps({"serit": {"ekip": {"esler": esler}}}),
                           capture_output=True, encoding="utf-8", timeout=60, check=True)
        self.assertIn('data-makine="laptop"', r.stdout)
        self.assertIn("Laptopta başlat", r.stdout)
        self.assertIn("Ana bilgisayarda çalışıyor", r.stdout)
        self.assertIn(" disabled", r.stdout)


class SiraZinciriTesti(EkipKurulum):
    def setUp(self) -> None:
        super().setUp()
        for ad, metin in (("UI-UX/Zincir.md", ZINCIR), ("Güvenlik ve onay/Başka.md", BASKA)):
            (self.kok / "yol-haritasi" / "alanlar" / ad).write_text(metin, encoding="utf-8")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "zincir")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        ekip.al(self.laptop, "ui-znc-1a")  # laptop zincire girdi

    def engel(self, id_: str) -> str | None:
        h = Harita.yukle(self.ayar)
        return sahiplik.engel(self.ayar, h, h.madde(id_), "ana-oturum", uzak=ekip.liste(self.kok))

    def test_zincir_makineler_arasi_kilit_degil(self) -> None:
        # Kişi kararı 2026-12-10: sıra zinciri öbür makineyi bekletmez; aynı alan notu yine kilit (numara çakışmasın)
        self.assertIn("aynı alan", self.engel("ui-znc-1b") or "")
        self.assertIsNone(self.engel("ui-znc-1c"))  # `ust::` ile başka notta: yalnız zincir, kilit yok

    def test_bagimli_is_oteki_makineye_kapali(self) -> None:
        self.assertIn("işine bağlı", self.engel("guv-znc-6") or "")

    def test_bagimsiz_is_acik(self) -> None:
        self.assertIsNone(self.engel("guv-znc-5"))

    def test_sahip_makine_once_kendi_zincirini_surdurur(self) -> None:
        h = Harita.yukle(self.lap)
        self.assertEqual(sahiplik.sec(self.lap, h, oturum="x")[0].id, "guv-znc-5")  # zincirsiz sıra: P1 önde
        m, neden = sahiplik.sec(self.lap, h, oturum="laptop-oturum", uzak=ekip.liste(self.laptop))
        self.assertIsNone(neden)
        assert m is not None
        self.assertEqual(sahiplik.zincir(m), "ui-znc-1")

    def test_p0_zincirin_onune_gecer(self) -> None:
        yol = self.laptop / "yol-haritasi" / "alanlar" / "Güvenlik ve onay" / "Başka.md"
        yol.write_text(yol.read_text(encoding="utf-8").replace("oncelik:: P1", "oncelik:: P0"), encoding="utf-8")
        m, _ = sahiplik.sec(self.lap, Harita.yukle(self.lap), oturum="x", uzak=ekip.liste(self.laptop))
        assert m is not None
        self.assertEqual(m.id, "guv-znc-5")


class AnaItTesti(EkipKurulum):
    def test_ana_gece_dali_acmaz(self) -> None:
        self.assertIsNone(kos.gece_dali(self.ayar))
        self.assertEqual(git(self.kok, "rev-parse", "--abbrev-ref", "HEAD"), "main")

    def test_ana_biten_isi_uzakla_birlestirip_iter(self) -> None:
        (self.laptop / "laptop.txt").write_text("l\n", encoding="utf-8")  # bu arada uzak ilerledi
        git(self.laptop, "add", "laptop.txt")
        git(self.laptop, "commit", "--quiet", "-m", "laptop")
        git(self.laptop, "push", "--quiet", "origin", "main")
        (self.kok / "ana.txt").write_text("a\n", encoding="utf-8")
        git(self.kok, "add", "ana.txt")
        git(self.kok, "commit", "--quiet", "-m", "ana işi")
        self.assertEqual(ekip_kos.ana_it(self.ayar), "ekip: main itildi")
        dosyalar = git(self.uzak, "ls-tree", "--name-only", "main")
        self.assertIn("ana.txt", dosyalar)
        self.assertIn("laptop.txt", dosyalar)

    def test_uye_ana_it_yapmaz(self) -> None:
        self.assertEqual(ekip_kos.ana_it(self.lap), "")

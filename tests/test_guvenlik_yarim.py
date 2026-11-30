"""MOT-BAS-38c: yarım proje zincirinde güvenlik taraması adımı (`yh guvenlik tara --tur`)."""

from __future__ import annotations

import contextlib
import io
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import guvenlik, islem, yarim, yarim_hepsi, zincir
from yolharitasi.cli import main

# Sahte gizli değerler parça parça kurulur: bu test dosyası taranınca kendisi bulgu vermesin.
AWS = "AKIA" + "Q7ZP" * 4
PAROLA = "h7Kq" + "Zp2Lw9xR"
ADIM = "MOT-BAS-38c"


class GuvenlikYarimTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        p = mock.patch.object(guvenlik, "_bul", return_value="")  # makinede kurulu dış araç sonucu değiştirmesin (38b)
        p.start()
        self.addCleanup(p.stop)
        self.dugum = yarim.kurulum_dugumu(self.ayar)

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def kos(self, *arg: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue(), err.getvalue()

    def adim_maddesi(self):  # type: ignore[no-untyped-def]
        ust = self.harita().madde(self.dugum)
        return next(c for c in ust.cocuklar if c.deger("asama") == ADIM.lower())

    def test_sirada_arac_denetiminden_sonra_bosluktan_once(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        i = kodlar.index(ADIM)
        self.assertEqual(kodlar[i - 1], "MOT-BAS-26e")
        self.assertEqual(kodlar[i + 1], "MOT-BAS-2e")
        self.assertEqual(dict((k, c) for k, c, _ in yarim.SIRA)[ADIM], "yh guvenlik tara --tur --dugum <ID>")
        self.assertNotIn(ADIM, yarim_hepsi.KAYITSIZ, "adım zincire yazılır")

    def test_kurulum_adim_maddesini_acar(self) -> None:
        m = self.adim_maddesi()
        self.assertEqual(m.deger("hat"), "yarim")
        self.assertIn("yh guvenlik tara --tur --dugum", m.deger("kabul"))

    def test_temiz_projede_kayit_yazilir_aciklar_adim_maddesine(self) -> None:
        self.yaz("app/vt.py", 'def al(uid):\n    return f"SELECT * FROM users WHERE id = {uid}"\n')
        kod, cikti, hata = self.kos("guvenlik", "tara", "--tur", "--dugum", self.dugum)
        self.assertEqual(kod, 0, hata)
        self.assertIn("Güvenlik taraması: 1 açık", cikti)
        kayit = zincir.oku(self.ayar)["adimlar"][ADIM]
        self.assertFalse(kayit["bayat"])
        self.assertIn("açık kayıt 1, kritik 0", kayit["cikti"])
        h = self.harita()
        aid = self.adim_maddesi().id
        self.assertTrue(all(s.madde == aid for s in h.sorunlar.values() if s.tur == "guvenlik"), "açık adım maddesine bağlı")
        self.assertNotEqual(h.etkin(h.madde(aid)), "!", "kritik değil: iş sürer")

    def test_yeniden_tarama_imzayi_degistirmez_sonrasi_bayatlamaz(self) -> None:
        self.yaz("app/vt.py", 'def al(uid):\n    return f"SELECT * FROM users WHERE id = {uid}"\n')
        self.assertEqual(self.kos("guvenlik", "tara", "--tur")[0], 0, "düğümsüz: kurulum düğümü")
        zincir.kaydet(self.ayar, "MOT-BAS-2e", "bosluk", "boşluk çıktısı")
        imza = zincir.oku(self.ayar)["adimlar"][ADIM]["imza"]
        self.assertEqual(self.kos("guvenlik", "tara", "--tur")[0], 0)
        v = zincir.oku(self.ayar)["adimlar"]
        self.assertEqual(v[ADIM]["imza"], imza, "zaten kayıtlı açık: durum aynı, imza aynı")
        self.assertFalse(v["MOT-BAS-2e"]["bayat"])
        self.assertEqual(len([s for s in self.harita().sorunlar.values() if s.tur == "guvenlik"]), 1, "kayıt çoğalmaz")

    def test_kritik_acik_kayit_yazmaz_madde_durur_kapaninca_surer(self) -> None:
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\n')
        kod, cikti, hata = self.kos("guvenlik", "tara", "--tur", "--dugum", self.dugum)
        self.assertEqual(kod, 2)
        self.assertIn("kritik güvenlik açığı 1", hata)
        self.assertIn("yh yarim --hepsi", hata)
        self.assertNotIn(ADIM, zincir.oku(self.ayar)["adimlar"], "kritik açıkken adım kaydolmaz")
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(self.adim_maddesi().id)), "!", "adım maddesi durur")
        metin = cikti + hata + "\n".join(s.yol.read_text(encoding="utf-8") for s in h.sorunlar.values())
        self.assertNotIn(AWS, metin, "gizli değer kayda yazılmaz")
        # düzelt + çözümü bitir: aynı komut kalan yerden sürer
        self.yaz("app/ayar.py", 'import os\nAWS_ID = os.environ["AWS_ID"]\n')
        s = next(s for s in h.sorunlar.values() if s.tur == "guvenlik" and s.ciddiyet == "kritik")
        self.assertTrue(s.cozum, "kritik açık P0 çözüm maddesi açar")
        islem.bitti(self.ayar, s.cozum, "dosya: app/ayar.py")
        self.assertEqual(self.harita().sorunlar[s.id].durum, "kapali", "çözüm bitince açık kapanır")
        kod, cikti, hata = self.kos("guvenlik", "tara", "--tur", "--dugum", self.dugum)
        self.assertEqual(kod, 0, hata)
        self.assertIn(ADIM, zincir.oku(self.ayar)["adimlar"])

    def test_hepsi_kritik_acikta_bu_adimda_durur(self) -> None:
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\n')
        komutlar = {
            tuple(yarim_hepsi.argv(c, self.dugum, str(self.ayar.kok))): k for k, c, _ in yarim.SIRA if k != ADIM
        }

        def kos_(arg: list[str]) -> int:
            kod = komutlar.get(tuple(arg))
            if kod is None:  # güvenlik adımı gerçek komutla
                return main(["--kok", str(self.kok), *arg])
            if kod not in yarim_hepsi.KAYITSIZ:
                zincir.kaydet(self.ayar, kod, " ".join(arg), f"çıktı {kod}")
            return 0

        s = yarim_hepsi.yurut(self.ayar, kos_)
        self.assertIsNotNone(s.takilan)
        assert s.takilan is not None
        self.assertEqual(s.takilan.kod, ADIM)
        self.assertIn("kritik güvenlik açığı", s.takilan.not_)
        self.assertNotIn("MOT-BAS-2e", zincir.oku(self.ayar)["adimlar"], "sonraki adım koşmaz")

    def test_tur_kuru_birlikte_reddedilir(self) -> None:
        kod, _, hata = self.kos("guvenlik", "tara", "--tur", "--kuru")
        self.assertEqual(kod, 2)
        self.assertIn("--kuru", hata)

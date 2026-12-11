"""EKO-CKR-3a: görev dağıtım kuralı — makine uygunluğu, ortak dosya ön denetimi, bağımlılık, faz, entegrasyon.
EKO-CKR-3b: proje geçiş kartı. EKO-VRZ-6a: çapraz proje sorun doğrulaması."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from unittest import mock

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import cli, ekip, fikir, olay, sira
from yolharitasi.ayar import yukle
from yolharitasi.bicim import Madde
from yolharitasi.eko import katalog, kaynak, koordinator
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine


class KoordTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ad = mock.patch("yolharitasi.ekip.makine_adi", return_value="burasi")
        ad.start()
        self.addCleanup(ad.stop)
        self.rol = ""
        rol = mock.patch("yolharitasi.ekip.makine_rolu", side_effect=lambda kok: self.rol)
        rol.start()
        self.addCleanup(rol.stop)

    def ilk(self) -> Madde:
        m = koordinator.dagit(self.ayar, self.harita(), uzaklar={}).madde
        assert m is not None
        return m

    def alan_ekle(self, m: Madde, satir: str) -> None:
        yol = m.alan.yol
        satirlar = yol.read_text(encoding="utf-8").split("\n")
        i = next(n for n, s in enumerate(satirlar) if s.rstrip().endswith(f"^{m.id}"))
        girinti = " " * (len(satirlar[i]) - len(satirlar[i].lstrip()) + 2)
        satirlar.insert(i + 1, f"{girinti}- {satir}")
        yol.write_text("\n".join(satirlar), encoding="utf-8", newline="\n")

    def yetenek_ayari(self, deger: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8") + f"\n[kos.makine.burasi]\nyetenek = {deger}\n",
            encoding="utf-8",
            newline="\n",
        )

    def test_dagitilan_is_hazir_ve_yeni(self) -> None:
        h = self.harita()
        m = self.ilk()
        self.assertEqual(m.kutu, " ")
        self.assertIsNone(sira.bekleme_nedeni(h, h.madde(m.id), otomatik=True))

    def test_bagimliligi_bitmemis_is_engelli(self) -> None:
        h = self.harita()
        bekleyen = next(
            m for m in h.maddeler.values()
            if m.yaprak and (sira.bekleme_nedeni(h, m, otomatik=True) or "").startswith("bekliyor:")
        )
        self.assertIn("bekliyor", koordinator.engel(self.ayar, h, bekleyen, uzaklar={}) or "")

    def test_yetenek_eksikse_siradaki_uygun_is(self) -> None:
        m = self.ilk()
        self.alan_ekle(m, "gerek:: gpu")
        self.yetenek_ayari('["blender"]')
        d = koordinator.dagit(self.ayar, self.harita(), uzaklar={})
        self.assertNotEqual(d.madde.id if d.madde else "", m.id)
        self.assertIn("gerek:: gpu", dict(d.elenen)[m.kod])

    def test_yetenek_burada_uzakta_ya_da_bilinmiyorsa_elenmez(self) -> None:
        m = self.ilk()
        self.alan_ekle(m, "gerek:: gpu")
        self.assertEqual(self.ilk().id, m.id)  # yetenek ayarı yok: bilinmiyor
        self.yetenek_ayari('["blender"]')
        uzaklar = {"u": Makine(ad="u", ssh="x", kok="y", yetenek=("GPU",))}
        h = self.harita()
        self.assertIsNone(koordinator.makine_engeli(self.ayar, h.madde(m.id), uzaklar))
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8").replace('["blender"]', '["gpu"]'), encoding="utf-8", newline="\n")
        self.assertEqual(self.ilk().id, m.id)

    def test_rol_siniri(self) -> None:
        m = self.ilk()
        self.alan_ekle(m, "makine:: ana")
        self.rol = "uye"
        d = koordinator.dagit(self.ayar, self.harita(), uzaklar={})
        self.assertIn("makine:: ana", dict(d.elenen)[m.kod])

    def test_ortak_dosya_ve_uzak_sahiplik(self) -> None:
        m = self.ilk()
        s = ekip.Sahiplik(m.id.lower(), "oteki", "2999-01-01T00:00:00+00:00", "d", "0" * 40)
        d = koordinator.dagit(self.ayar, self.harita(), sahiplikler=[s], uzaklar={})
        self.assertNotEqual(d.madde.id if d.madde else "", m.id)
        self.assertIn("başka makinede", dict(d.elenen)[m.kod])

    def test_faz_tercihi_ve_obur_fazdan_is(self) -> None:
        h = self.harita()
        hazir = [m for m in sira.sirala(h, otomatik=True) if m.yaprak and m.kutu == " "]
        ilk_faz = h.not_kategori_kodu(hazir[0].alan)
        diger = next(m for m in hazir if h.not_kategori_kodu(m.alan) != ilk_faz)
        d = koordinator.dagit(self.ayar, h, faz=h.not_kategori_kodu(diger.alan).lower(), uzaklar={})
        assert d.madde is not None
        self.assertEqual(d.madde.id, diger.id)
        self.assertFalse(d.faz_disi)
        d = koordinator.dagit(self.ayar, h, faz="YOK", uzaklar={})
        assert d.madde is not None
        self.assertEqual(d.madde.id, hazir[0].id)
        self.assertTrue(d.faz_disi)

    def test_arbiter_goruntusu_girdiye_ve_nabza_girer(self) -> None:
        olcum = kaynak.Kaynak(True, durum={"vram": 4096, "commit": 8192})
        ilk = self.ilk()
        with mock.patch("yolharitasi.eko.kaynak.oku", return_value=olcum):
            d = koordinator.dagit(self.ayar, self.harita(), uzaklar={})
            self.assertEqual(koordinator.nabiz_kaynagi(self.ayar), {"vram": 4096, "commit": 8192})
        self.assertEqual(d.kaynak, olcum)
        assert d.madde is not None
        self.assertEqual(d.madde.id, ilk.id)  # görüntü dağıtım kuralını değiştirmez

    def test_arbiter_yoksa_nabza_bir_sey_girmez(self) -> None:
        d = koordinator.dagit(self.ayar, self.harita(), uzaklar={})
        assert d.madde is not None and d.kaynak is not None
        self.assertFalse(d.kaynak.var)
        self.assertEqual(koordinator.nabiz_kaynagi(self.ayar), {})

    def test_entegrasyon_yalniz_ana(self) -> None:
        for rol, beklenen in (("ana", True), ("", True), ("uye", False)):
            self.rol = rol
            self.assertEqual(koordinator.entegrator_mu(self.ayar), beklenen, rol)


class DogrulamaTesti(KasaTesti):
    """EKO-VRZ-6a: tek sorun, etkilenen projelerde doğrulama görevi, test + commit kanıtı, birlikte kapanış."""

    def setUp(self) -> None:
        super().setUp()
        self.diger = ornek.kur(self._gecici / "oteki")
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8") + '\n[[motor]]\nad = "Oteki"\nkok = "../oteki"\n',
            encoding="utf-8",
            newline="\n",
        )
        self.kayit = self.ayar.harita / "eko" / "sorunlar.toml"
        self.kayit.parent.mkdir(parents=True, exist_ok=True)
        self.kayit.write_text(
            f'bicim = 1\n\n[[proje]]\nad = "{self.ayar.ad}"\n\n[[proje]]\nad = "Oteki"\n'
            f'\n[[sorun]]\nid = "S-1"\nbaslik = "ortak hata"\nproje = "Oteki"\ndurum = "açık"\n',
            encoding="utf-8",
            newline="\n",
        )

    def gorev_ekle(self, kok: Path, kutu: str, kanit: str) -> None:
        h = Harita.yukle(yukle(kok))
        m = next(m for m in h.maddeler.values() if m.yaprak and m.kutu == " ")
        satirlar = m.alan.yol.read_text(encoding="utf-8").split("\n")
        i = next(n for n, s in enumerate(satirlar) if s.rstrip().endswith(f"^{m.id}"))
        satirlar[i] = satirlar[i].replace("[ ]", f"[{kutu}]").replace(m.baslik, f"[S-1] {m.baslik}")
        girinti = " " * (len(satirlar[i]) - len(satirlar[i].lstrip()) + 2)
        if kanit:
            satirlar.insert(i + 1, f"{girinti}- kanit:: {kanit}")
        m.alan.yol.write_text("\n".join(satirlar), encoding="utf-8", newline="\n")

    def durumlar(self) -> dict[str, str]:
        return {p["proje"]: p["durum"] for p in koordinator.dogrulama_verisi(self.ayar, "S-1")["projeler"]}

    def test_gorev_yoksa_komut_onerir_ve_kapanmaz(self) -> None:
        v = koordinator.dogrulama_verisi(self.ayar, "S-1")
        self.assertEqual([p["komut"] for p in v["projeler"]], ['yh fikir "[S-1] ortak hata" --motor "Oteki"'])
        self.assertFalse(v["kapanabilir"])
        once = self.kayit.read_bytes()
        with self.assertRaisesRegex(YhHata, r"Oteki \(görev yok\)"):
            koordinator.sorun_kapat(self.ayar, "S-1")
        self.assertEqual(self.kayit.read_bytes(), once)

    def test_acik_is_ve_yerlesmemis_fikir_acik_sayilir(self) -> None:
        fikir.ac(yukle(self.diger), "[S-1] ortak hata")
        self.assertEqual(self.durumlar(), {"Oteki": "açık"})

    def test_commit_ya_da_test_eksikse_kanitsiz(self) -> None:
        self.gorev_ekle(self.diger, "x", "test 3/3")
        p = koordinator.dogrulama_verisi(self.ayar, "S-1")["projeler"][0]
        self.assertEqual(p["durum"], "kanıtsız")
        self.assertIn("commit yok", p["ayrinti"])

    def test_test_ve_commit_kanitiyla_birlikte_kapanir(self) -> None:
        self.gorev_ekle(self.diger, "x", "commit abc1234 · test 3/3")
        with mock.patch("yolharitasi.kanit.commit_var", return_value=True):
            self.assertEqual(self.durumlar(), {"Oteki": "doğrulandı"})
            once = {p: p.read_bytes() for p in self.diger.rglob("*") if p.is_file()}
            self.assertTrue(koordinator.sorun_kapat(self.ayar, "S-1")["kapali"])
        self.assertIn('durum = "kapandı"', self.kayit.read_text(encoding="utf-8"))
        self.assertTrue(koordinator.dogrulama_verisi(self.ayar, "S-1")["kapali"])
        self.assertEqual(once, {p: p.read_bytes() for p in self.diger.rglob("*") if p.is_file()})

    def test_bir_proje_eksikse_hicbiri_kapanmaz(self) -> None:
        metin = self.kayit.read_text(encoding="utf-8")
        self.kayit.write_text(
            metin.replace('ad = "Oteki"\n', f'ad = "Oteki"\nust = "{self.ayar.ad}"\n'), encoding="utf-8", newline="\n"
        )
        self.gorev_ekle(self.diger, "x", "commit abc1234 · test 3/3")
        with mock.patch("yolharitasi.kanit.commit_var", return_value=True):
            self.assertEqual(self.durumlar(), {"Oteki": "doğrulandı", self.ayar.ad: "görev yok"})
            with self.assertRaisesRegex(YhHata, "görev yok"):
                koordinator.sorun_kapat(self.ayar, "S-1")

    def komut(self, *argv: str) -> tuple[int, str, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), "eko", "dogrula", *argv])
        return kod, cikti.getvalue(), hata.getvalue()

    def test_komut_durumu_gosterir_ve_yazmaz(self) -> None:
        once = self.kayit.read_bytes()
        kod, cikti, _ = self.komut("S-1")
        self.assertEqual(kod, 0)
        self.assertIn("S-1 · ortak hata · açık", cikti)
        self.assertIn("- Oteki: görev yok", cikti)
        self.assertIn('yh fikir "[S-1] ortak hata" --motor "Oteki"', cikti)
        self.assertIn("kapanamaz", cikti)
        self.assertFalse(json.loads(self.komut("S-1", "--json")[1])["kapanabilir"])
        self.assertEqual(self.kayit.read_bytes(), once)

    def test_komut_eksik_projede_kapatmaz(self) -> None:
        once = self.kayit.read_bytes()
        kod, _, hata = self.komut("S-1", "kapat")
        self.assertNotEqual(kod, 0)
        self.assertIn("Oteki (görev yok)", hata)
        self.assertEqual(self.kayit.read_bytes(), once)

    def test_komut_dogrulaninca_kapatir(self) -> None:
        self.gorev_ekle(self.diger, "x", "commit abc1234 · test 3/3")
        with mock.patch("yolharitasi.kanit.commit_var", return_value=True):
            self.assertIn("yh eko dogrula S-1 kapat", self.komut("S-1")[1])
            kod, cikti, _ = self.komut("S-1", "kapat")
        self.assertEqual(kod, 0)
        self.assertIn("S-1 · ortak hata · kapandı", cikti)
        self.assertIn('durum = "kapandı"', self.kayit.read_text(encoding="utf-8"))

    def test_komut_eksik_ya_da_yanlis_arguman(self) -> None:
        for argv in ((), ("S-1", "sil")):
            kod, _, hata = self.komut(*argv)
            self.assertNotEqual(kod, 0)
            self.assertIn("yh eko dogrula <sorun> [kapat]", hata)

    def test_bilinmeyen_sorun(self) -> None:
        with self.assertRaisesRegex(YhHata, "bilinmeyen düğüm"):
            koordinator.dogrulama_verisi(self.ayar, "S-9")


class GecisKartiTesti(KasaTesti):
    def motor_ekle(self, ad: str, kok: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8") + f'\n[[motor]]\nad = "{ad}"\nkok = "{kok}"\ntakma = ["m"]\n',
            encoding="utf-8",
            newline="\n",
        )

    def kos(self, *argv: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "eko", "gec", *argv]), 0)
        return cikti.getvalue()

    def test_bu_projenin_karti_bolumleri_ve_sinir(self) -> None:
        kart = koordinator.gecis_karti(koordinator.gecis_verisi(self.ayar))
        for baslik in ("Son durum", "Açık işler", "Son kararlar", "Bağlı dosyalar", "Bağlı projeler", "Son test"):
            self.assertIn(f"\n{baslik}\n", kart)
        self.assertIn("- kayıt yok", kart)
        self.assertLessEqual(len(kart.split("\n")), koordinator.KART_SINIR)

    def test_kayitli_motora_ad_ve_takma_ile_gecis_salt_okur(self) -> None:
        diger = ornek.kur(self._gecici / "öteki")
        olay.yaz(yukle(diger).durum_dizini, "kos_tam_takim", sonuc="geçti", sha="abc1234", test=12, basarisiz=0)
        self.motor_ekle("Oteki", "../öteki")
        once = {p: p.read_bytes() for p in diger.rglob("*") if p.is_file()}
        v = koordinator.gecis_verisi(self.ayar, "OTEKI")
        self.assertEqual(koordinator.gecis_verisi(self.ayar, "m")["ad"], "Oteki")
        self.assertIn("geçti · 12 test, 0 başarısız · abc1234", koordinator.gecis_karti(v))
        self.assertIn(f"{self.ayar.ad} (buradan kayıtlı)", v["projeler"])
        self.assertEqual(once, {p: p.read_bytes() for p in diger.rglob("*") if p.is_file()})

    def test_ortak_etiketli_proje_ve_aciklama(self) -> None:
        dizin = self.ayar.harita / "eko"
        katalog.proje_ekle(dizin, {"ad": self.ayar.ad, "aciklama": "ana iş", "etiketler": ["web"]})
        katalog.proje_ekle(dizin, {"ad": "Komşu", "etiketler": ["web"]})
        v = koordinator.gecis_verisi(self.ayar)
        self.assertEqual(v["aciklama"], "ana iş")
        self.assertIn("Komşu (ortak etiket: web)", v["projeler"])

    def test_uzun_veri_altmis_satiri_asmaz(self) -> None:
        v = koordinator.gecis_verisi(self.ayar)
        v["dosyalar"] = [f"d{i}" * 200 for i in range(100)]
        satirlar = koordinator.gecis_karti(v).split("\n")
        self.assertEqual(len(satirlar), koordinator.KART_SINIR)
        self.assertTrue(all(len(x) <= koordinator.SATIR_SINIR for x in satirlar))

    def test_bilinmeyen_ve_klasoru_olmayan_proje(self) -> None:
        with self.assertRaisesRegex(YhHata, "yolu bilinmiyor"):
            koordinator.gecis_verisi(self.ayar, "yok")
        self.motor_ekle("Kayip", "../yok")
        with self.assertRaisesRegex(YhHata, "yh kurulu değil"):
            koordinator.gecis_verisi(self.ayar, "Kayip")

    def test_komut_metin_ve_json(self) -> None:
        self.assertIn("Proje geçiş kartı", self.kos())
        self.assertEqual(json.loads(self.kos("--json"))["ad"], self.ayar.ad)

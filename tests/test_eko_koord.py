"""EKO-CKR-3a: görev dağıtım kuralı — makine uygunluğu, ortak dosya ön denetimi, bağımlılık, faz, entegrasyon."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ekip, sira
from yolharitasi.bicim import Madde
from yolharitasi.eko import koordinator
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

    def test_entegrasyon_yalniz_ana(self) -> None:
        for rol, beklenen in (("ana", True), ("", True), ("uye", False)):
            self.rol = rol
            self.assertEqual(koordinator.entegrator_mu(self.ayar), beklenen, rol)

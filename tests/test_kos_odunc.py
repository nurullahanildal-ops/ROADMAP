"""MOT-KOS-132: kapsamında alınabilir iş kalmayan makine (`[kos.makine.<ad>] bosta_hepsi`) başka alandan ödünç iş alır."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from tests.test_ekip_kos import EkipKurulum, git, paket_kodu
from yolharitasi import ekip, kos, olay, sira
from yolharitasi.harita import Harita

NOT = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md"


class OduncTesti(EkipKurulum):
    """Laptop kapsamı GUV: örnek kasada GUV'un tek maddesi kişi kapısında, yani kapsamda alınabilir iş yok."""

    def ayarla(self, yalniz: str = "GUV", bosta: bool = True, not_ek: tuple[str, str] | None = None) -> None:
        toml = self.kok / ".yolharitasi.toml"
        ek = f'\n[kos.makine.laptop]\nyalniz = ["{yalniz}"]\n' + ("bosta_hepsi = true\n" if bosta else "")
        toml.write_text(toml.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")
        if not_ek:
            yol = self.kok / NOT
            metin = yol.read_text(encoding="utf-8")
            self.assertIn(not_ek[0], metin)
            yol.write_text(metin.replace(*not_ek), encoding="utf-8", newline="\n")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "ayar")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "origin", "main")
        sira._makine_ad.cache_clear()

    def odunc_olaylari(self) -> list[str]:
        return [str(k["id"]) for k in olay.oku(self.lap.durum_dizini) if k.get("olay") == "kos_odunc"]

    def test_kapsam_bosken_baska_alandan_alir(self) -> None:
        self.ayarla()
        kod = paket_kodu(kos.sonraki(self.lap))
        self.assertFalse(kod.startswith("GUV"))
        self.assertEqual(self.odunc_olaylari(), [kod.lower()])
        self.assertEqual(self.sahipler(), {kod.lower(): "laptop"})
        self.assertEqual(Harita.yukle(self.lap).madde(kod).kutu, "/")
        self.assertIn(f"ödünç iş: {kod}", kos.durum_satiri(self.lap))
        self.assertIn(f"ödünç iş: {kod}", kos.durum_metni(self.lap))

    def test_baslamis_odunc_is_geri_birakilmaz(self) -> None:
        self.ayarla()
        kod = paket_kodu(kos.sonraki(self.lap))
        git(self.laptop, "add", "-A")
        git(self.laptop, "commit", "--quiet", "-m", "ara")
        self.assertEqual(paket_kodu(kos.sonraki(self.lap)), kod)
        self.assertFalse([k for k in olay.oku(self.lap.durum_dizini) if k.get("olay") == "kos_geri_birakildi"])

    def test_makine_ana_maddeyi_almaz(self) -> None:
        self.ayarla(not_ek=("^be-ses-2\n", "^be-ses-2\n  - makine:: ana\n"))
        kod = paket_kodu(kos.sonraki(self.lap))
        self.assertEqual(kod, "UI-AJN-2b")

    def test_yalniz_makine_ana_kalirsa_durur(self) -> None:
        self.ayarla(not_ek=("^be-ses-2\n", "^be-ses-2\n  - makine:: ana\n"))
        ekip.al(self.kok, "ui-ajn-2b", "main")
        p = kos.sonraki(self.lap)
        self.assertTrue(p.startswith("DUR "), p)
        self.assertEqual(self.odunc_olaylari(), [])

    def test_baska_makinenin_isi_odunc_alinmaz(self) -> None:
        self.ayarla()
        ana = paket_kodu(kos.sonraki(self.ayar))
        self.assertNotEqual(paket_kodu(kos.sonraki(self.lap)), ana)

    def test_kapsamda_is_varken_disaridan_almaz(self) -> None:
        self.assertEqual(paket_kodu(kos.sonraki(self.ayar, baslat=False)), "BE-SES-2")  # bütün projede sıranın başı
        self.ayarla(yalniz="UI")
        self.assertEqual(paket_kodu(kos.sonraki(self.lap)), "UI-AJN-2b")
        self.assertEqual(self.odunc_olaylari(), [])
        self.assertNotIn("ödünç", kos.durum_satiri(self.lap))

    def test_ayar_yoksa_eski_davranis(self) -> None:
        self.ayarla(bosta=False)
        p = kos.sonraki(self.lap)
        self.assertTrue(p.startswith("DUR "), p)
        self.assertEqual(self.odunc_olaylari(), [])
        self.assertEqual(self.sahipler(), {})

    def test_bakis_olay_yazmaz(self) -> None:
        self.ayarla()
        paket_kodu(kos.sonraki(self.lap, baslat=False))
        self.assertEqual(self.odunc_olaylari(), [])

    def test_ssh_isteyen_is_gozetimsiz_odunc_alinmaz(self) -> None:
        self.ayarla(not_ek=("^be-ses-2\n", "^be-ses-2\n  - kabul:: ssh gerekir\n"))
        self.assertEqual(paket_kodu(kos.sonraki(self.lap, gozetimsiz=True)), "UI-AJN-2b")

    def test_askiya_al_uyede_soru_yazmaz(self) -> None:
        self.ayarla()
        once = {p: p.read_bytes() for p in Path(self.laptop, "yol-haritasi").rglob("*.md")}
        with sira.genis_kapsam():
            self.assertEqual(kos.askiya_al(self.lap), [])
        self.assertEqual({p: p.read_bytes() for p in Path(self.laptop, "yol-haritasi").rglob("*.md")}, once)
        kos.sonraki(self.lap)
        h = Harita.yukle(self.lap)
        self.assertEqual([m.kod for m in h.maddeler.values() if m.kutu == "?"], ["UI-AJN-2a"])

    def test_genis_kapsam_blokla_biter(self) -> None:
        self.ayarla(bosta=False)
        h = Harita.yukle(self.lap)
        m = h.madde("be-ses-2")
        with mock.patch.object(sira, "_makine_ad", return_value="laptop"):
            with sira.genis_kapsam():
                self.assertIsNone(sira.kapsam_disi(h, m))
            self.assertIn("kapsam dışı", sira.kapsam_disi(h, m) or "")

"""Kişi isteği 2026-12-10 ("koşu durmasın"): iki makinede koşu engelde durmaz, boşta kör beklemez, panel uzun işte
sessiz kalmaz; maddeler ekip merkezinden (GitHub) gelir, masaüstüne ait faz laptopa gitmez."""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_ekip_kos import EkipKurulum, git, paket_kodu
from yolharitasi import birlesim_surucu, duraklat, ekip, hazirla, kos, olay, sahiplik, sira
from yolharitasi.ayar import Ayar
from yolharitasi.bicim import Madde
from yolharitasi.harita import Harita

FAZ_NOTU = """---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-FZT
kilometre: "[[FAZ 6 C diski ve fiziksel düzen]]"
---
# Faz testi

- [ ] **1** Faz 6 işi [id:: ui-fzt-1] ^ui-fzt-1
- [ ] **2** Kendi kilometresi başka [id:: ui-fzt-2] ^ui-fzt-2
  - kilometre:: [[FAZ 60 Başka]]
"""


def hazir_madde(h: Harita) -> Madde:
    for m in h.maddeler.values():
        if m.yaprak and m.kutu == " " and sira.bekleme_nedeni(h, m, otomatik=True) is None:
            return m
    raise AssertionError("örnek kasada hazır madde yok")


def olaylar(ayar: Ayar, ad: str) -> list[dict[str, object]]:
    yol = ayar.durum_dizini / "olaylar.jsonl"
    if not yol.is_file():
        return []
    sonuc = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        k = json.loads(s)
        if k.get("olay") == ad:
            sonuc.append(k)
    return sonuc


class MakineFazTesti(KasaTesti):
    def test_faz_onekine_bagli_madde_anaya_kalir(self) -> None:
        (self.kok / "yol-haritasi" / "alanlar" / "UI-UX" / "Faz testi.md").write_text(FAZ_NOTU, encoding="utf-8")
        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["makine_faz"] = {"FAZ 6": "ana"}
        h = Harita.yukle(ayar)
        self.assertEqual(sahiplik._makine_siniri(h.madde("ui-fzt-1"), ayar), "ana")
        # "FAZ 60" FAZ 6 öneki değil; madde kendi kilometre::'siyle notun fazından çıkar
        self.assertIsNone(sahiplik._makine_siniri(h.madde("ui-fzt-2"), ayar))
        ayar.ham["kos"]["makine_faz"] = {}
        self.assertIsNone(sahiplik._makine_siniri(h.madde("ui-fzt-1"), ayar))


class DuraklatilanSecilmezTesti(KasaTesti):
    def test_duraklatilan_madde_devam_edene_dek_beklemede(self) -> None:
        ayar = self.ayar
        m = hazir_madde(Harita.yukle(ayar))
        duraklat.duraklat(ayar, m.kod)
        h = Harita.yukle(ayar)
        self.assertEqual(sira.bekleme_nedeni(h, h.madde(m.id), otomatik=True), f"bekliyor: duraklatıldı (yh devam {m.kod})")
        self.assertIn("duraklatıldı", kos.bekleme_ozeti(h))
        duraklat.devam(ayar, m.kod)
        h = Harita.yukle(ayar)
        self.assertIsNone(sira.bekleme_nedeni(h, h.madde(m.id), otomatik=True))


class UyanikBekleyisTesti(KasaTesti):
    def test_uyandirici_olay_ve_not_degisikligini_gorur(self) -> None:
        ayar = self.ayar
        u = kos.Uyandirici(ayar)
        self.assertEqual(u.degisti(), "")
        olay.yaz(ayar.durum_dizini, "kos_adim")  # sürücünün kendi kaydı uyandırmaz
        self.assertEqual(u.degisti(), "")
        olay.yaz(ayar.durum_dizini, "cevap", id="x")
        self.assertEqual(u.degisti(), "olay")
        self.assertEqual(u.degisti(), "")
        notu = next((ayar.harita / "alanlar").rglob("*.md"))
        st = notu.stat()
        os.utime(notu, (st.st_atime, st.st_mtime + 30))  # kişi Obsidian'da kutu işaretledi
        self.assertEqual(u.degisti(), "not")

    def test_uyku_adim_adim_ve_degisiklikte_erken_doner(self) -> None:
        ayar = self.ayar
        uyunan: list[float] = []
        kos.uyanik_uyku(ayar, uyunan.append, adim=15)(40)
        self.assertEqual(uyunan, [15, 15, 10])

        uyunan.clear()

        def cevap_gelir(sn: float) -> None:
            uyunan.append(sn)
            olay.yaz(ayar.durum_dizini, "cevap", id="x")

        kos.uyanik_uyku(ayar, cevap_gelir, adim=15)(300)
        self.assertEqual(uyunan, [15])
        self.assertEqual([k.get("neden") for k in olaylar(ayar, "kos_uyandi")], ["olay"])

        uyunan.clear()
        kos.uyanik_uyku(ayar, uyunan.append, dur=lambda: True, adim=15)(300)
        self.assertEqual(uyunan, [15])


class NabizTesti(KasaTesti):
    def test_nabiz_yalniz_bu_surucunun_kaydina(self) -> None:
        ayar = self.ayar
        kos._canli_kaydet(ayar, {"surucu": {"pid": os.getpid()}, "yuvalar": {"1": {"kod": "A-1"}}}, 1.0)
        kos.canli_nabiz(ayar, etkinlik="komut sürüyor: python -m unittest", saat=lambda: 50.0)
        kos.canli_nabiz(ayar, k=1, saat=lambda: 60.0)
        v = kos.canli_oku(ayar)
        s, y = v["surucu"], v["yuvalar"]
        assert isinstance(s, dict) and isinstance(y, dict)
        self.assertEqual((s["nabiz"], s["etkinlik"]), (50.0, "komut sürüyor: python -m unittest"))
        self.assertEqual(y["1"]["nabiz"], 60.0)
        kos._canli_kaydet(ayar, {"surucu": {"pid": os.getpid() + 1}}, 1.0)  # başka sürücünün kaydı
        kos.canli_nabiz(ayar, saat=lambda: 70.0)
        s = kos.canli_oku(ayar)["surucu"]
        assert isinstance(s, dict)
        self.assertNotIn("nabiz", s)


class IhlalAtlaTesti(KasaTesti):
    def test_git_ihlali_maddeyi_engelle_kapatir_kosu_surer(self) -> None:
        ayar = self.ayar
        m = hazir_madde(Harita.yukle(ayar))
        kos.ihlal_atla(ayar, m, "HEAD değişti")
        self.assertEqual(Harita.yukle(ayar).madde(m.id).kutu, "!")
        self.assertEqual([k.get("id") for k in olaylar(ayar, "kos_engel_atla")], [m.id])


class TeshisYapilmisAtlanirTesti(KasaTesti):
    def test_teshisi_yapilmis_madde_engel_olur_sira_surer(self) -> None:
        ayar = self.ayar
        ilk = paket_kodu(kos.sonraki(ayar, baslat=False))
        ilk_id = Harita.yukle(ayar).madde(ilk).id
        gercek_deneme, gercek_teshis = kos.denemeler, kos.teshis_durumu
        with mock.patch.object(kos, "denemeler", lambda a, i: 99 if i == ilk_id else gercek_deneme(a, i)), \
                mock.patch.object(kos, "teshis_durumu",
                                  lambda a, i: ("yapildi", True) if i == ilk_id else gercek_teshis(a, i)):
            sonraki = paket_kodu(kos.sonraki(ayar))
        self.assertNotEqual(sonraki, ilk)
        self.assertEqual(Harita.yukle(ayar).madde(ilk_id).kutu, "!")
        self.assertEqual([k.get("id") for k in olaylar(ayar, "kos_engel_atla")], [ilk_id])

    def test_bakista_eski_dur_kalir(self) -> None:
        ayar = self.ayar
        ilk_id = Harita.yukle(ayar).madde(paket_kodu(kos.sonraki(ayar, baslat=False))).id
        with mock.patch.object(kos, "denemeler", lambda a, i: 99), \
                mock.patch.object(kos, "teshis_durumu", lambda a, i: ("yapildi", True)):
            p = kos.sonraki(ayar, baslat=False)
        self.assertTrue(p.startswith("DUR") and "deneme kapanmadı" in p, p)
        self.assertNotEqual(Harita.yukle(ayar).madde(ilk_id).kutu, "!")


class BirlesimTercihTesti(unittest.TestCase):
    ATA = ("- [ ] **1** A [id:: x-1] ^x-1\n  - not:: a\n"
           "- [ ] **2** B [id:: x-2] ^x-2\n  - not:: a\n")
    BIZ = ATA.replace("not:: a", "not:: ana")
    ONLAR = ATA.replace("not:: a", "not:: dal")

    def test_tercihsiz_cakisir(self) -> None:
        with mock.patch.dict(os.environ, {"YH_BIRLESIM_ANA": "", "YH_BIRLESIM_DAL_MADDE": ""}), \
                self.assertRaises(birlesim_surucu.Cakisma):
            birlesim_surucu.birim_birlestir(self.ATA, self.BIZ, self.ONLAR)

    def test_dal_kendi_maddesinde_ana_otekilerde_kazanir(self) -> None:
        with mock.patch.dict(os.environ, {"YH_BIRLESIM_ANA": "biz", "YH_BIRLESIM_DAL_MADDE": "X-2"}):
            sonuc = birlesim_surucu.birim_birlestir(self.ATA, self.BIZ, self.ONLAR)
        self.assertEqual(sonuc, "- [ ] **1** A [id:: x-1] ^x-1\n  - not:: ana\n- [ ] **2** B [id:: x-2] ^x-2\n  - not:: dal\n")

    def test_cok_degerli_anahtar_cakismaz(self) -> None:
        ata = "- [?] **1** Soru [id:: x-1] ^x-1\n  - secenek:: A\n  - secenek:: B\n"
        biz = ata + "  - oncelik:: P1\n"
        onlar = ata.replace("- [?]", "- [ ]")
        with mock.patch.dict(os.environ, {"YH_BIRLESIM_ANA": "", "YH_BIRLESIM_DAL_MADDE": ""}):
            sonuc = birlesim_surucu.birim_birlestir(ata, biz, onlar)
        self.assertIn("secenek:: A\n  - secenek:: B\n", sonuc)
        self.assertIn("oncelik:: P1", sonuc)
        self.assertTrue(sonuc.startswith("- [ ] "))


class MerkezUzakTesti(EkipKurulum):
    def setUp(self) -> None:
        super().setUp()
        ekip._UZAK_ONBELLEK.clear()
        self.addCleanup(ekip._UZAK_ONBELLEK.clear)
        self.hub = self._gecici / "hub.git"
        git(self._gecici, "init", "--quiet", "--bare", "-b", "main", str(self.hub))
        git(self.kok, "remote", "add", "github", str(self.hub))
        git(self.kok, "push", "--quiet", "github", "main")

    def toml_uzak(self, ad: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + f'\n[ekip]\nuzak = "{ad}"\n', encoding="utf-8", newline="\n")
        ekip._UZAK_ONBELLEK.clear()

    def test_sira_makine_ayari_toml_origin(self) -> None:
        self.assertEqual(ekip.uzak_adi(self.kok), "origin")
        self.toml_uzak("github")
        self.assertEqual(ekip.uzak_adi(self.kok), "github")
        git(self.kok, "config", "yh.uzak", "origin")  # makineye özel ayar önce gelir
        ekip._UZAK_ONBELLEK.clear()
        self.assertEqual(ekip.uzak_adi(self.kok), "origin")

    def test_olmayan_uzak_origine_duser(self) -> None:
        self.toml_uzak("yok")
        self.assertEqual(ekip.uzak_adi(self.kok), "origin")

    def test_sahiplik_merkezde_ana_dal_aynaya_da_gider(self) -> None:
        self.toml_uzak("github")
        h = Harita.yukle(self.ayar)
        m = hazir_madde(h)
        ekip.al(self.kok, m.id)
        ref = ekip.ONEK + m.id

        def var(uzak: Path) -> bool:
            return subprocess.run(["git", "-C", str(uzak), "rev-parse", "--verify", "--quiet", ref],
                                  capture_output=True).returncode == 0

        self.assertTrue(var(self.hub))
        self.assertFalse(var(self.uzak))
        self.assertEqual([s.id for s in ekip.liste(self.kok)], [m.id])
        git(self.kok, "commit", "--quiet", "--allow-empty", "-m", "ileri")
        git(self.kok, "push", "--quiet", "github", "main")
        self.assertEqual(ekip.ayna_it(self.kok, "main:main"), "")
        self.assertEqual(git(self.uzak, "rev-parse", "main"), git(self.kok, "rev-parse", "HEAD"))


class KapsamBittiMetniTesti(EkipKurulum):
    def test_odunc_acik_makinede_plan_bitti_neyin_beklendigini_soyler(self) -> None:
        toml = self.kok / ".yolharitasi.toml"
        toml.write_text(toml.read_text(encoding="utf-8") + '\n[kos.makine.laptop]\nyalniz = ["GUV"]\nbosta_hepsi = true\n',
                        encoding="utf-8", newline="\n")
        yol = self.kok / "yol-haritasi" / "alanlar" / "Güvenlik ve onay" / "Onay akışı.md"
        yol.write_text(yol.read_text(encoding="utf-8").replace("- [ ] **1**", "- [x] **1**"), encoding="utf-8", newline="\n")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "ayar")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "origin", "main")
        sira._makine_ad.cache_clear()
        self.addCleanup(sira._makine_ad.cache_clear)
        lap = self.lap
        with mock.patch.object(kos, "_odunc_sec", lambda a, h, u, isaretle: (h, None)), \
                mock.patch.object(kos, "_bekleyen_soru", lambda h: 0):  # örnek kasadaki soru bu testin konusu değil
            p = kos.sonraki(lap)
        self.assertTrue(p.startswith("DUR plan bitti (bu makinenin kapsamı); ödünç alınacak hazır iş yok"), p)
        self.assertIn("kalan:", p)


class UyeHazirlikTesti(EkipKurulum):
    def test_uye_butun_harita_yazmaz(self) -> None:
        with mock.patch.object(hazirla, "sorunlari_planla", side_effect=AssertionError("üye yazmamalı")), \
                mock.patch("yolharitasi.onemsira.duzenle", side_effect=AssertionError("üye sıralamamalı")):
            hazirla.baslangic(self.lap)
        self.assertEqual(git(self.laptop, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()

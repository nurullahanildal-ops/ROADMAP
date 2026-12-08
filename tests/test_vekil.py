"""MOT-BEY-13: bekleyen soruları vekil cevaplar; boşta duran üye eşitlenir, limit bekleyişi sağır kalmaz."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import bilgi, ekip_kos, ekip_uzak, kos, kutu, suzgec, vekil
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.bicim import alan_yaz, kutu_degistir, not_yaz
from yolharitasi.harita import Harita

ID = "ui-ajn-2b"


def soru_koy(ayar: Ayar, soru: str, secenekler: tuple[str, ...] = ("7 gün", "30 gün"), **alanlar: str) -> None:
    """Süzgeçten geçmeden `[?]` olmuş soru (vekil açılmadan önce sorulmuş gibi)."""
    m = Harita.yukle(ayar).madde(ID)
    kutu_degistir(m.alan.satirlar, m, "?")
    not_yaz(m.alan.yol, m.alan.satirlar)
    suzgec.soru_alanlari_yaz(ayar, ID, soru, list(secenekler), secenekler[0])
    for ad, deger in alanlar.items():
        m = Harita.yukle(ayar).madde(ID)
        alan_yaz(m.alan.satirlar, m, ad, deger)
        not_yaz(m.alan.yol, m.alan.satirlar)


class _Ev:
    def ev_kur(self) -> None:
        ev = tempfile.TemporaryDirectory(prefix="yh-ev-")
        self.addCleanup(ev.cleanup)  # type: ignore[attr-defined]
        yama = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        yama.start()
        self.addCleanup(yama.stop)  # type: ignore[attr-defined]
        self.kisi = Path(ev.name) / "kisi.toml"


class VekilGecisTesti(_Ev, KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()
        self.assertIn("vekil açıldı", vekil.ac())

    def test_bekleyen_soru_cevaplanir_kutu_kapanir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        self.assertEqual(len(kutu.bekleyenler()), 1)
        s = vekil.gecis(self.ayar)
        self.assertEqual(len(s["cevaplanan"]), 1, s)
        m = self.harita().madde(ID)
        self.assertEqual(m.kutu, " ")
        k = bilgi.kararlar_bul(self.ayar, str(m.deger("karar")))
        self.assertEqual((k.kaynak, k.cevap), ("vekil", "7 gün"))
        self.assertEqual(kutu.bekleyenler(), [])
        # aynı soru yeniden gelirse sonsuz dönmez, kişiye kalır
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        self.assertEqual(vekil.gecis(self.ayar)["cevaplanan"], [])

    def test_kisi_cevabi_ve_bayat_kayit_kutuyu_kapatir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        self.assertEqual(len(kutu.bekleyenler()), 1)
        suzgec.cevap(self.ayar, ID, "7 gün")
        self.assertEqual(kutu.bekleyenler(), [], "kişi cevabı da kutu kaydını kapatır")
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        m = Harita.yukle(self.ayar).madde(ID)
        kutu_degistir(m.alan.satirlar, m, "x")
        not_yaz(m.alan.yol, m.alan.satirlar)
        kutu.ekle("baska", self.kok.parent, "Öteki proje?", ["a", "b"], "a", madde=ID)
        kutu.ekle(self.kok.name, self.kok, "Fikir sorusu?", ["a", "b"], "a", madde="F-0001")
        self.assertEqual(suzgec.kutu_bayat_kapat(self.ayar), 1)
        self.assertEqual(sorted(k["soru"] for k in kutu.bekleyenler()), ["Fikir sorusu?", "Öteki proje?"])

    def test_kisiye_kalanlar(self) -> None:
        for soru, sec in (
            ("Eski kayıtlar silinsin mi?", ("Evet", "Hayır")),
            ("Satırı otomatik izin denetimi reddetti. Nasıl eklensin?", ("Yine de eklensin", "Eklenmesin")),
            ("Kartı kim uygulasın?", ("Kartı ben uygularım", "Sürücü uygulasın")),
            ("Eski kayıtlar ne olsun?", ("Kalıcı olarak silinsin", "Kalsın")),
            ("Şimdi yapılsın mı?", ("Bekle, sonra", "Yapılsın")),
            (f"Koşu bu işi yapsın mı? ({suzgec.KAPI_SORUSU})", ("Evet, yap", "Hayır")),
        ):
            with self.subTest(soru=soru):
                soru_koy(self.ayar, soru, sec)
                s = vekil.gecis(self.ayar)
                self.assertEqual(s["cevaplanan"], [], s)
                self.assertIn("UI-AJN-2b", dict(s["kalan"]))
                self.assertEqual(self.harita().madde(ID).kutu, "?")

    def test_kisi_kapisi_ve_hat_kisinin(self) -> None:
        for alan in ({"kisi": "hesap"}, {"hat": "yarim"}):
            soru_koy(self.ayar, "Liste kaç gün tutulsun?", **alan)
            self.assertEqual(vekil.gecis(self.ayar)["cevaplanan"], [], alan)

    def test_yer_sorusu_tasima_demez(self) -> None:
        soru_koy(self.ayar, "Yeni maddelerde yer / sıra: gizlilik.py ile aynı dosya. Ne yapılsın?",
                 ("Bulgudaki taşıma / sıra düzeltmesi yapılsın", vekil.YER_KALSIN))
        self.assertIn(vekil.YER_KALSIN, vekil.gecis(self.ayar)["cevaplanan"][0][1])

    def test_surucu_secimde_cevaplar_kapaliyken_cevaplamaz(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        self.kisi.unlink()
        self.assertIn("kapalı", vekil.komut(yukle(self.kok)))
        kos.sonraki(yukle(self.kok))
        self.assertEqual(self.harita().madde(ID).kutu, "?")
        vekil.ac()
        kos.sonraki(yukle(self.kok), zorla=True)
        self.assertNotEqual(self.harita().madde(ID).kutu, "?")


class EkipVekilTesti(_Ev, EkipKurulum):
    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()
        vekil.ac()

    def test_soruyu_sahibi_cevaplar(self) -> None:
        soru_koy(self.lap, "Liste kaç gün tutulsun?")
        self.assertEqual(vekil.gecis(self.lap)["cevaplanan"], [], "işaretsiz soru ana makinenin")
        soru_koy(self.lap, "Liste kaç gün tutulsun?", soru_makine="laptop")
        self.assertEqual(len(vekil.gecis(self.lap)["cevaplanan"]), 1)

    def test_bosta_uye_ana_dali_alir(self) -> None:
        self.assertFalse(ekip_kos.bosta_esitle(self.lap), "yeni bir şey yok")
        (self.kok / "yeni.txt").write_text("x\n", encoding="utf-8")
        git(self.kok, "add", "yeni.txt")
        git(self.kok, "commit", "--quiet", "-m", "ana iş")
        git(self.kok, "push", "--quiet", "origin", "main")
        (self.laptop / "kod.py").write_text("yarım\n", encoding="utf-8")
        self.assertFalse(ekip_kos.bosta_esitle(self.lap), "kod değişikliği olan ağaca dokunulmaz")
        (self.laptop / "kod.py").unlink()
        uykular: list[float] = []
        kos.bosta_bekle(self.lap, "DUR kişi: 2 soru bekliyor", uykular.append, None)
        self.assertTrue((self.laptop / "yeni.txt").is_file())
        self.assertEqual(uykular, [], "yeni iş geldi: beklemeden yeniden seçer")
        self.assertFalse(ekip_kos.bosta_esitle(self.ayar), "ana zaten güncel")

    def test_bosta_ana_uzak_ana_dali_alir(self) -> None:
        self.assertFalse(ekip_kos.bosta_esitle(self.ayar), "yeni bir şey yok")
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "checkout", "--quiet", "-B", "elle", "origin/main")
        (self.laptop / "elle.txt").write_text("x\n", encoding="utf-8")
        git(self.laptop, "add", "elle.txt")
        git(self.laptop, "commit", "--quiet", "-m", "elle kapatma")
        git(self.laptop, "push", "--quiet", "origin", "elle:main")
        (self.kok / "kod.py").write_text("yarım\n", encoding="utf-8")
        self.assertFalse(ekip_kos.bosta_esitle(self.ayar), "kod değişikliği olan ağaca dokunulmaz")
        (self.kok / "kod.py").unlink()
        self.assertTrue(ekip_kos.bosta_esitle(self.ayar))
        self.assertTrue((self.kok / "elle.txt").is_file())
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), git(self.kok, "rev-parse", "origin/main"), "itildi")

    def test_kapanmadi_beklerken_elle_kapanan_madde_gorulur(self) -> None:
        # ders: sürücü "2 deneme kapanmadı" beklerken madde başka oturumda kapatılıp itilmişti
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "checkout", "--quiet", "-B", "elle", "origin/main")
        m = Harita.yukle(self.lap).madde(ID)
        kutu_degistir(m.alan.satirlar, m, "x")
        not_yaz(m.alan.yol, m.alan.satirlar)
        git(self.laptop, "commit", "--quiet", "-am", "elle kapatma")
        git(self.laptop, "push", "--quiet", "origin", "elle:main")
        self.assertNotEqual(self.harita().madde(ID).kutu, "x", "yerel harita henüz eski")
        uykular: list[float] = []
        kos.bosta_bekle(self.ayar, "DUR UI-AJN-2b: 2 deneme kapanmadı", uykular.append, None)
        self.assertEqual(self.harita().madde(ID).kutu, "x")
        self.assertEqual(uykular, [], "yeni commit geldi: uyumadan yeniden seçer")

    def test_limit_beklerken_dur_gorulur_soru_cevaplanir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        uykular: list[float] = []

        def uyku(sn: float) -> None:
            uykular.append(sn)
            if len(uykular) == 2:
                kos.dur_iste(self.ayar, kisi=True)

        self.assertFalse(kos._limit_uyku(self.ayar, 9999, uyku, lambda: 0.0))
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN] * 2)
        self.assertNotEqual(self.harita().madde(ID).kutu, "?")

    def test_nabiz_bosta_nedeni(self) -> None:
        for canli, beklenen in (
            ({"asama": {"ad": "limit"}}, "limit"), ({"bekliyor": "kişi: 2 soru bekliyor"}, "soru"),
            ({"bekliyor": "plan bitti"}, "iş yok"), ({"madde": {"kod": "X"}}, ""),
        ):
            with mock.patch.object(kos, "canli_oku", return_value=canli):
                self.assertEqual(ekip_uzak._bekliyor(self.ayar, True), beklenen)
                self.assertEqual(ekip_uzak._bekliyor(self.ayar, False), "")

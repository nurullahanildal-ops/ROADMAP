"""MOT-BEY-13: bekleyen soruları vekil cevaplar; boşta duran üye eşitlenir, limit bekleyişi sağır kalmaz."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti, elle_yaz
from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import bilgi, ekip_kos, ekip_uzak, kos, kutu, olay, suzgec, vekil
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.bicim import alan_yaz, kutu_degistir
from yolharitasi.harita import Harita

ID = "ui-ajn-2b"


def soru_koy(
    ayar: Ayar, soru: str, secenekler: tuple[str, ...] = ("7 gün", "30 gün"), oneri: str | None = None, **alanlar: str
) -> None:
    """Süzgeçten geçmeden `[?]` olmuş soru (vekil açılmadan önce sorulmuş gibi). `oneri=""`: önerisiz soru."""
    m = Harita.yukle(ayar).madde(ID)
    kutu_degistir(m.alan.satirlar, m, "?")
    elle_yaz(m.alan.yol, m.alan.satirlar)
    suzgec.soru_alanlari_yaz(ayar, ID, soru, list(secenekler), secenekler[0] if oneri is None else oneri)
    for ad, deger in alanlar.items():
        m = Harita.yukle(ayar).madde(ID)
        alan_yaz(m.alan.satirlar, m, ad, deger)
        elle_yaz(m.alan.yol, m.alan.satirlar)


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
        elle_yaz(m.alan.yol, m.alan.satirlar)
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


class VekilMakineSorusuTesti(_Ev, KasaTesti):
    """MOT-KOS-142: işin hangi bilgisayarda yürüyeceğini vekil seçmez (K-0751, K-0765)."""

    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()
        vekil.ac()

    def test_makine_sorusu_kisiye_kalir(self) -> None:
        secenekler = ("yalnız diske dokunan maddeler", "bütün FAZ 6 alanı")
        soru_koy(self.ayar, "Masaüstüne bağlanacak FAZ 6 kapsamı ne olsun?", secenekler, secenekler[0])
        r = vekil.gecis(self.ayar)
        self.assertEqual(r["cevaplanan"], [])
        self.assertIn("kritik: masaüstüne", [n for _, n in r["kalan"]])
        self.assertEqual(bilgi.kararlar(self.ayar), [])

    def test_makine_ve_sahiplik_terimleri_kritik(self) -> None:
        for soru in (
            "Makine sınırı eksikliği nasıl çözülsün?",
            "Laptopun tuttuğu sahipliği bırakalım mı?",
            "Bu alan hangi bilgisayarda yürüsün?",
            "makine_alan tablosuna alan eklensin mi?",
            "Maddeye makine:: yazılsın mı?",
        ):
            self.assertIsNotNone(suzgec.kritik(self.ayar, soru), soru)
        self.assertIsNone(suzgec.kritik(self.ayar, "Liste kaç gün tutulsun?"))


class VekilKorunanDosyaTesti(_Ev, KasaTesti):
    """S-0247: korunan dosyaya yazım isteyen soruyu vekil cevaplamaz; cevap koşuyu boşuna yeniden denetirdi."""

    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()
        vekil.ac()

    def test_korunan_dosya_sorusu_kisiye_kalir(self) -> None:
        secenekler = ("Kural metni merkez dosyaya gömülsün", "Her hesabın dosyasına çağırma satırı eklensin")
        soru = "Merkezdeki talimat dosyası proje dışında ve korunan; hangi yolla düzeltelim?"
        soru_koy(self.ayar, soru, secenekler, secenekler[0])
        r = vekil.gecis(self.ayar)
        self.assertEqual(r["cevaplanan"], [])
        self.assertIn("kritik: korunan yol", [n for _, n in r["kalan"]])
        self.assertEqual(bilgi.kararlar(self.ayar), [])

    def test_korunan_yol_adi_da_kritik(self) -> None:
        ayar = self.ayar  # örnek ayarın korunan listesinde `çekirdek/` var
        self.assertEqual(suzgec.kritik(ayar, "Değer çekirdek/sabit.txt dosyasına mı yazılsın?"), "korunan yol")
        self.assertIsNone(suzgec.kritik(ayar, "Değer docs/TASARIM.md dosyasına mı yazılsın?"))


class SahteModel:
    """Katman 2 taklidi: istemleri toplar, verilen cevabı ve token sayısını döner."""

    def __init__(self, cevap: str = "2", token: int = 37) -> None:
        self.cevap, self.token, self.istemler, self.modeller = cevap, token, [], []  # type: ignore[var-annotated]

    def __call__(self, ayar: Ayar, istem: str, mdl: str) -> tuple[str, int]:
        self.istemler.append(istem)
        self.modeller.append(mdl)
        return self.cevap, self.token


class VekilKatmanTesti(_Ev, KasaTesti):
    """MOT-BEY-13b: sıfır token önce, önerisiz soru ucuz modele, kritik soru modelsiz kişiye; token olaya yazılır."""

    def setUp(self) -> None:
        super().setUp()
        self.ev_kur()
        vekil.ac()
        yama = mock.patch.dict(os.environ, {"YH_VEKIL_MODEL": ""})
        yama.start()
        self.addCleanup(yama.stop)

    def olaylar(self, tur: str) -> list[dict[str, Any]]:
        return [o for o in olay.oku(self.ayar.durum_dizini) if o.get("tur") == tur or o.get("olay") == tur]

    def test_oneri_varken_model_cagrilmaz(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?")
        sahte = SahteModel()
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual((len(s["cevaplanan"]), s["model"], s["token"]), (1, 0, 0))
        self.assertEqual(sahte.istemler, [])

    def test_onerisiz_soru_ucuz_modele_gider_token_olaya_yazilir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?", oneri="")
        sahte = SahteModel("2", 37)
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual((s["model"], s["token"]), (1, 37), s)
        self.assertIn("30 gün", s["cevaplanan"][0][1])
        self.assertEqual(sahte.modeller, [vekil.MODEL])
        istem = sahte.istemler[0]
        for parca in ("Proje amacı:", "Soru: Liste kaç gün tutulsun?", "1) 7 gün", "2) 30 gün"):
            self.assertIn(parca, istem)
        self.assertNotIn(str(self.kok), istem, "istem dosya / yol taşımaz")
        k = bilgi.kararlar_bul(self.ayar, str(self.harita().madde(ID).deger("karar")))
        self.assertEqual((k.kaynak, k.cevap), ("vekil", "30 gün"))
        self.assertIn("ucuz model", k.yol.read_text(encoding="utf-8"), "karar gerekçesi katmanı söyler")
        g = self.olaylar("vekil_gecis")
        self.assertTrue(g, "geçiş olayı yazıldı")
        self.assertEqual((g[-1]["model"], g[-1]["token"], g[-1]["cevaplanan"]), (1, 37, 1))

    def test_model_secemezse_kisiye_kalir_yeniden_sorulmaz(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?", oneri="")
        sahte = SahteModel("0", 20)
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual(s["cevaplanan"], [])
        self.assertIn("model seçemedi", dict(s["kalan"])["UI-AJN-2b"])
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual((len(sahte.istemler), s["token"]), (1, 0), "aynı soru önbellekten: ikinci geçiş 0 token")
        self.assertEqual(self.harita().madde(ID).kutu, "?")
        self.assertEqual(self.olaylar("vekil_gecis")[-1]["token"], 20, "boş ikinci geçiş olay yazmaz")

    def test_kritik_soruda_model_hic_cagrilmaz(self) -> None:
        soru_koy(self.ayar, "Eski kayıtlar kalıcı olarak silinsin mi?", ("Evet", "Hayır"), oneri="")
        sahte = SahteModel("1")
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual((s["cevaplanan"], sahte.istemler), ([], []))
        self.assertIn("kritik", dict(s["kalan"])["UI-AJN-2b"])

    def test_kisinin_onceki_karari_sifir_token(self) -> None:
        bilgi.karar_yaz(self.ayar, "Liste kaç gün tutulsun?", "30 gün", "proje", "", "", "kisi", ["7 gün", "30 gün"], "")
        soru_koy(self.ayar, "Liste kaç gün tutulsun?", oneri="")
        sahte = SahteModel("1")
        s = vekil.gecis(self.ayar, model=sahte)
        self.assertEqual((s["model"], sahte.istemler), (0, []))
        self.assertIn("30 gün", s["cevaplanan"][0][1])
        self.assertEqual(self.olaylar("vekil_karari")[-1]["katman"], "onceki_karar")

    def test_model_kapaliyken_onerisiz_kisiye_kalir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?", oneri="")
        sahte = SahteModel()
        for ortam in ({"YH_VEKIL_MODEL": "0"}, {}):
            with self.subTest(ortam=ortam), mock.patch.dict(os.environ, ortam):
                model = sahte if ortam else None
                s = vekil.gecis(self.ayar, model=model)
                self.assertEqual(dict(s["kalan"])["UI-AJN-2b"], "öneri yok")
        self.assertEqual(sahte.istemler, [])

    def test_surucu_gecisi_model_katmanini_kullanir(self) -> None:
        soru_koy(self.ayar, "Liste kaç gün tutulsun?", oneri="")
        sahte = SahteModel("1", 11)
        with mock.patch.object(vekil, "claude_sor", sahte):
            kos.sonraki(yukle(self.kok), zorla=True)
        self.assertEqual(len(sahte.istemler), 1)
        self.assertNotEqual(self.harita().madde(ID).kutu, "?")

    def test_gecis_basina_cagri_siniri(self) -> None:
        sahte = SahteModel("0")
        g = vekil._Gecis(self.ayar, sahte)
        for i in range(vekil.EN_COK_MODEL + 2):
            g.sec(f"Soru {i}?", ["a", "b"])
        self.assertEqual(len(sahte.istemler), vekil.EN_COK_MODEL)

    def test_ayikla_ve_claude_cagrisi(self) -> None:
        self.assertEqual(vekil.ayikla("2", ["a", "b"]), "b")
        self.assertEqual(vekil.ayikla("Seçim: 1.", ["a", "b"]), "a")
        for bos in ("0", "3", "", "yok"):
            self.assertEqual(vekil.ayikla(bos, ["a", "b"]), "")
        cikti = json.dumps({"result": "1", "usage": {"input_tokens": 120, "output_tokens": 2, "cache_read_input_tokens": 8}})
        with mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, cikti, "")) as r:
            self.assertEqual(vekil.claude_sor(self.ayar, "istem", "haiku"), ("1", 130))
        komut = r.call_args.args[0]
        self.assertIn("haiku", komut)
        self.assertEqual(komut[komut.index("--tools") + 1], "", "araçsız: dosya okunmaz")
        self.assertEqual(komut[komut.index("--effort") + 1], "low")
        with mock.patch.object(subprocess, "run", side_effect=OSError("claude yok")):
            self.assertEqual(vekil.claude_sor(self.ayar, "istem", "haiku"), ("", 0))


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

    def test_bosta_ana_kirli_harita_notuyla_alir(self) -> None:
        # ders 2026-12-09: elle kapanıştan kalan not uzakta da değişince merge "would be overwritten" diye reddetti,
        # ana makine eşitlenemeden bekledi
        not_ = self.ayar.harita / "elle.md"
        not_.write_text("a\nb\nc\n", encoding="utf-8")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "not")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "checkout", "--quiet", "-B", "elle", "origin/main")
        uzak = self.laptop / not_.relative_to(self.kok)
        uzak.write_text("a\nb\nc\nd\n", encoding="utf-8")
        git(self.laptop, "commit", "--quiet", "-am", "uzak not")
        git(self.laptop, "push", "--quiet", "origin", "elle:main")
        not_.write_text("A\nb\nc\n", encoding="utf-8")
        self.assertTrue(ekip_kos.bosta_esitle(self.ayar))
        self.assertEqual(not_.read_text(encoding="utf-8"), "A\nb\nc\nd\n")
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), git(self.kok, "rev-parse", "origin/main"), "itildi")
        self.assertEqual(ekip_kos.kirli_yollar(self.kok), [])

    def test_kapanmadi_beklerken_elle_kapanan_madde_gorulur(self) -> None:
        # ders: sürücü "2 deneme kapanmadı" beklerken madde başka oturumda kapatılıp itilmişti
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "checkout", "--quiet", "-B", "elle", "origin/main")
        m = Harita.yukle(self.lap).madde(ID)
        kutu_degistir(m.alan.satirlar, m, "x")
        elle_yaz(m.alan.yol, m.alan.satirlar)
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

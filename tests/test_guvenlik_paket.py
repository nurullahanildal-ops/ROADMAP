"""MOT-BAS-39c: `yh guvenlik paket`: kayıtlı açıklar + kapsam + repo dışı çıktı dizini istemi, yalnız kişinin kendi kodu."""

from __future__ import annotations

import contextlib
import io
import json
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_son_skill import skill_yaz
from yolharitasi import cli, guvenlik_paket, hat, islem, olay, sonmadde, suzgec
from yolharitasi.hata import YhHata


class GuvenlikPaketTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self.kok.parent / "ev"
        self.ev.mkdir(exist_ok=True)
        yama = mock.patch("pathlib.Path.home", return_value=self.ev)  # kişinin gerçek ~ dizini okunmaz / yazılmaz
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")  # MOT-KOS-60d: denetim proje bitince
        m = sonmadde.bul(self.harita(), sonmadde.DENETIM)
        assert m is not None
        self.m = m
        self.hedef = self.harita().madde("BE-HAT-1")

    def kapsam_cevapla(self, cevap: str) -> None:
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, cevap)

    def acik_yaz(self, baslik: str, ciddiyet: str, belirti: str) -> str:
        return str(islem.sorun(self.ayar, self.hedef.id, baslik, "guvenlik", ciddiyet=ciddiyet, belirti=belirti)["sorun"])

    def istem(self) -> str:
        return (self.ayar.durum_dizini / guvenlik_paket.PAKET_DOSYA).read_text(encoding="utf-8")

    def test_kayitli_kapsam_istem_acik_yer_cikti_olay(self) -> None:
        skill_yaz(self.ev / ".claude" / "skills")
        s1 = self.acik_yaz("SQL birleştirme", "yuksek", "app/db.py:12: sorgu f-string ile")
        s2 = self.acik_yaz("Gizli dosya git dışı değil", "orta", "config/.env:1: .gitignore dışı")
        islem.kapat(self.ayar, s2, "düzeltildi")
        self.kapsam_cevapla("yalnız kayıtlılar")
        sonuc = guvenlik_paket.paket(self.ayar)
        beklenen = self.ev / "security-audit-skill" / self.kok.resolve().name / "run-1"
        self.assertIn(f"çıktı {beklenen.as_posix()}", sonuc)
        self.assertIn("kapsam kayitli · kayıtlı açık 2", sonuc)
        self.assertIn(f"yh guvenlik al {(beklenen / 'findings.json').as_posix()}", sonuc)
        metin = self.istem()
        self.assertIn("yalnız kayıtlı açıklar doğrulanır", metin)
        self.assertNotIn("yeni açık aranır", metin)
        self.assertIn("araç: security-audit skill (kullanıcı:", metin)
        self.assertIn(f"- {s1} [yuksek] açık (doğrula) · SQL birleştirme · yer: app/db.py:12", metin)
        self.assertIn(f"- {s2} [orta] düzeldi (doğrula)", metin)
        self.assertIn("Kayıtlı açıklar (2, doğrulanacak 2)", metin)
        self.assertIn("Yalnız kişinin kendi kodu", metin)
        self.assertIn("proje deposuna dosya yazılmaz", metin)
        self.assertFalse(beklenen.exists(), "yh çıktı dizinini açmaz")
        self.assertEqual(self.harita().madde(self.m.id).deger("cikti"), beklenen.as_posix())
        olaylar = (self.ayar.durum_dizini / "olaylar.jsonl").read_text(encoding="utf-8").splitlines()
        son = [json.loads(s) for s in olaylar if '"guvenlik_paket"' in s][-1]
        self.assertEqual((son["kapsam"], son["acik"], son["dugum"]), ("kayitli", 2, self.m.id))

    def test_tam_kapsam_yeni_acik_avi(self) -> None:
        skill_yaz(self.kok / ".claude" / "skills")
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        self.assertIn("kapsam tam", guvenlik_paket.paket(self.ayar))
        metin = self.istem()
        self.assertIn("tam denetim (yeni açık avı)", metin)
        self.assertIn("yeni açık aranır", metin)
        self.assertIn("araç: security-audit skill (proje:", metin)
        self.assertIn("kayıtlı güvenlik açığı yok", metin)

    def test_run_numarasi_siradaki(self) -> None:
        skill_yaz(self.ev / ".claude" / "skills")
        taban = self.ev / "security-audit-skill" / self.kok.resolve().name
        for ad in ("run-1", "run-3", "eski"):
            (taban / ad).mkdir(parents=True)
        self.assertEqual(guvenlik_paket.cikti_dizini(self.ayar), taban / "run-4")

    def test_cikti_repo_ici_ve_goreli_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            guvenlik_paket.cikti_dizini(self.ayar, str(self.kok / "denetim"))
        with self.assertRaises(YhHata):
            guvenlik_paket.cikti_dizini(self.ayar, "denetim")
        dis = self.kok.parent / "dis-cikti"
        self.assertEqual(guvenlik_paket.cikti_dizini(self.ayar, str(dis)), dis)

    def test_cevapsiz_atla_ve_kurulu_olmayan_arac(self) -> None:
        with self.assertRaises(YhHata) as h:
            guvenlik_paket.paket(self.ayar)
        self.assertIn("kapsam cevapsız", str(h.exception))
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        with self.assertRaises(YhHata) as h:  # skill yok, kurulum kararı yok: istem verilmez
            guvenlik_paket.paket(self.ayar)
        self.assertIn("denetim aracı hazır değil", str(h.exception))
        self.assertFalse((self.ayar.durum_dizini / guvenlik_paket.PAKET_DOSYA).exists())

    def test_atla_istem_vermez(self) -> None:
        self.kapsam_cevapla("atla")
        with self.assertRaises(YhHata) as h:
            guvenlik_paket.paket(self.ayar)
        self.assertIn("atladı", str(h.exception))

    def test_kurma_cevabi_arac_siz_ve_yalniz_kayitlilar(self) -> None:
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, sonmadde.KURULUM_SECENEK[2])
        self.assertIn("kapsam kayitli", guvenlik_paket.paket(self.ayar))
        metin = self.istem()
        self.assertIn("araçsız doğrulanır", metin)
        self.assertNotIn("yeni açık aranır", metin)

    def test_ucuncu_taraf_disarida_kendi_kod_icerde(self) -> None:
        for d in ("node_modules", "web/vendor", ".venv", "src"):
            (self.kok / d).mkdir(parents=True, exist_ok=True)
        (self.kok / ".gitmodules").write_text('[submodule "lib"]\n\tpath = dis/lib\n', encoding="utf-8")
        liste = guvenlik_paket.ucuncu_taraf(self.kok)
        self.assertEqual(liste, [".venv", "dis/lib", "node_modules", "web/vendor"])
        self.assertNotIn("src", liste)
        skill_yaz(self.ev / ".claude" / "skills")
        self.kapsam_cevapla("yalnız kayıtlılar")
        guvenlik_paket.paket(self.ayar)
        metin = self.istem()
        self.assertIn("- node_modules/", metin)
        self.assertIn("- dis/lib/", metin)
        self.assertNotIn("- src/", metin)

    def test_gizli_deger_maskelenir(self) -> None:
        self.assertEqual(guvenlik_paket.maskele("app.py:3: password = hunter2xyz"), "app.py:3: password=***")
        self.assertNotIn("AKIA", guvenlik_paket.maskele("k.py:1 AKIAABCDEFGHIJKLMNOP"))
        skill_yaz(self.ev / ".claude" / "skills")
        self.acik_yaz("Parola ataması", "yuksek", "app.py:3: parola=gizli123")
        self.kapsam_cevapla("yalnız kayıtlılar")
        guvenlik_paket.paket(self.ayar)
        metin = self.istem()
        self.assertNotIn("gizli123", metin)
        self.assertIn("app.py:3: parola=***", metin)

    def test_cli_paket_cikti(self) -> None:
        skill_yaz(self.ev / ".claude" / "skills")
        self.kapsam_cevapla("yalnız kayıtlılar")
        dis = self.kok.parent / "denetim-cikti"
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "guvenlik", "paket", "--cikti", str(dis)])
        self.assertIn(f"çıktı {dis.as_posix()}", cikti.getvalue())
        self.assertIn(dis.as_posix(), self.istem())

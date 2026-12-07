"""Gizlilik denetimi (YAY-HER-1d): yayın paketinde e-posta, kişisel yol, proje adı, kullanıcı adı yok.

`test_gercek_paket_temiz` yayın kapısıdır: test takımı yayından önce çalışır, pakette bulgu varsa düşer. Terimler bu makineden
okunur (git adı / e-postası, ev dizini, yer imlerindeki projeler, `~/.yolharitasi/gizlilik.txt`); bu dosya adları taşımaz.
"""

import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli, gizlilik
from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent
AT = "@"  # örnek adresler parçalı: bu dosya da pakette, gerçek denetime takılmasın
EPOSTA = "biri" + AT + "baskaalan.org"
GIT_EPOSTA = "zorbalak.dener" + AT + "ornekalan.net"
EV = "Users"
HOME = "ho" + "me"


class GercekPaketTesti(unittest.TestCase):
    def test_gercek_paket_temiz(self) -> None:
        # Test ev dizini (YH_EV) öbür testlerin sahte projeleriyle dolu; yalnız kişinin gerçek yer imleri okunur.
        with mock.patch.dict(os.environ):
            os.environ.pop("YH_EV", None)
            bulgular = gizlilik.denetle(KOK)
        self.assertEqual([b.metin() for b in bulgular], [])

    def test_paket_kasayi_ve_tasarimi_almaz(self) -> None:
        dosyalar = gizlilik.paket_dosyalari(KOK)
        self.assertIn("motor/yolharitasi/gizlilik.py", dosyalar)
        self.assertIn("tests/test_gizlilik.py", dosyalar)
        self.assertFalse([d for d in dosyalar if d.startswith("yol-haritasi/") or d == "docs/TASARIM.md"])
        self.assertFalse([d for d in dosyalar if "__pycache__" in d])


class SahteDepoTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.ust = Path(tempfile.mkdtemp(prefix="yh-gizli-")).resolve()  # CI TEMP kısa yol (RUNNER~1)
        self.kok = self.ust / "depo"
        self.kok.mkdir()
        self.ev = self.ust / "ev"
        self.ev.mkdir()
        self.eski_ev = os.environ.get("YH_EV")
        os.environ["YH_EV"] = str(self.ev)
        # ev dizini: gerçek kullanıcının yol haritası verisi ve araçları teste girmesin (MOT-VRM-21b)
        self._yama_ev = mock.patch.object(Path, "home", return_value=self.ev)
        self._yama_ev.start()
        self.git("init", "-q")
        self.git("config", "user.name", "Zorbalak Dener")
        self.git("config", "user.email", GIT_EPOSTA)
        (self.ev / "gizlilik.txt").write_text("# yorum\nkarakuyruk\n", encoding="utf-8")
        satir = {"proje": "mavibalina_kask", "kok": str(self.ust / "mavibalina_kask")}
        (self.ev / "yerimleri.jsonl").write_text(json.dumps(satir) + "\n", encoding="utf-8")

    def tearDown(self) -> None:
        self._yama_ev.stop()
        if self.eski_ev is None:
            os.environ.pop("YH_EV", None)
        else:
            os.environ["YH_EV"] = self.eski_ev
        gecici_sil(self.ust)

    def git(self, *a: str) -> None:
        subprocess.run(["git", "-C", str(self.kok), *a], check=True, capture_output=True)

    def yaz(self, ad: str, metin: str) -> None:
        p = self.kok / ad
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8")

    def turler(self) -> dict[str, set[str]]:
        sonuc: dict[str, set[str]] = {}
        for b in gizlilik.denetle(self.kok):
            sonuc.setdefault(b.dosya, set()).add(b.tur)
        return sonuc

    def test_temiz_paket_bulgusuz(self) -> None:
        self.yaz("motor/a.py", "x = 1\n# Co-Authored-By: Claude <noreply@anthropic.com>\n")
        self.yaz("tests/test_a.py", "yol = 'C:/x'\nr = '/users/5'\nkim = 'ali@example.com'\n")
        self.yaz("skills/yh/SKILL.md", f"Kurulum: `C:\\{EV}\\<ad>\\.claude` ya da `/{HOME}/kisi/.claude`.\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_her_tur_yakalanir(self) -> None:
        self.yaz("motor/eposta.py", f"YAZAR = '{EPOSTA}'\n")
        self.yaz("motor/ev.py", f"YOL = r'C:\\{EV}\\birisi\\Belgeler'\nU = '/{HOME}/birisi/x'\nM = '/{EV}/birisi/y'\n")
        self.yaz("tests/test_ad.py", '"""Zorbalak Dener yazdı; mavibalina_kask projesinden."""\n')
        self.yaz("commands/elle.md", "KaraKuyruk notu\n")
        self.yaz("hooks/git.json", json.dumps({"e": GIT_EPOSTA}) + "\n")
        t = self.turler()
        self.assertEqual(t["motor/eposta.py"], {"e-posta"})
        self.assertEqual(t["motor/ev.py"], {"ev yolu"})
        self.assertEqual(t["tests/test_ad.py"], {"terim"})
        self.assertEqual(t["commands/elle.md"], {"terim"})
        self.assertEqual(t["hooks/git.json"], {"e-posta", "terim"})
        satirlar = [b.satir for b in gizlilik.denetle(self.kok) if b.dosya == "motor/ev.py"]
        self.assertEqual(sorted(satirlar), [1, 2, 3])

    def test_kisinin_klasor_koku_yakalanir(self) -> None:
        self.yaz("motor/kok.py", f"KOK = {str(self.ust)!r}\n")
        self.assertIn("terim", self.turler()["motor/kok.py"])

    def test_dosya_adi_yakalanir(self) -> None:
        self.yaz("tests/test_mavibalina_kask.py", "x = 1\n")
        self.assertIn("dosya adı", self.turler()["tests/test_mavibalina_kask.py"])

    def test_paket_disi_taranmaz(self) -> None:
        self.yaz("yol-haritasi/_durum/olaylar.jsonl", json.dumps({"e": EPOSTA, "p": "mavibalina_kask"}) + "\n")
        self.yaz("docs/TASARIM.md", "mavibalina_kask\n")
        self.yaz("motor/__pycache__/a.txt", EPOSTA + "\n")
        self.yaz("motor/a.py", "x = 1\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_kendi_adi_terim_degil(self) -> None:
        satir = {"proje": "depo", "kok": str(self.kok)}
        with (self.ev / "yerimleri.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(satir) + "\n")
        self.yaz("motor/a.py", "AD = 'depo'\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def yerimi_ekle(self, proje: str) -> None:
        satir = {"proje": proje, "kok": str(self.ust / proje)}
        with (self.ev / "yerimleri.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(satir) + "\n")

    def test_varsayilan_harita_klasoru_oteki_proje_degil(self) -> None:
        self.yerimi_ekle("yol-haritasi")  # MOT-PRJ-9: yh deposu yer imlerinde
        self.yaz("motor/a.py", "HARITA = 'yol-haritasi'\n")
        self.yaz("tests/yol-haritasi.md", "x\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])
        self.assertNotIn("yol-haritasi", gizlilik.oteki_adlar(self.kok))
        self.assertIn("mavibalina_kask", gizlilik.proje_adlari(self.kok))

    def test_projenin_harita_klasoru_oteki_proje_degil(self) -> None:
        self.yerimi_ekle("pusulakasa")
        self.assertIn("pusulakasa", gizlilik.proje_adlari(self.kok))
        self.yaz(".yolharitasi.toml", '[proje]\nad = "Depo"\nkod = "DEP"\nharita = "pusulakasa"\n')
        self.assertNotIn("pusulakasa", gizlilik.proje_adlari(self.kok))

    def test_elle_listedeki_harita_adi_yine_denetlenir(self) -> None:
        (self.ev / "gizlilik.txt").write_text("yol-haritasi\n", encoding="utf-8")
        self.yaz("motor/a.py", "HARITA = 'yol-haritasi'\n")
        self.assertEqual(self.turler()["motor/a.py"], {"terim"})

    def acik_kimlik(self, ad: str = "Zorbalak Dener", **ek: object) -> None:
        adres = "https://github.com/zorbalak/depo"
        yazar: dict[str, object] = {"name": ad, "url": "https://github.com/zorbalak", **ek}
        eklenti = {"name": "yh", "author": yazar, "homepage": adres, "repository": adres}
        self.yaz(".claude-plugin/plugin.json", json.dumps(eklenti) + "\n")
        pazar = {"name": "depo", "owner": {"name": ad}, "plugins": [{"name": "yh", "source": "./"}]}
        self.yaz(".claude-plugin/marketplace.json", json.dumps(pazar) + "\n")

    def test_acik_kimlik_istisnasi(self) -> None:
        self.acik_kimlik()
        self.yaz(
            "README.md",
            "    /plugin marketplace add zorbalak/depo\n    git clone https://github.com/zorbalak/depo.git x\n"
            "Ana sayfa: github.com/zorbalak/depo\n",
        )
        self.yaz("LICENSE", "Copyright (c) 2026 Zorbalak Dener\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])
        kamu = gizlilik.kamu_kimligi(self.kok)
        for x in ("zorbalak dener", "https://github.com/zorbalak/depo", "github.com/zorbalak/depo", "zorbalak/depo"):
            self.assertIn(x, kamu)

    def test_doldurulan_gercek_bicim_bulgusuz(self) -> None:
        """YAY-HER-1n-3: doldurulan kimliğin gerçek biçimi (git adı büyük harf, sahip tireli, repo büyük harf, sahip
        adresi owner.url'de) README kurulum satırlarıyla 0 bulgu verir; açık kimlik dışı gizli proje adı yine bulgudur."""
        self.git("config", "user.name", "ZORBALAK")
        sahip, adres = "https://github.com/zorbalak-ops", "https://github.com/zorbalak-ops/DEPO"
        yazar = {"name": "Zorbalak", "url": sahip}
        eklenti = {"name": "yh", "author": yazar, "homepage": adres, "repository": adres}
        self.yaz(".claude-plugin/plugin.json", json.dumps(eklenti, indent=2) + "\n")
        pazar = {"name": "depo", "owner": yazar, "plugins": [{"name": "yh", "source": "./"}]}
        self.yaz(".claude-plugin/marketplace.json", json.dumps(pazar, indent=2) + "\n")
        self.yaz(
            "README.md",
            f"    /plugin marketplace add {adres}\n"
            f'    git clone {adres} "$HOME/.yh" && python3 "$HOME/.yh/kur.py"\n'
            "Kısa yol: zorbalak-ops/DEPO · Yazan: Zorbalak\n",
        )
        self.assertEqual([b.metin() for b in gizlilik.denetle(self.kok)], [])
        kamu = gizlilik.kamu_kimligi(self.kok)
        for x in ("zorbalak", sahip, adres.lower(), "zorbalak-ops/depo", "github.com/zorbalak-ops"):
            self.assertIn(x, kamu)
        self.yaz("motor/a.py", "# mavibalina_kask notu\n")
        self.assertEqual(self.turler(), {"motor/a.py": {"terim"}})

    def test_gercek_kimlik_paketle_uyumlu(self) -> None:
        """Gerçek paketteki doldurulan adres README'de geçer ve açık kimlikte: istisna gerçek ad/adrese göre güncel."""
        eklenti = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        kamu = gizlilik.kamu_kimligi(KOK)
        adres = eklenti["repository"]
        self.assertNotIn("<repo-url>", adres)
        self.assertIn(adres.lower(), kamu)
        self.assertIn(eklenti["author"]["name"].lower(), kamu)
        for belge in ("README.md", "README.en.md"):
            self.assertIn(adres, (KOK / belge).read_text(encoding="utf-8"), belge)

    def test_acik_kimlik_disinda_yine_bulgu(self) -> None:
        self.acik_kimlik(email=GIT_EPOSTA)
        self.yaz("motor/a.py", "# zorbalak notu; mavibalina_kask\n")
        t = self.turler()
        self.assertEqual(t["motor/a.py"], {"terim"})
        self.assertEqual(t[".claude-plugin/plugin.json"], {"e-posta", "terim"})  # e-posta istisna almaz

    def test_kisa_gorunen_ad_uzun_adi_ortmez(self) -> None:
        self.acik_kimlik(ad="Zorbalak")
        self.yaz("LICENSE", "Copyright (c) 2026 Zorbalak\n")
        self.yaz("README.md", "Yazan: Zorbalak Dener\n")
        t = self.turler()
        self.assertNotIn("LICENSE", t)
        self.assertEqual(t["README.md"], {"terim"})

    def karar(self, no: int, soru: str, cevap: str, kaynak: str = "kisi") -> None:
        govde = "---\ntur: karar\nid: K-{no:04d}\nkaynak: {kaynak}\n---\n# K-{no:04d} {soru}\n- Soru: {soru}\n- Cevap: {cevap}\n"
        self.yaz(f"yol-haritasi/kararlar/K-{no:04d} x.md", govde.format(no=no, kaynak=kaynak, soru=soru, cevap=cevap))

    def test_yazar_adi_karari_istisna(self) -> None:
        """Kişinin "görünen yazar adı" sorusuna cevabı açık kimlik; ret, başka soru ya da başka kaynak değil."""
        self.karar(1, "Repo adresi ve görünen yazar adı ne olsun?", "Zorbalak olsun (panelden, 2026-11-28)")
        self.karar(2, "Görünen yazar adı ne olsun?", "Bekle, sonra sor (panelden, 2026-11-28)")
        self.karar(3, "Renk ne olsun?", "Mavibalina olsun")
        self.karar(4, "Görünen yazar adı?", "Kertenkele olsun", kaynak="operator")
        self.assertEqual(gizlilik.yazar_kararlari(self.kok), {"Zorbalak olsun"})
        kamu = gizlilik.kamu_kimligi(self.kok)
        self.assertIn("zorbalak olsun", kamu)
        self.assertTrue(gizlilik.serbest_mi('"cevap": "Zorbalak olsun (panelden, 2026-11-28)"', "zorbalak", kamu))
        self.assertFalse(gizlilik.serbest_mi("Zorbalak olsun; ayrıca zorbalak_kask", "zorbalak", kamu), "istisna dışı geçiş")
        self.assertTrue(gizlilik.serbest_mi("hiç geçmiyor", "zorbalak", kamu))

    def test_bozuk_eklenti_bilgisi_istisnasiz(self) -> None:
        self.yaz(".claude-plugin/plugin.json", "{bozuk\n")
        self.assertEqual(gizlilik.kamu_kimligi(self.kok), set())

    def test_cli_bulgu_varsa_1(self) -> None:
        self.yaz("motor/a.py", f"x = '{EPOSTA}'\n")
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "gizlilik"])
        self.assertEqual(kod, 1)
        self.assertIn("gizlilik: 1 bulgu", cikti.getvalue())
        (self.kok / "motor" / "a.py").write_text("x = 1\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--kok", str(self.kok), "gizlilik"]), 0)


if __name__ == "__main__":
    unittest.main()

"""MOT-EKP-4a: ana makinede `yh ekip al` — laptopun ekip dalı listelenir, birleşik hâliyle geçici ağaçta sınanır,
kişi onayıyla ana dala birleşir; üretilen notlar yeniden yazılır, ana kök sınamada değişmez."""

from __future__ import annotations

import io
import subprocess
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.test_ekip_kos import EkipKurulum, git, paket_kodu
from yolharitasi import cli, ekip_kos, islem, kos, olay
from yolharitasi.hata import YhHata


class EkipAlTesti(EkipKurulum):
    def laptop_isi(self) -> tuple[str, str]:
        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "laptop.txt").write_text("laptop\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, k.upper(), "laptop işi", "x")
        return k, f"yh/laptop/{k}"

    def test_liste_temiz_dal(self) -> None:
        _, dal = self.laptop_isi()
        liste = ekip_kos.dallar(self.ayar)
        self.assertEqual([(d.dal, d.cakisma) for d in liste], [(dal, [])])
        self.assertIn(f"- {dal} · 1 commit", ekip_kos.dallar_metni(liste))

    def test_sina_ana_koke_dokunmaz(self) -> None:
        _, dal = self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        gorulen: list[Path] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            gorulen.append(dizin)
            self.assertTrue((dizin / "laptop.txt").is_file())  # birleşik hâl
            self.assertTrue(git(dizin, "branch", "--show-current").startswith("yh-sina/"), "dalsız HEAD değil")
            return 0, "Ran 3 tests in 0.1s\n\nOK\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            metin = ekip_kos.sina(self.ayar, dal, calistir)
        self.assertIn("test geçti · 3 test, 0 başarısız", metin)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertFalse((self.kok / "laptop.txt").exists())
        self.assertFalse(gorulen[0].exists(), "geçici ağaç silindi")
        self.assertEqual(git(self.kok, "branch", "--list", "yh-sina/*"), "", "geçici dal silindi")

    def test_sina_etkilenen_kipinde_yalniz_bagli_test(self) -> None:
        """`[ekip] sina = "etkilenen"`: tam takım koşmaz; dalın getirdiği yeni test dosyası seçilir."""
        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "tests").mkdir(exist_ok=True)
        (self.laptop / "tests" / "test_yeni_lap.py").write_text("import unittest\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, k.upper(), "laptop işi", "x")
        dal = f"yh/laptop/{k}"
        ayar = self.ayar
        ayar.ham.setdefault("ekip", {})["sina"] = "etkilenen"
        komutlar: list[str] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            komutlar.append(komut)
            return 0, "Ran 1 test in 0.1s\n\nOK\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest discover -s tests -t ."):
            metin = ekip_kos.sina(ayar, dal, calistir)
        self.assertIn("test geçti", metin)
        self.assertEqual(len(komutlar), 1)
        self.assertIn("tests.test_yeni_lap", komutlar[0])
        self.assertNotIn("discover", komutlar[0])

    def test_sina_bagli_test_yoksa_tam_takim(self) -> None:
        """S-0161: boş test seçimi geçti sayılmaz; tam takım koşar."""
        _, dal = self.laptop_isi()
        ayar = self.ayar
        ayar.ham.setdefault("ekip", {})["sina"] = "etkilenen"
        komutlar: list[str] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            komutlar.append(komut)
            return 1, "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"

        tam = "py -m unittest discover -s tests -t ."
        with mock.patch("yolharitasi.kos._test_komutu", return_value=tam):
            metin = ekip_kos.sina(ayar, dal, calistir)
        self.assertEqual(komutlar, [tam])
        self.assertIn("test KIRIK", metin)
        self.assertIn("bağlı test yok, tam takım koştu", metin)

    def test_sina_etkilenen_kipinde_her_zaman_listesi_eklenir(self) -> None:
        """S-0163: depo çapı bekçi testi import bağı olmadan da koşar; ağaçta olmayan yol atlanır."""
        (self.kok / "tests").mkdir(exist_ok=True)
        (self.kok / "tests" / "test_bekci_ornek.py").write_text("import unittest\n", encoding="utf-8")
        git(self.kok, "add", "tests/test_bekci_ornek.py")
        git(self.kok, "commit", "-q", "-m", "bekçi testi")
        ayar = self.ayar
        ayar.ham.setdefault("ekip", {})["her_zaman"] = ["tests/test_bekci_ornek.py", "tests/test_olmayan.py"]
        tam = "py -m unittest discover -s tests -t ."
        with mock.patch.object(ekip_kos, "_git", return_value=(0, "tests/test_yeni.py", "")):
            (self.kok / "tests" / "test_yeni.py").write_text("import unittest\n", encoding="utf-8")
            komut = ekip_kos.etkilenen_komut(ayar, self.kok, tam)
        self.assertEqual(komut, "py -m unittest tests.test_bekci_ornek tests.test_yeni")

    def test_uzun_secim_tam_takima_duser(self) -> None:
        """2026-12-10: komut satırına sığmayan seçim cmd.exe'de "command line is too long" verdi; tam takım koşar."""
        (self.kok / "tests").mkdir(exist_ok=True)
        yollar = [f"tests/test_{'u' * 40}_{i}.py" for i in range(400)]
        for y in yollar:
            (self.kok / y).write_text("import unittest\n", encoding="utf-8")
        tam = "py -m unittest discover -s tests -t ."
        komut = ekip_kos.etkilenen_komut(self.ayar, self.kok, tam, yollar)
        self.assertEqual(komut, tam)
        kisa = ekip_kos.etkilenen_komut(self.ayar, self.kok, tam, yollar[:3])
        self.assertIsNotNone(kisa)
        self.assertNotEqual(kisa, tam)
        self.assertLess(len(kisa or ""), ekip_kos.KOMUT_SINIRI)

    def test_her_zaman_listesi_bos_secimi_doldurmaz(self) -> None:
        """S-0161 korunur: bağlı test yoksa yalnız bekçiler değil tam takım koşar."""
        (self.kok / "tests").mkdir(exist_ok=True)
        (self.kok / "tests" / "test_bekci_ornek.py").write_text("import unittest\n", encoding="utf-8")
        ayar = self.ayar
        ayar.ham.setdefault("ekip", {})["her_zaman"] = ["tests/test_bekci_ornek.py"]
        with mock.patch.object(ekip_kos, "_git", return_value=(0, "laptop.txt", "")):
            self.assertIsNone(ekip_kos.etkilenen_komut(ayar, self.kok, "py -m unittest discover -s tests -t ."))

    def test_sina_kipi_ontanim_tam(self) -> None:
        ayar = self.ayar
        self.assertEqual(ekip_kos.sina_kipi(ayar), "tam")
        ayar.ham.setdefault("ekip", {})["sina"] = "bilinmez"
        self.assertEqual(ekip_kos.sina_kipi(ayar), "tam")
        ayar.ham["ekip"]["sina"] = "Etkilenen"
        self.assertEqual(ekip_kos.sina_kipi(ayar), "etkilenen")

    def test_birlestir_ana_dala_alir_notlari_uretir(self) -> None:
        k, dal = self.laptop_isi()
        metin = ekip_kos.birlestir(self.ayar, dal)
        self.assertIn(f"ekip al: {dal} → main birleşti", metin)
        self.assertTrue((self.kok / "laptop.txt").is_file())
        self.assertEqual(self.harita().madde(k).kutu, "x")
        self.assertEqual(git(self.kok, "status", "--porcelain"), "")
        self.assertEqual(ekip_kos.dallar(self.ayar), [])

    def test_birlestir_kirli_agacta_reddeder(self) -> None:
        _, dal = self.laptop_isi()
        (self.kok / "yarim.txt").write_text("x\n", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "çalışma ağacı temiz değil"):
            ekip_kos.birlestir(self.ayar, dal)

    def test_cli_al(self) -> None:
        _, dal = self.laptop_isi()
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "ekip", "al"]), 0)
        self.assertIn(dal, cikti.getvalue())


class EkipOtoAlTesti(EkipAlTesti):
    """Kişi isteği 2026-12-06: ana makinenin gece koşusu beklerken ekip dallarını sınayıp birleştirir ve iter."""

    test_liste_temiz_dal = None  # type: ignore[assignment]
    test_sina_ana_koke_dokunmaz = None  # type: ignore[assignment]
    test_birlestir_ana_dala_alir_notlari_uretir = None  # type: ignore[assignment]
    test_birlestir_kirli_agacta_reddeder = None  # type: ignore[assignment]
    test_cli_al = None  # type: ignore[assignment]

    def ac(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[ekip]\noto_al = true\n", encoding="utf-8")
        git(self.kok, "commit", "--quiet", "-am", "oto al açık")
        git(self.kok, "push", "--quiet", "origin", "main")  # itilmemiş elle commit ayrıca sınanırdı (S-0165)

    def al(self, rc: int = 0) -> tuple[list[str], list[Path]]:
        gorulen: list[Path] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            gorulen.append(dizin)
            return rc, "Ran 3 tests in 0.1s\n\nOK\n" if rc == 0 else "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            return ekip_kos.oto_al(self.ayar, calistir), gorulen

    def test_kapaliyken_hicbir_sey_yapmaz(self) -> None:
        self.laptop_isi()
        self.assertEqual(self.al()[0], [])

    def test_sinar_birlestirir_iter(self) -> None:
        self.ac()
        k, dal = self.laptop_isi()
        satirlar, gorulen = self.al()
        self.assertEqual(len(gorulen), 1)
        self.assertTrue(any(f"{dal} → main birleşti" in s for s in satirlar), satirlar)
        self.assertIn("ekip al: main itildi", satirlar)
        self.assertEqual(self.harita().madde(k).kutu, "x")
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), git(self.kok, "rev-parse", "origin/main"))
        self.assertEqual(ekip_kos.dallar(self.ayar), [])

    def test_kisi_durdurunca_dal_sinanmaz(self) -> None:
        self.ac()
        _, dal = self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        kos.dur_iste(self.ayar, kisi=True)
        satirlar, gorulen = self.al()
        self.assertEqual(gorulen, [], "durdurma isteğinde ~15 dk'lık sınama başlamaz")
        self.assertIn("ekip al: durdu (kişi durdurma istedi)", satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertEqual([d.dal for d in ekip_kos.dallar(self.ayar)], [dal])

    def test_kirik_dal_birlesmez_iki_kez_denenir(self) -> None:
        self.ac()
        _, dal = self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        for _ in range(ekip_kos.OTO_AL_DENEME):  # yükte yanlış kırmızıya karşı bir kez daha
            satirlar, gorulen = self.al(rc=1)
            self.assertTrue(any("KIRIK" in s for s in satirlar), satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertEqual(self.al(rc=1), ([], []))  # aynı uç commit artık sınanmaz
        self.assertEqual([d.dal for d in ekip_kos.dallar(self.ayar)], [dal])  # kişiye kaldı

    def test_motor_degisince_arac_hatasi_redi_sayilmaz(self) -> None:
        """2026-12-10: 0 testlik KIRIK (komut satırı uzun) iki kez reddedildi; motor düzelince dal yeniden sınanır."""
        self.ac()
        _, dal = self.laptop_isi()
        uc = git(self.laptop, "rev-parse", dal)
        d = self.ayar.durum_dizini
        neden = f"ekip al: {dal} birleşik hâlde test KIRIK · 0 test, 0 başarısız"
        for _ in range(ekip_kos.OTO_AL_DENEME):
            olay.yaz(d, "ekip_oto_al_red", dal=dal, uc=uc, neden=neden)
        self.assertEqual(self.al(), ([], []), "motor değişmeden aynı uç sınanmaz")
        olay.yaz(d, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        satirlar, gorulen = self.al()
        self.assertEqual(len(gorulen), 1)
        self.assertTrue(any(f"{dal} → main birleşti" in s for s in satirlar), satirlar)

    def test_gercek_kirik_red_motor_degisince_de_sayilir(self) -> None:
        self.ac()
        _, dal = self.laptop_isi()
        uc = git(self.laptop, "rev-parse", dal)
        d = self.ayar.durum_dizini
        neden = f"ekip al: {dal} birleşik hâlde test KIRIK · 3 test, 1 başarısız"
        for _ in range(ekip_kos.OTO_AL_DENEME):
            olay.yaz(d, "ekip_oto_al_red", dal=dal, uc=uc, neden=neden)
        olay.yaz(d, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        self.assertEqual(self.al(), ([], []))

    def test_kirik_elle_commit_birlesimle_itilmez(self) -> None:
        self.ac()
        self.laptop_isi()
        (self.kok / "elle.py").write_text("x = 1\n", encoding="utf-8")
        git(self.kok, "add", "elle.py")
        git(self.kok, "commit", "--quiet", "-m", "yh elle: deneme")
        uzak = git(self.kok, "rev-parse", "origin/main")

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            kirik = (dizin / "elle.py").is_file()  # dal sınaması elle commit'li ana daldan açılır
            sinama = len(gorulen)
            gorulen.append(dizin)
            if kirik and sinama:
                return 1, "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"
            return 0, "Ran 3 tests in 0.1s\n\nOK\n"

        gorulen: list[Path] = []
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            satirlar = ekip_kos.oto_al(self.ayar, calistir)
        self.assertTrue(any("elle commit test KIRIK" in s for s in satirlar), satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "origin/main"), uzak)

    def test_yigili_dallarda_uc_once_sinanir(self) -> None:
        """2026-12-10: laptop dalları üst üste yığılı (her dal öncekini içerir). Alfabe sırasıyla tek tek sınama dal başına
        ~15 dk sürdü, alttaki kırık commit hepsini kırdı, düzeltmeyi taşıyan uç dal sıraya hiç gelmedi; masaüstü madde
        alamadı. Önce en çok commit taşıyan uç sınanır; geçerse alttakiler onunla gelir, ayrıca sınanmaz."""
        self.ac()
        k1, dal1 = self.laptop_isi()
        k2, dal2 = self.laptop_isi()
        git(self.kok, "fetch", "--quiet", "origin")
        alt = subprocess.run(
            ["git", "-C", str(self.kok), "merge-base", "--is-ancestor", f"origin/{dal1}", f"origin/{dal2}"],
            capture_output=True,
            check=False,
        )
        self.assertEqual(alt.returncode, 0, "kurulum yığılı dal üretmeli")
        satirlar, gorulen = self.al()
        self.assertEqual(len(gorulen), 1, satirlar)
        self.assertTrue(any(f"{dal2} → main birleşti" in s for s in satirlar), satirlar)
        self.assertEqual(self.harita().madde(k1).kutu, "x")
        self.assertEqual(self.harita().madde(k2).kutu, "x")
        self.assertEqual(ekip_kos.dallar(self.ayar), [])

    def test_ikinci_denemede_gecen_birlesir(self) -> None:
        self.ac()
        k, _ = self.laptop_isi()
        self.al(rc=1)
        satirlar, _ = self.al(rc=0)
        self.assertIn("ekip al: main itildi", satirlar)
        self.assertEqual(self.harita().madde(k).kutu, "x")

    def test_sifir_test_birlesmez(self) -> None:
        self.ac()
        _, dal = self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            satirlar = ekip_kos.oto_al(self.ayar, lambda k, d: (0, "Ran 0 tests in 0.0s\n\nOK\n"))
        self.assertTrue(any("test koşulmadı" in s for s in satirlar), satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertEqual([d.dal for d in ekip_kos.dallar(self.ayar)], [dal])

    def test_test_komutu_yoksa_birlesmez(self) -> None:
        self.ac()
        self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        with mock.patch("yolharitasi.kos._test_komutu", return_value=""):
            satirlar = ekip_kos.oto_al(self.ayar)
        self.assertTrue(any("test koşulmadı" in s for s in satirlar), satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)

    def test_kirli_agacta_dokunmaz(self) -> None:
        self.ac()
        self.laptop_isi()
        (self.kok / "yarim.txt").write_text("x\n", encoding="utf-8")
        git(self.kok, "fetch", "--quiet", "origin")  # koşuda seçim her tur fetch eder (ekip_kos.hazirla)
        self.assertEqual(self.al(), ([], []))
        # 2026-12-11: koruma artık sessiz değil; sebep kayıtta, olay bir kez, kalkınca silinir
        from yolharitasi import engel_iz, kos

        self.assertIn("yarim.txt", engel_iz.oku(self.ayar)["ekip_al"]["neden"])
        self.al()
        olaylar = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "koruma_engel"]
        self.assertEqual(len(olaylar), 1, "aynı sebep her turda yeniden yazılmaz")
        self.assertIn("koruma laptop dalı alınamıyor", kos.durum_metni(self.ayar))
        (self.kok / "yarim.txt").unlink()
        self.al()
        self.assertNotIn("ekip_al", engel_iz.oku(self.ayar))

    def test_sinama_sirasinda_kod_kirlenirse_birlestirmez(self) -> None:
        self.ac()
        self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            (self.kok / "yarim.py").write_text("x = 1\n", encoding="utf-8")  # kişi bu arada kod yazdı
            return 0, "Ran 3 tests in 0.1s\n\nOK\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            satirlar = ekip_kos.oto_al(self.ayar, calistir)
        self.assertIn("ekip al: ağaçta kod değişikliği var, birleştirilmedi", satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertIn("yarim.py", git(self.kok, "status", "--porcelain"))  # commit'lenmedi

    def test_dur_birlesimden_once_durdurur(self) -> None:
        self.ac()
        self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        durlar = iter([False])  # sınamadan önce dur yok, sınama sürerken koşu başladı
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            satirlar = ekip_kos.oto_al(
                self.ayar, lambda k, d: (0, "Ran 3 tests in 0.1s\n\nOK\n"), dur=lambda: next(durlar, True)
            )
        self.assertIn("ekip al: durdu (bu makinede koşu başladı)", satirlar)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)

    def test_dur_sinamadan_once_durdurur(self) -> None:
        """Motor kodu değişti / koşu başladı: ~15 dk'lık sınama hiç başlamaz."""
        self.ac()
        self.laptop_isi()
        sinanan: list[Path] = []
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            satirlar = ekip_kos.oto_al(
                self.ayar, lambda k, d: (sinanan.append(d), (0, "Ran 3 tests in 0.1s\n\nOK\n"))[1], dur=lambda: True
            )
        self.assertEqual(sinanan, [])
        self.assertIn("ekip al: durdu (bu makinede koşu başladı)", satirlar)

    def test_en_cok_bir_dal_sinanir(self) -> None:
        self.ac()
        self.laptop_isi()
        self.laptop_isi()  # ikinci iş birincinin üstünde: iki dal bekler
        self.assertEqual(len(ekip_kos.dallar(self.ayar)), 2)
        gorulen: list[Path] = []
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            ekip_kos.oto_al(self.ayar, lambda k, d: (gorulen.append(d), (1, "FAILED (failures=1)\n"))[1], en_cok=1)
        self.assertEqual(len(gorulen), 1)

class ElleKapiTesti(EkipKurulum):
    """S-0165: ana dala elle yapılan commit test kapısından geçmeden itilmez."""

    def commitle(self, yol: str, konu: str) -> str:
        hedef = self.kok / yol
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(f"{konu}\n", encoding="utf-8")
        git(self.kok, "add", "--", yol)
        git(self.kok, "commit", "--quiet", "-m", konu)
        return git(self.kok, "rev-parse", "HEAD")

    def it(self, rc: int) -> tuple[str, int]:
        kosan: list[str] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            kosan.append(komut)
            return rc, "Ran 3 tests in 0.1s\n\nOK\n" if rc == 0 else "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            return ekip_kos.ana_it(self.ayar, calistir), len(kosan)

    def uzak_uc(self) -> str:
        return git(self.kok, "ls-remote", "origin", "refs/heads/main").split()[0]

    def test_kirik_elle_commit_itilmez_iki_kez_sinanir(self) -> None:
        once = self.uzak_uc()
        self.commitle("arac.py", "yh elle: deneme")
        for _ in range(ekip_kos.OTO_AL_DENEME):
            not_, n = self.it(rc=1)
            self.assertIn("itilmedi", not_)
            self.assertEqual(n, 1)
        not_, n = self.it(rc=1)
        self.assertIn("itilmedi", not_)
        self.assertEqual(n, 0)  # aynı uç bir daha sınanmaz
        self.assertEqual(self.uzak_uc(), once)

    def test_sifir_test_elle_commiti_itmez(self) -> None:
        once = self.uzak_uc()
        self.commitle("arac.py", "yh elle: deneme")
        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            not_ = ekip_kos.ana_it(self.ayar, lambda k, d: (0, "Ran 0 tests in 0.0s\n\nOK\n"))
        self.assertIn("itilmedi", not_)
        self.assertEqual(self.uzak_uc(), once)

    def test_gecen_elle_commit_itilir(self) -> None:
        uc = self.commitle("arac.py", "düzeltme")
        self.assertEqual(self.it(rc=0), ("ekip: main itildi", 1))
        self.assertEqual(self.uzak_uc(), uc)

    def test_duzeltme_commiti_yeniden_sinanir(self) -> None:
        self.commitle("arac.py", "bozuk")
        self.it(rc=1)
        uc = self.commitle("arac.py", "onarım")
        self.assertEqual(self.it(rc=0), ("ekip: main itildi", 1))
        self.assertEqual(self.uzak_uc(), uc)

    def test_isci_commiti_ve_harita_notu_sinanmadan_itilir(self) -> None:
        self.commitle("arac.py", "yh gece: MOT-X-1 iş")
        not_yolu = (self.ayar.harita / "elle-not.md").relative_to(self.kok).as_posix()
        uc = self.commitle(not_yolu, "not yazdım")
        self.assertEqual(self.it(rc=1), ("ekip: main itildi", 0))
        self.assertEqual(self.uzak_uc(), uc)

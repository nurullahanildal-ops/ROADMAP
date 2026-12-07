from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import bilgi, gorunum, kurulum
from yolharitasi.ayar import yukle
from yolharitasi.dogrula import dogrula
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita

KOK = Path(__file__).resolve().parent.parent


def hatalar(bulgular: list) -> list[str]:  # type: ignore[type-arg]
    return [b.mesaj for b in bulgular if b.seviye == "hata"]


class DogrulaTesti(KasaTesti):
    def test_ornek_kasa_temiz(self) -> None:
        self.assertEqual(hatalar(dogrula(self.ayar)), [])

    def test_hatalar_yakalanir(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Bozuk.md",
            '---\ntur: alan\nkod: UI-BZK\nkategori: "[[UI-UX]]"\n---\n# Bozuk\n\n'
            "- [x] **1** kanıtsız [id:: ui-bzk-1] ^ui-bzk-1\n"
            "- [ ] **2** kimliksiz\n"
            "- [ ] **3** yabancı [id:: ui-ajn-1] ^ui-ajn-1\n"
            "- [ ] **4** bilinmeyen [id:: ui-bzk-4] [dependsOn:: yok-1] ^ui-bzk-4\n"
            "- [/] **5** ikinci yapılan [id:: ui-bzk-5] ^ui-bzk-5\n"
            "- [/] **6** üçüncü yapılan [id:: ui-bzk-6] ^ui-bzk-6\n"
            "- [ ] **7** a [id:: ui-bzk-7] [dependsOn:: ui-bzk-8] ^ui-bzk-7\n"
            "- [ ] **8** b [id:: ui-bzk-8] [dependsOn:: ui-bzk-7] ^ui-bzk-8\n",
        )
        h = " | ".join(hatalar(dogrula(self.ayar)))
        for parca in (
            "kanıtsız [x]",
            "`[id:: …]` yok",
            "kimlik alan koduyla başlamıyor",
            "bilinmeyen bağımlılık",
            "aynı anda tek [/]",
            "döngü: UI-BZK-7 -> UI-BZK-8",
            "kimlik iki kez",
        ):
            self.assertIn(parca, h)

    def test_dosyasi_silinen_acik_madde_uyarilir(self) -> None:
        """EKO-KSF-17: silinen dosyaya bağlı açık madde uyarılır; henüz yazılmamış dosya sayılmaz."""

        def git(*a: str) -> None:
            ayar = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "-C", str(self.ayar.kok), *ayar, *a], check=True, capture_output=True)

        git("init", "-q")
        eski = self.ayar.kok / "eski_yuva.py"
        eski.write_text("x = 1\n", encoding="utf-8")
        git("add", "eski_yuva.py")
        git("commit", "-qm", "ekle")
        self.not_yaz(
            "alanlar/UI-UX/Silme.md",
            '---\ntur: alan\nkod: UI-SIL\nkategori: "[[UI-UX]]"\n---\n# Silme\n\n'
            "- [ ] **1** bağlı [id:: ui-sil-1] ^ui-sil-1\n  - dosyalar:: eski_yuva.py\n"
            "- [ ] **2** yeni dosya [id:: ui-sil-2] ^ui-sil-2\n  - dosyalar:: yeni_dosya.py\n"
            "- [-] **3** iptal [id:: ui-sil-3] ^ui-sil-3\n  - dosyalar:: eski_yuva.py\n",
        )

        def uyarilar() -> list[str]:
            return [b.mesaj for b in dogrula(self.ayar) if b.mesaj.startswith("dosyası silinmiş")]

        self.assertEqual(uyarilar(), [])
        git("rm", "-q", "eski_yuva.py")
        git("commit", "-qm", "sil")
        u = uyarilar()
        self.assertEqual(len(u), 1, u)
        self.assertIn("UI-SIL-1 (eski_yuva.py)", u[0])

    def test_buyuk_not_siniri_tek_kok_istisnasi(self) -> None:
        """K-0055: 8 KB üstü not, tek kök maddeliyse uyarı yok; iki kök maddeliyse var."""
        baslik = '---\ntur: alan\nkod: UI-BYK\nkategori: "[[UI-UX]]"\n---\n# Büyük\n\n'
        dolgu = "".join(f"  - not:: {'x' * 80} {i}\n" for i in range(110))
        tek = baslik + "- [ ] **1** kök [id:: ui-byk-1] ^ui-byk-1\n" + dolgu
        self.not_yaz("alanlar/UI-UX/Büyük.md", tek)
        self.assertEqual([u for u in dogrula(self.ayar) if "8 KB" in str(u)], [])
        iki = tek + "- [ ] **2** ikinci kök [id:: ui-byk-2] ^ui-byk-2\n"
        self.not_yaz("alanlar/UI-UX/Büyük.md", iki)
        self.assertTrue([u for u in dogrula(self.ayar) if "8 KB" in str(u)])

    def test_kisi_degerleri(self) -> None:
        # Hat kapanışı `kisi:: onay` yazar (hat.py); dogrula bunu uyarısız geçmeli (MOT-BAS-4).
        self.not_yaz(
            "alanlar/UI-UX/Kisi.md",
            '---\ntur: alan\nkod: UI-KIS\nkategori: "[[UI-UX]]"\n---\n# Kisi\n\n'
            "- [ ] **1** a [id:: ui-kis-1] ^ui-kis-1\n  - kisi:: onay\n"
            "- [ ] **2** b [id:: ui-kis-2] ^ui-kis-2\n  - kisi:: karar\n"
            "- [ ] **3** c [id:: ui-kis-3] ^ui-kis-3\n  - kisi:: el\n"
            "- [ ] **4** d [id:: ui-kis-4] ^ui-kis-4\n  - kisi:: §8\n"
            "- [ ] **5** e [id:: ui-kis-5] ^ui-kis-5\n  - kisi:: ben\n",
        )
        kisi = [b.mesaj for b in dogrula(self.ayar) if b.mesaj.startswith("kisi::")]
        self.assertEqual(kisi, ["kisi:: karar | el | onay | §8 olmalı (ben)"])

    def test_efor_yok_uyarir_ekle_yazar(self) -> None:
        # MOT-KOS-16: efor:: yazılmamış açık yaprak uyarılır; `yh ekle` Claude yazmazsa tablo yedeğini yazar.
        from yolharitasi import islem

        self.not_yaz(
            "alanlar/UI-UX/Efor.md",
            "---\ntur: alan\nkod: UI-EFR\nkategori: \"[[UI-UX]]\"\n---\n# Efor\n\n"
            "- [ ] **1** a [id:: ui-efr-1] ^ui-efr-1\n"
            "- [ ] **2** b [id:: ui-efr-2] ^ui-efr-2\n"
            "  - efor:: opus-high\n",
        )
        efor = [b.mesaj for b in dogrula(self.ayar) if b.mesaj.startswith("efor::") and "ui-efr" in b.mesaj.lower()]
        self.assertEqual(len(efor), 1)
        self.assertIn("ui-efr-1", efor[0].lower())
        kimlik = islem.ekle(self.ayar, "UI-EFR", "yeni iş")
        verilen = islem.ekle(self.ayar, "UI-EFR", "zor iş", alanlar={"efor": "opus-xhigh"})
        h = Harita.yukle(self.ayar)
        self.assertEqual(h.madde(verilen).deger("efor"), "opus-xhigh")
        self.assertTrue(h.madde(kimlik).deger("efor"))
        self.assertFalse([b for b in dogrula(self.ayar) if b.mesaj.startswith("efor::") and kimlik in b.mesaj.lower()])

    def test_bicim_surumu(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8").replace("bicim = 1", "bicim = 2"), encoding="utf-8")
        self.assertIn("biçim sürümü 2", " ".join(hatalar(dogrula(self.ayar))))

    def test_simdi_kisa(self) -> None:
        h = self.harita()
        s = gorunum.simdi(h)
        self.assertLessEqual(len(s.encode("utf-8")), 1024)
        self.assertIn("▶ BE-SES-2 Node yolunu kapat", s)
        g = gorunum.goster(h, h.madde("ui-ajn-1b"))
        self.assertLessEqual(len(g.encode("utf-8")), 2048)
        self.assertIn("bekliyor: BE-SES-2", g)

    def test_uret_simdi_md(self) -> None:
        yol = gorunum.uret(self.ayar)[0]
        metin = yol.read_text(encoding="utf-8")
        self.assertEqual(yol.name, "SIMDI.md")
        self.assertIn("▶ **[[Ses yolu#^be-ses-2|BE-SES-2]]**", metin)
        self.assertIn("## Kişi kararı bekliyor", metin)
        self.assertIn("kapı: korunan yol", metin)
        self.assertNotIn(b"\r\n", yol.read_bytes())


class InitTesti(unittest.TestCase):
    def test_init_iskelet_ve_ustune_yazmaz(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-init-"))
        try:
            olusan = kurulum.init(d, ad="Deneme", kod="DN")
            self.assertTrue((d / ".yolharitasi.toml").is_file())
            self.assertTrue((d / "yol-haritasi" / "kategoriler" / "UI-UX.md").is_file())
            self.assertTrue((d / "yol-haritasi" / "kategoriler" / "Güvenlik ve onay.md").is_file())
            self.assertTrue((d / "yol-haritasi" / "_durum" / "olaylar.jsonl").is_file())
            self.assertGreater(len(olusan), 5)
            self.assertEqual(kurulum.init(d), [])
            self.assertEqual(hatalar(dogrula(yukle(d))), [])
        finally:
            gecici_sil(d)

    def test_init_hafiza_klasoru_ve_ayar_satiri(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-init-"))
        try:
            kurulum.init(d, ad="Deneme", kod="DN")
            ayar = yukle(d)
            self.assertEqual(ayar.ham["baglayicilar"]["hafiza"], "yol-haritasi/hafiza")
            indeks = d / "yol-haritasi" / "hafiza" / "00_INDEX.md"
            self.assertEqual(indeks.read_bytes(), b"# Haf\xc4\xb1za dersleri\n\n")
            bilgi.ders_yaz(ayar, "Deneme dersi", "belirti", "sebep", "çözüm")
            self.assertIn("[[Deneme dersi]]", indeks.read_text(encoding="utf-8"))
        finally:
            gecici_sil(d)

    def test_init_var_olan_ayara_satir_ekler_klasore_dokunmaz(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-init-")).resolve()  # CI TEMP kısa yol (RUNNER~1)
        try:
            kurulum.init(d, ad="Deneme", kod="DN")
            ayar_yolu = d / ".yolharitasi.toml"
            eski = ayar_yolu.read_text(encoding="utf-8").split("[baglayicilar]")[0].rstrip("\n")
            ayar_yolu.write_text(eski + '\n\n[baglayicilar]\nbeyin = "../BEYIN"\n', encoding="utf-8", newline="\n")
            hafiza = d / "yol-haritasi" / "hafiza"
            shutil.rmtree(hafiza)
            hafiza.mkdir()
            (hafiza / "kendi.md").write_text("kişinin notu\r\n", encoding="utf-8", newline="")
            olusan = kurulum.init(d)
            self.assertEqual(olusan, [ayar_yolu])
            ayar = yukle(d)
            self.assertEqual(ayar.ham["baglayicilar"], {"beyin": "../BEYIN", "hafiza": "yol-haritasi/hafiza"})
            self.assertEqual([p.name for p in hafiza.iterdir()], ["kendi.md"])
            self.assertEqual((hafiza / "kendi.md").read_bytes(), "kişinin notu\r\n".encode())
            self.assertNotIn(b"\r\n", ayar_yolu.read_bytes())
            self.assertEqual(kurulum.init(d), [])
        finally:
            gecici_sil(d)

    def test_init_baglayicisiz_ayara_bolum_ekler(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-init-"))
        try:
            ayar_yolu = d / ".yolharitasi.toml"
            st = kurulum.ayar_metni("Deneme", "DN", "yazilim", ".", "harita")
            kes = st.index("[baglayicilar]")
            ayar_yolu.write_text("\n".join(st[: kes - 1]) + "\n", encoding="utf-8", newline="\n")
            kurulum.init(d)
            self.assertEqual(yukle(d).ham["baglayicilar"], {"hafiza": "harita/hafiza"})
            self.assertTrue((d / "harita" / "hafiza" / "00_INDEX.md").is_file())
        finally:
            gecici_sil(d)


class CliTesti(KasaTesti):
    def yh(self, *a: str) -> subprocess.CompletedProcess[str]:
        ortam = dict(os.environ, PYTHONPATH=str(KOK / "motor"), PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-m", "yolharitasi", "--kok", str(self.kok), *a],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=ortam,
            check=False,
        )

    def test_akis(self) -> None:
        r = self.yh("simdi")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("▶ BE-SES-2", r.stdout)
        r = self.yh("basla")
        self.assertIn("[/] BE-SES-2", r.stdout)
        r = self.yh("bitti", "BE-SES-2", "--kanit", "oldu")
        self.assertEqual(r.returncode, 2)
        self.assertIn("kanıt tanınmadı", r.stderr)
        r = self.yh("bitti", "BE-SES-2", "--kanit", "test 9/9")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.yh("ekle", "UI-AJN", "Yeni iş", "--bulundu", "be-ses-2", "--boyut", "S", "--sade", "Yeni iş kısaca")
        self.assertIn("+ UI-AJN-3 Yeni iş", r.stdout)
        r = self.yh("dogrula")
        self.assertEqual(r.returncode, 0, r.stdout)


class KendiHaritasiTesti(unittest.TestCase):
    """Motorun kendi haritası (depo kökünde `yol-haritasi/`) `yh dogrula` temiz olmalı."""

    def test_kendi_haritasi_temiz(self) -> None:
        if not (KOK / ".yolharitasi.toml").is_file():
            self.skipTest("kendi haritası henüz yok")
        self.assertEqual(hatalar(dogrula(yukle(KOK))), [])


if __name__ == "__main__":
    unittest.main()

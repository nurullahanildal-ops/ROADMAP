"""Başlangıç hattı uçtan uca (MOT-BAS-1j): boş projede `yh init`ten kod kapısı açılana kadar, yalnız CLI ile."""

from __future__ import annotations

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli, hat
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata
from yolharitasi.sira import sirala

KART = {
    "## Kabul\n": "## Kabul\n\n- örnek ses kaydı metne çevrilir (test)\n",
    "## Boyut gerekçesi\n": "## Boyut gerekçesi\n\nSes + çeviri + arayüz: üç dal, L.\n",
    "## İç tarama\n": "## İç tarama\n\nProjede kod yok (boş proje).\n",
    "## Sorgular\n": "## Sorgular\n\n- speech to text notes\n",
    "## Seçilen yol\n": "## Seçilen yol\n\nKendimiz yazarız, yerel model.\n",
    "## Neden hazırı değil\n": "## Neden hazırı değil\n\nAdayların hiçbiri yerel çalışmıyor.\n",
    "## Yapı taslağı\n": "## Yapı taslağı\n\n- 1 Ses kaydı\n",
    "## Etki\n": "## Etki\n\nYeni proje, etki yok.\n",
}
DEPOLAR = "".join(f"| ornek/depo{i} | 10 | 2026-01 | MIT | Python | 1 | reddet | örnek |\n" for i in range(1, 6))


class UctanUcaTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = Path(tempfile.mkdtemp(prefix="yh-uctan-"))
        self.kok = self._gecici / "boş proje"
        self.kok.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self._gecici, ignore_errors=True)

    def yh(self, *argv: str) -> str:
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            self.assertEqual(cli.calistir(["--kok", str(self.kok), *argv]), 0)
        return cikti.getvalue()

    def harita(self) -> Harita:
        return Harita.yukle(yukle(self.kok))

    def asama(self, ad: str) -> str:
        return next(str(m.kod) for m in self.harita().maddeler.values() if m.deger("asama") == ad)

    def etkin(self, kod: str) -> str:
        h = self.harita()
        return h.etkin(h.madde(kod))

    def basla_asama(self, ad: str) -> str:
        """İmleç yalnız hattı önerir: kimliksiz `basla` sıradaki aşamayı açar."""
        kod = self.asama(ad)
        self.assertIn(f"[/] {kod} ", self.yh("basla"), f"imleç {ad} aşamasında")
        return kod

    def test_bos_projede_hat_bastan_sona_kod_kapisi(self) -> None:
        # 0. Boş proje: init + harita kasası, ağa çıkmaz, indirme kökü proje içinde.
        self.yh("init", "--ad", "Sesli not", "--kod", "SNOT")
        ayar_yolu = self.kok / ".yolharitasi.toml"
        ayar_yolu.write_text(
            ayar_yolu.read_text(encoding="utf-8") + '\n[dosya]\nkok = "veri"\n\n[arastirma]\nag = "kapali"\n',
            encoding="utf-8",
        )
        self.yh("alan", "YON-HAT", "Başlangıç hattı", "--kategori", "YON", "--amac", "plan bitince kod")
        self.assertIn("12 aşama", self.yh("hat", "kur", "--alan", "YON-HAT"))
        self.assertIn("kod kapısı: kapalı", self.yh("hat", "durum"))

        # 1. amac: amaç + kapsam dışı kararı, kilometre (MVP).
        a = self.basla_asama("amac")
        self.yh("karar", "Ürün ne işe yarar?", "--cevap", "Sesle not alan kişisel not defteri", "--konu", "amac")
        self.yh("karar", "Kapsam dışı ne?", "--cevap", "bulut eşitleme yok; mobil yok", "--konu", "amac")
        self.yh("kilometre", "M1 Ses kaydı", "--hedef", "sesle not alınır", "--bitti", "test: kayıt", "--sira", "1")
        self.yh("bitti", a, "--kanit", "kişi: karar K-0001, K-0002 · 1 kilometre")

        # 2. skill: kurulu skill taraması (yalnız sahte kök; ev klasörüne bakmaz).
        a = self.basla_asama("skill")
        ev = self._gecici / "ev" / "skills" / "ses"
        ev.mkdir(parents=True)
        (ev / "SKILL.md").write_text("---\nname: ses\ndescription: speech to text\n---\n", encoding="utf-8")
        with mock.patch.object(hat, "skill_kokleri", lambda ayar: [ev.parent]):
            cikti = self.yh("hat", "skill", "--sorgu", "speech to text")
        self.assertIn("eşleşen 1", cikti)
        self.assertIn("ağ kapalı", cikti)
        self.yh("bitti", a, "--kanit", "kişi: skill kurulu ses, aday yok")

        # 3. benzer: kart kanıtlı olmadan önerilen kanıt reddedilir; kanıtlı olunca aynı kanıt kabul.
        a = self.basla_asama("benzer")
        self.yh("hat", "benzer")
        with self.assertRaisesRegex(YhHata, "kanıtlı değil: F-0001"):
            self.yh("bitti", a, "--kanit", "fikir: F-0001 kanitli")
        kart = next((self.kok / "yol-haritasi" / "fikirler").glob("F-0001*.md"))
        metin = kart.read_text(encoding="utf-8")
        for eski, yeni in KART.items():
            metin = metin.replace(eski, yeni, 1)
        metin = metin.replace("|---|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|---|\n" + DEPOLAR, 1)
        kart.write_text(metin, encoding="utf-8", newline="\n")
        self.assertIn("F-0001: kanitli", self.yh("fikir", "dogrula", "F-0001"))
        kapanis = self.yh("hat", "benzer").strip().splitlines()[-1]
        self.assertIn('--kanit "fikir: F-0001 kanitli"', kapanis, "hat benzer kapanış komutu verir")
        self.assertIn("kanıt: fikir", self.yh("bitti", a, "--kanit", "fikir: F-0001 kanitli"))

        # 4. indirme: kişi onayı, yh yer altına iner, sha256 ile kapanır.
        a = self.basla_asama("indirme")
        kayit = self.yh("hat", "indirme", "ekle", "Ses modeli", "--tur", "model", "--adres", "https://ornek/ses.zip").split()[0]
        self.assertEqual(self.etkin(kayit), "?", "indirme kişiye sorulur")
        self.yh("cevap", kayit, "indir")
        yer = Path(self.yh("yer", "indirme", kayit).strip())
        self.assertTrue(yer.is_relative_to(self.kok / "veri"), "indirme kökü projede")
        yer.mkdir(parents=True)
        (yer / "model.bin").write_bytes(b"model")
        self.assertIn("5 bayt", self.yh("hat", "indirme", "kaydet", kayit, "--yol", str(yer)))
        self.assertEqual(self.etkin(a), "x")

        # 5. dallar: şablon + projeye özgü dal, tek soruda onay, alan notları.
        a = self.basla_asama("dallar")
        self.yh("hat", "dallar", "ekle", "--sablon")
        self.yh("hat", "dallar", "ekle", "Ses kaydı", "--kod", "BE-SES", "--amac", "mikrofondan dosyaya")
        self.yh("hat", "dallar", "sor")
        self.yh("cevap", a, "onayla")
        self.assertIn("5 alan", self.yh("hat", "dallar", "uygula"))
        self.assertEqual(self.etkin(a), "x")

        # 6. kararlar: önerili sorular, tasarım geçilir, toplu kapanış.
        a = self.basla_asama("kararlar")
        dil = self.yh("hat", "kararlar", "ekle", "dil", "--soru", "Hangi dil?", "--secenek", "Python", "--secenek", "Go",
                      "--oneri", "Python").split()[0]  # fmt: skip
        alt = self.yh("hat", "kararlar", "ekle", "altyapi", "--soru", "Veri nerede?", "--secenek", "SQLite",
                      "--secenek", "dosya", "--oneri", "SQLite").split()[0]  # fmt: skip
        self.yh("hat", "kararlar", "gec", "tasarim", "--neden", "kişi: ilk sürüm komut satırı")
        self.assertIn("2 soru", self.yh("sor", "bekleyen_sorular"), "sorular toplu")
        self.yh("cevap", dil, "Python")
        self.yh("cevap", alt, "SQLite")
        self.assertIn("aşama kapandı", self.yh("hat", "kararlar", "kapat"))

        # 7. test: komutlar dil kararından, bitti tanımı + kanıt biçimi tek soruda; [tarif] + test iskeleti TST dalında.
        a = self.basla_asama("test")
        self.assertIn("3 komut önerisi eklendi", self.yh("hat", "test", "ekle", "--sablon"))
        self.assertIn("eklendi", self.yh("hat", "test", "ekle", "bicim", "--komut", "ruff format --check ."))
        self.yh("hat", "test", "sor")
        self.yh("cevap", a, "onayla")
        self.assertIn("[tarif] 4 komut", self.yh("hat", "test", "uygula"))
        self.assertEqual(yukle(self.kok).ham["tarif"]["bicim"], "ruff format --check .")
        self.assertEqual(self.etkin(a), "x")
        iskelet = next(m for m in self.harita().maddeler.values() if m.deger("iskelet") == "test")
        self.assertEqual(iskelet.alan.kod, "TST-OLC")

        # 8. hesap: kalemler + maliyet + gizli adlar + lisans tek soruda; .env.example, .gitignore, [proje] lisans.
        a = self.basla_asama("hesap")
        self.yh("hat", "hesap", "ekle", "Konuşma API", "--tur", "anahtar", "--maliyet", "5 USD/ay", "--gizli", "SES_API_KEY")
        self.yh("hat", "hesap", "lisans", "MIT")
        self.assertIn("1 ücretli, 1 gizli ad, lisans MIT", self.yh("hat", "hesap", "sor"))
        self.yh("cevap", a, "onayla")
        self.assertIn("LICENSE maddesi", self.yh("hat", "hesap", "uygula"))
        self.assertEqual((self.kok / ".env.example").read_text(encoding="utf-8").splitlines()[-1], "SES_API_KEY=")
        self.assertEqual(yukle(self.kok).ham["proje"]["lisans"], "MIT")
        self.assertEqual(self.etkin(a), "x")

        # 9. risk: belirsiz teknik karar küçük denemeyle (spike); sonucu kanıtlı karar, son deneme aşamayı kapatır.
        a = self.basla_asama("risk")
        d = self.yh("hat", "risk", "ekle", "ses", "--soru", "Türkçe ses tanıma yeter mi?", "--olcut", "WER < %15")
        d = d.split()[0]
        with self.assertRaisesRegex(YhHata, "yalnız kişi"):
            self.yh("hat", "risk", "sonuc", d, "--karar", "evet", "--kanit", "kişi: olur")
        cikti = self.yh("hat", "risk", "sonuc", d, "--karar", "evet: küçük model", "--kanit", "ölçüm WER 9")
        self.assertIn("aşama kapandı", cikti)
        self.assertEqual(self.etkin(a), "x")

        # 10. maddeler: dal dal ağaç, her dal tek soruda onay; kod maddeleri burada doğar, kapı kapalı.
        a = self.basla_asama("maddeler")
        ilk = self.yh("hat", "maddeler", "ac").splitlines()[0]
        self.assertIn("5 dal sıraya girdi: UI-BRK, BE-CEK, ALT-DIL, TST-OLC, BE-SES", ilk)
        kod_maddesi = ""
        for dal in ("UI-BRK", "BE-CEK", "ALT-DIL", "TST-OLC", "BE-SES"):
            ust = self.yh("ekle", dal, f"{dal} temeli").split()[1]
            kod_maddesi = self.yh("ekle", "-", f"{dal} ilk iş", "--ust", ust).split()[1]
            sira = next(c for c in self.harita().madde(a).cocuklar if c.deger("altdal") == dal)
            self.yh("hat", "maddeler", "sor")
            self.yh("cevap", str(sira.kod), "onayla")
            self.yh("hat", "maddeler", "kapat", "--acma")
        self.assertEqual(self.etkin(a), "x")
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            self.yh("basla", kod_maddesi)
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            self.yh("bitti", kod_maddesi, "--kanit", "test 1/1")
        self.assertTrue((self.kok / "yol-haritasi" / "Harita.canvas").is_file())

        # 11. duzen: klasörler + CLAUDE.md taslağı tek onayla; amaç satırı ilk amaç kararı.
        a = self.basla_asama("duzen")
        self.yh("hat", "duzen", "ekle", "--sablon")
        self.yh("hat", "duzen", "taslak")
        taslak = next((self.kok / "yol-haritasi" / "planlar").glob("*claude-md-taslagi.md")).read_text(encoding="utf-8")
        self.assertIn("Amaç: Sesle not alan kişisel not defteri (K-0001)", taslak)
        self.assertIn("- Kapsam dışı ne: bulut eşitleme yok; mobil yok (K-0002)", taslak)
        self.assertIn("**Dil:** Python", taslak)
        self.assertIn("test: `python -m unittest discover -s tests -t .`", taslak, "test aşamasının komutları")
        self.yh("hat", "duzen", "sor")
        self.yh("cevap", a, "onayla")
        self.yh("hat", "duzen", "uygula")
        self.assertNotIn(b"\r\n", (self.kok / "CLAUDE.md").read_bytes())
        self.assertTrue((self.kok / "src" / ".gitkeep").is_file())

        # 12. kapanis: doğrulama temiz; kişi onayı olmadan kapanmaz, onayla kod kapısı açılır.
        a = self.asama("kapanis")
        self.assertIn("0 hata", self.yh("dogrula"))
        self.assertIn("kapsam: boş", self.yh("kapsam"))
        with self.assertRaisesRegex(YhHata, "kişi onayı ister"):
            self.yh("bitti", a, "--kanit", "kişi: plan tamam")
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            self.yh("basla", kod_maddesi)
        self.yh("ayarla", a, "onay", "kişi 2026-11-26", "--neden", "kişi planı onayladı")
        self.yh("basla", a)
        self.yh("bitti", a, "--kanit", "kişi: plan kapanışı onaylandı")
        self.assertIn("kod kapısı: AÇIK", self.yh("hat", "durum"))
        self.assertEqual(sirala(self.harita())[0].id, iskelet.id, "ilk kod işi test iskeleti")
        self.assertIn(f"[/] {kod_maddesi}", self.yh("basla", kod_maddesi))
        self.yh("bitti", kod_maddesi, "--kanit", "test 1/1")
        self.assertIn("SONRAKİ ADIM", self.yh("devir"))


if __name__ == "__main__":
    unittest.main()

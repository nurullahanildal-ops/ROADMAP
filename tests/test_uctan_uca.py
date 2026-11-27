"""Başlangıç hattı uçtan uca (MOT-BAS-1j): boş projede `yh init`ten kod kapısı açılana kadar, yalnız CLI ile."""

from __future__ import annotations

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import bulgular, cli, hat, sira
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
    "## Yapı taslağı\n": "## Yapı taslağı\n\n- 1 Ses kaydı\n  - 1a Kayıt al\n",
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

    def asama(self, ad: str, son: bool = False) -> str:
        """Aşamanın kodu; `son`: en son kurulan hattınki (sonradan gelen dalın kısa hattı)."""
        kodlar = [str(m.kod) for m in self.harita().maddeler.values() if m.deger("asama") == ad]
        return kodlar[-1] if son else kodlar[0]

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
        self.assertIn("13 aşama", self.yh("hat", "kur", "--alan", "YON-HAT"))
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

        # 4. indirme: kişi onayı, yh yer altına iner, sha256 ölçülür, toplu kapanış.
        a = self.basla_asama("indirme")
        kayit = self.yh("hat", "indirme", "ekle", "Ses modeli", "--tur", "model", "--adres", "https://ornek/ses.zip").split()[0]
        self.assertEqual(self.etkin(kayit), "?", "indirme kişiye sorulur")
        self.yh("cevap", kayit, "indir")
        yer = Path(self.yh("yer", "indirme", kayit).strip())
        self.assertTrue(yer.is_relative_to(self.kok / "veri"), "indirme kökü projede")
        yer.mkdir(parents=True)
        (yer / "model.bin").write_bytes(b"model")
        self.assertIn("5 bayt", self.yh("hat", "indirme", "kaydet", kayit, "--yol", str(yer)))
        self.assertNotIn(self.etkin(a), ("x", "-"), "kaydet aşamayı erken kapatmaz")
        self.assertIn("1 kayıt kapandı", self.yh("hat", "indirme", "kapat"))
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

        # 12a. sorgu: motor taraması, KRİTİK açık değil (MOT-SRG-1f).
        s = self.asama("sorgu")
        self.assertIn("yh sorgula tara", self.yh("hat", "sorgu"))
        self.yh("sorgula", "tara")
        self.assertIn("aşama kapanabilir", self.yh("hat", "sorgu"))
        self.yh("bitti", s, "--kanit", "kişi: sorgu tarandı, KRİTİK açık 0")

        # 12. kapanis: doğrulama temiz; kişi onayı olmadan kapanmaz, onayla kod kapısı açılır.
        a = self.asama("kapanis")
        self.assertIn("dogrula: temiz", self.yh("dogrula"), "hat alan notu 8 KB'ı aşmaz (MOT-BAS-7)")
        self.assertIn("kapsam: boş", self.yh("kapsam"))
        with self.assertRaisesRegex(YhHata, "kişi onayı ister"):
            self.yh("bitti", a, "--kanit", "kişi: plan tamam")
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            self.yh("basla", kod_maddesi)
        self.assertIn("yh kapsam: boş", self.yh("hat", "kapanis"))
        self.assertIn("[?] onay sorusu kişiye", self.yh("hat", "kapanis", "sor"))
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            self.yh("basla", kod_maddesi)
        self.yh("cevap", a, "onayla")
        self.assertIn("kod kapısı AÇIK", self.yh("hat", "kapanis", "uygula"))
        self.assertIn("kod kapısı: AÇIK", self.yh("hat", "durum"))
        self.assertEqual(sirala(self.harita())[0].id, iskelet.id, "ilk kod işi test iskeleti")
        self.assertIn(f"[/] {kod_maddesi}", self.yh("basla", kod_maddesi))
        self.yh("bitti", kod_maddesi, "--kanit", "test 1/1")
        self.assertIn("SONRAKİ ADIM", self.yh("devir"))
        self.sonradan_dal()

    def sonradan_dal(self) -> None:
        """13. Sonradan gelen ana dal (MOT-BAS-1p): kod başladıktan sonra açılan dalda kısa hat bitmeden kod yok."""
        self.yh("alan", "UI-AYR", "Ayar ekranı", "--kategori", "UI", "--amac", "ses ayarları")
        ust = self.yh("ekle", "UI-AYR", "Ayar ekranı temeli").split()[1]
        yeni = self.yh("ekle", "-", "ayar kaydı", "--ust", ust).split()[1]
        with self.assertRaisesRegex(YhHata, "yeni dal UI-AYR planı yok"):
            self.yh("basla", yeni)
        self.assertNotIn(yeni, [m.kod for m in sirala(self.harita())], "imleç yeni dalı önermez")
        self.assertIn("yeni dal, planı yok (kodu bekler): UI-AYR", self.yh("hat", "durum"))
        with self.assertRaisesRegex(YhHata, "kod başladı"):
            self.yh("hat", "kur", "--alan", "YON-HAT")
        with self.assertRaisesRegex(YhHata, "dal zaten planda: BE-SES"):
            self.yh("hat", "kur", "--alan", "YON-HAT", "--dal", "BE-SES")
        self.assertIn("3 aşama (kısa hat", self.yh("hat", "kur", "--alan", "YON-HAT", "--dal", "UI-AYR"))
        with self.assertRaisesRegex(YhHata, "UI-AYR dalı planı bitmedi"):
            self.yh("basla", yeni)
        eski = self.yh("ekle", "BE-SES", "kayıt biçimi").split()[1]
        self.assertIn(f"[/] {eski}", self.yh("basla", eski), "planlı dala sonradan eklenen madde kod sürer")
        self.yh("bitti", eski, "--kanit", "test 1/1")

        dallar, maddeler, kapanis = (self.asama(ad, son=True) for ad in ("dallar", "maddeler", "kapanis"))
        self.yh("basla", dallar)
        with self.assertRaisesRegex(YhHata, "yalnız kendi dalını"):
            self.yh("hat", "dallar", "ekle", "Bulut", "--kod", "BE-BLT")
        self.yh("hat", "dallar", "ekle", "Ayar ekranı", "--kod", "UI-AYR", "--amac", "ses ayarları")
        self.yh("hat", "dallar", "sor")
        self.yh("cevap", dallar, "onayla")
        self.assertIn("1 alan (UI-AYR)", self.yh("hat", "dallar", "uygula"))
        self.yh("basla", maddeler)
        self.assertIn("1 dal sıraya girdi: UI-AYR", self.yh("hat", "maddeler", "ac").splitlines()[0])
        sira = next(c for c in self.harita().madde(maddeler).cocuklar if c.deger("altdal") == "UI-AYR")
        self.yh("hat", "maddeler", "sor")
        self.yh("cevap", str(sira.kod), "onayla")
        self.yh("hat", "maddeler", "kapat", "--acma")
        with self.assertRaisesRegex(YhHata, "UI-AYR dalı planı bitmedi"):
            self.yh("basla", yeni)
        self.assertIn("[?] onay sorusu kişiye: 1 açık madde, 1 alan", self.yh("hat", "kapanis", "sor"))
        self.yh("cevap", kapanis, "onayla")
        self.assertIn("kod kapısı AÇIK", self.yh("hat", "kapanis", "uygula"))
        self.assertIn(f"[/] {yeni}", self.yh("basla", yeni), "kısa hat bitince yeni dal kod sürer")
        self.assertIn("sonradan gelen dal: yh hat kur --alan YON-HAT --dal KAT-ALAN", self.yh("hat", "durum"))
        # MOT-BAS-7: hat notu dolunca alt maddeler devam notuna (`ust::`), hat ağacı bütün, her not ≤ 8 KB.
        hat_notlari = sorted((self.kok / "yol-haritasi" / "alanlar").rglob("Başlangıç hattı*.md"))
        self.assertGreater(len(hat_notlari), 1, "devam notu açıldı")
        self.assertTrue(all(y.stat().st_size <= 8 * 1024 for y in hat_notlari), [y.stat().st_size for y in hat_notlari])
        h = self.harita()
        bagli = [m for m in h.maddeler.values() if m.deger("ust")]
        self.assertTrue(bagli and all(m.ust is not None and m.ust.id == m.deger("ust") for m in bagli))
        self.assertIn("dogrula: temiz", self.yh("dogrula"))

    def yaz(self, goreli: str, metin: str = "x = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def denetim(self, tur: str) -> list:
        return [m for m in self.harita().maddeler.values() if str(m.deger("ice") or "").startswith(f"denetim:{tur}:")]

    def test_yarim_projede_uc_soru_maddelere_doner(self) -> None:
        """MOT-BAS-10e (F-0006): yarım projede ağaca dök → 3 soru (mimari, backend, yapı) → bulgular madde / tek soru;
        boşluk analizi (2e) denetimden sonra gelir."""
        # Örnek yarım proje: api ↔ cekirdek döngüsü, tanrı modül, Flask uç noktası boş except'li, kökte dağınık kod.
        self.yaz("requirements.txt", "flask>=3\n")
        self.yaz("cekirdek/__init__.py", "")
        self.yaz("cekirdek/ortak.py", "X = 1\n" * 900)
        self.yaz("cekirdek/is.py", "from api import uc\nfrom cekirdek import ortak\n")
        self.yaz("api/__init__.py", "")
        self.yaz(
            "api/uc.py",
            "from flask import Flask\nfrom cekirdek import ortak\n\napp = Flask(__name__)\n\n\n"
            "@app.get('/not/<int:nid>')\ndef oku(nid):\n    try:\n        return str(ortak.X + nid)\n"
            "    except Exception:\n        pass\n",
        )
        for i in range(4):
            self.yaz(f"arayuz/e{i}.py", "from cekirdek import ortak\nfrom api import uc\n")
        for i in range(5):
            self.yaz(f"modul{i}.py")
        self.yh("init", "--ad", "Not servisi", "--kod", "NOTS")
        ayar_yolu = self.kok / ".yolharitasi.toml"
        ayar_yolu.write_text(ayar_yolu.read_text(encoding="utf-8") + '\n[arastirma]\nag = "kapali"\n', encoding="utf-8")

        # 2d: var olanı ağaca dök; sıradaki adım boşluk analizi değil, mimari denetim (F-0006 sırası).
        agac = self.yh("yarim", "agac", "--uygula")
        self.assertIn("sıradaki: mimari denetim, 3 soru", agac)
        self.assertLess(agac.index("mimari denetim"), agac.index("boşluk analizi (MOT-BAS-2e)"), "2e denetimden sonra")
        self.yh("alan", "YON-DEN", "Mimari denetim", "--kategori", "YON", "--amac", "yarım projede 3 soru")
        dugum = self.yh("ekle", "YON-DEN", "Mimari denetim: 3 soru").split()[1]
        self.assertIn(f"[/] {dugum}", self.yh("basla", dugum))

        # Soru 1: amaç ↔ mimari. Amaç kararı, mimari kartı, gerekçeli öneri (menü değil), kart kanıtlı.
        with self.assertRaisesRegex(YhHata, "amaç yok"):
            self.yh("yarim", "mimari", "--fikir")
        self.yh("karar", "Proje ne için?", "--cevap", "Notları ağ üzerinden okuyan küçük servis", "--konu", "amac")
        self.assertIn("döngü", self.yh("yarim", "mimari", "--fikir"))
        kart = next((self.kok / "yol-haritasi" / "fikirler").glob("F-0001*.md"))
        metin = kart.read_text(encoding="utf-8")
        for eski, yeni in KART.items():
            if eski == "## Seçilen yol\n":
                yeni = (
                    "## Seçilen yol\n\ncevap: kısmen · kanıt: api ↔ cekirdek döngüsü · öneri: api yalnız çekirdeği"
                    " çağırır, çekirdek api'yi bilmez\n"
                )
            metin = metin.replace(eski, yeni, 1)
        metin = metin.replace("|---|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|---|\n" + DEPOLAR, 1)
        kart.write_text(metin, encoding="utf-8", newline="\n")
        self.assertIn("F-0001: kanitli", self.yh("fikir", "dogrula", "F-0001"))

        # Soru 2: backend. Soru 3: dosya yapısı. İkisi de bulguyu `bulundu:: <düğüm>` madde yazar.
        self.assertIn("boş", self.yh("yarim", "backend"))
        self.yh("yarim", "backend", "--uygula", "--dugum", dugum)
        self.yh("yarim", "yapi", "--uygula", "--dugum", dugum)

        # Bulgular: üç sorunun bulguları haritada; küçük doğrudan madde, büyük kisi:: karar + tek soru.
        cikti = self.yh("yarim", "bulgular", "--dugum", dugum, "--uygula", "--oneri", "hepsi")
        self.assertIn("soru kişiye", cikti)
        self.assertNotIn("sıradaki: boşluk analizi", cikti, "kişide soru varken boşluk analizine geçilmez")
        h = self.harita()
        dm = h.madde(dugum)
        for tur in ("mimari", "backend", "yapi"):
            maddeler = self.denetim(tur)
            self.assertTrue(maddeler, f"{tur} sorusu maddeye döndü")
            self.assertTrue(all(m.deger("bulundu") == dm.id for m in maddeler), tur)
        basliklar = {m.baslik: m for t in ("mimari", "backend", "yapi") for m in self.denetim(t)}
        dongu = next(m for b, m in basliklar.items() if b.startswith("Dallar arası döngü"))
        oneri = next(m for b, m in basliklar.items() if b.startswith("Mimari öneri"))
        dagınık = next(m for b, m in basliklar.items() if b.startswith("Kod kökte dağınık"))
        buyukler = [dongu, oneri, dagınık]
        for m in buyukler:
            self.assertEqual(m.deger("kisi"), "karar", m.baslik)
            self.assertEqual(sira.kapi(h, m), "kapı: kişi (karar)", "büyük onaysız sıraya girmez")
        kucuk = [m for m in basliklar.values() if m.deger("kisi") is None]
        self.assertTrue(any(b.startswith("Tanrı modül adayı") for b in (m.baslik for m in kucuk)), "küçük: doğrudan madde")
        self.assertTrue(any(m.baslik == "README yok" for m in kucuk))
        km = bulgular.karar_maddesi(h, dm.id)
        self.assertEqual(km.kutu, "?")
        for m in buyukler:
            self.assertIn(m.kod, km.deger("soru"), "bütün büyükler tek soruda")
        self.assertEqual(sum(1 for m in h.maddeler.values() if m.kutu == "?" and m.deger("bulundu") == dm.id), 1)
        self.assertNotIn(km.kod, [str(m.kod) for m in sirala(h)], "karar maddesi sürücüye iş olmaz")

        # Kişi tek turda cevaplar; onaylanan büyükler sıraya girer, sonra boşluk analizi.
        self.yh("cevap", km.kod, "hepsi")
        onay = self.yh("yarim", "bulgular", "--onay", "--dugum", dugum)
        self.assertIn(f"{len(buyukler)} onay", onay)
        self.assertIn("sıradaki: boşluk analizi (MOT-BAS-2e)", onay)
        h = self.harita()
        for m in buyukler:
            self.assertTrue(sira.onayli(h.madde(m.id)), m.baslik)
            self.assertNotEqual(sira.kapi(h, h.madde(m.id)), "kapı: kişi (karar)")
        self.assertEqual(h.madde(km.id).kutu, "x")
        tekrar = self.yh("yarim", "bulgular", "--dugum", dugum, "--uygula")
        self.assertIn("Yazıldı: 0 madde, 0 büyük", tekrar, "yeniden çalışınca eklemez")
        self.assertIn("sıradaki: boşluk analizi (MOT-BAS-2e)", tekrar)
        self.assertIn("dogrula: temiz", self.yh("dogrula"))
        self.yh("bitti", dugum, "--kanit", "kişi: 3 soru maddelere döndü, karar onaylandı")


if __name__ == "__main__":
    unittest.main()

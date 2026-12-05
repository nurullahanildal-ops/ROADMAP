"""Amacı geri çıkar (MOT-BAS-2b): tek cümle aday, kişi doğrular; istenen ↔ yapılmış sapma listesi."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import amac, bak, mimari
from yolharitasi.cli import main
from yolharitasi.dosya import gecici_sil

README = """# Kask

![rozet](x.svg)

Gözlüğü sabit tutan giyilebilir kask
gövdesi. Ağırlık kaska verilir.

## Özellikler

- Ped yuvası ve ped bağlantısı
- Fan kanalı ile havalandırma
- https://ornek.com/belge

## Kurulum

- python kur
- bağımlılıkları indir
"""

ROADMAP = """# Yol

- [x] Gövde kabuğu
- [x] Manyetik vizör kilidi
- [ ] Ped yuvası
- [ ] Kayış tokası
- [ ] Ped kılıfı rengi seçimi
"""

STATE = """# Durum

```
Amaç: örnek bloğundaki amaç sayılmaz
```

Amaç: Uzun süre rahat taşınan, yükü başa dağıtan VR başlığı.

## Açık
- [ ] kulaklık boşluğu
"""


def agac(kok: Path) -> dict[str, int]:
    return {p.relative_to(kok).as_posix(): p.stat().st_size for p in kok.rglob("*") if p.is_file() and ".git" not in p.parts}


@unittest.skipIf(shutil.which("git") is None, "git yok")
class AmacTesti(unittest.TestCase):
    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-C", str(self.proje), "-c", "user.name=t", "-c", "user.email=t@t", *a],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def yaz(self, goreli: str, metin: str) -> None:
        p = self.proje / goreli
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8", newline="\n")

    def commit(self, mesaj: str) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", mesaj)

    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-amaç-"))
        self.ev = self.d / "ev"
        self.proje = self.d / "kask"
        self.proje.mkdir()
        self.git("init", "-q", "-b", "main")
        self.yaz("README.md", README)
        self.yaz("pyproject.toml", '[project]\nname = "kask"\ndescription = "Gözlük sabit tutan giyilebilir kask gövdesi"\n')
        self.yaz("ROADMAP.md", ROADMAP)
        self.yaz("src/govde/kabuk.py", "K = 1\n")
        self.commit("Initial commit")
        self.yaz("src/govde/ped.py", "P = 1\n")
        self.commit("ped yuvası ilk hali")
        self.yaz("src/govde/toka.py", "T = 1\n")
        self.commit("kayış tokası eklendi")
        self.yaz("telemetri/gonder.py", "G = 1\n")
        self.yaz("telemetri/al.py", "A = 1\n")
        self.commit("telemetri gönderici")
        self.yaz("STATE.md", STATE)
        self.yaz(".env", "GIZLI=Amaç: gizli dosya okunmaz\n")
        self.yaz("TODO.secrets.md", "- [ ] gizli madde okunmaz\n")
        self.ortam = mock.patch.dict(os.environ, {"USERPROFILE": str(self.ev), "HOME": str(self.ev)})
        self.ortam.start()

    def tearDown(self) -> None:
        self.ortam.stop()
        gecici_sil(self.d)

    def test_adaylar_tek_cumle_birlesme_agirlik(self) -> None:
        a = amac.adaylar(self.proje)
        self.assertEqual(
            a[0].cumle, "Gözlüğü sabit tutan giyilebilir kask gövdesi.", "rozet atlanır, paragraf birleşir, tek cümle"
        )
        self.assertEqual(a[0].kaynaklar, ["README", "pyproject.toml"], "aynı şeyi söyleyenler birleşir, puan toplanır")
        self.assertEqual(
            a[1].cumle, "Uzun süre rahat taşınan, yükü başa dağıtan VR başlığı.", "açık Amaç: satırı tek kaynakla ikinci"
        )
        self.assertEqual(a[1].kaynaklar, ["STATE.md:7"], "kod bloğundaki örnek amaç atlanır, ilk gerçek satır")
        self.assertGreater(a[1].puan, a[2].puan, "açık Amaç: satırı commit adayından önde")
        tum = " ".join(x.cumle for x in a)
        self.assertNotIn("örnek bloğundaki", tum)
        self.assertNotIn("gizli", tum, "gizli dosya içeriği okunmaz")
        self.assertNotIn("Initial commit", tum, "genel ilk commit aday olmaz")
        self.assertIn("ped yuvası ilk hali", tum, "ilk anlamlı commit zayıf aday")
        self.assertEqual(a[-1].kaynaklar, ["ilk commit"])
        self.assertEqual(amac.tek_cumle("Kısa. " + "x" * 300)[-1], "…", "uzun cümle kesilir")

    def test_sapma_listesi(self) -> None:
        s = amac.cikar(self.proje)
        ist = {i.metin: i for i in s.istekler}
        self.assertNotIn("python kur", ist, "README'de istek başlığı dışındaki madde istek değil")
        self.assertNotIn("https://ornek.com/belge", ist, "yalnız bağlantı madde değil")
        self.assertEqual(ist["Ped yuvası ve ped bağlantısı"].durum, "-")
        self.assertEqual(ist["Ped yuvası"].durum, " ")
        self.assertEqual(ist["Gövde kabuğu"].kaynak, "ROADMAP.md:3")
        sp = amac.sapmalar(s)
        izsiz = {i.metin for i in sp["istenmiş, iz yok"]}
        self.assertIn("Fan kanalı ile havalandırma", izsiz)
        self.assertIn("kulaklık boşluğu", izsiz, "defter kutucuğu da istek")
        self.assertIn("Ped kılıfı rengi seçimi", izsiz, "3+ kökte tek kök örtüşmesi iz sayılmaz")
        self.assertNotIn("gizli madde okunmaz", ist, "gizli adlı plan dosyası okunmaz")
        self.assertEqual(
            {i.metin for i in sp["işaretli [x], iz yok"]}, {"Manyetik vizör kilidi"}, "gövde kabuğu dosya yolundan izli"
        )
        acik = {i.metin: i.iz for i in sp["açık [ ], iz var"]}
        self.assertEqual(set(acik), {"Ped yuvası", "Kayış tokası"})
        self.assertIn("kayış tokası eklendi", acik["Kayış tokası"], "iz: commit konusu")
        self.assertEqual(s.istenmemis, [("telemetri", 2)], "hiçbir istekte / amaçta geçmeyen kod klasörü")
        m = amac.metin(s)
        self.assertIn("**İstenmiş, iz yok", m)
        self.assertIn("← ", m)
        self.assertIn("telemetri (2 dosya)", m)
        self.assertLessEqual(len(m.encode("utf-8")), amac.CIKTI_SINIR)

    def test_dokuz_sinif(self) -> None:
        """MOT-DVR-8a: her istek dokuz sınıftan birine kanıtıyla düşer; kanıtsız belirsiz."""
        self.yaz(
            "ROADMAP.md",
            "# Yol\n\n- [x] Fatura raporu\n- [x] Sepet ekranı\n- [x] Arşiv servisi\n- [x] Profil listesi\n"
            "- [x] Ödeme akışı\n- [ ] Arama kutusu\n- [ ] Uzay modülü\n- [-] Telgraf desteği\n- ~~Disket yedeği~~\n"
            "- [x] Takvim senkronu\n- [x] Kupon motoru\n- [x] Hayalet özellik\n",
        )
        self.yaz("src/fatura.py", "F = 1\n")
        self.yaz("tests/test_fatura.py", "import unittest\n")
        self.yaz("web/components/sepet.tsx", "export const Sepet = () => null\n")
        self.yaz("api/arsiv.py", '@app.get("/arsiv")\ndef a(): ...\n')
        self.yaz("src/profil.py", "mockData = [1]\n")
        self.yaz("src/odeme.py", "O = 1\n")
        self.yaz("src/arama.py", "A = 1\n")
        self.yaz("src/takvim.py", "T = 1\n")
        self.yaz("src/kupon.py", "K = 1\n")
        self.commit("özellikler")
        self.yaz("notlar.txt", "x\n")
        self.commit("kupon motoru kaldırıldı")
        (self.proje / "src/kupon.py").unlink()
        self.commit("temizlik")
        dosyalar = amac._izlenen(self.proje)
        commit = amac.commitler(self.proje)
        liste = amac.istekler(self.proje)
        for i in liste:
            i.iz = amac.iz_bul(i.metin, commit, [(y, amac._yol_kokleri(y)) for y in dosyalar])
        taban = {"sonuc": {"test": {"ok": True}, "lint": {"ok": False, "dosyalar": ["src/odeme.py"], "kirmizi": []}}}
        amac.siniflandir(self.proje, liste, commit, dosyalar, taban)
        s = {i.metin: i.sinif for i in liste}
        beklenen = {
            "Fatura raporu": "doğrulandı",
            "Sepet ekranı": "yalnız UI",
            "Arşiv servisi": "yalnız backend",
            "Profil listesi": "sahte veri",
            "Ödeme akışı": "bozuk",
            "Arama kutusu": "kısmi",
            "Uzay modülü": "yapılmamış",
            "Telgraf desteği": "eskimiş",
            "Disket yedeği": "eskimiş",
            "Takvim senkronu": "belirsiz",
            "Kupon motoru": "eskimiş",
            "Hayalet özellik": "belirsiz",
        }
        self.assertEqual({k: s.get(k) for k in beklenen}, beklenen)
        self.assertEqual(set(beklenen.values()), set(amac.SINIFLAR))
        # MOT-DVR-27: kurulumu eksik komut ölçülmedi; dosyası da kırmızı adı da isteği bozuk yapmaz
        eksik = {"ok": False, "eksik": "bulunamayan paket: x", "dosyalar": ["src/odeme.py"]}
        eksik["kirmizi"] = ["tests.test_odeme_akisi"]
        amac.siniflandir(self.proje, liste, commit, dosyalar, {"sonuc": {"test": eksik}})
        self.assertEqual(next(i.sinif for i in liste if i.metin == "Ödeme akışı"), "belirsiz")
        # taban yoksa ya da dosya tabandan sonra değiştiyse doğrulandı denmez
        for t, degisen in (({}, set()), (taban, {"src/fatura.py"})):
            amac.siniflandir(self.proje, liste, commit, dosyalar, t, degisen)
            self.assertEqual(next(i.sinif for i in liste if i.metin == "Fatura raporu"), "belirsiz")
        # UI rotayı çağırınca iki taraf bağlı sayılır
        self.yaz("web/components/sepet.tsx", 'fetch("/arsiv")\n')
        amac.siniflandir(self.proje, liste, commit, dosyalar, taban)
        s = {i.metin: i.sinif for i in liste}
        self.assertEqual((s["Sepet ekranı"], s["Arşiv servisi"]), ("belirsiz", "belirsiz"))
        m = amac.metin(amac.cikar(self.proje))
        self.assertIn("## Özellik durumu (kanıtsız = belirsiz):", m)
        self.assertIn("- sahte veri: Profil listesi", m)
        self.assertIn("taban testi yok", m)

    def test_gunluk_olay_satiri_istek_degil(self) -> None:
        """MOT-BAS-14: JOURNAL / STATE defterinin kutusuz maddeleri (yapılanın kaydı) istek sayılmaz; README gibi yalnız
        istek başlığı altında. Tarihle başlayan kutusuz madde plan dosyasında da günlük olayıdır. Kutucuk her yerde istek."""
        self.yaz(
            "JOURNAL.md",
            "# kask — JOURNAL\n\n- 2026-11-16 08:09 proje oluşturuldu\n- 2026-11-17 [KARAR] vizör bandı tek parça\n"
            "- kafes denemesi bozuk çıktı\n- [ ] çene menteşesi ölçülecek\n",
        )
        self.yaz(
            "STATE.md",
            STATE + "\n## Kesinleşmiş kararlar\n- Gözlük yüze en yakın\n\n## Yapılacaklar\n- boyun eteği kalıbı\n"
            "- 2026-11-20 k33 Blender çöktü\n",
        )
        self.yaz("TODO.md", "# İş\n\n- kayış ayarı düğmesi\n- [2026-11-18] ilk baskı alındı\n- 18.11.2026 renk denendi\n")
        ist = {i.metin: i for i in amac.cikar(self.proje).istekler}
        for olay in ("proje oluşturuldu", "vizör bandı", "kafes denemesi", "Gözlük yüze", "k33 Blender", "ilk baskı", "renk"):
            self.assertFalse([m for m in ist if olay in m], f"günlük / defter maddesi istek değil: {olay}")
        self.assertEqual(ist["çene menteşesi ölçülecek"].durum, " ", "defter kutucuğu istek")
        self.assertEqual(ist["boyun eteği kalıbı"].kaynak, "STATE.md:16", "defterde istek başlığı altı istek")
        self.assertEqual(ist["kayış ayarı düğmesi"].durum, "-", "plan dosyasında tarihsiz kutusuz madde istek")
        self.assertIn("kulaklık boşluğu", ist)

    def test_salt_okuma_ve_kesif_satiri(self) -> None:
        once, durum = agac(self.proje), self.git("status", "--porcelain")
        amac.cikar(self.proje)
        cikti = bak.bak(self.proje)
        self.assertEqual(agac(self.proje), once, "projeye yazmaz")
        self.assertEqual(self.git("status", "--porcelain"), durum)
        self.assertIn(
            "**Amaç adayı (kişi doğrular):** Gözlüğü sabit tutan giyilebilir kask gövdesi. (README + pyproject.toml)", cikti
        )
        self.assertIn("**Sapma:** 8 istek · iz yok 3 · [x] izsiz 1 · açık izli 2", cikti)
        self.assertIn("istenmemiş klasör 1", cikti)

    def test_git_yok(self) -> None:
        git = self.proje / ".git"
        for y in git.rglob("*"):  # Windows salt okunur nesne dosyaları; onexc 3.12+, onerror 3.12'de eskidi
            os.chmod(y, stat.S_IWRITE | stat.S_IREAD | (stat.S_IEXEC if y.is_dir() else 0))
        shutil.rmtree(git)
        s = amac.cikar(self.proje)
        self.assertTrue(s.adaylar)
        self.assertIn("git yok", "\n".join(s.notlar))
        self.assertIn("Gövde kabuğu", {i.metin for i in s.istekler if i.iz}, "iz dosya yolundan")


class AmacKisiTesti(KasaTesti):
    def calistir(self, *argv: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            main(["--kok", str(self.kok), *argv])
        return cikti.getvalue()

    def test_kisi_dogrular_karar_amac(self) -> None:
        readme = "# P\n\nSesle çalışan masaüstü asistanı.\n\n## Özellikler\n\n- Ajanlar ekranı\n"
        (self.kok / "README.md").write_text(readme, encoding="utf-8", newline="\n")
        o = self.calistir("yarim", "amac")
        self.assertIn("**Aday:** Sesle çalışan masaüstü asistanı. (README", o)
        self.assertIn("yh yarim amac --sor --dugum <ID>", o)
        sapma = o.split("## Sapma")[1]
        self.assertNotIn("yol-haritasi", sapma, "harita kasası istek / klasör kaynağı değil")
        self.assertIn("**İstenmiş, iz yok (1):**\n- Ajanlar ekranı (README.md:7)", sapma, "kasadaki not yolu iz sayılmaz")
        self.assertIn("tahmin", mimari.amac(self.ayar)[1])
        o = self.calistir("yarim", "amac", "--sor", "--dugum", "ui-ajn-1b")
        self.assertTrue(o.startswith("SOR: Projenin amacı"), o)
        m = self.harita().madde("ui-ajn-1b")
        self.assertEqual(m.kutu, "?")
        self.assertIn("oneri:: Sesle çalışan masaüstü asistanı.", self.not_metni("alanlar/UI-UX/Ajanlar ekranı.md"))
        self.calistir(
            "cevap", "ui-ajn-1b", "Sesle çalışan, ajanları yöneten masaüstü asistanı", "--kapsam", "proje", "--konu", "amac"
        )
        o = self.calistir("yarim", "amac")
        self.assertIn("**Doğrulanmış:** Sesle çalışan, ajanları yöneten masaüstü asistanı (K-", o)
        self.assertIn("**Koddan aday:**", o)
        self.assertNotIn("--sor --dugum", o, "doğrulanınca yeniden sorulmaz")
        self.assertIn("sorulmaz", self.calistir("yarim", "amac", "--sor", "--dugum", "ui-ajn-2"))
        self.assertEqual(mimari.amac(self.ayar)[0], "Sesle çalışan, ajanları yöneten masaüstü asistanı")

    def test_sor_dugumsuz_kurulum_maddesine_baglanir(self) -> None:
        """MOT-BAS-25: --dugum yoksa 'Yarım proje kurulumu' maddesi kullanılır."""
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            main(["--kok", str(self.kok), "yarim", "amac", "--sor"])
        self.assertTrue([m for m in self.harita().maddeler.values() if m.baslik == "Yarım proje kurulumu"])


if __name__ == "__main__":
    unittest.main()

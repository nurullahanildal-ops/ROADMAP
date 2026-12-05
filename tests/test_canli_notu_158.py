"""MOT-BAS-158: koşu durunca CANLI.md "Şimdi yürüyen" göstermez; "Son yürüyen: KOD — bitti HH:MM:SS (neden)" olur."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import kos

EXT = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


class CanliNotKapanisTest(KasaTesti):
    def baslat(self) -> str:
        m = self.harita().madde("be-ses-2")
        kos.canli_surucu(self.ayar, 1)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "Yer")
        kos.canli_arac(self.ayar, "Bash", ayrinti="testler")
        return m.kod

    def satirlar(self) -> list[str]:
        return kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8").splitlines()

    def test_surucu_dur_ile_cikinca_ilk_satir(self) -> None:
        kod = self.baslat()
        kos.canli_bitir(self.ayar, "DUR plan bitti")
        self.assertRegex(self.satirlar()[0], rf"^# Son yürüyen: {kod} — bitti \d\d:\d\d:\d\d \(DUR plan bitti\)$")
        self.assertTrue(any("**Bash**" in s for s in self.satirlar()), "not silinmez")
        self.assertFalse(kos.canli_yolu(self.ayar).exists())

    def test_kaydet_sonra_surucu_nedeni_gunceller_saat_korunur(self) -> None:
        kod = self.baslat()
        kos.canli_temizle(self.ayar, lambda: 1000.0, kod=kod)
        ilk = self.satirlar()[0]
        self.assertIn("(madde kaydedildi)", ilk)
        kos.canli_bitir(self.ayar, "DUR azami tur", lambda: 5000.0)
        self.assertEqual(self.satirlar()[0], ilk.replace("madde kaydedildi", "DUR azami tur"))

    def test_baska_maddenin_notu_kapanmaz(self) -> None:
        kod = self.baslat()
        kos.canli_temizle(self.ayar, kod="BASKA-1")
        self.assertEqual(self.satirlar()[0], f"# Şimdi yürüyen: {kod}")

    def test_not_yoksa_olusmaz(self) -> None:
        kos.canli_bitir(self.ayar)
        self.assertFalse(kos.adim_notu_yolu(self.ayar).exists())

    def test_surucu_uctan_uca_cikinca_simdi_yuruyen_kalmaz(self) -> None:
        son = kos.sur(self.ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1)
        self.assertTrue(son.startswith("DUR"), son)
        self.assertTrue(self.satirlar()[0].startswith("# Son yürüyen: "), self.satirlar()[0])
        self.assertIn(" ".join(son.split())[:40], self.satirlar()[0])  # gerçek çıkış nedeni


@unittest.skipUnless(NODE, "node yok")
class EklentiSonYuruyenTest(unittest.TestCase):
    def test_kapanmis_notun_kodu_okunur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "CANLI.md").write_text("# Son yürüyen: A-1 — bitti 10:00:00 (DUR)\n\nBaşlık\n", encoding="utf-8")
            betik = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],0)))"
            komut = [str(NODE), "-e", betik, str(EXT), t]
            p = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr)
        c = json.loads(p.stdout)
        self.assertEqual((c["canli"], c["kod"], c["baslik"]), (False, "A-1", "Başlık"))


if __name__ == "__main__":
    unittest.main()

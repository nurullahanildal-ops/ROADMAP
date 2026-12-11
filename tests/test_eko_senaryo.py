"""EKO-VRZ-7d: uçtan uca senaryolar (F-0090), bütünüyle kurgu veriyle.

Zincir: `yh eko yetenek ara --json` → yönlendirici → üst iş DAG'ı → dağıtım (arbiter görüntüsüyle) → ilerleme.
Motor deposu (`[[motor]]` VAREZ) yalnız okunur; her senaryo sonunda içeriğinin değişmediği denetlenir.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi import cli, islem, kurulum
from yolharitasi.ayar import AYAR_ADI, yukle
from yolharitasi.bicim import not_yaz
from yolharitasi.eko import dag, koordinator, sirket, yetenek, yonlendir
from yolharitasi.harita import Harita

ARBITER = """
def snapshot():
    return {"vram_free": 4000, "vram_total": 8000, "commit_free": None, "commit_limit": None}
"""

# proje adı -> (kod, görünen ad, açıklama, yetenek kimliği, yetenek özeti)
PROJELER = {
    "devre": ("DV", "Şirket Devre", "Arduino ve elektronik kart tasarımı", "kart-cizimi", "Arduino şeması çizer"),
    "bicim": ("BC", "Şirket Biçim", "kutu ve parça modelleme", "kutu-cizimi", "kutu modeli çizer"),
    "ses": ("SS", "Şirket Ses", "müzik ve seslendirme", "uyari-sesi", "uyarı sesi üretir"),
}


def _alan(kok: Path, kod: str) -> None:
    not_yaz(yukle(kok).harita / "alanlar" / f"{kod}.md", ["---", "tur: alan", f"kod: {kod}", "---", f"# {kod}", ""])


def _icerik(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() if p.is_file() else b"" for p in sorted(kok.rglob("*"))}


class Senaryo(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depo = Path(tmp.name).resolve() / "sirket"
        self.motor = Path(tmp.name).resolve() / "motor-deposu"
        kaynaklar = self.motor / "varez" / "resources"
        kaynaklar.mkdir(parents=True)
        for yol in (self.motor / "varez" / "__init__.py", kaynaklar / "__init__.py"):
            yol.write_text("", encoding="utf-8")
        (kaynaklar / "arbiter.py").write_text(ARBITER, encoding="utf-8")
        self.motor_once = _icerik(self.motor)

        self.depo.mkdir()
        sirket.ac(self.depo)
        self.kok = sirket.dizin(self.depo)
        with open(self.kok / AYAR_ADI, "a", encoding="utf-8") as f:
            f.write(f"\n[[motor]]\nad = \"VAREZ\"\nkok = '{self.motor}'\n")
        _alan(self.kok, "SR-IS")
        self.ayar = yukle(self.kok)
        self.ust = islem.ekle(self.ayar, "SR-IS", "Uyarı veren Arduino cihazı")

        eko = self.ayar.harita / "eko"
        yayin = eko / yetenek.YAYIN_DIZINI / yetenek.YAYIMLANAN
        yayin.mkdir(parents=True, exist_ok=True)
        kayitlar = ["bicim = 1"]
        self.projeler: dict[str, Path] = {}
        for ad, (kod, gorunen, aciklama, kimlik, ozet) in PROJELER.items():
            kok = self.depo / "projeler" / ad
            kok.mkdir(parents=True)
            kurulum.init(kok, ad=ad, kod=kod, sablon="yazilim")
            _alan(kok, f"{kod}-IS")
            self.projeler[ad] = kok
            kayitlar.append(f'\n[[proje]]\nad = "{ad}"\ngorunen = "{gorunen}"\naciklama = "{aciklama}"')
            (yayin / f"{kimlik}@1.0.0.toml").write_text(
                f'id = "{kimlik}"\nproje = "{ad}"\ntur = "skill"\nsurum = "1.0.0"\ndurum = "hazir"\n'
                f'ozet = "{ozet}"\n\n[izin]\noku = []\nyaz = []\nag = false\ndis_eylem = false\n',
                encoding="utf-8",
            )
        (eko / "projeler.toml").write_text("\n".join(kayitlar) + "\n", encoding="utf-8")
        self.eko = eko

    def tearDown(self) -> None:
        self.assertEqual(self.motor_once, _icerik(self.motor), "motor deposuna yazıldı")

    def _ara(self, metin: str) -> list[str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "yetenek", "ara", metin, "--json"])
        self.assertEqual(kod, 0)
        return [b["id"] for b in json.loads(cikti.getvalue())]

    def _dagit(self, proje: str) -> str | None:
        """Projenin sıradaki işi; motor ayarı şirket kökünde olduğu için arbiter görüntüsü oradan okunur."""
        ayar = yukle(self.projeler[proje])
        goruntu = koordinator.kaynak.oku(self.ayar)
        self.assertTrue(goruntu.var, goruntu.neden)
        d = koordinator.dagit(ayar, Harita.yukle(ayar), goruntu=goruntu)
        self.assertIs(d.kaynak, goruntu)
        return d.madde.baslik if d.madde else None

    def _bitir(self, alt: sirket.Alt) -> None:
        islem._kutu(yukle(self.projeler[alt.proje]), alt.kimlik, "x")

    def _ilerleme(self) -> tuple[int, int]:
        i = sirket.ilerleme(Harita.yukle(self.ayar), self.ust)
        return i.biten, i.toplam

    def test_arduino(self) -> None:
        cumle = "bir Arduino tasarla"
        self.assertEqual(self._ara("Arduino"), ["kart-cizimi"])
        y = yonlendir.yonlendir(self.eko, cumle)
        self.assertEqual((y.proje, y.soru, y.hatalar), ("devre", "", ()))

        acilan = dag.ac(
            self.ayar,
            self.ust,
            [
                dag.Dal("sema", y.proje, "DV-IS", "Şemayı çiz"),
                dag.Dal("kart", y.proje, "DV-IS", "Kartı yerleştir", ("sema",)),
            ],
        )
        self.assertEqual(self._dagit("devre"), "Şemayı çiz")
        self.assertIsNone(self._dagit("bicim"))
        self._bitir(acilan["sema"])
        self.assertEqual(self._dagit("devre"), "Kartı yerleştir")
        self._bitir(acilan["kart"])
        self.assertEqual(self._ilerleme(), (2, 2))

    def test_cok_departman(self) -> None:
        cumle = "uyarı sesi veren bir Arduino cihazı ve kutu"
        y = yonlendir.yonlendir(self.eko, cumle)
        self.assertEqual({a.proje for a in y.adaylar}, set(PROJELER))
        self.assertEqual(
            [self._ara(m) for m in ("Arduino", "kutu", "uyarı sesi")],
            [["kart-cizimi"], ["kutu-cizimi"], ["uyari-sesi"]],
        )

        plan = [
            dag.Dal("kart", "devre", "DV-IS", "Kartı tasarla"),
            dag.Dal("ses", "ses", "SS-IS", "Uyarı sesini üret"),
            dag.Dal("kutu", "bicim", "BC-IS", "Kutuyu çiz", ("kart",)),
        ]
        acilan = dag.ac(self.ayar, self.ust, plan)

        # bağımsız dallar aynı anda hazır, bağımlı dal bekler
        self.assertEqual(self._dagit("devre"), "Kartı tasarla")
        self.assertEqual(self._dagit("ses"), "Uyarı sesini üret")
        self.assertIsNone(self._dagit("bicim"))
        self.assertEqual(dag.ilerlet(self.ayar, self.ust), [])

        self._bitir(acilan["ses"])
        self._bitir(acilan["kart"])
        self.assertEqual(dag.ilerlet(self.ayar, self.ust), [acilan["kutu"]])
        self.assertEqual(self._dagit("bicim"), "Kutuyu çiz")
        self._bitir(acilan["kutu"])
        self.assertEqual(self._ilerleme(), (3, 3))


if __name__ == "__main__":
    unittest.main()

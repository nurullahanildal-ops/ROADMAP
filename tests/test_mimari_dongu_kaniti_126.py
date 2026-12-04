"""MOT-BAS-126: döngü bulgusunun kanıtı döngüdeki dallardan birinin içe aktarma satırı."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import mimari, sorgu_yarim, yarim


class DonguKanitiTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def merkez(self) -> None:
        """Döngü dışı merkez modül: eski kanıt seçimi buna düşüyordu."""
        self.yaz("README.md", "# Proje\n\nSes komutlarıyla çalışan\nmasaüstü asistanı.\n")
        self.yaz("varez/__init__.py", "")
        self.yaz("varez/config.py", "X = 1\n")
        for i in range(6):
            self.yaz(f"varez/m{i}.py", "from varez import config\n")

    def dongu_bulgusu(self) -> str:
        yarim.uygula(self.ayar)
        b = [x for x in sorgu_yarim.tara(self.ayar)["bulgular"] if x["ozet"].startswith("döngü:")]
        self.assertEqual(len(b), 1, b)
        return str(b[0]["kanit"])

    def test_python_kaniti_ice_aktarma_satiri(self) -> None:
        self.merkez()
        self.yaz("api/__init__.py", "")
        self.yaz("api/uc.py", '"""uç."""\n\nfrom servis import is_\n')
        self.yaz("servis/__init__.py", "")
        self.yaz("servis/is_.py", "import os\nfrom api import uc\n")
        self.assertEqual(self.dongu_bulgusu(), "api/uc.py:3")
        self.assertEqual(mimari.ozet(self.ayar).dongu_kaniti, {("api", "servis"): "api/uc.py:3"})

    def test_js_kaniti_ice_aktarma_satiri(self) -> None:
        self.merkez()
        self.yaz("onyuz/a.ts", "// a\nimport {\n  b,\n} from '../arka/b';\n")
        self.yaz("arka/b.ts", "import { a } from '../onyuz/a';\n")
        self.assertEqual(self.dongu_bulgusu(), "arka/b.ts:1")

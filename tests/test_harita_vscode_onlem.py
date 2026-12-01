"""Önlem MOT-BAS-83: harita VS Code webview kurallarına bağlı kalır (tarayıcı hedefi dersi)."""
import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
DOSYALAR = [KOK / "harita" / "harita.html", KOK / "harita" / "kokpit.js"]


class VsCodeOnlem(unittest.TestCase):
    def test_satir_ici_olay_kodu_yok(self):
        # CSP satır içi olay kodunu (onclick=…) engeller; tarayıcıda çalışıp panelde ölür.
        for d in DOSYALAR:
            m = re.search(r"""<[a-zA-Z][^>]*\son[a-z]+\s*=""", d.read_text(encoding="utf-8"))
            self.assertIsNone(m, f"{d.name}: {m.group(0) if m else ''}")
            self.assertNotIn("javascript:", d.read_text(encoding="utf-8"), d.name)

    def test_dis_adres_yok(self):
        # default-src 'none': uzaktan yazı tipi, betik, görsel panelde yüklenmez.
        for d in DOSYALAR:
            m = re.search(r"""(?:src|href)\s*=\s*["']https?://|url\(\s*["']?https?://|@import""", d.read_text(encoding="utf-8"))
            self.assertIsNone(m, f"{d.name}: {m.group(0) if m else ''}")

    def test_govde_ve_arka_plan_sabit_renk_degil(self):
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        govde = re.search(r"body\{[^}]*\}", h).group(0)
        self.assertNotRegex(govde, r"background(?:-color)?:\s*#")  # sabit lacivert/siyah gövde yok
        self.assertIn("var(--vscode-editor-background", h)

    def test_tiklama_vscode_a_haber_verir(self):
        # Not açma panelden gider: acquireVsCodeApi + postMessage; yoksa tarayıcı yedeği sessiz kalır.
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn("acquireVsCodeApi", h)
        self.assertIn("postMessage", h)
        self.assertRegex(h, r"vs\s*\?|if \(vs\)")  # api yokken (tarayıcı) hata atmaz


if __name__ == "__main__":
    unittest.main()

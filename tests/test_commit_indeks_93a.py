"""test_denetci_93a yük düşüşünün kök nedeni: `commit --only` sonrası sahnede kalan sürüm.

`git commit --only -- <yol>` yolu diskten iki kez okur (önce gerçek indeks, sonra commit'in geçici indeksi). Arada başka bir
yazar dosyaya eklerse gerçek indekste commit'e girmeyen sürüm sahnede kalır; sahnede değişiklik varken `git merge`
"Your local changes … would be overwritten by merge" ile başlamaz ve sürücünün sonraki her iş birleşimi düşer. Aynı iz,
`add` yolların bir kısmını sahneye alıp düşünce de kalır (Windows'ta öbür yazar dosyayı açık tutar). Sürücü commit'i
(`koruma.oto_commit`) commit başarılı da olsa düşse de yolların indeksini HEAD'e eşitler. Gerçek git deposuyla.
"""

from __future__ import annotations

import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from yolharitasi import koruma
from yolharitasi.dosya import gecici_sil

GUNLUK = "harita/_durum/olaylar.jsonl"


class CommitIndeksTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-93a-indeks-"))
        self.addCleanup(gecici_sil, self.kok)
        (self.kok / "harita" / "_durum").mkdir(parents=True)
        (self.kok / "durum").mkdir()
        self._yaz(GUNLUK, "ilk\n")
        self._yaz("a.py", "A = 1\n")
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")  # oto_commit kimliği depodan okur
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")
        self.ayar = cast(Any, SimpleNamespace(kod_kok=self.kok, durum_dizini=self.kok / "durum"))
        self.m = cast(Any, SimpleNamespace(id="be-yuv-1", kod="BE-YUV-1"))

    def _yaz(self, y: str, metin: str, kip: str = "w") -> None:
        with (self.kok / y).open(kip, encoding="utf-8", newline="\n") as f:
            f.write(metin)

    def _git(self, *a: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *a],
            cwd=self.kok, check=check, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )

    def _sahne_temiz(self) -> bool:
        return self._git("diff", "--cached", "--quiet", check=False).returncode == 0

    def _commit(self) -> str | None:
        with mock.patch.object(koruma, "madde_mesaji", return_value="yh gece: BE-YUV-1"):
            return koruma.oto_commit(self.ayar, self.m, [GUNLUK, "a.py"], "yh gece")

    def test_commit_sirasinda_eklenen_satir_sahnede_kalmaz(self) -> None:
        """git'in iki okuması arasına düşen yazı, deterministik: commit döner dönmez gerçek indekse ayrı sürüm girer."""
        asil = koruma._git

        def araya_yaz(kok: Path, *a: str, **kw: Any) -> tuple[int, str]:
            sonuc = asil(kok, *a, **kw)
            if a and a[0] == "commit":  # gerçek indeksi yazan okuma ile commit'in okuması arasında gelen satır
                self._yaz(GUNLUK, "öbür yuvanın satırı\n", "a")
                asil(kok, "add", "--", GUNLUK)
            return sonuc

        self._yaz(GUNLUK, "bitti be-yuv-1\n", "a")
        self._yaz("a.py", "A = 2\n")
        with mock.patch.object(koruma, "_git", side_effect=araya_yaz):
            self.assertTrue(self._commit())
        self.assertTrue(self._sahne_temiz(), self._git("diff", "--cached", "--stat").stdout)
        self.assertIn("öbür yuvanın satırı", (self.kok / GUNLUK).read_text(encoding="utf-8"), "çalışma ağacına dokunulmaz")
        self.assertNotIn("öbür yuvanın satırı", self._git("show", f"HEAD:{GUNLUK}").stdout)

    def test_eszamanli_yazar_varken_sonraki_birlesim_baslar(self) -> None:
        """Gerçek yarış: başka iş parçacığı günlüğe sürekli eklerken sürücü commit'ler, sonra iş dalını birleştirir."""
        self._git("checkout", "-q", "-b", "yh/is/BE-YUV-2")
        self._yaz("b.py", "B = 1\n")
        self._git("add", "b.py")
        self._git("commit", "-q", "-m", "yh kos iş: BE-YUV-2")
        self._git("checkout", "-q", "main")
        dur = threading.Event()

        def yazar() -> None:
            i = 0
            while not dur.is_set():
                self._yaz(GUNLUK, f"satır {i}\n", "a")
                i += 1
                time.sleep(0.0005)

        t = threading.Thread(target=yazar)
        t.start()
        try:
            for n in range(8):
                self._yaz("a.py", f"A = {n + 10}\n")
                self.assertTrue(self._commit())
                self.assertTrue(self._sahne_temiz(), f"{n}. commit sonrası sahne kirli")
        finally:
            dur.set()
            t.join()
        r = self._git("merge", "--no-ff", "-q", "-m", "yh kos birleşim: BE-YUV-2", "yh/is/BE-YUV-2", check=False)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)

    def test_yarim_kalan_add_sahne_birakmaz(self) -> None:
        """Windows: `add` ilk yolu sahneye alır, öbür yazar ikinci dosyayı açık tuttuğu için düşer; commit atılmaz."""
        asil = koruma._git

        def add_yarida(kok: Path, *a: str, **kw: Any) -> tuple[int, str]:
            if a and a[0] == "add":
                asil(kok, "add", "--", GUNLUK)
                return 128, "error: open(\"a.py\"): Permission denied\nfatal: updating files failed"
            return asil(kok, *a, **kw)

        self._yaz(GUNLUK, "bitti be-yuv-1\n", "a")
        self._yaz("a.py", "A = 4\n")
        with mock.patch.object(koruma, "_git", side_effect=add_yarida):
            self.assertIsNone(self._commit())
        self.assertTrue(self._sahne_temiz(), self._git("diff", "--cached", "--stat").stdout)
        self.assertIn("bitti be-yuv-1", (self.kok / GUNLUK).read_text(encoding="utf-8"), "çalışma ağacına dokunulmaz")
        from yolharitasi import olay

        hata = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_commit_hata"]
        self.assertIn("Permission denied", hata[-1]["hata"])

    def test_esitleme_dusunce_olay_yazilir(self) -> None:
        asil = koruma._git

        def reset_duser(kok: Path, *a: str, **kw: Any) -> tuple[int, str]:
            return (1, "reset olmadı") if a and a[0] == "reset" else asil(kok, *a, **kw)

        self._yaz("a.py", "A = 3\n")
        with mock.patch.object(koruma, "_git", side_effect=reset_duser):
            self.assertTrue(self._commit())
        from yolharitasi import olay

        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_indeks_esitlenemedi"]
        self.assertEqual(kayit[-1]["id"], "be-yuv-1")


if __name__ == "__main__":
    unittest.main()

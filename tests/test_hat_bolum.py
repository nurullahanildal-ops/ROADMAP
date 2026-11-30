"""MOT-VRM-3b (R-04): başlangıç hattında bütün hat.md değil, yalnız ilgili aşamanın bölümü (≤ 4 KB) verilir."""

from __future__ import annotations

import contextlib
import io
import re

from tests.ornek import KasaTesti
from yolharitasi import cli, hat, islem


class HatBolumTesti(KasaTesti):
    def test_her_asama_kodunun_bolumu_var_ve_sinirda(self) -> None:
        kodlar = [str(a) for a, _ in hat.asamalar(self.ayar)]
        self.assertIn("amac", kodlar)
        bolumsuz = []
        for kod in kodlar:
            b = hat.bolum(self.ayar, kod)
            if b.startswith(f"{kod}: hat.md'de ayrı bölüm yok · aşama: "):
                bolumsuz.append(kod)  # alakasız bölüme düşülmez, aşamanın kendi başlığı söylenir
                continue
            self.assertTrue(b.startswith(f"## {kod}:"), f"{kod}: {b[:60]}")
            self.assertLessEqual(len(b.encode("utf-8")), hat.BOLUM_SINIRI, kod)
            self.assertRegex(b, r"\(kaynak: skills/yh/reference/hat\.md satır \d+\)$")
            self.assertNotIn("\n## ", b, f"{kod}: başka bölüm sızdı")
        self.assertLessEqual(len(bolumsuz), 2, bolumsuz)  # bugün yalnız `sorgu` (talimatı reference/sorgula.md)

    def test_baslik_metniyle_ve_bilinmeyenle(self) -> None:
        self.assertTrue(hat.bolum(self.ayar, "yarım hat sırası").startswith("## Yarım hat sırası"))
        self.assertTrue(hat.bolum(self.ayar, "MOT-BAS-2a").startswith("## Önce bak, dokunma"))
        b = hat.bolum(self.ayar, "olmayan-aşama")
        self.assertTrue(b.startswith("bölüm yok: olmayan-aşama · aşamalar: amac, skill"), b)

    def test_buyuk_bolum_kirpilir(self) -> None:
        yol = self.kok / "hat.md"
        yol.write_text("## amac: büyük\n" + "x" * 9000 + "\n## skill: öteki\n", encoding="utf-8")
        b = hat.bolum(self.ayar, "amac", yol)
        self.assertLessEqual(len(b.encode("utf-8")), hat.BOLUM_SINIRI)
        self.assertIn(" …", b)
        self.assertNotIn("öteki", b)

    def test_bos_ad_siradaki_asamayi_verir_durum_isaret_eder(self) -> None:
        self.assertTrue(hat.bolum(self.ayar).startswith("açık hat aşaması yok"))
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        self.assertTrue(hat.bolum(self.ayar).startswith("## amac:"))
        self.assertRegex(hat.durum(self.ayar), r"talimat: yh hat bolum amac \(≤ 4 KB\)")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "hat", "bolum", "dallar"]), 0)
        self.assertTrue(re.match(r"## dallar:", cikti.getvalue()))

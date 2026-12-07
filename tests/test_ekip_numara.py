"""MOT-EKP-11: ekip kipinde K- / S- numarası makineler arasında çakışmaz (2026-12-07: laptop ile ana aynı numarayı
verdi, birleşmede notlar çakıştı, laptop koşusu durdu)."""

from __future__ import annotations

import unittest

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import bilgi, ekip_kos, islem
from yolharitasi.ayar import Ayar
from yolharitasi.harita import Harita


class EkipNumaraTesti(EkipKurulum):
    def _kayitlar(self, ayar: Ayar, kim: str) -> tuple[list[str], list[str]]:
        kararlar = [bilgi.karar_yaz(ayar, f"{kim} sorusu {i}", "evet").id for i in range(2)]
        sorunlar = [islem._sorun_no(ayar, Harita.yukle(ayar))]
        yol = ayar.harita / "sorunlar" / f"{sorunlar[0]} {kim}.md"
        yol.parent.mkdir(exist_ok=True)
        yol.write_text(f"---\ntur: sorun\nid: {sorunlar[0]}\n---\n# {kim}\n", encoding="utf-8")
        return kararlar, sorunlar

    def test_itilmemis_kayitlar_cakismaz(self) -> None:
        ana_k, ana_s = self._kayitlar(self.ayar, "ana")
        lap_k, lap_s = self._kayitlar(self.lap, "laptop")  # ana henüz itmedi: laptop onları göremez
        self.assertEqual(len({*ana_k, *lap_k}), 4, (ana_k, lap_k))
        self.assertNotEqual(ana_s, lap_s)
        for kok in (self.kok, self.laptop):
            git(kok, "add", "-A")
            git(kok, "commit", "--quiet", "-m", "kayit")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "merge", "--quiet", "--no-edit", "-X", "ours", "origin/main")
        adlar = [y.name.split()[0] for y in (self.lap.harita / "kararlar").glob("K-*.md")]
        self.assertEqual(len(adlar), len(set(adlar)), adlar)

    def test_birlesmemis_daldaki_sorun_numarasi_verilmez(self) -> None:
        _, lap_s = self._kayitlar(self.lap, "laptop")
        git(self.laptop, "add", "-A")
        git(self.laptop, "commit", "--quiet", "-m", "kayit")
        git(self.laptop, "push", "--quiet", "origin", "HEAD:yh/laptop/x")
        git(self.kok, "fetch", "--quiet", "origin")
        yeni = islem._sorun_no(self.ayar, Harita.yukle(self.ayar))
        self.assertGreater(int(yeni[2:]), int(lap_s[0][2:]))

    def test_ekip_kapaliyken_sirali(self) -> None:
        ekip_kos.rol_yaz(self.kok, "kapali")
        self.assertEqual(bilgi.sonraki_no(self.kok, 6), 7)

    def test_paylar_ayrik_ve_elle_secilir(self) -> None:
        self.assertEqual([bilgi.sonraki_no(self.kok, n) for n in (0, 1, 362)], [1, 3, 363])
        git(self.laptop, "config", "yh.numara", "4")
        self.assertEqual([bilgi.sonraki_no(self.laptop, n) for n in (362, 364)], [364, 374])


if __name__ == "__main__":
    unittest.main()

"""P09: `kurallar/onay.md` onay kuralları — ayrıştırma, `gerekli_mi`, `yh onay degistir` (yalnız etkileşimli, işçide red),
kanca koruması (araçla ve komutla yazma reddi)."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kanca, olay, onay
from yolharitasi.hata import YhHata

DEPO = Path(__file__).resolve().parents[1]


def _kural_satiri(eylem: str, kural: str) -> str:
    return f"| `{eylem}` | {kural} | deneme |\n"


class Kurallar(KasaTesti):
    def dosya_yaz(self, ek: str = "") -> Path:
        yol = onay.yol(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(onay.metin({}) + ek, encoding="utf-8", newline="\n")
        return yol

    def test_depodaki_dosya_temel_kurallar_ve_bicim(self) -> None:
        metin = (DEPO / onay.DOSYA).read_text(encoding="utf-8")
        self.assertEqual(metin, onay.metin({}))  # motorun yazdığı biçimle aynı
        self.assertNotIn("\r", metin)
        self.dosya_yaz()
        self.assertEqual(onay.oku(self.ayar), dict.fromkeys(onay.TEMEL, onay.SOR))
        self.assertEqual(set(onay.TEMEL), {"yayin", "mesaj_gonder", "para", "satin_al", "sil", "baski_baslat",
                                           "ana_dala_birlestir", "disari_dosya_paylas"})

    def test_gerekli_mi_yayin_hep_true(self) -> None:
        self.assertTrue(onay.gerekli_mi("yayin"))
        self.assertTrue(onay.gerekli_mi("yayin", self.ayar))  # dosya yok
        self.dosya_yaz(_kural_satiri("yayin", "sorma"))  # elle gevşetilmiş olsa bile
        self.assertTrue(onay.gerekli_mi("yayin", self.ayar))
        self.assertTrue(onay.gerekli_mi("YAYIN ", self.ayar))
        for e in onay.TEMEL:
            self.assertTrue(onay.gerekli_mi(e, self.ayar), e)

    def test_bilinmeyen_eylem_sorulur_temel_disi_gevsetilebilir(self) -> None:
        self.dosya_yaz(_kural_satiri("rapor_yaz", "sorma") + _kural_satiri("taslak", "bozuk kural"))
        self.assertTrue(onay.gerekli_mi("hic_duyulmamis", self.ayar))
        self.assertTrue(onay.gerekli_mi("hic_duyulmamis"))
        self.assertFalse(onay.gerekli_mi("rapor_yaz", self.ayar))
        self.assertTrue(onay.gerekli_mi("taslak", self.ayar))  # tanınmayan kural metni: sor
        self.assertTrue(onay.gerekli_mi("rapor_yaz"))  # ayar verilmezse hep sor


class Degistir(KasaTesti):
    def degistir(self, eylem: str, kural: str, cevap: str = "evet", etkilesimli: bool = True) -> str:
        return onay.degistir(self.ayar, eylem, kural, sor=lambda _: cevap, etkilesimli=lambda: etkilesimli)

    def test_iscide_degistirme_reddi(self) -> None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}), self.assertRaisesRegex(YhHata, "işçi oturumunda"):
            self.degistir("rapor_yaz", "sorma")
        self.assertFalse(onay.yol(self.ayar).exists())

    def test_etkilesimsiz_ve_temel_gevsetme_reddi(self) -> None:
        with self.assertRaisesRegex(YhHata, "etkileşimli terminalde"):
            self.degistir("rapor_yaz", "sorma", etkilesimli=False)
        with self.assertRaisesRegex(YhHata, "gevşetilemez"):
            self.degistir("yayin", "sorma")
        with self.assertRaisesRegex(YhHata, "kural: sor"):
            self.degistir("rapor_yaz", "belki")
        with self.assertRaisesRegex(YhHata, "eylem adı"):
            self.degistir("Rapor Yaz", "sorma")

    def test_evet_ile_degisir_hayir_ile_degismez(self) -> None:
        self.assertEqual(self.degistir("rapor_yaz", "sorma", cevap="hayır"), "değiştirilmedi (onay verilmedi)")
        self.assertFalse(onay.yol(self.ayar).exists())
        self.assertIn("rapor_yaz: her zaman sor → sorma", self.degistir("rapor_yaz", "sorma"))
        veri = onay.yol(self.ayar).read_bytes()
        self.assertNotIn(b"\r", veri)
        self.assertIn("| `rapor_yaz` | sorma |", veri.decode("utf-8"))
        self.assertFalse(onay.gerekli_mi("rapor_yaz", self.ayar))
        self.assertTrue(any(o.get("olay") == "onay_degisti" and o.get("eylem") == "rapor_yaz"
                            for o in olay.oku(self.ayar.durum_dizini)))
        self.assertIn("değişiklik yok", self.degistir("rapor_yaz", "sorma"))

    def test_komut(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "onay"]), 0)
        self.assertIn("yayin: her zaman sor", cikti.getvalue())
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata), mock.patch("sys.stdin", io.StringIO("evet\n")):
            self.assertEqual(cli.main(["--kok", str(self.kok), "onay", "degistir", "rapor_yaz", "sorma"]), 2)
        self.assertIn("etkileşimli terminalde", hata.getvalue())  # boru ile verilen "evet" sayılmaz


class KancaKorumasi(KasaTesti):
    def girdi(self, arac: str, **ti: str) -> dict:
        return {"tool_name": arac, "tool_input": ti, "cwd": str(self.kok)}

    def red_mi(self, sonuc: dict | None) -> bool:
        return bool(sonuc) and sonuc["hookSpecificOutput"]["permissionDecision"] == "deny"  # type: ignore[index]

    def test_iscide_ve_sohbette_arac_ile_yazma_reddi(self) -> None:
        hedef = str(self.kok / "kurallar" / "onay.md")
        for ortam in ({"YH_KOS_SURUCU": "1"}, {"YH_KOS_SURUCU": ""}):
            with self.subTest(ortam=ortam), mock.patch.dict(os.environ, ortam):
                self.assertTrue(self.red_mi(kanca.yazma(self.girdi("Write", file_path=hedef, content="x"))))
                self.assertTrue(self.red_mi(kanca.yazma(self.girdi("Edit", file_path="KURALLAR/Onay.md"))))
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            self.assertIsNone(kanca.yazma(self.girdi("Write", file_path=str(self.kok / "kurallar" / "baska.md"))))

    def test_iscide_komutla_yazma_reddi(self) -> None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            for komut in ("echo x > kurallar/onay.md", "rm kurallar/onay.md", "cp yeni.md kurallar/onay.md",
                          "Set-Content -Path kurallar\\onay.md -Value x"):
                with self.subTest(komut=komut):
                    sonuc = kanca.git(self.girdi("Bash", command=komut))
                    self.assertTrue(self.red_mi(sonuc))
                    self.assertIn("yh onay degistir", sonuc["hookSpecificOutput"]["permissionDecisionReason"])  # type: ignore[index]
            for komut in ("cat kurallar/onay.md", "cp kurallar/onay.md yedek.md", "grep sil kurallar/onay.md"):
                with self.subTest(komut=komut):
                    self.assertIsNone(kanca.git(self.girdi("Bash", command=komut)))

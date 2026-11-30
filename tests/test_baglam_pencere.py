"""MOT-VRM-4a (R-05): bağlam penceresi bilinmiyorsa yüzde uydurulmaz; pencere ayardan ya da ayardaki model tahmininden."""

from __future__ import annotations

import io
import json
import os
import re
import sys
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import devir, kanca, kos


class PencereTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self._gecici / "ev"
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.ev)})
        yama.start()
        self.addCleanup(yama.stop)

    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin + "\n", encoding="utf-8", newline="\n")

    def transcript(self, oturum: str, token: int, model: str = "") -> Path:
        klasor = self.ev / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok))
        klasor.mkdir(parents=True, exist_ok=True)
        yol = klasor / f"{oturum}.jsonl"
        ileti: dict[str, object] = {"usage": {"input_tokens": token, "output_tokens": 0}}
        if model:
            ileti["model"] = model
        yol.write_text(json.dumps({"type": "assistant", "message": ileti}) + "\n", encoding="utf-8")
        return yol

    def bitis(self, yol: Path, oturum: str) -> dict[str, object] | None:
        cikti = io.BytesIO()
        girdi = {"cwd": str(self.kok), "transcript_path": str(yol), "session_id": oturum}
        with (
            mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(girdi).encode()))),
            mock.patch.object(sys, "stdout", io.TextIOWrapper(cikti, encoding="utf-8")) as so,
        ):
            self.assertEqual(kanca.main(["bitis"]), 0)
            so.flush()
        return json.loads(cikti.getvalue().decode("utf-8")) if cikti.getvalue() else None

    # --- pencere kaynağı ---

    def test_ayar_yoksa_200_bin_varsayilmaz(self) -> None:
        self.assertEqual(devir.pencere(self.ayar, "claude-opus-5-5"), (None, False))
        self.assertIsNone(devir.baglam_yuzde(self.ayar, 150_000, "claude-opus-5-5"))
        self.assertEqual(devir.baglam_olcumu(self.ayar, 150_000), (None, "bilinmiyor"))

    def test_ayardaki_pencere_kesin(self) -> None:
        self.ayar_ekle("[kos]\nbaglam_token = 1000000\n[kos.pencere_tahmin]\nopus = 200000")
        self.assertEqual(devir.pencere(self.ayar, "claude-opus-5-5"), (1_000_000, False), "kişinin ayarı tahminden önce")
        self.assertEqual(devir.baglam_olcumu(self.ayar, 500_000, "x"), (50, "ayar"))

    def test_model_tahmini_ayarda_ve_isaretli(self) -> None:
        self.ayar_ekle("[kos.pencere_tahmin]\nopus = 200000\n\"claude-opus-5-5\" = 400000\nsonnet = 0")
        self.assertEqual(devir.pencere(self.ayar, "claude-opus-5-5"), (400_000, True), "en uzun eşleşen anahtar")
        self.assertEqual(devir.pencere(self.ayar, "claude-opus-4-6"), (200_000, True))
        self.assertEqual(devir.pencere(self.ayar, "claude-sonnet-5-5"), (None, False), "0 / geçersiz değer sayılmaz")
        self.assertEqual(devir.pencere(self.ayar, "claude-haiku-5-5"), (None, False), "tabloda olmayan model")
        self.assertEqual(devir.pencere(self.ayar, ""), (None, False), "model bilinmiyorsa tahmin yok")
        self.assertEqual(devir.baglam_olcumu(self.ayar, 100_000, "claude-opus-4-6"), (50, "tahmin"))
        self.assertEqual(devir.baglam_metni(50, "tahmin"), "bağlam ~%50 (tahmin)")
        self.assertEqual(devir.baglam_metni(50, "ayar"), "bağlam %50")
        self.assertEqual(devir.baglam_metni(None, "bilinmiyor"), "bağlam bilinmiyor")

    def test_tahmin_tokeni_asarsa_yanlis_cikmistir(self) -> None:
        """Kayıttaki model kimliği 1M pencereyi ayırt etmez: 300 bin token 200 bin tahminiyle %100 sayılmaz."""
        self.ayar_ekle("[kos.pencere_tahmin]\nopus = 200000")
        self.assertEqual(devir.baglam_olcumu(self.ayar, 300_000, "claude-opus-4-6"), (None, "bilinmiyor"))
        self.ayar_ekle("[kos]\nbaglam_token = 200000")
        self.assertEqual(devir.baglam_olcumu(self.ayar, 300_000, "claude-opus-4-6"), (100, "ayar"), "kesin ayar kırpılır")

    def test_kayittan_model_okunur(self) -> None:
        yol = self.transcript("o1", 120_000, "claude-opus-5-5")
        self.assertEqual(devir.baglam_kullanim(yol), (120_000, "claude-opus-5-5"))
        self.assertEqual(devir.baglam_token(yol), 120_000)

    # --- kullanan yerler ---

    def test_kos_bilinmeyen_yuzdeyle_devretmez(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bu"}):
            self.transcript("bu", 190_000, "claude-opus-5-5")
            self.assertIsNone(kos.baglam_oku(self.ayar))
            self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET"), "bilinmeyen yüzde DEVRET demez")
            self.assertIn("kos · bağlam bilinmiyor", kos.durum_metni(self.ayar))
            self.ayar_ekle("[kos.pencere_tahmin]\nopus = 200000")
            d = kos.sonraki(self.ayar, baslat=False)
            self.assertTrue(d.startswith("DEVRET bağlam ~%95 (tahmin)"), d)
            self.assertIn("kos · bağlam ~%95 (tahmin)", kos.durum_metni(self.ayar))

    def test_devir_karti_bilinmeyen_yuzdeye_dayanmaz(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bu"}):
            self.transcript("bu", 190_000)
            kart = devir.kart(self.ayar, yaz=False)
            self.assertIn("bağlam bilinmiyor", kart)
            self.assertNotIn("dolu", kart)
            self.ayar_ekle("[kos]\nbaglam_token = 200000")
            self.assertIn("YENİ · bağlam %95 dolu", devir.kart(self.ayar, yaz=False))

    def test_stop_kancasi_bayttan_uydurmaz(self) -> None:
        yol = self.transcript("o2", 190_000, "claude-opus-5-5")
        with yol.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "user", "message": "x" * 500_000}) + "\n")
        v = self.bitis(yol, "o2")
        self.assertNotIn("bağlam", str((v or {}).get("systemMessage", "")), "bilinmeyen yüzde YENİ sohbet önermez")
        b = json.loads((self.ayar.durum_dizini / "baglam.json").read_text(encoding="utf-8"))
        self.assertEqual((b["yuzde"], b["kaynak"], b["oturum"]), (None, "bilinmiyor", "o2"))
        self.assertIsNone(devir.baglam_oku(self.ayar, "o2"), "dosyadaki bilinmiyor da bilinmiyor okunur")

        self.ayar_ekle("[kos.pencere_tahmin]\nopus = 200000")
        v = self.bitis(yol, "o2")
        self.assertIn("bağlam ~%95 (tahmin): `yh devir` kartı YENİ sohbet önerir", str((v or {})["systemMessage"]))
        b = json.loads((self.ayar.durum_dizini / "baglam.json").read_text(encoding="utf-8"))
        self.assertEqual((b["yuzde"], b["kaynak"]), (95, "tahmin"))
        self.assertEqual(devir.baglam_durumu(self.ayar, ""), (95, "tahmin"), "oturumsuz okuma kaynağı korur")

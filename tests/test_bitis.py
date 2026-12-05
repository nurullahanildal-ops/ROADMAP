"""MOT-BAS-26f: yarım zincir bitince tek bitiş kartı; `yh devir` biçiminde, ≤ 2 KB, harcanan token oturum kaydından ölçülür."""

import contextlib
import io
import json
import os
import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bitis, devir, olay, zincir
from yolharitasi.cli import main


def _ts(t: float) -> str:
    return datetime.fromtimestamp(t, UTC).isoformat().replace("+00:00", "Z")


def _ileti(t: float, mid: str, girdi: int, cikti: int, yan: bool = False) -> str:
    u = {"input_tokens": girdi, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": cikti}
    o = {"type": "assistant", "isSidechain": yan, "timestamp": _ts(t), "message": {"id": mid, "usage": u}}
    return json.dumps(o) + "\n"


class BitisKartiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.sid = f"test-{uuid.uuid4()}"
        self.ana = self._gecici / "claude"
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.ana), "CLAUDE_CODE_SESSION_ID": self.sid})
        yama.start()
        self.addCleanup(yama.stop)
        self.bas = time.time() - 100

    def yh(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, cikti.getvalue()

    def kayit_yaz(self) -> None:
        """Oturum kaydı: pencere içinde 2 ana ileti (biri iki satıra bölünmüş), 1 alt ajan iletisi; pencere dışında 1."""
        d = self.ana / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok)) / self.sid
        (d / "subagents").mkdir(parents=True)
        (d.parent / f"{self.sid}.jsonl").write_text(
            _ileti(self.bas - 5000, "m0", 999_999, 9)  # zincirden önce: sayılmaz
            + _ileti(self.bas + 10, "m1", 1000, 50)
            + _ileti(self.bas + 10, "m1", 1000, 50)  # aynı ileti ikinci satır: bir kez
            + _ileti(self.bas + 20, "m2", 2000, 70),
            encoding="utf-8",
        )
        (d / "subagents" / "a1.jsonl").write_text(_ileti(self.bas + 30, "s1", 400, 30, yan=True), encoding="utf-8")

    def zincir_bitir(self, ozet_ek: str = "") -> None:
        k = lambda kod, oz: zincir.kaydet(self.ayar, kod, kod, oz + ozet_ek, basla=self.bas)  # noqa: E731
        k("MOT-BAS-2b", "amaç: yarım projeyi tek komutla sürdürmek")
        k("MOT-BAS-10d", "3 mimari bulgu: 2 dal, 1 sorun")
        k("MOT-BAS-26e", "araç: 1 kapat (gereksiz@y), 1 ekle (blender)")
        k("MOT-BAS-2g", "yeni sıra: önce 1 kırık, sonra 2 yarım")
        v = zincir.oku(self.ayar)
        v["onaylar"] = {"amac:x": {"konu": "amac", "durum": "cevaplandi", "cevap": "hepsi", "karar": "K-0001"}}
        zincir.yaz(self.ayar, v)

    def test_bitmeyen_zincirde_kart_yok(self) -> None:
        zincir.kaydet(self.ayar, "MOT-BAS-2b", "x", "amaç")
        self.assertIsNone(bitis.kart(self.ayar))
        kod, cikti = self.yh("yarim", "bitis")
        self.assertEqual(kod, 1)
        self.assertIn("zincir bitmedi", cikti)
        self.assertNotIn("MOT-BAS-2a", cikti)  # keşif kayıtsız: engel değil

    def test_engel_bekleyen_onayi_soyler(self) -> None:
        self.zincir_bitir()
        v = zincir.oku(self.ayar)
        v["onaylar"]["arac:y"] = {"konu": "arac", "durum": "soruldu"}
        zincir.yaz(self.ayar, v)
        kod, cikti = self.yh("yarim", "bitis")
        self.assertEqual(kod, 1)
        self.assertIn("kişi onayı bekliyor (arac:y)", cikti)

    def test_bekleyen_onay_bitirmez(self) -> None:
        self.zincir_bitir()
        v = zincir.oku(self.ayar)
        v["onaylar"]["arac:y"] = {"konu": "arac", "durum": "soruldu"}
        zincir.yaz(self.ayar, v)
        self.assertIsNone(bitis.kart(self.ayar))

    def test_kart_icerik_bicim_ve_olculen_token(self) -> None:
        self.kayit_yaz()
        self.zincir_bitir()
        metin = bitis.kart(self.ayar)
        assert metin is not None
        satirlar = metin.splitlines()
        self.assertTrue(satirlar[0].startswith("BİTİŞ KARTI ─"))
        self.assertEqual(satirlar[-1], devir.CIZGI)
        for s in satirlar[1:-1]:  # devir biçimi: 8 karakter etiket, sonra değer
            self.assertRegex(s, r"^\S+ +\S")
            self.assertEqual(s[7], " ")
        etiket = [s[:8].strip() for s in satirlar[1:-1]]
        self.assertEqual(etiket[:7], ["Proje", "Amaç", "Mimari", "Karar", "Sıra", "Araç", "Token"])
        self.assertEqual(etiket[-1], "Yaz")
        self.assertIn("yarım projeyi tek komutla", metin)
        self.assertIn("3 mimari bulgu", metin)
        self.assertIn("K-0001", metin)
        self.assertIn("yeni sıra: önce 1 kırık", metin)
        self.assertIn("gereksiz@y", metin)
        # ölçüm: m1 (bir kez) + m2 + s1; m0 pencere dışı → girdi 3400, çıktı 150
        token = next(s for s in satirlar if s.startswith("Token"))
        self.assertIn("3 550 (girdi 3 400 · çıktı 150)", token)
        self.assertIn("1 oturum, 3 ileti", token)
        self.assertLessEqual(len(metin.encode("utf-8")), bitis.SINIR)
        self.assertIn(metin.splitlines()[1], (self.ayar.durum_dizini / bitis.DOSYA).read_text(encoding="utf-8"))
        son = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "bitis_karti"][-1]
        self.assertEqual(son["token"], 3550)

    def test_devralma_raporu_bolumu(self) -> None:
        """MOT-DVR-10a: tek bölüm; yığın, giriş noktası, özellik sınıfı, işletim riski, bilinmeyenler."""
        kok = self.ayar.kok
        (kok / "requirements.txt").write_text("flask==3.0", encoding="utf-8")
        satirlar = [
            "from flask import Flask",
            "app = Flask(__name__)",
            "@app.route('/x')",
            "def x():",
            "    return 'x'",
            "if __name__ == '__main__':",
            "    app.run()",
        ]
        (kok / "app.py").write_text(chr(10).join(satirlar), encoding="utf-8")
        (kok / "TODO.md").write_text("- [ ] fatura dışa aktarma ekranı", encoding="utf-8")
        self.zincir_bitir()
        metin = bitis.kart(self.ayar)
        assert metin is not None
        satir = {s[:8].strip(): s[8:] for s in metin.splitlines()[1:-1]}
        etiket = list(satir)
        i = etiket.index("Rapor")
        self.assertEqual(etiket[i : i + 6], ["Rapor", "Yığın", "Giriş", "Özellik", "İşletim", "Meçhul"])
        self.assertIn("Flask", satir["Yığın"])
        self.assertIn("app.py", satir["Giriş"])
        self.assertRegex(satir["Özellik"], r"(yapılmamış|belirsiz) [0-9]")
        self.assertIn("iz yok:", satir["İşletim"])
        self.assertIn("taban testi yok", satir["Meçhul"])
        self.assertLessEqual(len(metin.encode("utf-8")), bitis.SINIR)

    def test_rapor_bos_projede_uydurmaz(self) -> None:
        satir = {s[:8].strip(): s[8:] for s in bitis.rapor(self.ayar)}
        self.assertEqual(satir["Giriş"], "bulunamadı")
        self.assertIn("giriş noktası", satir["Meçhul"])

    def test_uzun_ozetle_kart_2kb(self) -> None:
        self.zincir_bitir(ozet_ek=" " + "çok uzun özet ğüşiöç " * 60)
        metin = bitis.kart(self.ayar)
        assert metin is not None
        self.assertLessEqual(len(metin.encode("utf-8")), bitis.SINIR)
        self.assertEqual(metin.splitlines()[-1], devir.CIZGI)
        self.assertTrue(any(s.startswith("Token") for s in metin.splitlines()))

    def test_kayit_yoksa_olculemedi(self) -> None:
        self.zincir_bitir()
        metin = bitis.kart(self.ayar)
        assert metin is not None
        self.assertIn("Token   ölçülemedi", metin)
        son = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "bitis_karti"][-1]
        self.assertNotIn("token", son)

    def test_kendiliginden_bir_kez(self) -> None:
        self.zincir_bitir()
        self.assertIsNotNone(bitis.kendiliginden(self.ayar))
        self.assertIsNone(bitis.kendiliginden(self.ayar))  # aynı zincir durumu: yeniden yazılmaz
        zincir.kaydet(self.ayar, "MOT-BAS-2g", "x", "yeni sıra değişti")
        self.assertIsNotNone(bitis.kendiliginden(self.ayar))

    def test_cli_kart(self) -> None:
        self.zincir_bitir()
        kod, cikti = self.yh("yarim", "bitis")
        self.assertEqual(kod, 0)
        self.assertIn("BİTİŞ KARTI", cikti)
        self.assertTrue(Path(self.ayar.durum_dizini / bitis.DOSYA).is_file())

    def test_adim_oturum_ve_basla_kaydi(self) -> None:
        zincir.kaydet(self.ayar, "MOT-BAS-2b", "x", "amaç", basla=self.bas)
        a = zincir.oku(self.ayar)["adimlar"]["MOT-BAS-2b"]
        self.assertEqual(a["oturum"], self.sid)
        self.assertEqual(a["basla"], int(self.bas))

    def test_mimari_ve_sira_baslik_degil_ozet(self) -> None:
        """MOT-BAS-53: gerçek adım çıktısı `# …` başlıkla açılır; kartta başlık değil ilk içerik satırı görünür."""
        from yolharitasi import bulgular, yenisira

        k = lambda kod, oz: zincir.kaydet(self.ayar, kod, kod, oz, basla=self.bas)  # noqa: E731
        k("MOT-BAS-2b", "amaç: x")
        k("MOT-BAS-10d", bulgular.metin([{"tur": "büyük", "kaynak": "mimari", "baslik": "dal böl", "neden": "", "var": False}]))
        k("MOT-BAS-26e", "araç: yok")
        k("MOT-BAS-2g", "# Yeni sıra (MOT-BAS-2g)\n\n**Açık iş:** 3 (kırık 1 · yarım 2) · kural: önce kırık\n- [kırık] A-1 x")
        metin = bitis.kart(self.ayar)
        assert metin is not None
        mimari = next(s for s in metin.splitlines() if s.startswith("Mimari"))
        sira = next(s for s in metin.splitlines() if s.startswith("Sıra"))
        self.assertNotIn("#", mimari + sira)
        self.assertIn("Bulgular: 0 küçük, 1 büyük", mimari)
        self.assertIn("Açık iş: 3 (kırık 1 · yarım 2)", sira)
        self.assertTrue(yenisira.metin([], mock.MagicMock()).startswith("# Yeni sıra"))  # başlıklı çıktı varsayımı

    def test_eski_kayit_basliktan_ciktiya_duser(self) -> None:
        """Düzeltmeden önce yazılmış kayıt: özet `# …` başlık; kart çıktıdan ilk içerik satırını alır (kırpık baş atlanır)."""
        self.zincir_bitir()
        v = zincir.oku(self.ayar)
        v["adimlar"]["MOT-BAS-2g"].update(ozet="# Yeni sıra (MOT-BAS-2g)", cikti="# Yeni sıra (MOT-BAS-2g)\n\n**Açık iş:** 5")
        v["adimlar"]["MOT-BAS-10d"].update(ozet="# Mimari denetim", cikti="ım satır\n**Bulgular:** 2 küçük" + "x" * 1600)
        zincir.yaz(self.ayar, v)
        metin = bitis.kart(self.ayar)
        assert metin is not None
        self.assertIn("Sıra    Açık iş: 5", metin)
        self.assertIn("Mimari  Bulgular: 2 küçük", metin)

    def test_ozet_cikar(self) -> None:
        self.assertEqual(zincir.ozet_cikar("# Başlık\n\n**A:** b  c\nd"), "A: b c")
        self.assertEqual(zincir.ozet_cikar("# Yalnız başlık\n"), "Yalnız başlık")
        self.assertEqual(zincir.ozet_cikar("yarım\nikinci", kirpik=True), "ikinci")
        self.assertEqual(zincir.ozet_cikar(""), "")

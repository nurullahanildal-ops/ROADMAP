"""MOT-BAS-41a: yarım projede mimari, backend ve yapı bulguları plan taslağına (var olan, öneri, değişim maliyeti)."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import faktor, faktor_yarim
from yolharitasi.cli import main
from yolharitasi.hata import YhHata


class FaktorYarimTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("requirements.txt", "flask>=3\nsqlalchemy\n")
        self.yaz("app/__init__.py", "")
        self.yaz("app/routes/__init__.py", "")
        self.yaz(
            "app/routes/users.py",
            "from app.models.user import User\n"
            "from flask import Flask\n"
            "app = Flask(__name__)\n\n"
            "@app.get('/users/<int:uid>')\n"
            "def al(uid):\n"
            '    q = f"SELECT * FROM users WHERE id = {uid}"\n'
            "    return q\n\n"
            "@app.post('/users')\n"
            "def ekle():\n"
            "    try:\n"
            "        return User()\n"
            "    except Exception:\n"
            "        pass\n",
        )
        self.yaz("app/models/__init__.py", "")
        self.yaz("app/models/user.py", "from app.routes.users import app\n\nclass User:\n    pass\n")
        self.yaz("tests/test_users.py", "def test_liste(c):\n    c.get('/users/5')\n")

    def plan(self, kod: str) -> str:
        return faktor.plan_yolu(self.ayar, kod).read_text(encoding="utf-8")

    def bolum(self, kod: str, baslik: str) -> str:
        return next((b.govde for b in faktor.bolumler(self.ayar, kod) if b.baslik == baslik), "")

    def test_maliyet_duzeyi(self) -> None:
        self.assertEqual(faktor_yarim.maliyet(0), "düşük")
        self.assertEqual(faktor_yarim.maliyet(2), "düşük (2 dosya)")
        self.assertEqual(faktor_yarim.maliyet(3), "orta (3 dosya)")
        self.assertEqual(faktor_yarim.maliyet(10), "yüksek (10 dosya)")
        self.assertEqual(faktor_yarim.maliyet(1, buyuk=True), "yüksek (1 dosya), çekirdek klasör taşınır: kişi kararı")
        self.assertIn("ertelemek riski sürdürür", faktor_yarim.maliyet(1, sorun=True))

    def test_taslak_bulgularla_dolar(self) -> None:
        cikti = faktor_yarim.calistir(self.ayar)
        self.assertIn("mimari: yol-haritasi/planlar/mimari.md · dolduruldu: Bağlam, Seçenekler, Yapı", cikti)
        self.assertIn("backend: yol-haritasi/planlar/backend.md · dolduruldu: Bağlam, Seçenekler, Yapı, Riskler", cikti)
        self.assertEqual(faktor.durum(self.ayar, "backend"), "taslak", "imza yazılmaz: onay kişide")
        # backend: var olan (Bağlam) + bulgu satırı üç alanla; sorun Riskler'e, iyileştirme Seçenekler'e
        baglam = self.bolum("backend", "Bağlam")
        self.assertIn("mevcut karardır", baglam)
        self.assertIn("- çatı: Flask", baglam)
        self.assertIn("- veri erişimi: SQLAlchemy", baglam)
        self.assertIn("GET /users/<int:uid>", baglam)
        risk = self.bolum("backend", "Riskler")
        self.assertRegex(
            risk, r"\*\*Veri: SQL sorgusu dize birleştirmeyle[^*]*\*\* · var olan: bulundu \(app/routes/users\.py:7\)"
        )
        self.assertIn("değişim maliyeti: düşük (1 dosya), ertelemek riski sürdürür", risk)
        sec = self.bolum("backend", "Seçenekler")
        self.assertIn("Hata yutuluyor", sec)
        self.assertNotIn("SQL sorgusu dize", sec, "sorun Seçenekler'e girmez")
        for satir in (s for s in (sec + "\n" + risk).split("\n") if s.startswith("- **")):
            self.assertRegex(satir, r" · var olan: .+ · öneri: .+ · değişim maliyeti: (düşük|orta|yüksek)")
        self.assertIn("- katman giris:", self.bolum("backend", "Yapı"))
        self.assertEqual(self.bolum("backend", "Karar"), "", "karar kişinin: boş kalır")
        # mimari: kod tek dalda (app/) yığılmış: var olan, öneri, maliyet; yapı bulguları Yapı bölümünde
        msec = self.bolum("mimari", "Seçenekler")
        self.assertRegex(msec, r"\*\*yığılma\*\* · var olan: kodun %\d+'i tek dalda: app/ \(5 dosya\)")
        self.assertIn("öneri: dalı sorumluluğa göre alt dallara böl · değişim maliyeti: orta (5 dosya)", msec)
        self.assertIn("- dallar: app/ 5 dosya", self.bolum("mimari", "Bağlam"))
        self.assertIn("- çekirdek: src/", self.bolum("mimari", "Yapı"))
        self.assertIn(faktor_yarim.IMLEC, self.plan("mimari"))

    def test_dolu_bolum_ve_onayli_plan_korunur(self) -> None:
        faktor.taslak_yaz(self.ayar, "backend")
        yol = faktor.plan_yolu(self.ayar, "backend")
        el = "## Bağlam\n\nKişinin yazdığı bağlam.\n"
        yol.write_text(self.plan("backend").replace("## Bağlam\n\n<!-- doldurulacak -->\n", el), encoding="utf-8", newline="\n")
        faktor_yarim.calistir(self.ayar, "backend")
        self.assertEqual(self.bolum("backend", "Bağlam"), "Kişinin yazdığı bağlam.", "dolu bölüme dokunulmaz")
        self.assertIn("Hata yutuluyor", self.bolum("backend", "Seçenekler"))
        once = self.plan("backend")
        self.assertIn("bölümler dolu, dokunulmadı", faktor_yarim.calistir(self.ayar, "backend"), "ikinci çalışma aynı")
        self.assertEqual(self.plan("backend"), once)
        faktor.imza_yaz(self.ayar, "backend", "K-0001")
        onayli = self.plan("backend")
        self.assertIn("plan onaylı, dokunulmadı", faktor_yarim.calistir(self.ayar, "backend"))
        self.assertEqual(self.plan("backend"), onayli)
        self.assertEqual(faktor.durum(self.ayar, "backend"), "onayli", "imza bozulmaz")

    def test_baslik_yoksa_sona_eklenir_ve_hatalar(self) -> None:
        yol = faktor.plan_yolu(self.ayar, "backend")
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text("---\ntur: plan\nfaktor: backend\n---\n# Backend\n\n## Karar\n\n<!-- doldurulacak -->\n", encoding="utf-8")
        durum, dolan = faktor_yarim.doldur(self.ayar, "backend", {"baglam": ["- var olan"], "risk": []})
        self.assertEqual((durum, dolan), ("yazildi", ["Bağlam"]))
        self.assertEqual([b.baslik for b in faktor.bolumler(self.ayar, "backend")], ["Bağlam"], "Karar boş kalır")
        with self.assertRaises(YhHata):
            faktor_yarim.calistir(self.ayar, "uiux")

    def test_cli(self) -> None:
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            kod = main(["--kok", str(self.kok), "hat", "planlar", "yarim", "mimari"])
        self.assertEqual(kod, 0)
        self.assertIn("mimari: yol-haritasi/planlar/mimari.md · dolduruldu", o.getvalue())
        self.assertFalse(faktor.plan_yolu(self.ayar, "backend").exists(), "yalnız istenen faktör")

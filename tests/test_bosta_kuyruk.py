"""Boşta bekleyen sürücü kuyruğu ve istekleri uygular (2026-12-09 ana oturum bulgusu).

Kuyruk yalnız madde bitince ve koşu sonunda uygulanıyordu. Sürücü "hazır madde yok" diye boşta beklerken sohbetten
eklenen madde kuyrukta kalıyor, iş olmadığı için hiçbir madde bitmiyor, koşu sonsuza dek boş bekliyordu (23:33'te
kuyruğa giren `ekle` 01:50'de hâlâ uygulanmamıştı)."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, kuyruk

BOS = "DUR sırada hazır madde yok (0 açık yaprak kapı / bekleme arkasında)"


class BostaKuyrukTest(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.uygulanan: list[list[str]] = []

    def _yaz(self) -> None:
        kuyruk.ekle(self.ayar, ["ekle", "MOT-X", "yeni iş"])

    def _calistir(self, argv: list[str]) -> int:
        self.uygulanan.append(argv)
        return 0

    def test_bosta_bekle_kuyrugu_uygular_ve_uyumaz(self) -> None:
        self._yaz()
        uykular: list[float] = []
        with mock.patch("yolharitasi.cli.calistir", side_effect=self._calistir):
            kos.bosta_bekle(self.ayar, BOS, uykular.append, None)
        self.assertEqual(len(self.uygulanan), 1)
        self.assertEqual(kuyruk.bekleyen(self.ayar), [])
        self.assertEqual(uykular, [])  # yeni iş gelmiş olabilir: beklemeden yeniden seçer

    def test_kuyruk_bossa_eskisi_gibi_uyur(self) -> None:
        uykular: list[float] = []
        with mock.patch("yolharitasi.cli.calistir", side_effect=self._calistir):
            kos.bosta_bekle(self.ayar, BOS, uykular.append, None)
        self.assertEqual(self.uygulanan, [])
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN])

    def test_ekip_bekle_de_kuyrugu_uygular(self) -> None:
        self._yaz()
        uykular: list[float] = []
        with (
            mock.patch("yolharitasi.cli.calistir", side_effect=self._calistir),
            mock.patch("yolharitasi.ekip_kos.oto_al", return_value=[]),
            mock.patch("yolharitasi.ekip_kos.bosta_esitle", return_value=False),
        ):
            kos.ekip_bekle(self.ayar, BOS, uykular.append)
        self.assertEqual(len(self.uygulanan), 1)
        self.assertEqual(uykular, [])

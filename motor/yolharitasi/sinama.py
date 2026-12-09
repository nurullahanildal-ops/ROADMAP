"""Sınama politikası (F-0091): makine başına sınama seçimi ve yük eşiği.

Karar koordinatörde; bu modül yalnız saf karar verir (ağ, süreç, dosya yok).
`once`: yük ne olursa olsun hemen sına. `bosta`: yük eşiğin altındaysa sına,
değilse beklet. `hayir`: bu makine sınamaz.
"""
from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

POLITIKALAR = ("once", "bosta", "hayir")
VARSAYILAN_POLITIKA = "bosta"
VARSAYILAN_ESIK = 0.7  # 0..1 arası: CPU doluluk oranı


@dataclass(frozen=True)
class SinamaAyar:
    politika: str = VARSAYILAN_POLITIKA
    yuk_esik: float = VARSAYILAN_ESIK


@dataclass(frozen=True)
class Karar:
    sina: bool
    neden: str


def ayar_oku(ham: dict[str, Any] | None, makine: str | None = None) -> SinamaAyar:
    """`[sinama]` tablosu; `[sinama.makine.<ad>]` makineye özel değeri ezer.

    Bilinmeyen politika ya da aralık dışı eşik sessizce varsayılana düşmez: hata verir.
    """
    ust = (ham or {}).get("sinama", {})
    if not isinstance(ust, dict):
        raise ValueError("[sinama] tablo olmalı")
    ozel = ust.get("makine", {}).get(makine, {}) if makine else {}
    if not isinstance(ozel, dict):
        raise ValueError(f"[sinama.makine.{makine}] tablo olmalı")
    politika = ozel.get("politika", ust.get("politika", VARSAYILAN_POLITIKA))
    esik = ozel.get("yuk_esik", ust.get("yuk_esik", VARSAYILAN_ESIK))
    if politika not in POLITIKALAR:
        raise ValueError(f"sınama politikası {'|'.join(POLITIKALAR)} olmalı: {politika!r}")
    if isinstance(esik, bool) or not isinstance(esik, int | float) or not 0 < esik <= 1:
        raise ValueError(f"yük eşiği 0 ile 1 arasında olmalı: {esik!r}")
    return SinamaAyar(politika, float(esik))


def karar_ver(ayar: SinamaAyar, yuk: float | None) -> Karar:
    """Makine şimdi sınasın mı? `yuk` 0..1; ölçülemediyse None (bosta'da güvenli yan: bekle)."""
    if ayar.politika == "hayir":
        return Karar(False, "politika hayır: bu makine sınamaz")
    if ayar.politika == "once":
        return Karar(True, "politika önce: yüke bakılmaz")
    if yuk is None:
        return Karar(False, "yük ölçülemedi: boşta beklenir")
    if yuk < ayar.yuk_esik:
        return Karar(True, f"yük {yuk:.2f} eşiğin ({ayar.yuk_esik:.2f}) altında")
    return Karar(False, f"yük {yuk:.2f} eşikte ya da üstünde ({ayar.yuk_esik:.2f})")


def sinayici_sec(
    makineler: dict[str, tuple[SinamaAyar, float | None]],
) -> list[str]:
    """Koordinatör girdisi: {makine: (ayar, yük)} -> şimdi sınayabilecekler, yüke göre azalan boşluk sırasıyla.

    Önce politikası `once` olanlar, sonra `bosta` olup boş olanlar (en düşük yük başta).
    """
    adaylar: list[tuple[int, float, str]] = []
    for ad, (ayar, yuk) in makineler.items():
        if karar_ver(ayar, yuk).sina:
            adaylar.append((0 if ayar.politika == "once" else 1, yuk if yuk is not None else 0.0, ad))
    return [ad for _, _, ad in sorted(adaylar)]


# --- Sınama durum modeli (MOT-KOS-137a) ---
# Sonuç beş durumdan biridir; "hiç test seçilmedi" geçti sayılmaz.
DURUMLAR = ("gecti", "kaldi", "hata", "atlandi", "secilmedi")
# Yalnız `gecti` işi kapatmaya yeter.
GECER = frozenset({"gecti"})


def durum_belirle(
    secilen: int, gecen: int = 0, kalan: int = 0, hata: bool = False,
    atlandi: bool = False,
) -> str:
    """Sayımlardan tek durum üretir. Önce hata, sonra atlama; sıfır test
    seçilmişse `secilmedi` (geçti DEĞİL); kalan varsa `kaldi`."""
    if hata:
        return "hata"
    if atlandi:
        return "atlandi"
    if secilen <= 0:
        return "secilmedi"
    if kalan > 0 or gecen < secilen:
        return "kaldi"
    return "gecti"


def gecti_mi(durum: str) -> bool:
    if durum not in DURUMLAR:
        raise ValueError(f"bilinmeyen sınama durumu: {durum}")
    return durum in GECER


# --- Ref kuyruğu (MOT-KOS-137b) ---
# Her SHA bir kayıt. Kayıt: bekliyor -> alindi (bir makine) -> bitti; yeni SHA gelince
# eski bekleyenler `bayat` olur (sınanmaz). Saf veri: dosya/ağ yok, durum dict'e çevrilir.
KUYRUK_DURUMLARI = ("bekliyor", "alindi", "bitti", "bayat")


class SinamaKuyrugu:
    def __init__(self) -> None:
        # ekleme sırası korunur (dict sıralı)
        self._kayit: dict[str, dict[str, str | None]] = {}

    def ekle(self, sha: str) -> bool:
        """SHA'yı kuyruğa koyar. Zaten varsa False (ikinci kayıt açılmaz).
        Eklenen SHA öncekilerin en yenisi olur; eski `bekliyor` kayıtlar bayat olur."""
        if not sha or not isinstance(sha, str):
            raise ValueError("SHA boş olamaz")
        if sha in self._kayit:
            return False
        for k in self._kayit.values():
            if k["durum"] == "bekliyor":
                k["durum"] = "bayat"
        self._kayit[sha] = {"durum": "bekliyor", "makine": None}
        return True

    def al(self, makine: str) -> str | None:
        """Makineye bekleyen en yeni SHA'yı verir ve `alindi` yapar; yoksa None.
        Aynı SHA ikinci makineye verilmez."""
        for sha in reversed(list(self._kayit)):
            k = self._kayit[sha]
            if k["durum"] == "bekliyor":
                k["durum"] = "alindi"
                k["makine"] = makine
                return sha
        return None

    def bitir(self, sha: str, makine: str) -> None:
        k = self._kayit.get(sha)
        if k is None:
            raise KeyError(f"kuyrukta yok: {sha}")
        if k["durum"] != "alindi" or k["makine"] != makine:
            raise ValueError(f"{sha} bu makineye ait değil ya da alınmamış")
        k["durum"] = "bitti"

    def birak(self, sha: str, makine: str) -> bool:
        """Alan makine sınayamadıysa SHA geri döner; ama artık en yeni değilse bayat olur."""
        k = self._kayit.get(sha)
        if k is None or k["durum"] != "alindi" or k["makine"] != makine:
            return False
        en_yeni = next(reversed(self._kayit)) == sha
        k["durum"] = "bekliyor" if en_yeni else "bayat"
        k["makine"] = None
        return True

    def durum(self, sha: str) -> str | None:
        k = self._kayit.get(sha)
        return k["durum"] if k else None

    def dict_e(self) -> dict[str, dict[str, str | None]]:
        return {s: dict(k) for s, k in self._kayit.items()}

    @classmethod
    def dict_ten(cls, ham: dict[str, dict[str, str | None]]) -> SinamaKuyrugu:
        kuyruk = cls()
        for sha, k in ham.items():
            if k.get("durum") not in KUYRUK_DURUMLARI:
                raise ValueError(f"bilinmeyen kuyruk durumu: {k.get('durum')!r}")
            kuyruk._kayit[sha] = {"durum": k["durum"], "makine": k.get("makine")}
        return kuyruk


# --- Geçici dalda koşu (MOT-KOS-137c) ---
# Sınama sabit bir SHA'dan açılan geçici dal + iş ağacında koşar; bitince (hata olsa da)
# ağaç ve dal silinir. Ana ağaca, indekse ve stash'e dokunulmaz.
class GeciciDalHata(RuntimeError):
    pass


def _git(kok: Path, *arg: str) -> tuple[int, str]:
    p = subprocess.run(
        ["git", "-C", str(kok), *arg], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300
    )
    return p.returncode, (p.stdout + p.stderr).strip()


@contextmanager
def gecici_dalda(kok: str | Path, sha: str, makine: str = "m") -> Iterator[Path]:
    """`sha`'dan geçici dal açar, iş ağacının yolunu verir; çıkışta ağacı ve dalı temizler."""
    if not sha or not isinstance(sha, str) or sha.startswith("-"):
        raise ValueError("SHA geçersiz")
    kok = Path(kok)
    dal = f"yh/sinama/{makine}-{sha[:12]}"
    ust = Path(tempfile.mkdtemp(prefix="yh-sinama-"))
    agac = ust / "agac"
    kod, cikti = _git(kok, "worktree", "add", "--quiet", "-b", dal, str(agac), sha)
    if kod != 0:
        _git(kok, "branch", "-D", dal)
        with suppress(OSError):
            ust.rmdir()
        raise GeciciDalHata(f"geçici dal açılamadı: {cikti[:200]}")
    try:
        yield agac
    finally:
        _git(kok, "worktree", "remove", "--force", str(agac))
        _git(kok, "worktree", "prune")
        _git(kok, "branch", "-D", dal)
        with suppress(OSError):
            ust.rmdir()

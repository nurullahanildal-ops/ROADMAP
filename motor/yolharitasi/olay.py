"""Olay günlüğü (`_durum/olaylar.jsonl`, eklenir, üretilmez) ve yazıcı kilidi (TASARIM §18, §23.5).

Arşiv (R-14): canlı günlük eşiği aşınca tek atomik adla `olay_arsiv/olaylar.NNNNNN.jsonl` parçasına taşınır; bayt bayt
aynı kalır, satır silinmez, yeniden yazılmaz. `oku` parçaları numara sırasıyla, sonra canlı günlüğü okur: arşiv öncesiyle
aynı liste. `ozet.json` parça başına satır / bayt / sha256 / ilk-son zaman / olay sayısı tutar; her koşuda eksik ya da
eskimiş girdi yeniden hesaplanır (tekrar çalıştırılabilir).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Any, ClassVar, TypeVar

from .hata import YhHata

GUNLUK = "olaylar.jsonl"
KILIT = ".kilit"
T = TypeVar("T")
ARSIV = "olay_arsiv"
ARSIV_KILIT = ".arsiv_kilit"
OZET = "ozet.json"
ARSIV_ESIK = 1_000_000  # bayt: canlı günlük bundan büyükse arşivlenir
_PARCA = re.compile(r"^olaylar\.(\d{6})\.jsonl$")
EKLE_BEKLE = 5.0  # sn: paylaşım ihlalinde yeniden deneme süresi
EKLE_ARA = 0.01


def simdi() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def yaz(durum_dizini: Path, olay: str, **veri: Any) -> dict[str, Any]:
    durum_dizini.mkdir(parents=True, exist_ok=True)
    kayit: dict[str, Any] = {"zaman": simdi(), "olay": olay, **veri}
    satir = json.dumps(kayit, ensure_ascii=False) + "\n"
    son = time.monotonic() + EKLE_BEKLE
    while True:
        try:
            with (durum_dizini / GUNLUK).open("a", encoding="utf-8", newline="\n") as f:
                f.write(satir)
            return kayit
        except PermissionError:
            # Windows: başka süreç dosyayı kopyalarken paylaşım ihlali verir; kısa süre sonra düzelir.
            if time.monotonic() >= son:
                raise
            time.sleep(EKLE_ARA)


def _satirlar(yol: Path) -> list[dict[str, Any]]:
    sonuc = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        if s.strip():
            try:
                sonuc.append(json.loads(s))
            except json.JSONDecodeError:
                continue
    return sonuc


def parcalar(durum_dizini: Path) -> list[Path]:
    """Arşiv parçaları, numara sırasıyla (eskiden yeniye)."""
    d = durum_dizini / ARSIV
    if not d.is_dir():
        return []
    bulunan = [(_parca_no(y), y) for y in d.iterdir() if y.is_file() and _PARCA.match(y.name)]
    return [y for _, y in sorted(bulunan)]


def _parca_no(yol: Path) -> int:
    m = _PARCA.match(yol.name)
    return int(m.group(1)) if m else 0


def oku(durum_dizini: Path, arsiv: bool = True) -> list[dict[str, Any]]:
    """Bütün olaylar, eskiden yeniye: arşiv parçaları + canlı günlük. `arsiv=False`: yalnız canlı günlük (hızlı)."""
    sonuc: list[dict[str, Any]] = []
    if arsiv:
        for p in parcalar(durum_dizini):
            sonuc.extend(_satirlar(p))
    yol = durum_dizini / GUNLUK
    if yol.is_file():
        sonuc.extend(_satirlar(yol))
    return sonuc


def oku_son(durum_dizini: Path, bul: Callable[[list[dict[str, Any]]], T | None]) -> T | None:
    """Sık okuyanlar için hızlı yol: `bul` önce yalnız canlı günlükte aranır, bulamazsa arşivle birlikte (sonuç aynı kalır)."""
    sonuc = bul(oku(durum_dizini, arsiv=False))
    if sonuc is None and parcalar(durum_dizini):
        sonuc = bul(oku(durum_dizini))
    return sonuc


def arsivle_gerekirse(durum_dizini: Path, esik: int = ARSIV_ESIK) -> Path | None:
    """Komut / koşu sonu: canlı günlük eşiği aşmadıysa dokunmaz (ucuz boy bakışı); hata komutu bozmaz."""
    try:
        canli = durum_dizini / GUNLUK
        if not canli.is_file() or canli.stat().st_size <= esik:
            return None
        return arsivle(durum_dizini, esik)
    except (OSError, YhHata):
        return None


def _parca_ozeti(yol: Path) -> dict[str, Any]:
    veri = yol.read_bytes()
    kayitlar = []
    for s in veri.decode("utf-8").splitlines():
        if s.strip():
            try:
                k = json.loads(s)
            except json.JSONDecodeError:
                continue
            if isinstance(k, dict):
                kayitlar.append(k)
    zaman = [str(k["zaman"]) for k in kayitlar if k.get("zaman")]
    return {
        "dosya": yol.name,
        "bayt": len(veri),
        "sha256": hashlib.sha256(veri).hexdigest(),
        "satir": len(kayitlar),
        "ilk": zaman[0] if zaman else None,
        "son": zaman[-1] if zaman else None,
        "olay": dict(sorted(Counter(str(k.get("olay")) for k in kayitlar).items())),
    }


def ozet(durum_dizini: Path) -> dict[str, Any]:
    """Arşiv özeti; `ozet.json` yoksa ya da bir parçanın boyu değiştiyse o parça yeniden hesaplanır ve yazılır."""
    d = durum_dizini / ARSIV
    yol = d / OZET
    eski: dict[str, dict[str, Any]] = {}
    if yol.is_file():
        try:
            for g in json.loads(yol.read_text(encoding="utf-8")).get("parcalar", []):
                if isinstance(g, dict) and isinstance(g.get("dosya"), str):
                    eski[g["dosya"]] = g
        except (json.JSONDecodeError, AttributeError):
            eski = {}
    girdiler = []
    for p in parcalar(durum_dizini):
        g = eski.get(p.name)
        if g is None or g.get("bayt") != p.stat().st_size:
            g = _parca_ozeti(p)
        girdiler.append(g)
    sonuc: dict[str, Any] = {"parcalar": girdiler, "satir": sum(int(g.get("satir", 0)) for g in girdiler)}
    if girdiler and list(eski.values()) != girdiler:
        _atomik_yaz(yol, json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n")
    return sonuc


def _atomik_yaz(yol: Path, metin: str) -> None:
    gecici = yol.with_name(f"{yol.name}.{os.getpid()}.tmp")
    gecici.write_text(metin, encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


def arsivle(durum_dizini: Path, esik: int = ARSIV_ESIK) -> Path | None:
    """Canlı günlük `esik` bayttan büyükse sıradaki arşiv parçasına taşır; taşınan parçanın yolunu döner, iş yoksa None.

    Güvence: tek `os.rename` (atomik; içerik yeniden yazılmaz, satır kaybolmaz). Var olan parçanın üstüne yazılmaz.
    Eşzamanlı `yaz` taşımadan önce bitmişse satırı parçada, sonra başlamışsa yeni canlı günlüktedir; Windows'ta açık
    dosya taşınamaz, kısa süre yeniden denenir. İki arşivci aynı anda çalışmaz (`.arsiv_kilit`). Yarıda kesilirse yeniden
    çalıştırmak yeter: parça yerindedir, özet eksikse tamamlanır.
    """
    canli = durum_dizini / GUNLUK
    with Kilit(durum_dizini, ad=ARSIV_KILIT):
        hedef: Path | None = None
        if canli.is_file() and canli.stat().st_size > esik:
            d = durum_dizini / ARSIV
            d.mkdir(parents=True, exist_ok=True)
            var = parcalar(durum_dizini)
            no = _parca_no(var[-1]) + 1 if var else 1
            hedef = d / f"olaylar.{no:06d}.jsonl"
            if hedef.exists():
                raise YhHata(f"arşiv parçası zaten var, üstüne yazılmaz: {hedef}")
            son = time.monotonic() + EKLE_BEKLE
            while True:
                try:
                    os.rename(canli, hedef)
                    break
                except PermissionError:
                    if time.monotonic() >= son:
                        raise
                    time.sleep(EKLE_ARA)
            canli.open("a", encoding="utf-8").close()  # canlı günlük var kalır (kurulum `init` yazmaz)
        ozet(durum_dizini)
        return hedef


def pid_canli(pid: int) -> bool:
    """Süreç yaşıyor mu? Windows'ta `os.kill(pid, 0)` süreci öldürür; bu yüzden OpenProcess."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return bool(k.GetLastError() == 5)  # erişim reddi: süreç var
        kod = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(kod))
        k.CloseHandle(h)
        return bool(ok and kod.value == 259)  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return not _zombi(pid)


def _zombi(pid: int) -> bool:
    """Linux: süreç bitmiş ama ebeveyni toplamamış (zombi) mi? `os.kill(pid, 0)` zombiyi canlı sayar: kilit sahibi ölmüş
    sürücü bayat kilidi sonsuza dek tutardı. `/proc/<pid>/stat`ta durum harfi son `)`tan sonraki ilk alandır (süreç adı
    `)` içerebilir). Okunamazsa (Linux dışı, /proc yok) False."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    alanlar = stat[stat.rfind(")") + 1 :].split()
    return bool(alanlar) and alanlar[0] == "Z"


_TUTULAN: dict[str, int] = {}  # P02: kilit dosyası -> onu tutan iş parçacığı (bu süreçte)
_TUTULAN_KORU = threading.Lock()


def _anahtar(yol: Path) -> str:
    return os.path.normcase(os.path.abspath(yol))


def tutuyor_mu(durum_dizini: Path, ad: str = KILIT) -> bool:
    """Bu iş parçacığı `durum_dizini` kilidini tutuyor mu."""
    with _TUTULAN_KORU:
        return _TUTULAN.get(_anahtar(Path(durum_dizini) / ad)) == threading.get_ident()


@contextmanager
def harita_kilidi(durum_dizini: Path, bekle: float = 60.0) -> Iterator[None]:
    """Harita notunu oku-değiştir-yaz için kilit (P02 kayıp güncelleme). Bu iş parçacığı kilidi zaten tutuyorsa yeniden
    almaz (iç içe çağrı beklemez); tutmuyorsa alır. Okuma kilit alındıktan SONRA yapılmalı: kilitten önce okunan not
    öbür yazıcının araya giren yazısını geri siler."""
    if tutuyor_mu(durum_dizini):
        yield
        return
    with Kilit(durum_dizini, bekle=bekle):
        yield


class Kilit:
    """Aynı anda iki yazıcıyı önler. Bayat kilit: sahibi (pid) ölüyse silinir; pid okunamazsa `bayat` sn.

    Windows (MOT-KOS-83): başkası kilit dosyasını okurken silme WinError 32 verir, silinmeyi bekleyen dosyayı
    yeniden açma da erişim reddi. İkisi de "meşgul" sayılır, yeniden denenir; silme `silme_suresi` içinde hiç
    olmazsa dosya boşaltılıp eskitilir: sahibe bağlı kalmaz, sonraki yazıcı bayat diye alır.

    Adalet: bırakan iş parçacığı hemen yeniden isterse ilk denemeyi beklemeden yapıp hep kazanırdı (bekleyenler
    `yoklama` aralığıyla yoklar); bekleyen, öbürlerinin bütün işi bitene dek aç kalırdı. Bu yüzden süreç içinde aynı
    kilidi isteyenler ilk gelen ilk alır sırasına (FIFO) girer: dosyayı yalnız sıranın başındaki dener, bırakıp
    yeniden isteyen sona geçer. Süreye bağlı değildir, yük altında da tutar; tek isteyen için gecikme yoktur.
    Bırakma bekleyenleri hemen uyandırır (koşul değişkeni). Adalet ve hız süreç içidir; süreçler arasında yoklama
    sürer. Sıranın başı kilit dosyasını (`_bayat_mi`) her yoklamada değil en çok `bayat_yoklama` sn'de bir okur:
    Windows'ta açık okuma sahibin silmesini geciktirir.
    """

    silme_suresi = 5.0
    yoklama = 0.05
    bayat_yoklama = 0.5
    _bekleyenler: ClassVar[dict[str, list[object]]] = {}  # kilit yolu -> süreç içi sıra (bilet listesi, FIFO)
    _kosul: ClassVar[threading.Condition] = threading.Condition(threading.Lock())

    def __init__(self, durum_dizini: Path, bekle: float = 60.0, bayat: float = 120.0, ad: str = KILIT) -> None:
        self.yol = durum_dizini / ad
        self.bekle = bekle
        self.bayat = bayat
        self._fd: int | None = None

    def __enter__(self) -> Kilit:
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        son = time.monotonic() + self.bekle
        anahtar = str(self.yol)
        bilet = object()
        sirada = False
        try:
            with self._kosul:
                sira = self._bekleyenler.setdefault(anahtar, [])
                sira.append(bilet)
                sirada = True
                while sira[0] is not bilet:  # önümde süreç içi bekleyen var: sıra bana gelene dek bekle
                    kalan = son - time.monotonic()
                    if kalan <= 0:
                        raise YhHata(f"harita kilitli (başka bir yazıcı çalışıyor): {self.yol}")
                    self._kosul.wait(kalan)
            bayat_bak = 0.0
            while True:
                try:
                    fd = os.open(self.yol, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                except FileExistsError:
                    if time.monotonic() >= bayat_bak:
                        bayat_bak = time.monotonic() + self.bayat_yoklama
                        try:
                            if self._bayat_mi():
                                bayat_bak = 0.0  # bayat: silinene dek her yoklamada dene
                                self.yol.unlink(missing_ok=True)
                                continue
                        except FileNotFoundError:
                            continue
                        except OSError:
                            bayat_bak = time.monotonic() + self.yoklama  # geçici hata: bir sonraki yoklamada yine bak
                except PermissionError:
                    pass  # Windows: silinmeyi bekleyen dosya yeniden açılamaz; meşgul
                else:
                    self._fd = fd
                    with _TUTULAN_KORU:
                        _TUTULAN[_anahtar(self.yol)] = threading.get_ident()
                    try:
                        os.write(fd, str(os.getpid()).encode())
                    except BaseException:
                        self.__exit__(None, None, None)
                        raise
                    return self
                if time.monotonic() > son:
                    raise YhHata(f"harita kilitli (başka bir yazıcı çalışıyor): {self.yol}") from None
                self._uyu(self.yoklama)
        finally:
            if sirada:
                with self._kosul:
                    sira = self._bekleyenler[anahtar]
                    sira.remove(bilet)
                    if not sira:
                        del self._bekleyenler[anahtar]
                    self._kosul.notify_all()  # sıradaki başa geçti: uyansın

    def _uyu(self, sure: float) -> None:
        """Süreç içi bekleyenler için uyku: bırakma `notify_all` ile erken uyandırır."""
        if sure > 0:
            with self._kosul:
                self._kosul.wait(sure)

    def _bayat_mi(self) -> bool:
        try:
            pid = int(self.yol.read_text(encoding="utf-8").strip())
        except FileNotFoundError:
            raise
        except (OSError, ValueError):
            pid = 0
        if pid > 0:
            return not pid_canli(pid)
        return time.time() - self.yol.stat().st_mtime > self.bayat

    def __exit__(self, tur: type[BaseException] | None, deger: BaseException | None, iz: TracebackType | None) -> None:
        if self._fd is None:
            return
        try:
            os.close(self._fd)
            self._fd = None
            with _TUTULAN_KORU:
                _TUTULAN.pop(_anahtar(self.yol), None)
            son = time.monotonic() + self.silme_suresi
            while True:
                try:
                    self.yol.unlink(missing_ok=True)
                    return
                except PermissionError:
                    if time.monotonic() > son:
                        break
                    time.sleep(0.01)
            try:  # silinemedi: sahipsiz ve eski yap ki sonraki yazıcı bayat sayıp alsın
                with open(self.yol, "w", encoding="utf-8"):
                    pass
                os.utime(self.yol, (0, 0))
            except OSError:
                pass
        finally:
            with self._kosul:
                self._kosul.notify_all()

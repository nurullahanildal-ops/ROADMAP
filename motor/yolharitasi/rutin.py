"""Rutinler ve zamanlayıcı (P10): `yh rutin ekle | listele | sil | kos | gorev`.

Kayıtlar `<harita>/rutinler.md` tablosundadır (insan okur, motor ayrıştırır): ad, zaman, tür (`komut` | `istem`), iş, kanal
(`ntfy` | `varez` | `yok`). Zaman ifadeleri:

- `her gun 08:30` (`her gün` de olur): her gün o dakikada;
- `pazartesi 09:00` (salı, çarşamba, perşembe, cuma, cumartesi, pazar; ASCII yazımı da olur): o gün o dakikada;
- `her 6 saat`: 00:00, 06:00, 12:00, 18:00 (saat N'e bölünürken dakika 0); `her 15 dakika`: dakika 15'e bölünürken.

`yh rutin kos` dakikada bir çağrılır (Windows görevi `yh-rutin-kos`, `yh rutin gorev --onay` ile kurulur; kendiliğinden
kurulmaz). Son çağrıdan bu yana geçen dakikalara (en çok `YAKALAMA_DK` geriye) bakar; vakti gelen rutini o dakika için bir kez
koşar. Aynı rutin aynı dakikada iki kez koşmaz: koşu kilitli, son koşulan dakika `_durum/rutin_son.json`'da. Komut yalnız
`yh …` olabilir (kabuk komutu çalışmaz); çıktısı kanala gider. İstem metni olduğu gibi kanala gider. Her koşu olay
günlüğüne `rutin_kos` yazar.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

DOSYA = "rutinler.md"
SON_DOSYASI = "rutin_son.json"
KILIT = "rutin.kilit"
GOREV = "yh-rutin-kos"
YAKALAMA_DK = 10
ZAMAN_ASIMI = 600
TURLER = ("komut", "istem")
KANALLAR = ("ntfy", "varez", "yok")
GUNLER = {
    "pazartesi": 0, "sali": 1, "salı": 1, "carsamba": 2, "çarşamba": 2, "persembe": 3, "perşembe": 3, "cuma": 4,
    "cumartesi": 5, "pazar": 6,
}
_AD = re.compile(r"[a-z0-9][a-z0-9_-]{0,40}")
_SAAT = r"(?P<sa>[01]?\d|2[0-3]):(?P<dk>[0-5]\d)"
_SATIR = re.compile(r"^\|\s*`(?P<ad>[^`]+)`\s*\|(?P<geri>.*)\|\s*$")


@dataclass(frozen=True)
class Zaman:
    tur: str  # gun | haftagunu | saat | dakika
    deger: int = 0  # haftagunu: 0-6; saat / dakika: aralık
    saat: int = 0
    dakika: int = 0

    def eslesir(self, an: datetime) -> bool:
        if self.tur == "gun":
            return (an.hour, an.minute) == (self.saat, self.dakika)
        if self.tur == "haftagunu":
            return an.weekday() == self.deger and (an.hour, an.minute) == (self.saat, self.dakika)
        if self.tur == "saat":
            return an.minute == 0 and an.hour % self.deger == 0
        return (an.hour * 60 + an.minute) % self.deger == 0


def zaman_coz(ifade: str) -> Zaman:
    """Zaman ifadesini çözer; tanınmazsa `YhHata`."""
    s = " ".join(ifade.strip().lower().replace("gün", "gun").split())
    if m := re.fullmatch(rf"her gun {_SAAT}", s):
        return Zaman("gun", saat=int(m["sa"]), dakika=int(m["dk"]))
    if (m := re.fullmatch(rf"(?P<g>[a-zçğıöşü]+) {_SAAT}", s)) and m["g"] in GUNLER:
        return Zaman("haftagunu", GUNLER[m["g"]], int(m["sa"]), int(m["dk"]))
    if m := re.fullmatch(r"her (\d{1,2}) saat", s):
        n = int(m[1])
        if 1 <= n <= 24:
            return Zaman("saat", n)
    if m := re.fullmatch(r"her (\d{1,4}) (?:dakika|dk)", s):
        n = int(m[1])
        if 1 <= n <= 1440:
            return Zaman("dakika", n)
    raise YhHata(f"rutin: zaman anlaşılmadı: {ifade!r} (ör. \"her gun 08:30\", \"pazartesi 09:00\", \"her 6 saat\")")


@dataclass(frozen=True)
class Rutin:
    ad: str
    zaman: str
    tur: str
    is_: str
    kanal: str = "yok"


def yol(ayar: Ayar) -> Path:
    return ayar.harita / DOSYA


def _hucre(metin: str) -> str:
    return metin.replace("|", "\\|").replace("\n", " ").strip()


def _metin(rutinler: list[Rutin]) -> list[str]:
    return [
        "# Rutinler",
        "",
        "`yh rutin kos` dakikada bir vakti geleni koşar. Değiştirmek için: `yh rutin ekle | sil`.",
        "",
        "| ad | zaman | tür | iş | kanal |",
        "|---|---|---|---|---|",
        *(f"| `{r.ad}` | {r.zaman} | {r.tur} | {_hucre(r.is_)} | {r.kanal} |" for r in rutinler),
    ]


def listele(ayar: Ayar) -> list[Rutin]:
    """Dosyadaki rutinler; bozuk satır atlanır."""
    try:
        satirlar = yol(ayar).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    sonuc = []
    for s in satirlar:
        if not (m := _SATIR.match(s.strip())):
            continue
        hucreler = [h.replace("\\|", "|").strip() for h in re.split(r"(?<!\\)\|", m["geri"])]
        if len(hucreler) != 4:
            continue
        zaman, tur, is_, kanal = hucreler
        try:
            zaman_coz(zaman)
        except YhHata:
            continue
        if tur in TURLER and kanal in KANALLAR:
            sonuc.append(Rutin(m["ad"], zaman, tur, is_, kanal))
    return sonuc


def _yaz(ayar: Ayar, rutinler: list[Rutin]) -> None:
    from .bicim import not_yaz

    not_yaz(yol(ayar), _metin(rutinler))


def _yh_arg(komut: str) -> list[str]:
    parca = shlex.split(komut, posix=True)
    if not parca or parca[0] != "yh" or len(parca) < 2:
        raise YhHata("rutin: komut `yh …` biçiminde olmalı (kabuk komutu çalışmaz)")
    return parca[1:]


def ekle(ayar: Ayar, ad: str, zaman: str, komut: str = "", istem: str = "", kanal: str = "yok") -> Rutin:
    ad = ad.strip().lower()
    if not _AD.fullmatch(ad):
        raise YhHata("rutin adı küçük harf, rakam, - ve _ olmalı")
    zaman_coz(zaman)
    if bool(komut.strip()) == bool(istem.strip()):
        raise YhHata("rutin: --komut ya da --istem (yalnız biri) gerekli")
    if komut.strip():
        _yh_arg(komut)
    if kanal not in KANALLAR:
        raise YhHata(f"rutin: kanal {' | '.join(KANALLAR)}")
    var = listele(ayar)
    if any(r.ad == ad for r in var):
        raise YhHata(f"rutin zaten var: {ad} (önce yh rutin sil {ad})")
    r = Rutin(ad, " ".join(zaman.split()), "komut" if komut.strip() else "istem", " ".join((komut or istem).split()), kanal)
    _yaz(ayar, [*var, r])
    return r


def sil(ayar: Ayar, ad: str) -> bool:
    var = listele(ayar)
    kalan = [r for r in var if r.ad != ad.strip().lower()]
    if len(kalan) == len(var):
        return False
    _yaz(ayar, kalan)
    return True


# --- koşu ----------------------------------------------------------------------------------------------------------------


def _dakika(an: datetime) -> datetime:
    return an.replace(second=0, microsecond=0)


def _anahtar(an: datetime) -> str:
    return an.strftime("%Y-%m-%dT%H:%M")


def _son_oku(ayar: Ayar) -> dict[str, Any]:
    try:
        v = json.loads((ayar.durum_dizini / SON_DOSYASI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _son_yaz(ayar: Ayar, v: dict[str, Any]) -> None:
    p = ayar.durum_dizini / SON_DOSYASI
    p.parent.mkdir(parents=True, exist_ok=True)
    gecici = p.with_name(p.name + ".tmp")
    gecici.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8", newline="\n")
    gecici.replace(p)


def _komut_calistir(ayar: Ayar, arg: list[str]) -> tuple[int, str]:
    yh = Path(__file__).resolve().parents[2] / "yh.py"
    r = subprocess.run(  # noqa: S603  yalnız bu deponun yh.py'si, kabuk yok
        [sys.executable, str(yh), "--kok", str(ayar.kok), *arg],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=ZAMAN_ASIMI, check=False,
    )
    return r.returncode, (r.stdout or r.stderr).strip()


def _gonder(ayar: Ayar, r: Rutin, metin: str) -> bool:
    if r.kanal == "ntfy":
        from . import kos

        return bool(kos.ntfy_konu(ayar)) and bool(kos.ntfy_gonder(ayar, f"yh rutin {r.ad}", metin))
    if r.kanal == "varez":
        from . import kanal

        kayit = {"kimlik": f"RUTIN-{r.ad}", "tur": "rutin", "proje": ayar.ad, "kok": str(ayar.kok), "soru": metin,
                 "secenekler": [], "oneri": "", "ajan": "yh rutin"}
        return kanal.gonder(ayar, kayit)
    return False


def kos(
    ayar: Ayar,
    simdi: datetime | None = None,
    calistir: Callable[[Ayar, list[str]], tuple[int, str]] = _komut_calistir,
    gonder: Callable[[Ayar, Rutin, str], bool] = _gonder,
) -> list[str]:
    """Vakti gelen rutinleri koşar; satırlar döner. Başka koşu sürüyorsa (kilit) hiçbir şey yapmaz."""
    from . import olay

    an = _dakika(simdi or datetime.now())
    try:
        kilit = olay.Kilit(ayar.durum_dizini, bekle=0.0, ad=KILIT)
        kilit.__enter__()
    except YhHata:
        return ["rutin: başka bir koşu sürüyor, bu tetik atlandı"]
    try:
        son = _son_oku(ayar)
        try:
            onceki = _dakika(datetime.fromisoformat(str(son.get("tik"))))
        except ValueError:
            onceki = an - timedelta(minutes=1)
        bas = max(onceki + timedelta(minutes=1), an - timedelta(minutes=YAKALAMA_DK - 1))
        dakikalar = [bas + timedelta(minutes=i) for i in range(int((an - bas).total_seconds() // 60) + 1)]
        kosulan: dict[str, str] = dict(son.get("rutin") or {})
        satirlar: list[str] = []
        for r in listele(ayar):
            vakit = [d for d in dakikalar if zaman_coz(r.zaman).eslesir(d)]
            if not vakit or kosulan.get(r.ad, "") >= _anahtar(vakit[-1]):
                continue
            anahtar = _anahtar(vakit[-1])
            kosulan[r.ad] = anahtar  # önce işaretlenir: koşu çökse de aynı dakika yeniden koşmaz
            _son_yaz(ayar, {"tik": son.get("tik"), "rutin": kosulan})
            if r.tur == "komut":
                try:
                    kod, cikti = calistir(ayar, _yh_arg(r.is_))
                except (OSError, subprocess.SubprocessError, YhHata) as e:
                    kod, cikti = 1, f"{type(e).__name__}: {e}"
            else:
                kod, cikti = 0, r.is_
            gitti = gonder(ayar, r, cikti) if r.kanal != "yok" and cikti else False
            olay.yaz(ayar.durum_dizini, "rutin_kos", ad=r.ad, dakika=anahtar, kod=kod, kanal=r.kanal, gitti=gitti)
            satirlar.append(f"{r.ad} ({anahtar}): çıkış {kod}" + (f" · {r.kanal}'a gitti" if gitti else ""))
        _son_yaz(ayar, {"tik": _anahtar(an), "rutin": kosulan})
        return satirlar
    finally:
        kilit.__exit__(None, None, None)


# --- Windows görevi (kurulmaz; kişi onayıyla) ------------------------------------------------------------------------------


def gorev_komutu(kok: Path) -> list[str]:
    """`ekip_uzak.gorev_komutu` ile aynı (penceresiz konsol), yalnız eylem `rutin kos`."""
    from .ekip_uzak import gorev_komutu as ekip_komutu

    return [*ekip_komutu(kok)[:-2], "rutin", "kos"]


def gorev_kur(ayar: Ayar, onay: bool = False, calistir: Callable[[list[str]], int] | None = None) -> str:
    """Windows görevi `yh-rutin-kos`: dakikada bir `yh rutin kos`. `onay` yoksa yalnız ne kurulacağını gösterir."""
    import os

    komut = gorev_komutu(ayar.kok)
    if os.name != "nt":
        return "görev yalnız Windows'ta kurulur; başka sistemde cron: `* * * * * " + " ".join(komut) + "`"
    tr = " ".join(f'"{p}"' if " " in p else p for p in komut)
    schtasks = ["schtasks", "/Create", "/F", "/TN", GOREV, "/SC", "MINUTE", "/MO", "1", "/TR", tr]
    if not onay:
        return f"kurulacak görev {GOREV} (dakikada bir): {tr}\nonaylamak için: yh rutin gorev --onay"
    kod = (calistir or (lambda k: subprocess.run(k, capture_output=True, check=False).returncode))(schtasks)  # noqa: S603
    return f"görev {GOREV} kuruldu (dakikada bir)" if kod == 0 else f"görev kurulamadı (schtasks çıkış {kod})"


def liste_metni(ayar: Ayar) -> str:
    rs = listele(ayar)
    if not rs:
        return "rutin yok (yh rutin ekle <ad> --zaman \"her gun 08:30\" --komut \"yh …\")"
    return "\n".join([f"rutinler ({len(rs)})", *(f"  {r.ad} · {r.zaman} · {r.tur}: {r.is_} · kanal {r.kanal}" for r in rs)])

"""Plan yürütücü (F-0003, MOT-KOS): `yh kos sonraki` iş paketi ya da DUR, `yh kos kaydet <ID>` sonucu doğrular.

Motor yalnız ne yapılacağını söyler ve sonucu kanıttan doğrular; işi orkestratörün başlattığı alt ajan yapar
(`skills/yh/reference/kos.md`). Kapılar `sira.kapi(otomatik=True)` + `bekleme_nedeni`; yeni kapı yazılmaz.
"""

from __future__ import annotations

import contextlib
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from . import istek, kalip
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .devir import baglam_durumu, baglam_metni, efor_sec
from .devir import baglam_oku as baglam_oku  # testler ve eski çağıranlar `kos.baglam_oku` kullanır
from .dosya import gecici_sil
from .harita import Harita
from .hata import YhHata
from .makine import Makine
from .saglayici import BILESENLER as BILESENLER
from .saglayici import HAFIF_ARACLAR as HAFIF_ARACLAR
from .saglayici import LIMIT_ADI as LIMIT_ADI
from .saglayici import VARSAYILAN_DIZIN, limit_sorgu_komutu, limit_sorgu_ortami, oturum_ortami
from .saglayici import Limitler as Limitler
from .saglayici import _bilesenler as _bilesenler
from .saglayici import _kullanim_topla as _kullanim_topla
from .saglayici import claude_komutu as _claude_komutu
from .saglayici import etiket as etiket
from .saglayici import hafif_bayraklari as _hafif_bayraklari
from .saglayici import hesap_etiketi as hesap_etiketi
from .saglayici import json_satirlari as _json_satirlari
from .saglayici import kullanim_ayikla as kullanim_ayikla
from .saglayici import limit_ayikla as limit_ayikla
from .saglayici import oturum_komutu as oturum_komutu  # ajan_motoru.ClaudeMotoru ve testler `kos.oturum_komutu` kullanır

_etiket = etiket  # haritaveri ve eski çağıranlar `kos._etiket` kullanır

PAKET_SINIRI = 4096
BAGLAM_SINIRI = 1400
OZET_SINIRI = 160  # `kaydet` özeti: kanıt motorda (`yh bitti`), alt ajan çıkışı tek satır
DENEME_SINIRI = 2
KUCUK_ARAC = 3  # tahmini ≤ 3 araçlık madde zincire gitmez, bu sohbette yapılır (MOT-KOS-24)
ARAC_SINIRI = 25  # 23a ölçümünde bu kadar araç çağrısını aşan madde türü bölünür (MOT-KOS-23e)
TOKEN_TAVANI = 2_500_000  # madde denemesi toplam token'ı (girdi + önbellek + çıktı) bunu aşarsa uyar, durdurmaz (K-0185)


def esik(ayar: Ayar) -> int:
    return int(ayar.ham.get("kos", {}).get("baglam_esigi", 70))


def limit_esigi(ayar: Ayar) -> int:
    return int(ayar.ham.get("kos", {}).get("limit_esigi", 99))


def _limit_dosyasi(ayar: Ayar) -> dict[str, Limitler]:
    """Dosyadaki tüm hesaplar. Eski düz biçim (`limitler` en üstte) varsayılan hesaba taşınır."""
    try:
        veri = json.loads((ayar.durum_dizini / "limit.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(veri, dict):
        return {}
    hesaplar = veri.get("hesaplar")
    if isinstance(hesaplar, dict):
        return {str(k): v["limitler"] for k, v in hesaplar.items() if isinstance(v, dict) and isinstance(v.get("limitler"), dict)}
    eski = veri.get("limitler")
    return {VARSAYILAN_DIZIN: eski} if isinstance(eski, dict) else {}


def _limit_okundu(ayar: Ayar) -> dict[str, float]:
    """Hesap başına son okunma zamanı (eski biçimde yalnız genel `okundu`: varsayılan hesaba)."""
    try:
        veri = json.loads((ayar.durum_dizini / "limit.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(veri, dict):
        return {}
    hesaplar = veri.get("hesaplar")
    if isinstance(hesaplar, dict):
        return {
            str(k): float(v["okundu"])
            for k, v in hesaplar.items()
            if isinstance(v, dict) and isinstance(v.get("okundu"), (int, float))
        }
    o = veri.get("okundu")
    return {VARSAYILAN_DIZIN: float(o)} if isinstance(o, (int, float)) else {}


BAYAT_SURESI = 5 * 3600  # 5 saatlik pencereden eski okuma güvenilmez


def limit_satirlari(ayar: Ayar, simdi: float) -> list[str]:
    """MOT-KOS-22d: her hesap bir satır: `.claude · 5 saat %40 (sıfırlanma 14:30) · hafta %12 (sıfırlanma 30.11 09:00)`.
    Okunma zamanı 5 saatten eskiyse sonuna `bayat (okundu …)` yazılır."""
    tum, okundu = _limit_dosyasi(ayar), _limit_okundu(ayar)
    satirlar = []
    for et in sorted(tum):
        parca = []
        for ad in ("five_hour", "seven_day"):
            d = tum[et].get(ad)
            if not isinstance(d, dict) or not isinstance(d.get("utilization"), (int, float)):
                continue
            s = d.get("resetsAt")
            if isinstance(s, (int, float)):
                bicim = "%H:%M" if ad == "five_hour" else "%d.%m %H:%M"
                zaman = "sıfırlandı" if s <= simdi else f"sıfırlanma {datetime.fromtimestamp(s).strftime(bicim)}"
            else:
                zaman = "sıfırlanma bilinmiyor"
            parca.append(f"{LIMIT_ADI[ad]} %{d['utilization']:.0f} ({zaman})")
        if not parca:
            continue
        o = okundu.get(et)
        if o is None:
            parca.append("bayat (okunma zamanı yok)")
        elif simdi - o > BAYAT_SURESI:
            parca.append(f"bayat (okundu {datetime.fromtimestamp(o).strftime('%d.%m %H:%M')})")
        satirlar.append(f"{et} · " + " · ".join(parca))
    return satirlar


def _limit_oku(ayar: Ayar) -> Limitler:
    return _limit_dosyasi(ayar).get(hesap_etiketi(), {})


def limit_yaz(ayar: Ayar, yeni: Limitler, simdi: float, etiket: str = "") -> None:
    """`_durum/limit.json`: hesap başına son bilinen değerler (yeni olay o hesabın eskisinin üstüne yazar)."""
    if not yeni:
        return
    yol = ayar.durum_dizini / "limit.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    tum = _limit_dosyasi(ayar)
    et = etiket or hesap_etiketi()
    tum[et] = {**tum.get(et, {}), **yeni}
    onceki = _limit_okundu(ayar)
    hesaplar: dict[str, dict[str, object]] = {k: {"limitler": v} for k, v in tum.items()}
    for k, o in onceki.items():
        if k in hesaplar:
            hesaplar[k]["okundu"] = o
    hesaplar[et]["okundu"] = simdi
    veri = {"okundu": simdi, "hesaplar": hesaplar}
    yol.write_text(json.dumps(veri, indent=1) + "\n", encoding="utf-8", newline="\n")
    with contextlib.suppress(Exception):
        from yh_ajan import KotaDefteri

        if tum and all(
            any(
                isinstance(d, dict) and float(d.get("utilization") or 0) >= 95.0
                and (d.get("resetsAt") is None or float(d["resetsAt"]) > simdi)
                for w in LIMIT_ADI
                if (d := tum[k].get(w)) is not None
            )
            for k in tum
        ):
            KotaDefteri().limit_kaydet("claude", yeni, simdi=simdi)


def limit_tazele(ayar: Ayar, simdi: float, calistir: Callable[[Path | None], str] | None = None) -> dict[str, Limitler]:
    """Her hesabın limitini tek küçük `claude -p` çağrısıyla okuyup `limit.json`a yazar (hesap başına). `[kos] hesaplar`
    yoksa girişli tüm `~/.claude*` hesapları. Okunamayan hesap atlanır, eski kayıt kalır. kanca sohbet başına çağırır."""
    uygun, _ = hesap_dizinleri(ayar)
    if not uygun and not isinstance(ayar.ham.get("kos", {}).get("hesaplar"), list):
        uygun = sorted(p.parent for p in Path.home().glob(".claude*/.credentials.json"))  # ayar yoksa girişli tüm hesaplar
    bulunan: dict[str, Limitler] = {}
    for d in cast("list[Path | None]", uygun) or [None]:
        try:
            cikti = (calistir or (lambda x: _limit_sorgu(ayar, x)))(d)
        except (OSError, subprocess.SubprocessError):
            continue
        yeni = limit_ayikla(cikti)
        if yeni:
            et = _etiket(d.name if d else "")
            limit_yaz(ayar, yeni, simdi, et)
            bulunan[et] = yeni
    return bulunan


def _limit_sorgu(ayar: Ayar, hesap: Path | None) -> str:
    r = subprocess.run(  # noqa: S603
        limit_sorgu_komutu(claude_komutu(ayar)),
        input=".",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        env=limit_sorgu_ortami(hesap),
        cwd=ayar.kok,
    )
    return r.stdout


def limit_doldu(
    ayar: Ayar, simdi: float, etiket: str = "", esik: int | None = None
) -> tuple[str, float | None] | None:
    """Eşiği (`[kos] limit_esigi`, %99) aşan ve sıfırlanmamış limit: (ad, resetsAt). Yoksa None.
    `etiket` boşsa şu anki hesap (`CLAUDE_CONFIG_DIR`), doluysa o hesap. `esik` verilirse o (P04 yedek eşiği)."""
    tum = _limit_dosyasi(ayar).get(etiket, {}) if etiket else _limit_oku(ayar)
    sinir = limit_esigi(ayar) if esik is None else esik
    for ad in ("five_hour", "seven_day"):
        d = tum.get(ad) or {}
        sifirla, u = d.get("resetsAt"), d.get("utilization")
        if not isinstance(u, (int, float)) or u < sinir:
            continue
        if isinstance(sifirla, (int, float)) and sifirla <= simdi:
            continue  # pencere sıfırlandı
        return ad, (float(sifirla) if isinstance(sifirla, (int, float)) else None)
    return None


def limit_dur_metni(ayar: Ayar, dolu: tuple[str, float | None]) -> str:
    ad, t = dolu
    saat = datetime.fromtimestamp(t).strftime("%d.%m %H:%M") if t else "bilinmiyor"
    return _dur(f"limit: {LIMIT_ADI[ad]} limiti ≥ %{limit_esigi(ayar)} · sıfırlanma {saat}")


def denemeler(ayar: Ayar, kimlik: str) -> int:
    from . import olay

    n = 0
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") != kimlik:
            continue
        if k.get("olay") == "kos_deneme":
            n += 1
        elif k.get("olay") in ("sorun_kapandi", "kos_bayat_dal"):
            n = 0  # sorun çözüldü: madde taze denemeyle başlar
    return n


def _dur(neden: str) -> str:
    return f"DUR {neden}"


_OZET_SINIFLARI = (
    ("bekliyor: kapsam dışı", "kapsam dışı"),
    ("bekliyor: duraklatıldı", "duraklatıldı"),
    ("bekliyor:", "bağımlılık"),
    ("faz kapısı", "faz kapısı"),
    ("kapı: kişi", "kişi kapısı"),
    ("kapı:", "kapı"),
    ("son evre", "son evre"),
    ("durum [!]", "engel [!]"),
    ("durum [?]", "soru [?]"),
    ("üstü", "üstü kapalı"),
)


def bekleme_ozeti(h: Harita, sinir: int = 5, hepsi: bool = False) -> str:
    """Hazır olmayan açık yaprakların neden özeti (2026-12-10: panel "bekliyor" derken neyi beklediği görünmüyordu):
    "35 bağımlılık · 12 faz kapısı (FAZ 6 …) · 3 kişi kapısı (EKO-DSK-13, …)". Kapsam bu makinenin `[kos] yalniz`ı;
    `hepsi`: bütün proje (ödünç alan makine kendi kapsamı bitince)."""
    from .sira import bekleme_nedeni, dalda_mi, havuzda, kapsam

    dallar = [] if hepsi else kapsam(h)
    say: dict[str, list[str]] = {}
    fazlar: set[str] = set()
    for x in h.maddeler.values():
        if not x.yaprak or h.etkin(x) in BITMIS or havuzda(h, x) or not dalda_mi(h, x, dallar):
            continue
        n = bekleme_nedeni(h, x, otomatik=True)
        if not n:
            continue
        ad = next((a for on, a in _OZET_SINIFLARI if n.startswith(on)), "öteki")
        if ad == "faz kapısı" and (fm := re.match(r"faz kapısı: (.+?) bitmedi", n)):
            fazlar.add(fm.group(1))
        say.setdefault(ad, []).append(x.kod)
    parca = []
    for ad, kodlar in sorted(say.items(), key=lambda t: -len(t[1]))[:sinir]:
        ek = ""
        if ad == "faz kapısı" and fazlar:
            ek = f" ({', '.join(sorted(fazlar))[:60]})"
        elif ad in ("kişi kapısı", "engel [!]", "soru [?]", "kapı", "duraklatıldı"):
            ek = f" ({', '.join(kodlar[:3])}{', …' if len(kodlar) > 3 else ''})"
        parca.append(f"{len(kodlar)} {ad}{ek}")
    return " · ".join(parca)


def _atlanan_sayi(h: Harita) -> int:
    """MOT-KOS-35e: bekleyen sorulardan (`[?]`) herhangi birine bağlı, bitmemiş, cevap gelene dek atlanan madde sayısı."""
    from .sira import acilanlar

    ters = h.ters_bagimli()
    kimlikler: set[str] = set()
    for m in h.maddeler.values():
        if m.kutu == "?":
            kimlikler.update(x.id for x in acilanlar(h, m, ters) if x.kutu != "?")
    return len(kimlikler)


def _bekleyen_soru(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.kutu == "?")


def model_efor(kademe: str) -> tuple[str, str]:
    """`sonnet-medium` -> (`sonnet`, `medium`)."""
    model, _, efor = kademe.partition("-")
    return model, efor or "medium"


def _tekrar_kademe(ayar: Ayar, h: Harita, m: Madde) -> tuple[str, str, str]:
    """TEKRAR kademesi (efor +1) ve sıcak devam: model değişmezse `aynı ajan` (SendMessage), değişirse `yeni ajan`."""
    e = efor_sec(ayar, h, m)
    model, efor = model_efor(ayar.kademe.ust(e.kademe))
    return model, efor, "aynı ajan" if model == model_efor(e.kademe)[0] else "yeni ajan"


ANA_OTURUM = "yürüt: bu sohbet (korunan yol: işçiye kapalı, ana oturum yazar)"


ANA_SSH = "yürüt: bu sohbet (ssh / elle oturum: işçide ağ yok, ana oturum yapar)"
_SSH_IZ = re.compile(r"\bssh gerek(?:ir|tirir|iyor)\b|\(ana oturum,\s*ssh\)|ağsız işçiye verilmez", re.IGNORECASE)


def ssh_gerekir(m: Madde) -> bool:
    """MOT-KOS-127: başlığı ya da `kabul::` metni ssh istediğini söyleyen madde. İşçiye ağ yasak, ssh yapamaz."""
    return bool(_SSH_IZ.search(" ".join([m.baslik, *m.alanlar.get("kabul", [])])))


_KARAR_ANA = re.compile(r"\bana oturum(?:da)?\b[^.;]*\b(?:yürüt|yap|koş)(?!ma)", re.IGNORECASE)


def karar_ana_oturum(ayar: Ayar, m: Madde) -> bool:
    """EKO-KTL-6: maddeye uygulanan son kararın cevabı işi ana oturuma veriyor ("ana oturum … yürütsün") ya da
    elle oturum istiyor (S-0195: kalıp tanınmadan önce verilmiş cevapta `oturum:: elle` yazılmamış olabilir)."""
    from .bilgi import klasor
    from .sira import elle_oturum_mu

    kid = (m.alanlar.get("karar") or [""])[-1].strip().upper()
    if not re.fullmatch(r"K-\d+", kid):
        return False
    for yol in klasor(ayar, "karar").glob(f"{kid} *.md"):
        for satir in yol.read_text(encoding="utf-8").splitlines():
            if satir.startswith("- Cevap:"):
                return bool(_KARAR_ANA.search(satir)) or elle_oturum_mu(satir.removeprefix("- Cevap:"))
    return False


def _ssh_elle_isaretle(ayar: Ayar) -> None:
    """MOT-KOS-127: gözetimsiz sürücünün sırasındaki ssh maddesi `oturum:: elle` olur; elle oturum kapısı onu işçiye
    vermez, kişiye soru olarak bırakır."""
    from . import islem, olay
    from .sira import bekleme_nedeni, elle_oturum

    h = Harita.yukle(ayar)
    adaylar = [
        m.id
        for m in h.maddeler.values()
        if not elle_oturum(m)
        and bekleme_nedeni(h, m, otomatik=True, kapilar=False) is None
        and (ssh_gerekir(m) or karar_ana_oturum(ayar, m))
    ]
    for kimlik in adaylar:
        islem._alan(ayar, kimlik, "oturum", "elle")
        olay.yaz(ayar.durum_dizini, "kos_ssh_elle", id=kimlik)


def ana_oturum_satiri(ayar: Ayar, m: Madde) -> str:
    """Maddeyi ana oturum yapmak zorundaysa `yürüt:` satırı, değilse boş."""
    from .sira import elle_oturum

    if ssh_gerekir(m) or elle_oturum(m) or karar_ana_oturum(ayar, m):
        return ANA_SSH
    return ANA_OTURUM if _korunan_yazar(ayar, m) else ""


def ana_oturum_gerekir(ayar: Ayar, m: Madde) -> bool:
    """MOT-KOS-127: ssh isteyen ya da elle oturumlu madde de alt ajana gitmez."""
    return bool(ana_oturum_satiri(ayar, m))


def _korunan_yazar(ayar: Ayar, m: Madde) -> bool:
    """MOT-BAS-120: `dosyalar::` korunan yola (ör. `.claude/skills`) dokunan madde, onaylı olsa da alt ajana gitmez:
    işçiye korunan yol yasak, auto mod yazımı reddeder (MOT-KOS-88, MOT-BAS-119b). İşi ana oturum yapar.
    MOT-BAS-155: skill çözüm maddesi `dosyalar::` taşımasa da `.claude/skills` yazar; o da ana oturumda."""
    from .olcum import skill_maddesi
    from .sira import dosyalar, korunan_mu

    if skill_maddesi(m.baslik):
        return True
    return any(korunan_mu(d, ayar.korunan) for d in dosyalar(m))


def yurut_satiri(model: str, efor: str, oturum: str = "", kucuk: bool = False, ana: bool | str = False) -> str:
    """K-0024: model bu sohbetinkiyle aynıysa madde sohbette yapılır (alt ajan yok, token tasarrufu); değilse alt ajan.
    MOT-KOS-24: küçük madde (tahmini ≤ KUCUK_ARAC araç) model ne olursa olsun sohbette yapılır: zincir sabit maliyeti 6–11 KB.
    MOT-BAS-120: `ana` (ana oturum zorunlu) her zaman bu sohbette; metinse `yürüt:` satırının kendisi."""
    if ana:
        return ana if isinstance(ana, str) else ANA_OTURUM
    if oturum and (kucuk or oturum.lower() == model):
        return "yürüt: bu sohbet"
    return f"yürüt: alt ajan · model: {model} · efor: {efor}"


def kucuk_mu(ayar: Ayar, m: Madde) -> bool:
    """Tahmini 1–KUCUK_ARAC araç: `arac:: N` alanı ya da son ölçüm (`kos_kaydet` / `kos_deneme`). `boyut:: L` küçük değil."""
    from . import olay

    if m.deger("boyut") == "L":
        return False
    tahmin = m.deger("arac")
    if tahmin and tahmin.isdigit():
        return 1 <= int(tahmin) <= KUCUK_ARAC
    son = None
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") == m.id and k.get("olay") in ("kos_kaydet", "kos_deneme") and isinstance(k.get("arac"), int):
            son = k["arac"]
    return son is not None and 1 <= son <= KUCUK_ARAC


def yurut(ayar: Ayar, kimlik: str, oturum: str) -> str:
    """`/yh` için: maddeyi bu sohbet mi yapar, alt ajan mı (tek satır)."""
    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    model, efor = model_efor(efor_sec(ayar, h, m).kademe)
    return f"{m.kod} {yurut_satiri(model, efor, oturum, kucuk_mu(ayar, m), ana_oturum_satiri(ayar, m))}"


def _kaynak_baglari(h: Harita, m: Madde) -> list[str]:
    """Maddenin `kaynak::` bağları; yoksa atanınki; o da yoksa alan notunun ortak kaynağı."""

    def baglar(x: Madde) -> list[str]:
        v = x.alanlar.get("kaynak", []) or ([x.alan.on_str("kaynak")] if x.alan.on_str("kaynak") else [])
        return [b for s in v for b in re.findall(r"\[\[([^\]]+)\]\]", s)]

    for x in [m, *h.atalar(m)]:
        if bag := baglar(x):
            return bag
    sayim: dict[str, int] = {}  # hiçbiri yoksa aynı alan notunun en çok anılan kaynağı
    for x in h.maddeler.values():
        if x.alan is m.alan:
            for b in baglar(x):
                sayim[b] = sayim.get(b, 0) + 1
    return [max(sayim, key=lambda b: sayim[b])] if sayim else []


def _bolum_ozeti(ayar: Ayar, dizin: dict[str, Any], ad: str, bolum: str = "") -> tuple[Path, str] | None:
    """(belge yolu, 'başlık — ilk cümle') ya da None. Önce belge dizini, sonra harita klasörü (fikirler); ad kesik olabilir."""
    from .katman import bolumler

    yol = next((ayar.kok / g for g in dizin if Path(g).stem == ad), None)
    if yol is None and ad:
        yol = next((p for p in sorted(ayar.harita.rglob(f"{ad}*.md")) if p.is_file()), None)
    if yol is None:
        return None
    bol = bolumler(yol.read_text(encoding="utf-8"))
    if not bol:
        return None
    b = next((x for x in bol if bolum and bolum in x["baslik"]), bol[0])
    return yol, f"{b['baslik'][:60]} — {b['ozet']}".rstrip(" —")


def _kod_yerleri(ayar: Ayar, m: Madde, sinir: int = 8) -> str:
    """Maddenin .py dosyalarında başlık / kabul sözcüğüne uyan fonksiyonların `dosya:satır ad` yerleri."""
    import ast

    from .sira import dosyalar

    kelimeler = re.findall(r"[a-zçğıöşü]{4,}", " ".join([m.baslik, *m.alanlar.get("kabul", [])]).lower())
    tam, kok = set(kelimeler), {w[:6] for w in kelimeler if len(w) >= 7}
    bulunan: list[tuple[int, str]] = []
    for g in dosyalar(m):
        yol = ayar.kok / g
        if yol.suffix != ".py" or not yol.is_file():
            continue
        try:
            agac = ast.parse(yol.read_text(encoding="utf-8"))
        except (SyntaxError, ValueError):
            continue
        test = "tests/" in g.replace("\\", "/") or yol.name.startswith("test_")
        for d in ast.walk(agac):
            if isinstance(d, ast.FunctionDef | ast.ClassDef):
                tl = [t for t in d.name.lower().split("_") if len(t) >= 4 and t != "test"]
                puan = 2 * sum(t in tam for t in tl) + sum(len(t) >= 6 and t[:6] in kok for t in tl)
                if puan:
                    bulunan.append((puan - (100 if test else 0), f"{Path(g).name}:{d.lineno} {d.name}"))
    bulunan.sort(key=lambda x: -x[0])
    return " · ".join(y for _, y in bulunan[:sinir])


def baglam(ayar: Ayar, h: Harita, m: Madde) -> list[str]:
    """Paketin bağlam satırları (alt ajan keşif okuması yapmasın): kaynak fikir / TASARIM § özeti, fonksiyon yerleri."""
    from .katman import belge_dizini, bolumler

    try:
        dizin = belge_dizini(ayar)["dosyalar"]
    except OSError:
        return []
    satirlar: list[str] = []
    fikirden: list[str] = []
    for bag in _kaynak_baglari(h, m):
        ad, _, bolum = bag.split("|")[0].partition("#")
        o = _bolum_ozeti(ayar, dizin, ad.strip(), bolum.strip())
        if o is None:
            continue
        belge, ozet = o
        fikir = belge.stem.startswith("F-")
        satirlar.append(f"{'fikir' if fikir else belge.stem[:20]}: {ozet}"[:300])
        if fikir:  # fikrin en çok andığı TASARIM § numaraları
            sayim: dict[str, int] = {}
            for n in re.findall(r"§\s?(\d+)", belge.read_text(encoding="utf-8")):
                sayim[n] = sayim.get(n, 0) + 1
            fikirden += sorted(sayim, key=lambda n: -sayim[n])[:2]
    metin = " ".join([m.baslik, *(v for vs in m.alanlar.values() for v in vs)])
    yol = ayar.kok / "docs" / "TASARIM.md"
    tas = bolumler(yol.read_text(encoding="utf-8")) if yol.is_file() else []
    goruldu: list[str] = []
    for n in re.findall(r"§\s?(\d+)", metin) + fikirden:
        if not tas or n in goruldu or len(goruldu) >= 2:
            continue
        b = next((x for x in tas if x["seviye"] == 2 and re.match(rf"{n}\.\s", x["baslik"])), None)
        if b:
            goruldu.append(n)
            satirlar.append(f"TASARIM §{n}: {b['baslik'][:60]} — {b['ozet']}"[:300])
    if yerler := _kod_yerleri(ayar, m):
        satirlar.append(f"yerler: {yerler}")
    sonuc: list[str] = []
    boy = 0
    for s in satirlar:
        boy += len(s.encode("utf-8")) + 1
        if boy > BAGLAM_SINIRI:
            break
        sonuc.append(s)
    return sonuc


def bol_nedeni(ayar: Ayar, m: Madde) -> str | None:
    """Yaprak madde bölünmeli mi: `boyut:: L` ya da önceki ölçümde `arac` > ARAC_SINIRI. Bir madde bir kez bölünmeye
    çalışılır (`kos_bol` olayı); bölünmediyse normal paketle sürer, döngü yok."""
    from . import olay

    if not m.yaprak or m.kutu not in (" ", "/"):
        return None
    neden = "boyut L" if m.deger("boyut") == "L" else None
    bolundu = teshis = False  # teşhis "büyük" (MOT-KOS-43) önceki bölme denemesine rağmen bir bölme daha açar
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") != m.id:
            continue
        if k.get("olay") == "kos_bol":
            bolundu = True
        elif k.get("olay") == "kos_teshis" and k.get("sinif") == "buyuk":
            bolundu, teshis = False, True
        a = k.get("arac")
        if neden is None and k.get("olay") in ("kos_kaydet", "kos_deneme") and isinstance(a, int) and a > ARAC_SINIRI:
            neden = f"önceki ölçüm {a} araç çağrısı > {ARAC_SINIRI}"
    if bolundu:
        return None
    return "teşhis: büyük" if teshis else neden


def bol_paketi(ayar: Ayar, h: Harita, m: Madde, neden: str, oturum: str = "") -> str:
    """Bölme paketi: alt ajan yalnız a / b / c alt maddelerini yazar (kabul + dosyalar taşır), kod yazmaz."""
    model, efor = model_efor(efor_sec(ayar, h, m).kademe)
    st = [
        f"PAKET {m.kod}",
        f"model: {model} · efor: {efor} (bölme: {neden})",
        yurut_satiri(model, efor, oturum),
        f"görev: BÖL {m.kod} ({m.baslik[:160]}). Maddeyi YAPMA, kod yazma; yalnız 2-4 alt madde yaz.",
        f"yer: {h.yol_adi(m)} · not: {m.alan.yol.relative_to(ayar.kok).as_posix()}#^{m.blok or m.id}",
    ]
    for ad in ("kabul", "dosyalar", "dogrulama", "kaynak"):
        for v in m.alanlar.get(ad, []):
            st.append(f"{ad}: {v}")
    from . import dosya_tahmin

    ip = dosya_tahmin.ipucu(ayar, h, m)  # MOT-KOS-68b: ana maddede dosya listesi yoksa tahmin pakete girer
    if ip:
        st.append(f"dosya tahmini: {ip}")
    st += [
        "bölme kuralı: her alt madde ≤ 20 araç çağrısına sığar (tek iş, en çok 1-2 dosya); sırayla bağımlı (--dependsOn).",
        f'komut: yh ekle - "<alt başlık>" --ust {m.kod} --kabul "<ölçülür kabul>" --dosyalar "<yol,yol>" --boyut S|M'
        ' --sade "<kod bilmeyenin anlayacağı tek cümle>"'
        " (alt maddelerin kabul / dosyaları ana maddeninkini örter)",
        "kapanış: alt maddeler yazılınca dur; tek satır 'bölündü: <alt kodlar>' dön (yh bitti ve yh kos kaydet DEĞİL:"
        " kaydı sürücü ya da yönetici yapar; ana madde alt maddelerle kapanır)",
    ]
    return "\n".join(st)


TESHIS_SINIFLARI = {"kapi": "kapı", "bagimlilik": "bağımlılık", "buyuk": "büyük", "dis": "dış", "hata": "hata"}
_TR_ASCII = str.maketrans("ıİğĞüÜşŞöÖçÇ", "iigguussoocc")
_TESHIS_DESENI = re.compile(r"(?:teşhis|teshis|TEŞHİS|TEŞHIS|Teşhis)\s*:\s*(.+)", re.IGNORECASE)


def _deneme_ozetleri(ayar: Ayar, kimlik: str) -> list[str]:
    """Son sorun kapanışından beri `kos_deneme` özetleri (teşhis paketi + sorun belirtisi)."""
    from . import olay

    ozet: list[str] = []
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") != kimlik:
            continue
        if k.get("olay") in ("sorun_kapandi", "kos_bayat_dal"):
            ozet = []
        elif k.get("olay") == "kos_deneme":
            ozet.append(" ".join(str(k.get("ozet") or "-").split())[:200])
    return ozet


def teshis_durumu(ayar: Ayar, kimlik: str) -> tuple[str, bool]:
    """Teşhis turu durumu (MOT-KOS-43): "" (bu sorun döngüsünde verilmedi), `bekliyor` (paket verildi, sonuç yok),
    `yapildi`. İkinci değer: son kayıt teşhis sonucu mu (işçi + sürücü çift kaydı yeniden işlenmez)."""
    from . import olay

    durum, son = "", False
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") != kimlik:
            continue
        o = k.get("olay")
        if o == "sorun_kapandi":
            durum, son = "", False
        elif o == "kos_bayat_dal":
            durum = ""  # `son` kalır: aynı turun ikinci kaydı (işçi + sürücü) yeniden işlenmez
        elif o == "kos_teshis_paket":
            durum, son = "bekliyor", False
        elif o == "kos_teshis":
            durum, son = "yapildi", True
        elif o in ("kos_kaydet", "kos_deneme", "kos_bol", "basla"):
            son = False
    return durum, son


def teshis_ayikla(metin: str) -> dict[str, str] | None:
    """İşçinin teşhis satırı: `teşhis: <sınıf> · neden: … [· bagla: <ID>] [· bekle: …] [· soru: … · secenek: A | B ·
    oneri: A]`. Sınıf tanınmazsa None."""
    bul = _TESHIS_DESENI.search(metin)
    if not bul:
        return None
    parca = [x.strip() for x in re.split(r"\s+·\s+|\s+\|\|\s+", bul.group(1)) if x.strip()]
    if not parca:
        return None
    sinif = parca[0].translate(_TR_ASCII).lower().strip(" .`'\"")
    sinif = "kapi" if sinif in ("kisi", "kapi") else sinif
    if sinif not in TESHIS_SINIFLARI:
        return None
    t = {"sinif": sinif}
    for x in parca[1:]:
        ad, _, deger = x.partition(":")
        ad = ad.strip().translate(_TR_ASCII).lower()
        if deger.strip() and ad in ("neden", "bagla", "bekle", "soru", "secenek", "oneri"):
            t[ad] = deger.strip().strip("`")
    t.setdefault("neden", "")
    return t


def teshis_paketi(ayar: Ayar, h: Harita, m: Madde, oturum: str = "") -> str:
    """Teşhis paketi (MOT-KOS-43): iki deneme kapanmadı; alt ajan kod yazmaz, nedeni bulur, tek satır sınıf döner."""
    model, efor, _ = _tekrar_kademe(ayar, h, m)
    n = denemeler(ayar, m.id)
    st = [
        f"PAKET {m.kod}",
        f"model: {model} · efor: {efor} (teşhis: {n} deneme kapanmadı)",
        yurut_satiri(model, efor, oturum),
        f"görev: TEŞHİS {m.kod} ({m.baslik[:160]}). Maddeyi YAPMA, kod / dosya yazma; yalnız neden kapanmadığını bul.",
        f"yer: {h.yol_adi(m)} · not: {m.alan.yol.relative_to(ayar.kok).as_posix()}#^{m.blok or m.id}",
        kok_satiri(ayar),
    ]
    for ad in ("kabul", "dosyalar", "dogrulama", "boyut"):
        for v in m.alanlar.get(ad, []):
            st.append(f"{ad}: {v}")
    st += [f"deneme {i}: {o}" for i, o in enumerate(_deneme_ozetleri(ayar, m.id), 1)]
    from . import oteki_kopya

    st += oteki_kopya.satirlar(ayar)  # EKO-KSF-62: kayıp kod önce bu makinedeki öteki klonlarda aranır
    tarif = ayar.ham.get("tarif", {})
    if tarif:
        st.append("komutlar: " + " · ".join(f"{k}: {v}" for k, v in tarif.items()))
    st += [
        "okuma: yh goster <ID>, maddenin dosyaları (grep -n, sed), test çıktısı (-q | tail -20); yazma yok",
        "sınıflar: kapı = kişinin onayı / kararı / eli gerekir (kişi yalnız bu sınıfta sorulur) · bağımlılık = önce başka"
        " açık madde bitmeli (bagla: <ID>) · büyük = tek oturuma sığmıyor, bölünmeli · dış = dışarıdan bir şey bekleniyor"
        " (ağ, araç, hesap, başka depo; bekle: <ne>) · hata = kodda / testte hata ya da eksik; ayrı çözüm maddesi gerekir",
        "kapanış: sözleşmenin `durum:` satırı yerine TEK satır `teşhis: <kapı|bağımlılık|büyük|dış|hata> · neden: <düz cümle>"
        " [· bagla: <ID>] [· bekle: <ne>] [· soru: <kişiye soru> · secenek: <A> | <B> · oneri: <A>]`; yh bitti / yh kos"
        " kaydet / yh sor / yh ekle YOK: kaydı sürücü ya da yönetici yapar, sınıfın işlemini motor",
    ]
    metin = "\n".join(st)
    b = metin.encode("utf-8")
    return metin if len(b) <= PAKET_SINIRI else b[: PAKET_SINIRI - 4].decode("utf-8", errors="ignore") + " …"


def _baslatici() -> str:
    """Python başlatıcısı: Windows'ta `py -3` (yoksa `python`), Linux / macOS'ta `python3` (kur_kullanici.baslatici ile aynı)."""
    if os.name != "nt":
        return "python3"
    return "py -3" if shutil.which("py") else "python"


def kok_satiri(ayar: Ayar) -> str:
    """MOT-KOS-25: alt ajan orkestratör deposunda başlar; proje kökü ve `yh --kok` pakete girer."""
    return f"kök: {ayar.kok} · tüm komutlar bu dizinde (cd); yh = {_baslatici()} -m yolharitasi --kok {Path(ayar.kok).as_posix()}"


def paket(ayar: Ayar, h: Harita, m: Madde, oturum: str = "") -> str:
    from . import olcum as olcum_mod
    from .hat import paket_skill_satiri
    from .katman import dersler
    from .sira import dosyalar

    e = efor_sec(ayar, h, m)
    model, efor = model_efor(e.kademe)
    st = [
        f"PAKET {m.kod}",
        f"model: {model} · efor: {efor} ({e.neden})",
        yurut_satiri(model, efor, oturum, kucuk_mu(ayar, m), ana_oturum_satiri(ayar, m)),
        f"görev: {m.baslik}",
        paket_skill_satiri(ayar, m.baslik, dosyalar(m), m.id, frozenset(olcum_mod.is_turu(k) for k in h.maddeler)),
        f"yer: {h.yol_adi(m)} · not: {m.alan.yol.relative_to(ayar.kok).as_posix()}#^{m.blok or m.id}",
        kok_satiri(ayar),
    ]
    from . import koruma
    from .yarim import KURULUM_ANAHTAR

    if skill_satiri := olcum_mod.skill_paket_satiri(ayar, m.baslik):  # MOT-BAS-155
        st.append(skill_satiri)
    from .eko.yetenek import ajan_satirlari  # EKO-BYN-2c: yalnız eşleşen ajanın kurulu skill / MCP adları

    st += ajan_satirlari(ayar.kok, ayar.harita / "eko", " ".join([m.baslik, *(Path(d).stem for d in dosyalar(m))]))

    if m.deger("hat") == "yarim" or KURULUM_ANAHTAR in m.alanlar.get("ice", []):  # MOT-BAS-46: kos yarım hattı böyle sürer
        st.append(
            "yarım hat: yh yarim --hepsi · kayıtlı adımı atlar, biten adımın maddesini kapatır; takılınca adımı ve nedeni yazar"
            " (onay turu kişideyse çıkış: durum: soru)"
        )
    st += [x[:200] for x in koruma.onceki_iz(ayar, m)]
    if m_dosyalar := dosyalar(m):
        from . import dal_bekci

        with contextlib.suppress(Exception):
            for _u in dal_bekci.cakisma_denetle(ayar, m_dosyalar)[:3]:
                st.append(
                    f"dal uyarısı: {', '.join(_u['dosyalar'][:3])} zaten {_u['dal']} (+{_u['onde']}) dalında değişmiş; "
                    "önce `yh dal-bekci tasi` ile kontrol et"
                )
    from . import ara as _ara

    st += [f"ara kayıt: {x[:200]}" for x in _ara.oku(ayar, m.id)[-12:]]  # MOT-KOS-52c: yeni oturum kaldığı yerden sürer
    if amac := next((s for s in m.alan.satirlar[: m.alan.govde_basi + 3] if s.startswith("Amaç")), ""):
        st.append(amac[:200])
    for ad in ("kabul", "dosyalar", "dogrulama", "kaynak", "plan", "not", "boyut"):
        for v in m.alanlar.get(ad, []):
            st.append(f"{ad}: {v}")
    from . import dosya_ogren

    if ogrenilen := dosya_ogren.ogren(ayar, h, m):  # MOT-KOS-91: geçmiş isabetten (okunan / liste dışı yazılan)
        st.append(f"okunması muhtemel (geçmiş isabet): {', '.join(ogrenilen)}")
    from .eko import baglam as eko_baglam

    st += eko_baglam.paket_satirlari(ayar.kok, ayar.kod_kok, dosyalar(m), m.baslik)  # EKO-IDX-11
    for d in dersler(ayar, dosyalar(m)):
        st.append(f"ders: {d}")
    from . import olcum_yeri

    if yer_uyarisi := olcum_yeri.uyari(m):  # EKO-KSF-36
        st.append(yer_uyarisi)
    st += [f"süreç dersi: {ad}" for ad in kalip.surec_dersleri(ayar) if f"ders: {ad}" not in st]
    bekleyen = kalip.bekleyenler(ayar)
    if bekleyen:
        ad, belirti = bekleyen[0]
        st.append(
            f"önce taslak ders ({len(bekleyen)}): {ad} — {belirti[:80]} · sebep ve çözümü biliyorsan "
            f'`yh ders doldur {ad} --sebep "…" --cozum "…"`; bilmiyorsan dokunma, taslak işaretli kalır'
        )
    st += [f"bağlam {x}" for x in baglam(ayar, h, m)]
    st += istek.baglam(ayar, h, m)
    st += komut_satirlari(ayar, m)
    n = denemeler(ayar, m.id)
    if n:
        st.append(f"deneme: {n + 1}. (önceki kapanmadı; nedenini çöz)")
    st.append(f'kapanış: yh bitti {m.kod} --kanit "…" (sözleşme: skills/yh/reference/kos.md)')
    metin = "\n".join(st)
    b = metin.encode("utf-8")
    return metin if len(b) <= PAKET_SINIRI else b[: PAKET_SINIRI - 4].decode("utf-8", errors="ignore") + " …"


# --- MOT-KOS-92 (K-0236): işçi yalnız etkilenen testleri koşar; tam takım sürücüde, N işte bir, ayrı kopyada ---
TAM_TAKIM_HER = 5  # `[kos] tam_takim_her`: kaç TAMAM işte bir tam takım (0 = kapalı)


def _paralel_varsayilani(cekirdek: int | None) -> int:
    """Çekirdeğin yarısı, 4 ile 8 arası (MOT-VRM-25: 16 çekirdekte 4 süreç 311 sn, 8 süreç 205 sn)."""
    return max(4, min(8, (cekirdek or 0) // 2))


# `[kos] tam_takim_paralel`: tam takımda aynı anda koşan test modülü (unittest biçiminde; 1 = tek süreç)
TAM_TAKIM_PARALEL = _paralel_varsayilani(os.cpu_count())
TAM_TAKIM_SURE = 3600  # tek tam takım koşusunun üst sınırı (sn)
YAVAS_ORTAMI = "YH_YAVAS_TEST"  # "1": `@yavas` (uykulu yük) testler de koşar (gece tam takımı); başka değerde atlanır
ETKILENEN_SINIRI = 360  # paketteki test komutu bu karakteri geçerse modül listesi dosyaya yazılır
TAM_TAKIM_DOSYASI = "tam_takim.json"  # `.yolharitasi/` altında (git dışı): yürüyen tam takım


def _test_komutu(ayar: Ayar) -> str:
    from .koruma import _test_komutu as tk

    return tk(ayar)


def _unittest_bicimi(komut: str) -> tuple[str, str, str] | None:
    """`… -m unittest discover -s D [-t T]` → (baş, başlangıç dizini, üst dizin); başka biçim None."""
    m = re.match(r"^(.*?-m\s+unittest)\s+discover\b(.*)$", komut.strip())
    if not m:
        return None
    s = re.search(r"(?:-s|--start-directory)\s+(\S+)", m.group(2))
    t = re.search(r"(?:-t|--top-level-directory)\s+(\S+)", m.group(2))
    if not s:
        return None
    return m.group(1).strip(), s.group(1), t.group(1) if t else s.group(1)


def _test_dosyalari(ayar: Ayar, komut: str) -> list[Path]:
    u = _unittest_bicimi(komut)
    if u:
        kok = ayar.kod_kok / u[1]
        return sorted(p for p in kok.rglob("test*.py") if "__pycache__" not in p.parts)
    if re.search(r"\bpytest\b", komut):
        kok = ayar.kod_kok / "tests" if (ayar.kod_kok / "tests").is_dir() else ayar.kod_kok
        atla = {".git", ".venv", "venv", "node_modules", "__pycache__", ".yh-is", ".yolharitasi"}
        return sorted(
            p for p in kok.rglob("*.py")
            if (p.name.startswith("test_") or p.name.endswith("_test.py")) and not atla & set(p.parts)
        )
    return []


def _bagli_mi(metin: str, yol: str) -> bool:
    """Test metni değişen yola bağlı mı: modülün noktalı adı (`paket.modul`), `from paket import … modul`, göreli
    `from .modul import`; Python dışı dosyada dosya adı (`kos.md`). Doğrudan bağ; dolaylı kırık tam takımda çıkar."""
    p = Path(yol)
    if p.suffix != ".py":
        return len(p.name) >= 4 and p.name in metin
    parca = list(p.with_suffix("").parts)
    if parca and parca[-1] == "__init__":
        parca = parca[:-1]
    if not parca:
        return False
    alt = 1 if p.stem == "__init__" else 2
    for i in range(len(parca)):
        ad = ".".join(parca[i:])
        if len(parca) - i >= alt and re.search(rf"(?<![\w.]){re.escape(ad)}(?!\w)", metin):
            return True
    yaprak = parca[-1]
    if re.search(rf"^\s*from\s+\.{re.escape(yaprak)}\s+import\b", metin, re.M):
        return True
    for i in range(len(parca) - 1):
        ust = ".".join(parca[i:-1])
        for g in re.finditer(rf"^\s*from\s+{re.escape(ust)}\s+import\s+(\([^)]*\)|[^\n]*)", metin, re.M):
            if re.search(rf"(?<!\w){re.escape(yaprak)}(?!\w)", g.group(1)):
                return True
    return False


ZINCIR_DERINLIGI = 2  # değişen modülü dolaylı kullanan modül kaç halka öteye kadar izlenir (0 = yalnız doğrudan)
HER_ZAMAN_TESTLER = ("tests/test_altsurec_kodlama.py",)  # .py değişince listede hep olan testler
_KAYNAK_ATLA = {".git", ".venv", "venv", "node_modules", "__pycache__", ".yh-is", ".yolharitasi", ".claude"}


def _dolayli_kaynaklar(kok: Path, testler: set[Path], py_yollar: list[str], derinlik: int) -> list[str]:
    """MOT-KOS-138a: değişen modülü içe aktaran kaynak modüller, `derinlik` halka boyunca (zincir). Test dosyaları
    hariç; dönen yollar köke göreli, değişenlerin kendisi dışında."""
    if derinlik <= 0 or not py_yollar:
        return []
    kaynaklar: dict[str, str] = {}
    for p in kok.rglob("*.py"):
        if _KAYNAK_ATLA & set(p.relative_to(kok).parts) or p in testler:
            continue
        try:
            kaynaklar[p.relative_to(kok).as_posix()] = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    gorulen = set(py_yollar)
    sinir = list(py_yollar)
    bulunan: list[str] = []
    for _ in range(derinlik):
        yeni = [
            g for g, metin in kaynaklar.items()
            if g not in gorulen and any(_bagli_mi(metin, y) for y in sinir)
        ]
        if not yeni:
            break
        gorulen.update(yeni)
        bulunan.extend(yeni)
        sinir = yeni
    return sorted(bulunan)


def etkilenen_testler(ayar: Ayar, yollar: list[str], komut: str = "", derinlik: int = ZINCIR_DERINLIGI) -> list[str]:
    """Değişen (ya da değişecek) yollara bağlı test dosyaları, köke göreli. Dizin ve olmayan yol atlanır; test dosyası
    kendisi listededir. Dolaylı bağ: değişeni kullanan modülü kullanan testler de (`derinlik` halka). Test komutu
    tanınmıyorsa (unittest discover / pytest değil) boş."""
    komut = komut or _test_komutu(ayar)
    testler = _test_dosyalari(ayar, komut)
    kok = ayar.kod_kok
    goreli = {t: t.relative_to(kok).as_posix() for t in testler}
    secili: set[str] = set()
    adaylar = []
    py_dosya_var = False
    for y in yollar:
        y = y.strip().strip("`").replace("\\", "/").lstrip("./")
        if not y or y.endswith("/") or any(c in y for c in "*?[") or (kok / y).is_dir():
            continue
        if y.endswith(".py"):
            py_dosya_var = True
        if y in goreli.values():
            secili.add(y)
        else:
            adaylar.append(y)
    if adaylar:
        for t, g in goreli.items():
            if g in secili:
                continue
            try:
                metin = t.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if any(_bagli_mi(metin, y) for y in adaylar):
                secili.add(g)
        dolayli = _dolayli_kaynaklar(kok, set(testler), [y for y in adaylar if y.endswith(".py")], derinlik)
        if dolayli:
            for t, g in goreli.items():
                if g in secili:
                    continue
                try:
                    metin = t.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if any(_bagli_mi(metin, y) for y in dolayli):
                    secili.add(g)
    if py_dosya_var:
        secili.update(h for h in HER_ZAMAN_TESTLER if h in goreli.values())
    return sorted(secili)


def _modul_adi(yol: str, ust: str) -> str:
    u = ust.strip("./")
    y = yol[len(u) + 1 :] if u and yol.startswith(u + "/") else yol
    return y[:-3].replace("/", ".") if y.endswith(".py") else y


def secili_komut(ayar: Ayar, testler: list[str], komut: str = "") -> str | None:
    """Seçili test dosyalarını koşan komut; biçim tanınmazsa ya da liste boşsa None."""
    komut = komut or _test_komutu(ayar)
    if not testler:
        return None
    u = _unittest_bicimi(komut)
    if u:
        return f"{u[0]} " + " ".join(_modul_adi(t, u[2]) for t in testler)
    if re.search(r"\bpytest\b", komut):
        return f"{komut.strip()} " + " ".join(testler)
    return None


def _liste_yolu(ayar: Ayar, kimlik: str) -> Path:
    return ayar.kok / ".yolharitasi" / "testler" / f"{kimlik}.txt"


def test_satiri(ayar: Ayar, m: Madde) -> str:
    """Paketin test komutu: maddenin dosyalarına bağlı testler. Uzun liste `.yolharitasi/testler/<id>.txt`'e yazılır,
    komut onu `$(cat …)` ile okur (bash ve PowerShell). Biçim tanınmazsa ya da bağlı test yoksa tarifin komutu."""
    from .sira import dosyalar

    komut = _test_komutu(ayar)
    testler = etkilenen_testler(ayar, dosyalar(m), komut)
    secili = secili_komut(ayar, testler, komut)
    if secili is None:
        if _unittest_bicimi(komut) or re.search(r"\bpytest\b", komut):
            return f"test: bağlı test bulunamadı; yazdığın testi koş (tam takım sürücüde) · tam takım komutu: {komut}"
        return f"test: {komut}"
    if len(secili) > ETKILENEN_SINIRI:
        dosya = _liste_yolu(ayar, m.id)
        u = _unittest_bicimi(komut)
        ogeler = [_modul_adi(t, u[2]) for t in testler] if u else testler
        with contextlib.suppress(OSError):
            dosya.parent.mkdir(parents=True, exist_ok=True)
            dosya.write_text("\n".join(ogeler) + "\n", encoding="utf-8", newline="\n")
            bas = u[0] if u else komut.strip()
            secili = f'{bas} $(cat "{dosya.as_posix()}")'
    return f"test ({len(testler)} dosya, maddenin dosyalarına bağlı): {secili}" + _uzak_test_eki(ayar, m, testler, komut)


def _uzak_test_eki(ayar: Ayar, m: Madde, testler: list[str], komut: str) -> str:
    """MOT-KOS-103c: `gerek::` / `[kos] uzak_komut` uzak makineye işaret ederse testin `yh uzak` satırı (ek satır)."""
    from . import makine, uzak

    try:
        tum = makine.yukle(ayar.ham)
        inline = secili_komut(ayar, testler, komut)
        if not tum or inline is None:
            return ""
        hedef = uzak.test_makinesi(ayar.ham, m.alanlar, inline, tum)
        satir = uzak.test_satiri(hedef, inline) if hedef else None
    except YhHata:
        return ""
    return "\n" + satir if satir else ""


def komut_satirlari(ayar: Ayar, m: Madde) -> list[str]:
    """Paketin `komutlar:` satırı (MOT-KOS-92): tam takım yerine etkilenen testler; tam takımı sürücü koşar."""
    tarif = ayar.ham.get("tarif", {})
    if not tarif:
        return []
    diger = [f"{k}: {v}" for k, v in tarif.items() if k != "test"]
    st = ["komutlar: " + " · ".join(diger)] if diger else []
    if "test" in tarif:
        st.append(test_satiri(ayar, m))
        st.append(
            "test kuralı: tam takımı işçi koşmaz (sürücü birkaç işte bir ayrı kopyada koşar); listeye yazdığın / "
            "değiştirdiğin test dosyasını ve dokunduğun başka modülün testini ekle (`grep -l <modül> tests/`)"
        )
    return st


TAM_TAKIM_ORTAMI = "YH_TAM_TAKIM"  # "0": sürücü tam takım başlatmaz (testler kendi koşusunu doğurmasın)


def koruma_acik(ayar: Ayar) -> bool:
    from . import koruma

    return bool(koruma.acik_mi(ayar))


def tam_takim_her(ayar: Ayar) -> int:
    if os.environ.get(TAM_TAKIM_ORTAMI) == "0":
        return 0
    v = ayar.ham.get("kos", {}).get("tam_takim_her", TAM_TAKIM_HER)
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return TAM_TAKIM_HER


def _tam_takim_kaydi(ayar: Ayar) -> Path:
    return ayar.kok / ".yolharitasi" / TAM_TAKIM_DOSYASI


def _son_pass_dosyasi(ayar: Ayar) -> Path:
    return ayar.kok / ".yolharitasi" / "son-pass.json"


def son_pass_yaz(ayar: Ayar, sha: str) -> None:
    """Tam takım geçince SHA kaydedilir (MOT-KOS-139d)."""
    if not sha:
        return
    d = _son_pass_dosyasi(ayar)
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(json.dumps({"sha": sha}), encoding="utf-8")


def son_pass_sha(ayar: Ayar) -> str | None:
    """Son geçen SHA; HEAD'in atası değilse (ya da yoksa) None: sürücü o zaman HEAD'e döner."""
    from .koruma import _git

    try:
        sha = str(json.loads(_son_pass_dosyasi(ayar).read_text(encoding="utf-8")).get("sha") or "")
    except (OSError, ValueError, AttributeError):
        return None
    if not sha:
        return None
    rc, _ = _git(ayar.kod_kok, "merge-base", "--is-ancestor", sha, "HEAD", zaman=30)
    return sha if rc == 0 else None


def tam_takim_sayaci(ayar: Ayar, olaylar: list[dict[str, Any]] | None = None) -> int:
    """Son tam takım başlangıcından beri kanıtla kapanan iş sayısı (`kos_kaydet` tamam; olaylardan okunur: sürücü
    yeniden başlasa da sayaç sürer)."""
    from . import olay

    olaylar = olay.oku(ayar.durum_dizini) if olaylar is None else olaylar
    n = 0
    for o in reversed(olaylar):
        if o.get("olay") == "kos_tam_takim_basla":
            break
        if o.get("olay") == "kos_kaydet" and o.get("sonuc") == "tamam":
            n += 1
    return n


# Windows'ta dışarıdan öldürülen süreç çıkışları: DBG_TERMINATE_PROCESS (0x40010004), STATUS_CONTROL_C_EXIT (0xC000013A).
KESILME_CIKISLARI = (1073807364, 3221225786)


def tam_takim_kesildi(dusen: list[str]) -> bool:
    """2026-12-08: oturum kapanınca test süreçleri öldürüldü, 892 testlik yarım koşu "kırık 422" diye kaydedildi. Sonuçsuz
    modüllerin çıkışı öldürülme koduysa koşu kesilmiştir: kırık sayılmaz, sorun açılmaz (sonraki tur yeniden koşar)."""
    return any(f"(sonuçsuz, çıkış {c})" in d for d in dusen for c in KESILME_CIKISLARI)


# Süreç havuzu: her test modülü ayrı süreçte, aynı anda en çok N; çıktılar sırayla tek günlüğe. Sonuç satırı vermeyen
# modül (çöktü) `ERROR: <modül> (sonuçsuz …)` + `FAILED (errors=1)` yazar: özet kırık sayar.
HAVUZ_KODU = (
    "import concurrent.futures as cf, subprocess, sys\n"
    "n, bas, liste = int(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
    "mods = [m for m in open(liste, encoding='utf-8').read().split() if m]\n"
    "def k(m):\n"
    "    r = subprocess.run(bas + ' ' + m, shell=True, capture_output=True, stdin=subprocess.DEVNULL)\n"
    "    c = (r.stdout + r.stderr).decode('utf-8', 'replace')\n"
    "    if 'Ran ' not in c:\n"
    "        c += '\\nERROR: ' + m + ' (sonuçsuz, çıkış ' + str(r.returncode) + ')\\nFAILED (errors=1)\\n'\n"
    "    return c\n"
    "with cf.ThreadPoolExecutor(n) as ex:\n"
    "    for c in ex.map(k, mods):\n"
    "        sys.stdout.buffer.write((c + '\\n').encode('utf-8')); sys.stdout.flush()\n"
)


def _ayarli_paralel(ayar: Ayar) -> int:
    """Tarifte yazan sayı; yoksa 0 (koşan makine kendi varsayılanını seçer)."""
    v = ayar.ham.get("kos", {}).get("tam_takim_paralel")
    return int(v) if isinstance(v, int) and v > 0 else 0


def tam_takim_paralel(ayar: Ayar) -> int:
    return _ayarli_paralel(ayar) or TAM_TAKIM_PARALEL


def tam_takim_modulleri(ayar: Ayar, kok: Path | None = None) -> list[str]:
    """unittest biçiminde bütün test modülleri, büyük dosya önce (uzun modül havuzun başında başlar: kuyruk kısalır).
    Biçim tanınmazsa boş. `kok`: test dosyalarının arandığı kopya (varsayılan proje kökü)."""
    u = _unittest_bicimi(_test_komutu(ayar))
    if not u:
        return []
    taban = kok or ayar.kod_kok
    dosyalar = [p for p in (taban / u[1]).rglob("test*.py") if "__pycache__" not in p.parts]
    dosyalar.sort(key=lambda p: (-p.stat().st_size, p.as_posix()))
    return [_modul_adi(p.relative_to(taban).as_posix(), u[2]) for p in dosyalar]


def tam_takim_komutu(ayar: Ayar, gecici: Path, kok: Path | None = None) -> str | list[str]:
    """Tam takım komutu: unittest biçiminde ve `[kos] tam_takim_paralel` > 1 ise süreç havuzu (liste `gecici`ye
    yazılır, argüman listesi döner), değilse tarifin komutu (kabuk dizgesi)."""
    komut = _test_komutu(ayar)
    u = _unittest_bicimi(komut)
    n = tam_takim_paralel(ayar)
    mods = tam_takim_modulleri(ayar, kok)
    if not u or n <= 1 or not mods:
        return komut
    liste = gecici / "moduller.txt"
    liste.write_text("\n".join(mods) + "\n", encoding="utf-8")
    return [sys.executable, "-c", HAVUZ_KODU, str(n), u[0], str(liste)]


# --- MOT-KOS-119: tam takım uzak makinede (`[kos] tam_takim_makine`); olmazsa yerelde, neden olaya -------------------
UZAK_TAM_SURE = 2400  # uzak koşunun üst sınırı (sn): yerele dönüşe `TAM_TAKIM_SURE` içinde pay kalır
UZAK_SONUC_DOSYASI = "uzak.json"  # geçici klasörde: koşunun nerede bittiği
_OZET_KALIBI = r"^(FAIL: |ERROR: |Ran \d+ tests? in|FAILED|OK( |$))"


def tam_takim_makinesi(ayar: Ayar, sorgu: Callable[..., Any] | None = None) -> tuple[Makine | None, str]:
    """(makine, neden). Ayar yoksa (None, ""). Makine açık değil, ulaşılamıyor ya da yük eşiği aşılmışsa (None, neden)."""
    from . import makine, uzak, uzak_ssh

    ad = str(ayar.ham.get("kos", {}).get("tam_takim_makine") or "").strip()
    if not ad:
        return None, ""
    sorgu = sorgu or uzak_ssh.calistir
    try:
        m = makine.yukle(ayar.ham).get(ad)
        if m is None:
            return None, f"{ad}: `[kos] makineler` ile açık değil"
        if not m.cikti:
            return None, f"{ad}: `cikti` klasörü tanımlı değil"
        s = sorgu(m, "'YH|son|ok'", dizin=m.cikti)
        if not s.tamam:
            return None, f"{ad} ulaşılamadı: {uzak_ssh.hata_ozeti(s.hata, s.cikti, s.kod)}"
        if engel := uzak.yuk_engeli(m, sorgu):
            return None, f"{ad} meşgul: {engel}"
    except YhHata as e:
        return None, f"{ad}: {e}"[:200]
    return m, ""


def uzak_tam_takim_komutu(ayar: Ayar, m: Makine, hedef: Path, gece: bool) -> str:
    """Uzak PowerShell'de tam takım. Kopyada motor varsa süreç havuzu, yoksa tarifin komutu; Python `m.python`."""
    komut = _test_komutu(ayar)
    u = _unittest_bicimi(komut)
    if u and (hedef / "motor" / "yolharitasi" / "kos.py").is_file():
        ic = f"from yolharitasi import kos; kos.uzak_havuz({_ayarli_paralel(ayar)}, '{u[1]}', '{u[2]}')"
        kosu = f'{m.python} -c "{ic}"'
    elif i := re.search(r"\s-m\s+(?:unittest|pytest)\b", komut):
        kosu = m.python + komut[i.start() :]
    else:
        kosu = komut
    return (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
        "$env:PYTHONPATH=(Join-Path (Get-Location).Path 'motor'); $env:PYTHONIOENCODING='utf-8'; "
        f"$env:YH_TARAYICI='0'; $env:{YAVAS_ORTAMI}='{1 if gece else 0}'; {kosu}"
    )


def uzak_havuz(n: int, bas_dizin: str, ust: str) -> None:
    """Uzak makinede, HEAD kopyasının kökünde: bütün test modülleri süreç havuzunda (büyük dosya önce)."""
    import tempfile

    dosyalar = [p for p in Path(bas_dizin).rglob("test*.py") if "__pycache__" not in p.parts]
    dosyalar.sort(key=lambda p: (-p.stat().st_size, p.as_posix()))
    with tempfile.TemporaryDirectory(prefix="yh-liste-") as d:
        liste = Path(d) / "moduller.txt"
        liste.write_text("\n".join(_modul_adi(p.as_posix(), ust) for p in dosyalar) + "\n", encoding="utf-8")
        bas = f'"{sys.executable}" -m unittest'
        subprocess.run([sys.executable, "-c", HAVUZ_KODU, str(n or TAM_TAKIM_PARALEL), bas, str(liste)], check=False)


def uzak_tam_takim_ciktisi(
    m: Makine, hedef: Path, komut: str, git: Any = None, uzakta: Any = None, sorgu: Callable[..., Any] | None = None
) -> str:
    """Kopyanın HEAD'ini uzağa gönderip koşar; uzak günlükten yalnız özet ve düşen test satırlarını getirir.
    Koşu SSH oturumunda değil, kişi oturumundaki zamanlanmış görevle (119d: SSH'ta py.exe Uygulama Denetimi'ne takılır);
    SSH yalnız tetikler ve bekler. Sonuç alınamazsa `YhHata`."""
    from . import uzak, uzak_ssh

    s = uzak.calistir(m, hedef, komut, zaman=UZAK_TAM_SURE, git=git, uzakta=uzakta or uzak.gorevle_calistir)
    if not s.tamam or not s.log:
        neden = "; ".join(s.uyari[-1:] + s.son[-1:]) or "sonuç yok"
        raise YhHata(f"uzak koşu başarısız (kod {s.kod}): {neden}"[:200])
    yol = s.log.replace("'", "''")
    betik = (
        f"Get-Content -Encoding UTF8 -LiteralPath '{yol}' | Where-Object {{ $_ -cmatch '{_OZET_KALIBI}' }}"
    )
    r = (sorgu or uzak_ssh.calistir)(m, betik, dizin=m.cikti)
    if not r.tamam or not tam_takim_ozeti(r.cikti)["test"]:
        raise YhHata(f"uzak koşudan test sayısı alınamadı (günlük: {s.log})"[:200])
    return str(r.cikti) + "\n"


def uzak_kosucu_komutu(is_dosyasi: Path) -> list[str]:
    motor = str(Path(__file__).resolve().parents[1])
    ic = "import sys; sys.path.insert(0, sys.argv[1]); from yolharitasi import kos; kos.uzak_kosucu(sys.argv[2])"
    return [sys.executable, "-c", ic, motor, str(is_dosyasi)]


def uzak_kosucu(is_dosyasi: str) -> None:
    """Arka plan süreci (çıktısı tam takım günlüğü): uzakta koşar; olmazsa aynı kopyada yerel komutu koşar."""
    from . import ayar as ayar_modulu
    from . import makine

    veri = json.loads(Path(is_dosyasi).read_text(encoding="utf-8"))
    hedef, ad = Path(veri["hedef"]), str(veri["makine"])
    try:
        a = ayar_modulu.yukle(Path(veri["kok"]))
        m = makine.yukle(a.ham).get(ad)
        if m is None:
            raise YhHata("`[kos] makineler` ile açık değil")
        cikti = uzak_tam_takim_ciktisi(m, hedef, uzak_tam_takim_komutu(a, m, hedef, bool(veri["gece"])))
    except Exception as e:  # noqa: BLE001  uzaktaki her hata yerele döner
        yer = {"makine": "yerel", "uzak_neden": f"{ad}: {e}"[:200]}
        Path(veri["sonuc"]).write_text(json.dumps(yer, ensure_ascii=False), encoding="utf-8")
        k = veri["yerel"]
        subprocess.run(k, cwd=hedef, shell=isinstance(k, str), stderr=subprocess.STDOUT, check=False)
        return
    Path(veri["sonuc"]).write_text(json.dumps({"makine": ad}), encoding="utf-8")
    sys.stdout.buffer.write(cikti.encode("utf-8"))
    sys.stdout.flush()


def tam_takim_ozeti(cikti: str) -> dict[str, Any]:
    """unittest / pytest çıktısından sayılar: test, başarısız, atlanan, düşen test adları (en çok 10)."""
    test = sum(int(x) for x in re.findall(r"^Ran (\d+) tests? in", cikti, re.M))
    basarisiz = sum(int(x) for x in re.findall(r"(?:failures|errors)=(\d+)", cikti))
    atlanan = sum(int(x) for x in re.findall(r"skipped=(\d+)", cikti))
    adlar = re.findall(r"^(?:FAIL|ERROR): (\S+ \([^)]*\))", cikti, re.M)
    if not test and (p := re.search(r"(\d+) passed", cikti)):
        test = int(p.group(1)) + sum(int(x) for x in re.findall(r"(\d+) (?:failed|error)", cikti))
        basarisiz = sum(int(x) for x in re.findall(r"(\d+) (?:failed|error)", cikti))
    return {"test": test, "basarisiz": basarisiz, "atlanan": atlanan, "dusen": adlar[:10]}


def _ayri_temp() -> Path:
    """Tam takımın boş TEMP'i. Adı kısa: testlerin yol uzunluğu payı dar (MAX_PATH, uzak istem sınırı)."""
    import secrets
    import tempfile

    while True:
        d = Path(tempfile.gettempdir()) / f"y{secrets.token_hex(2)}"
        with contextlib.suppress(FileExistsError):
            d.mkdir(mode=0o700)
            return d


def gecici_artiklari(dizin: Path) -> list[str]:
    """Tam takımın ayrı TEMP'inde kalan test / motor klasör ve dosyaları (`yh…`, Python'un `tmp…` adları).
    Araçların kendi önbellekleri sayılmaz."""
    try:
        return sorted(p.name for p in dizin.iterdir() if p.name.startswith(("yh", "tmp")))
    except OSError:
        return []


def tam_takim_suruyor(ayar: Ayar) -> dict[str, Any] | None:
    try:
        return cast(dict[str, Any], json.loads(_tam_takim_kaydi(ayar).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None


def tam_takim_baslat(
    ayar: Ayar, gece: bool, saat: Callable[[], float] = time.time, madde: str = ""
) -> dict[str, Any] | None:
    """HEAD'i geçici worktree'de, arka planda, parçalı koşar: işçinin ağacına dokunmaz, sürücü beklemez.
    Gece `YH_YAVAS_TEST=1` (`@yavas` testler de), gündüz 0. Yürüyen varsa ya da kopya açılamazsa None."""
    import tempfile

    from . import olay
    from .koruma import _git

    if tam_takim_suruyor(ayar):
        return None
    gecici = Path(tempfile.mkdtemp(prefix="yh-tam-"))
    hedef = gecici / "agac"
    rc, cikti = _git(ayar.kod_kok, "worktree", "add", "--detach", str(hedef), "HEAD", zaman=120)
    if rc != 0:
        gecici_sil(gecici)
        olay.yaz(ayar.durum_dizini, "kos_tam_takim", sonuc="açılamadı", neden=cikti[:200])
        return None
    _, sha = _git(ayar.kod_kok, "rev-parse", "--short", "HEAD", zaman=30)
    ortam = dict(os.environ, YH_TARAYICI="0", PYTHONIOENCODING="utf-8")
    ortam.pop("YH_KOS_SURUCU", None)
    ortam[YAVAS_ORTAMI] = "1" if gece else "0"
    temp = _ayri_temp()  # koşu bitince içinde kalan, silinmeyen geçici klasördür
    ortam.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    kok = str(ayar.kod_kok)
    if ortam.get("PYTHONPATH"):  # canlı ağacı değil HEAD kopyasını içe aktarsın
        ortam["PYTHONPATH"] = ortam["PYTHONPATH"].replace(kok, str(hedef)).replace(kok.replace("\\", "/"), str(hedef))
    elif (hedef / "motor").is_dir():
        ortam["PYTHONPATH"] = str(hedef / "motor")
    bayrak = 0x08000000 | 0x00000200 if os.name == "nt" else 0  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    parcalar = []
    k = tam_takim_komutu(ayar, gecici, hedef)
    uzak_dosya = gecici / UZAK_SONUC_DOSYASI
    secilen, neden = tam_takim_makinesi(ayar)
    if secilen:
        is_dosyasi = gecici / "uzak-is.json"
        veri = {
            "kok": str(ayar.kok), "hedef": str(hedef), "makine": secilen.ad, "gece": gece, "yerel": k,
            "sonuc": str(uzak_dosya),
        }
        is_dosyasi.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
        k = uzak_kosucu_komutu(is_dosyasi)
    elif neden:
        yer = {"makine": "yerel", "uzak_neden": neden}
        uzak_dosya.write_text(json.dumps(yer, ensure_ascii=False), encoding="utf-8")
    gunluk = gecici / "parca-1.log"
    with open(gunluk, "wb") as f:
        p = subprocess.Popen(
            k, cwd=hedef, shell=isinstance(k, str), stdout=f, stderr=subprocess.STDOUT, env=ortam,
            creationflags=bayrak, stdin=subprocess.DEVNULL,
        )
    parcalar.append({"pid": p.pid, "gunluk": str(gunluk)})
    kayit = {
        "gecici": str(gecici), "hedef": str(hedef), "sha": sha.strip(), "baslangic": saat(), "gece": gece,
        "parcalar": parcalar, "madde": madde, "temp": str(temp),
    }
    if secilen or neden:
        kayit["uzak_dosya"] = str(uzak_dosya)
    _tam_takim_kaydi(ayar).parent.mkdir(parents=True, exist_ok=True)
    _tam_takim_kaydi(ayar).write_text(json.dumps(kayit, ensure_ascii=False), encoding="utf-8")
    olay.yaz(ayar.durum_dizini, "kos_tam_takim_basla", sha=kayit["sha"], gece=gece, parca=len(parcalar))
    _tam_takim_canli(ayar, saat)
    return kayit


def tam_takim_denetle(
    ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None,
    son_madde: str = "",
) -> dict[str, Any] | None:
    """Yürüyen tam takım bittiyse sonucu olaya yazar, kopyayı kaldırır, döner; sürüyorsa None. Kırıksa
    (başarısız > 0) son işe `hata` sorunu açılır: çözüm maddesi zincire girer (aynı kırık ikinci kez açılmaz)."""
    from . import olay
    from .koruma import _git

    k = tam_takim_suruyor(ayar)
    if not k:
        return None
    canli = canli or olay.pid_canli
    baslangic = float(k.get("baslangic") or 0)
    yasayan = [p for p in k.get("parcalar", []) if canli(int(p["pid"]))]
    # süre aşımı yalnız süren koşuda: bitmiş koşu geç okunabilir (sürücü durup sonra açılır)
    asim = bool(yasayan) and saat() - baslangic > TAM_TAKIM_SURE
    if yasayan and not asim:
        return None
    bitis = saat()
    if not yasayan:  # bitiş anı: günlüğe son yazılma
        yazilma = []
        for p in k.get("parcalar", []):
            with contextlib.suppress(OSError):
                yazilma.append(Path(p["gunluk"]).stat().st_mtime)
        if yazilma:
            bitis = min(bitis, max(yazilma))
    for p in yasayan:  # süre aşıldı: durdur
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p["pid"])], capture_output=True, timeout=30)
            else:
                os.kill(int(p["pid"]), 9)
    cikti, coken = "", []
    for i, p in enumerate(k.get("parcalar", []), 1):
        parca = ""
        with contextlib.suppress(OSError):
            parca = Path(p["gunluk"]).read_text(encoding="utf-8", errors="replace")
        if not tam_takim_ozeti(parca)["test"]:  # sonuç satırı yok: parça çöktü (içe aktarma, sözdizimi, öldürüldü)
            son_satir = next((s.strip() for s in reversed(parca.splitlines()) if s.strip()), "çıktı yok")
            coken.append(f"parça {i} sonuçsuz: {son_satir[:120]}")
        cikti += parca + "\n"
    oz = tam_takim_ozeti(cikti)
    if coken:
        oz["basarisiz"] += len(coken)
        oz["dusen"] = (oz["dusen"] + coken)[:10]
    sure = max(0, round(bitis - baslangic))
    kesildi = not asim and tam_takim_kesildi(oz["dusen"])
    kirik = (bool(oz["basarisiz"]) or asim or not oz["test"]) and not kesildi
    sonuc = {
        "sonuc": "zaman aşımı" if asim else "kesildi" if kesildi else ("kırık" if kirik else "geçti"), "sha": k.get("sha"),
        "sure": sure,
        "gece": k.get("gece"), **oz,
    }
    if k.get("uzak_dosya"):  # MOT-KOS-119: nerede koştu; yerele döndüyse neden
        with contextlib.suppress(OSError, ValueError):
            sonuc.update(json.loads(Path(k["uzak_dosya"]).read_text(encoding="utf-8")))
    if kirik and not asim and oz["dusen"]:  # MOT-BAS-122: ağaçta geçiyorsa kırık commitsiz, kod düzeltme işi açılmaz
        from . import tam_takim_agac

        with contextlib.suppress(Exception):
            if tam_takim_agac.agacta_gecer(ayar, oz["dusen"]):
                sonuc.update(tam_takim_agac.commitsiz_bilgi(ayar))
    # öldürülen / çöken koşu temizliğe varamaz: artık yalnız tamamlanan koşuda sayılır
    temp = str(k.get("temp") or "")  # eski kayıtta yok
    artik = [] if asim or coken or not temp else gecici_artiklari(Path(temp))
    if artik:
        sonuc.update(artik=len(artik), artik_ornek=artik[:5])
    olay.yaz(ayar.durum_dizini, "kos_tam_takim", **sonuc)
    if sonuc["sonuc"] == "geçti":
        son_pass_yaz(ayar, str(sonuc.get("sha") or ""))
    _git(ayar.kod_kok, "worktree", "remove", "--force", str(k.get("hedef")), zaman=120)
    _git(ayar.kod_kok, "worktree", "prune", zaman=60)
    gecici_sil(str(k.get("gecici")))
    if temp:
        gecici_sil(temp)
    with contextlib.suppress(OSError):
        _tam_takim_kaydi(ayar).unlink()
    _tam_takim_canli(ayar, saat)
    son_madde = son_madde or str(k.get("madde") or "")
    if artik and son_madde:
        onceki = [o for o in olay.oku(ayar.durum_dizini)[:-1] if o.get("olay") == "kos_tam_takim"]
        if not (onceki and onceki[-1].get("artik")):  # süren artık ikinci kez sorun açmaz
            from . import islem

            try:
                islem.sorun(
                    ayar, son_madde, f"Tam takım TEMP'te artık bıraktı: {len(artik)} öğe ({sonuc['sha']})", "hata",
                    belirti=", ".join(artik[:5])[:300],
                )
            except Exception as e:  # noqa: BLE001  sürücüyü durdurmaz
                olay.yaz(ayar.durum_dizini, "kos_tam_takim_sorun_hata", neden=f"{type(e).__name__}: {e}"[:200])
    if kirik and son_madde and oz["dusen"] and not sonuc.get("commitsiz"):
        onceki = [
            o for o in olay.oku(ayar.durum_dizini)[:-1] if o.get("olay") == "kos_tam_takim" and o.get("sonuc") == "kırık"
        ]
        if not (onceki and onceki[-1].get("dusen") == oz["dusen"]):
            from . import islem

            try:
                islem.sorun(
                    ayar, son_madde, f"Tam takım kırık: {oz['basarisiz']} test düştü ({sonuc['sha']})", "hata",
                    belirti="; ".join(oz["dusen"][:5])[:300],
                )
            except Exception as e:  # noqa: BLE001  sürücüyü durdurmaz
                olay.yaz(ayar.durum_dizini, "kos_tam_takim_sorun_hata", neden=f"{type(e).__name__}: {e}"[:200])
    return sonuc


def tam_takim_turu(
    ayar: Ayar, gece: bool, son_madde: str = "", saat: Callable[[], float] = time.time,
    canli: Callable[[int], bool] | None = None, son: bool = False, uyku: Callable[[float], None] = time.sleep,
) -> None:
    """Sürücünün madde arası adımı: biten tam takımı kaydeder; N TAMAM iş birikmişse (ya da koşu sonunda en az biri
    varsa) yenisini başlatır. Gece koşusunun sonunda sonucu bekler (rapora girsin). `[kos] tam_takim_her = 0` kapatır."""
    n = tam_takim_her(ayar)
    if n <= 0:
        return
    tam_takim_denetle(ayar, saat, canli, son_madde)
    biriken = tam_takim_sayaci(ayar)
    if biriken >= n or (son and biriken > 0):
        tam_takim_baslat(ayar, gece, saat, son_madde)
    if son and gece:
        from . import yuva

        with yuva.asama(ayar, "tam_test", saat):  # MOT-HRT-48b: sürücü sonucu bekliyor
            while tam_takim_suruyor(ayar) and tam_takim_denetle(ayar, saat, canli) is None:
                uyku(15)


def tam_takim_satiri(ayar: Ayar) -> str | None:
    """`kos durum` satırı: yürüyen ya da son tam takım."""
    from . import olay

    with contextlib.suppress(OSError, ValueError, YhHata):
        tam_takim_denetle(ayar)  # bitmiş koşu (sürücü kapanmışsa) burada kaydedilir, kopya kaldırılır
    if k := tam_takim_suruyor(ayar):
        return f"tam takım: sürüyor ({k.get('sha')}, {tam_takim_paralel(ayar)} süreç)"
    son = next((o for o in reversed(olay.oku(ayar.durum_dizini)) if o.get("olay") == "kos_tam_takim"), None)
    if not son:
        return None
    ek = " · commitsiz: düşen testler ağaçta geçiyor, kod yazma; eksik dosyalar commit'e girsin" if son.get("commitsiz") else ""
    if son.get("artik"):
        ek += f" · TEMP artığı {son.get('artik')} öğe"
    if son.get("makine"):
        ek += f" · makine {son.get('makine')}" + (f" ({son.get('uzak_neden')})" if son.get("uzak_neden") else "")
    return (
        f"tam takım: {son.get('sonuc')} · {son.get('test')} test, {son.get('basarisiz')} başarısız, "
        f"{son.get('sure')} sn ({son.get('sha')}){ek}"
    )


TABAN_DOSYASI = "kos_taban.json"
ADIM_NOTU = "CANLI.md"  # Obsidian'da açık durur: yürüyen maddenin adımları (kod yazar, model okumaz: token yok)
ADIM_SINIRI = 60  # not küçük kalsın: son N adım
# `/.merge_file_`: git birleşiminin (ekip oto al) geçici dosyaları; işçi yazmadı (S-0117, MOT-KOS-128d)
DENETIM_DISI = (
    ".obsidian/", ".vscode/", "__pycache__/", ".git/", ".yolharitasi/", "kos_canli.json", ADIM_NOTU, "/.merge_file_",
)


def _anlik(ayar: Ayar) -> dict[str, str] | None:
    """Git'in değişmiş / izlenmeyen dosyalarının {kök-göreli yol: içerik özeti}. Git yoksa ya da depo değilse None.
    Yalnız okuma komutları (rev-parse, status)."""
    import hashlib

    def git(*a: str) -> str | None:
        try:
            r = subprocess.run(["git", *a], cwd=ayar.kod_kok, capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return None
        return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else None

    ust = git("rev-parse", "--show-toplevel")
    cikti = git("status", "--porcelain", "-z", "-uall")
    if not ust or cikti is None:
        return None
    ust_yol = Path(ust.strip())
    sonuc: dict[str, str] = {}
    parcalar = cikti.split("\0")
    i = 0
    while i < len(parcalar):
        p = parcalar[i]
        i += 1
        if len(p) < 4:
            continue
        if p[0] in "RC":
            i += 1  # eski ad
        yol = ust_yol / p[3:]
        try:
            gor = yol.relative_to(ayar.kod_kok).as_posix()
        except ValueError:
            continue
        yeni = "?" if p.startswith("??") else ""
        try:
            sonuc[gor] = yeni + hashlib.sha1(yol.read_bytes()).hexdigest()
        except OSError:
            sonuc[gor] = yeni + "-"
    return sonuc


def _taban_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / TABAN_DOSYASI


def _taban_oku(ayar: Ayar) -> dict[str, dict[str, str]]:
    try:
        v = json.loads(_taban_yolu(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _taban_yaz(ayar: Ayar, v: dict[str, dict[str, str]]) -> None:
    with contextlib.suppress(OSError):
        _taban_yolu(ayar).write_text(json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def taban_al(ayar: Ayar, kimlik: str) -> None:
    """Madde için taban anlık görüntüsü; varsa (ilk deneme) korunur. Git yoksa sessiz."""
    v = _taban_oku(ayar)
    if kimlik in v:
        return
    a = _anlik(ayar)
    if a is None:
        return
    v[kimlik] = a
    _taban_yaz(ayar, v)


SHA_DOSYASI = "kos_sha.json"


def sha_oku(ayar: Ayar) -> dict[str, dict[str, str]]:
    """EKO-KPT-18: madde → `{bas, son}` kısa sha. Dosya yoksa ya da bozuksa boş (tahmin edilmez)."""
    try:
        v = json.loads((ayar.durum_dizini / SHA_DOSYASI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): {a: str(b) for a, b in x.items() if isinstance(b, str) and b}
            for k, x in v.items() if isinstance(x, dict)} if isinstance(v, dict) else {}


def _sha_yaz(ayar: Ayar, v: dict[str, dict[str, str]]) -> None:
    with contextlib.suppress(OSError):
        (ayar.durum_dizini / SHA_DOSYASI).write_text(
            json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def sha_basla(ayar: Ayar, kimlik: str) -> None:
    """Madde başlarken HEAD (ilk deneme korunur; bitiş sha'sı varsa yeni deneme onu siler). HEAD okunamazsa yazılmaz."""
    from . import koruma

    v = sha_oku(ayar)
    if v.get(kimlik, {}).get("bas") and not v[kimlik].get("son"):
        return
    rc, cikti = koruma._git(ayar.kok, "rev-parse", "--short", "HEAD")
    sha = cikti.strip()
    if rc != 0 or not sha:
        return
    v[kimlik] = {"bas": sha}
    _sha_yaz(ayar, v)


def sha_bitir(ayar: Ayar, kimlik: str, sha: str | None) -> None:
    """Madde commit'i atılınca bitiş sha'sı; commit yoksa (None) boş kalır."""
    if not sha:
        return
    v = sha_oku(ayar)
    v.setdefault(kimlik, {})["son"] = sha
    _sha_yaz(ayar, v)


CANLI_DOSYASI = "kos_canli.json"


def canli_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / CANLI_DOSYASI


def canli_oku(ayar: Ayar) -> dict[str, object]:
    """Canlı durum: `{madde: {...} | yok, surucu: {...} | yok, guncelleme: zaman}`. Dosya yok / bozuksa boş.

    Windows'ta `_canli_kaydet` dosyayı yerine koyduğu an okuyucu PermissionError, hedef bir an yoksa FileNotFoundError alır:
    kısa arayla yeniden denenir (yazıcının geçici dosyası duruyorsa). Eskiden boş döndü: yuva özeti boş göründü, oku-değiştir-
    yaz çağıranları öteki alanları silebiliyordu (P23 tam takımı, test_yuva_ozet_77a, 2026-12-14)."""
    from .bicim import YER_DEGISTIRME_DENEME

    yol = canli_yolu(ayar)
    for i in range(YER_DEGISTIRME_DENEME):
        try:
            v = json.loads(yol.read_text(encoding="utf-8"))
            return v if isinstance(v, dict) else {}
        except PermissionError:
            pass
        except FileNotFoundError:
            if not any(yol.parent.glob(f"{glob.escape(yol.name)}.*.tmp")):
                return {}
        except (OSError, ValueError):
            return {}
        time.sleep(0.01 if i < 10 else 0.05)
    return {}


def _canli_kaydet(ayar: Ayar, v: dict[str, object], simdi: float) -> None:
    v["guncelleme"] = simdi
    yol = canli_yolu(ayar)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.{threading.get_ident()}.tmp")
    from .bicim import YER_DEGISTIRME_DENEME

    with contextlib.suppress(OSError):  # gösterge: yazılamasa da koşu aksamaz
        gecici.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        for i in range(YER_DEGISTIRME_DENEME):  # Windows: okuyucu dosyayı açıkken os.replace PermissionError verir
            try:
                os.replace(gecici, yol)
                break
            except PermissionError:
                if i == YER_DEGISTIRME_DENEME - 1:
                    raise
                time.sleep(0.01 if i < 10 else 0.05)
    with contextlib.suppress(OSError):
        gecici.unlink()


def canli_madde(ayar: Ayar, m: Madde, model: str, efor: str, yer: str, saat: Callable[[], float] = time.time) -> None:
    """`sonraki` paketi verince: şu an yürüyen madde. Aynı madde sürerse başlangıç korunur."""
    v = canli_oku(ayar)
    onceki = v.get("madde")
    simdi = saat()
    ayni = isinstance(onceki, dict) and onceki.get("id") == m.id
    if not ayni:
        sha_basla(ayar, m.id)  # EKO-KPT-18
    # MOT-HRT-48a: paralelde notu yuvalar yazar, yeni paket ötekilerin adımını silmesin
    if not ayni and not v.get("yuvalar"):
        _adim_notu_ac(ayar, m, model, yer, simdi)
    if not ayni and isinstance(s := v.get("surucu"), dict):
        s.pop("cikti", None)  # EKO-KPT-21: önceki maddenin terminal çıktısı yenisine görünmesin
    v["madde"] = {
        "id": m.id,
        "kod": m.kod,
        "model": model,
        "efor": efor,
        "yer": yer,
        "hesap": hesap_etiketi(),
        "oturum": os.environ.get("CLAUDE_CODE_SESSION_ID", ""),
        "baslangic": onceki.get("baslangic", simdi) if ayni and isinstance(onceki, dict) else simdi,
        "adim": int(onceki.get("adim") or 0) if ayni and isinstance(onceki, dict) else 0,
        **({"odunc": True} if _odunc_mu(ayar, m.id) else {}),
    }
    _canli_kaydet(ayar, v, simdi)


def adim_notu_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / ADIM_NOTU


_ADIM_BASI = "## Adımlar\n\n"


def _saat(t: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t))


def _adim_notu_ac(ayar: Ayar, m: Madde, model: str, yer: str, simdi: float) -> None:
    """Yeni madde: not baştan yazılır (yalnız o madde)."""
    bas = f"# Şimdi yürüyen: {m.kod}\n\n{m.baslik}\n\n{yer} · {model} · başladı {_saat(simdi)}\n\n{_ADIM_BASI}"
    with contextlib.suppress(OSError):
        adim_notu_yolu(ayar).write_text(bas, encoding="utf-8", newline="\n")


def _adim_notu_ekle(ayar: Ayar, satir: str) -> None:
    """Nota bir adım satırı; son `ADIM_SINIRI` adım kalır (başlık korunur)."""
    yol = adim_notu_yolu(ayar)
    try:
        eski = yol.read_text(encoding="utf-8")
    except OSError:
        return  # madde başlamadan adım yok
    bas, ayrac, govde = eski.partition(_ADIM_BASI)
    satirlar = [s for s in govde.splitlines() if s.strip()] + [satir]
    satirlar = [s for s in satirlar if not s.startswith("- … ")]
    if len(satirlar) > ADIM_SINIRI:
        satirlar = ["- … eski adımlar atıldı", *satirlar[-ADIM_SINIRI:]]
    with contextlib.suppress(OSError):
        yol.write_text(bas + (ayrac or _ADIM_BASI) + "\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")


_YURUYEN, _SON = "# Şimdi yürüyen: ", "# Son yürüyen: "


def _adim_notu_kapat(ayar: Ayar, neden: str, simdi: float, kod: str = "") -> None:
    """MOT-BAS-158: not silinmez, ilk satırı `# Son yürüyen: KOD — bitti HH:MM:SS (neden)` olur. `kod` verilirse yalnız o
    maddenin yürüyen notu kapanır (paralel); verilmezse kapanmış notun nedeni de güncellenir, bitiş saati korunur."""
    yol = adim_notu_yolu(ayar)
    try:
        ilk, ayrac, govde = yol.read_text(encoding="utf-8").partition("\n")
    except OSError:
        return
    if ilk.startswith(_YURUYEN):
        yazan, zaman = ilk[len(_YURUYEN) :].strip(), _saat(simdi)
    elif not kod and ilk.startswith(_SON):
        yazan, _, kalan = ilk[len(_SON) :].partition(" — bitti ")
        zaman = kalan.split(" ", 1)[0] or _saat(simdi)
    else:
        return
    if kod and yazan != kod:
        return
    bas = f"{_SON}{yazan} — bitti {zaman} ({' '.join(neden.split())[:160]})"
    with contextlib.suppress(OSError):
        yol.write_text(bas + ayrac + govde, encoding="utf-8", newline="\n")


def _surucusuz_not_kapat(ayar: Ayar, neden: str, saat: Callable[[], float] = time.time, kod: str = "") -> None:
    """MOT-KOS-116: canlı sürücü ve dolu yuva yoksa nottaki "Şimdi yürüyen" kapanır; `kos_canli.json`a dokunmaz."""
    v = canli_oku(ayar)
    if v.get("yuvalar") or (isinstance(v.get("surucu"), dict) and canli_bayat(ayar, saat) is None):
        return
    _adim_notu_kapat(ayar, neden, saat(), kod)


def canli_temizle(ayar: Ayar, saat: Callable[[], float] = time.time, kod: str = "") -> None:
    """`kaydet`: madde bitti ya da döndü. Sürücü bölümü kalır (sürücü sonraki maddeye geçer); hiçbiri kalmazsa dosya silinir."""
    v = canli_oku(ayar)
    m = v.get("madde")
    kod = kod or (str(m.get("kod") or "") if isinstance(m, dict) else "")
    if kod:
        _adim_notu_kapat(ayar, "madde kaydedildi", saat(), kod)
    if not v:
        return
    v.pop("madde", None)
    if isinstance(v.get("surucu"), dict) or v.get("yuvalar"):  # MOT-KOS-71b: dolu yuva varken dosya silinmez
        _canli_kaydet(ayar, v, saat())
    else:
        with contextlib.suppress(OSError):
            canli_yolu(ayar).unlink()


def canli_madde_kapandi(ayar: Ayar, kimlik: str) -> None:
    """`yh bitti`: kayıttaki madde buysa `kapandi` işareti. `kos kaydet` denmeden kapanan madde (sohbet içi) başka
    oturumların yazmasını `[kos] oturum_sn` boyunca engellemesin (MOT-KOS-38). Kayıt silinmez: `kaydet` ölçümü
    `baslangic`ı okur, sonra kaydı kendisi temizler."""
    v = canli_oku(ayar)
    m = v.get("madde")
    if isinstance(m, dict) and m.get("id") == kimlik:
        m["kapandi"] = True
        _canli_kaydet(ayar, v, float(v.get("guncelleme") or time.time()))  # type: ignore[arg-type]
        _surucusuz_not_kapat(ayar, "madde kapandı", kod=str(m.get("kod") or ""))  # MOT-KOS-116: `kaydet` gelmeyebilir


def canli_surucu(ayar: Ayar, pid: int, saat: Callable[[], float] = time.time, kip: str = "gece") -> None:
    v = canli_oku(ayar)
    simdi = saat()
    v["surucu"] = {"pid": pid, "baslangic": simdi, "hesap": hesap_etiketi(), "kip": kip}
    v.pop("asama", None)  # MOT-HRT-48b: önceki sürücüden kalan aşama
    _canli_kaydet(ayar, v, simdi)
    _tam_takim_canli(ayar, saat)


def _tam_takim_canli(ayar: Ayar, saat: Callable[[], float] = time.time) -> None:
    """MOT-HRT-48b: arka plandaki tam testin durumu canlı kayda (sürücü kaydı yoksa dokunmaz)."""
    from . import yuva

    yuva.tam_takim_yaz(ayar, tam_takim_suruyor(ayar), saat)


def _surucu_mu(ayar: Ayar) -> bool:
    s = canli_oku(ayar).get("surucu")
    return isinstance(s, dict) and s.get("pid") == os.getpid()


def baska_zincir(ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None) -> str | None:
    """MOT-KOS-30: projede tek zincir. İki hesap (ya da sohbet + gece sürücüsü) aynı maddeyi yapmasın: yaşayan sürücü bu
    süreç değilse, ya da kaydedilmemiş taze madde başka hesabın sohbetindeyse neden metni. Bayat kayıt (ölü pid, eski
    güncelleme) engellemez."""
    v = canli_oku(ayar)
    if not v or canli_bayat(ayar, saat, canli):
        return None
    s = v.get("surucu")
    if isinstance(s, dict):
        try:
            pid = int(s.get("pid") or 0)
        except (TypeError, ValueError):
            pid = 0
        if pid and pid != os.getpid():
            return f"zincir gece sürücüsünde (pid {pid}, hesap {s.get('hesap') or '?'}): yh kos durum"
        return None
    m = v.get("madde")
    if not isinstance(m, dict) or m.get("kapandi"):
        return None
    if m.get("hesap") and m.get("hesap") != hesap_etiketi():
        return f"{m.get('kod')} başka hesabın sohbetinde sürüyor ({m.get('hesap')}): orada kaydet ya da bayatlamasını bekle"
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if m.get("oturum") and sid and m.get("oturum") != sid:  # aynı hesapta ikinci sohbet
        return f"{m.get('kod')} başka sohbette sürüyor (oturum {str(m.get('oturum'))[:8]}): orada kaydet ya da bekle"
    return None


def canli_yer(ayar: Ayar, yer: str, saat: Callable[[], float] = time.time) -> None:
    v = canli_oku(ayar)
    if isinstance(v.get("madde"), dict):
        v["madde"]["yer"] = yer  # type: ignore[index]
        _canli_kaydet(ayar, v, saat())


def canli_arac(ayar: Ayar, arac: str, saat: Callable[[], float] = time.time, ayrinti: str = "") -> None:
    """Sürücü: alt oturumun son aracı + zamanı (stream-json `tool_use`); maddenin adım sayısı artar, adım notuna satır."""
    from . import yuva

    with yuva._KILIT:  # işçi nabzı başka iş parçacığından yazar (`isci_nabzi`)
        v = canli_oku(ayar)
        simdi = saat()
        s = v.get("surucu")
        eski = {k: x for k, x in s.items() if k != "etkinlik"} if isinstance(s, dict) else {"pid": os.getpid()}
        v["surucu"] = {**eski, "arac": arac, "arac_zaman": simdi, "ayrinti": ayrinti}
        m = v.get("madde")
        if isinstance(m, dict) and not m.get("kapandi"):
            m["adim"] = int(m.get("adim") or 0) + 1
            _adim_notu_ekle(ayar, f"- {_saat(simdi)} **{arac}**" + (f" · {ayrinti}" if ayrinti else ""))
        _canli_kaydet(ayar, v, simdi)


def canli_arac_bitti(ayar: Ayar, saat: Callable[[], float] = time.time, cikti: list[str] | None = None) -> None:
    """Sürücü: son aracın sonucu geldi (`arac_bitti`). Panel bununla "test çalışıyor, N dk" beklemesini kapatır."""
    from . import yuva

    with yuva._KILIT:
        v = canli_oku(ayar)
        s = v.get("surucu")
        if not isinstance(s, dict) or not s.get("arac"):
            return
        simdi = saat()
        s["arac_bitti"] = simdi
        s.pop("etkinlik", None)
        cikti_ekle(s, cikti or [])
        _canli_kaydet(ayar, v, simdi)


NABIZ_SN = 30  # işçi nabzı: süreç ağacına bu aralıkla bakılır


def canli_nabiz(ayar: Ayar, k: int | None = None, etkinlik: str = "", saat: Callable[[], float] = time.time) -> None:
    """Sürücü yaşıyor ve iş sürüyor: canlı kayıtta `nabiz` (+ işçinin o an ne yaptığı, `etkinlik`) tazelenir. Panel
    sessizliği son araç / nabızdan sayar; uzun test ya da bekleyiş "takılmış olabilir" görünmez (2026-12-10 kişi isteği:
    "uzun madde yapımında canlı koşu panelinde sessizlik olmasın"). Sürücü kaydı yoksa (sohbet, test) dokunulmaz."""
    from . import yuva

    with yuva._KILIT:
        v = canli_oku(ayar)
        s = v.get("surucu")
        if not isinstance(s, dict) or (s.get("pid") and int(s.get("pid") or 0) != os.getpid()):
            return
        hedef: object = s
        if k is not None:
            yv = v.get("yuvalar")
            hedef = yv.get(str(k)) if isinstance(yv, dict) else None
        if not isinstance(hedef, dict):
            return
        simdi = saat()
        hedef["nabiz"] = simdi
        if etkinlik:
            hedef["etkinlik"] = etkinlik[:160]
        else:
            hedef.pop("etkinlik", None)
        _canli_kaydet(ayar, v, simdi)


_YARDIMCI_SUREC = ("conhost.exe", "claude", "claude.exe", "node", "node.exe", "cmd.exe", "bash.exe", "sh.exe")


def isci_etkinligi(pid: int, onceki_cpu: float | None) -> tuple[bool, str, float | None]:
    """İşçi süreç ağacı çalışıyor mu: (etkin, ne yaptığı, ağacın CPU toplamı). Ağaçta komut (test, git, python) varsa
    ya da CPU harcanıyorsa etkin; ağaç boşta ve komutsuzsa model cevabı bekleniyor olabilir (etkin değil: gerçekten
    takılan işçi panelde yine "sessiz" görünür)."""
    from . import ajan_denetle

    agac = ajan_denetle.agac(ajan_denetle.surecler(), pid)
    if not agac:
        return False, "", None
    cpu = sum(c for x in agac if (c := ajan_denetle.cpu_sn(x[0])) is not None)
    komutlar = sorted({x[2] for x in agac[1:] if x[2].lower() not in _YARDIMCI_SUREC})
    harcadi = onceki_cpu is not None and cpu - onceki_cpu >= ajan_denetle.CPU_ESIK
    if komutlar:
        return True, "komut sürüyor: " + ", ".join(komutlar)[:120], cpu
    return harcadi, "model çalışıyor" if harcadi else "", cpu


def isci_nabzi(ayar: Ayar, pid: int, bitti: threading.Event, k: int | None = None, aralik: float = NABIZ_SN) -> None:
    """`claude_calistir`ın yan iş parçacığı: işçi bitene dek `aralik`ta bir ağaca bakar, etkinse nabız yazar."""
    onceki: float | None = None
    while not bitti.wait(aralik):
        try:
            etkin, ne, onceki = isci_etkinligi(pid, onceki)
            if etkin:
                canli_nabiz(ayar, k, ne)
        except Exception:  # noqa: BLE001,S112  gösterge: nabız yazılamasa da işçi aksamaz
            continue


def canli_bitir(ayar: Ayar, neden: str = "sürücü durdu", saat: Callable[[], float] = time.time) -> None:
    """Sürücü çıkarken: canlı dosya kalkar, adım notu gerçek nedenle kapanır (neden `kos_sur_bitti` olayında da)."""
    _adim_notu_kapat(ayar, neden, saat())
    with contextlib.suppress(OSError):
        canli_yolu(ayar).unlink()


def canli_bayat(ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None) -> str | None:
    """Dosya var ama güvenilmez mi: sürücü pid'i yaşamıyorsa ya da son güncelleme `[kos] oturum_sn`'den eskiyse neden
    metni; taze ya da dosya yoksa None."""
    v = canli_oku(ayar)
    if not v:
        return None
    s = v.get("surucu")
    if isinstance(s, dict):
        try:
            pid = int(s.get("pid") or 0)
        except (TypeError, ValueError):
            pid = 0
        if not (canli or yasiyor)(pid):
            return f"sürücü yaşamıyor (pid {pid})"
    sn = int(ayar.ham.get("kos", {}).get("oturum_sn", 3600))
    try:
        yas = saat() - float(v.get("guncelleme") or 0)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "güncelleme zamanı okunamadı"
    if yas > sn:
        return f"{int(yas)} sn güncellenmedi (sınır {sn} sn)"
    return None


def _sure(sn: float) -> str:
    sn = max(0, int(sn))
    return f"{sn // 60} dk" if sn >= 60 else f"{sn} sn"


def durum_satiri(ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None) -> str:
    """Claude Code `statusLine` için TEK satır (F-0008); ağ yok, yalnız yerel dosya.
    Taze canlı dosya: `kos ▶ KOD · yer model · süre · son araç`; sürücü kaydı var ama ölü / bayat: `kos ✖ durdu (neden)`;
    kayıt yoksa: `ad %yüzde · sıradaki KOD`."""
    v = canli_oku(ayar)
    simdi = saat()
    if v:
        neden = canli_bayat(ayar, saat, canli)
        if neden:
            if isinstance(v.get("surucu"), dict):
                return f"kos ✖ durdu ({neden})"
        else:
            m = v.get("madde")
            sv = v.get("surucu")
            s: dict[str, Any] = sv if isinstance(sv, dict) else {}
            if isinstance(m, dict):
                try:
                    sure = _sure(simdi - float(m.get("baslangic") or simdi))
                except (TypeError, ValueError):
                    sure = "?"
                parcalar = [f"kos ▶ {m.get('kod') or m.get('id')}", f"{m.get('yer') or '?'} {m.get('model') or ''}".strip(), sure]
                if s.get("arac"):
                    parcalar.append(str(s["arac"]))
                if m.get("odunc"):  # MOT-KOS-132
                    parcalar.append(f"ödünç iş: {m.get('kod') or m.get('id')}")
                return " · ".join(parcalar)
            y = _yuva_satirlari(ayar, saat)  # MOT-KOS-71b: paralel koşu, yuva başına parça
            oz = _yuva_ozeti(ayar)  # MOT-KOS-77a: kaç ajan, neden
            if y or oz:
                return "kos ▶ " + " | ".join([*([oz] if oz else []), *y])
            if s:
                return "kos ▶ sürücü canlı · madde arası"
    from .gorunum import sayilar
    from .sira import imlec

    h = Harita.yukle(ayar)
    n = sayilar(h)
    yuzde = 100 * n["biten"] // n["toplam"] if n["toplam"] else 0
    sonraki_m = imlec(h)
    return f"{ayar.ad} %{yuzde}" + (f" · sıradaki {sonraki_m.kod}" if sonraki_m else "")


def _harita_goreli(ayar: Ayar) -> str:
    try:
        return ayar.harita.relative_to(ayar.kok).as_posix().rstrip("/") + "/"
    except ValueError:
        return "\0"


def yazma_ihlali(ayar: Ayar, m: Madde, agacta: bool = False) -> list[str]:
    """Taban alındıktan sonra değişen, maddenin `dosyalar` listesi dışındaki dosyalar. Yeni test dosyası, motorun durum
    dosyaları (harita klasörü), editör klasörleri ve maddenin `x.py` dosyasının `test_x.py`si serbest. Taban ya da git yoksa
    boş."""
    from .sira import dosyalar

    izinli = [d.rstrip("/") for d in dosyalar(m)]
    grup = canli_oku(ayar).get("grup")
    if isinstance(grup, list) and m.id in grup:  # tek ajan birlikte yürütülen maddelerin hepsine yazar
        h = Harita.yukle(ayar)
        for g in grup:
            if g != m.id and g in h.maddeler:
                izinli += [d.rstrip("/") for d in dosyalar(h.madde(g))]
    taban = _taban_oku(ayar).get(m.id)
    simdi = _anlik(ayar)
    if taban is None or simdi is None or not izinli:
        return []
    harita = _harita_goreli(ayar)
    kendi_testi = {f"test_{Path(d).stem}.py" for d in izinli if d.endswith(".py")}  # x.py -> test_x.py da serbest
    ihlal = []
    for yol, ozet in sorted(simdi.items()):
        if taban.get(yol) == ozet or yol.startswith(harita) or any(s in f"/{yol}" for s in DENETIM_DISI):
            continue
        if any(yol == d or yol.startswith(d + "/") for d in izinli):
            continue
        ad = yol.rsplit("/", 1)[-1]
        if yol not in taban and ozet.startswith("?") and ad.startswith("test") and ad.endswith(".py"):
            continue  # yeni test dosyası
        if ad in kendi_testi:
            continue  # maddenin modülünün mevcut test dosyası
        ihlal.append(yol)
    if agacta:  # MOT-PRJ-14
        kayit = set(yazi_kaydi(ayar, m.id) or [])
        ihlal = [y for y in ihlal if y in kayit]
    return ihlal


GENISLEME_SINIRI = 8  # MOT-PRJ-14: bundan çok liste dışı dosya maddenin işi sayılmaz, kendiliğinden eklenmez


def _sinir_genislet(ayar: Ayar, m: Madde, ihlal: list[str]) -> list[str]:
    """MOT-KOS-91 (K-0234): yazma sınırı ihlali maddede bir kez otomatik genişletilir: liste dışı yazılan dosyalar
    `dosyalar::`a eklenir, `kos_genislet` olayı yazılır (dosya ipucu da bundan öğrenir). İkinci ihlal, korunan yol ya da
    maddenin dosya listesi hiç yoksa genişletilmez (eski davranış: TEKRAR, sonra sorun). MOT-PRJ-14: `GENISLEME_SINIRI`
    üstü toplu değişiklik ve (işçi yazı kaydı varsa) kayıtta olmayan dosya da genişletilmez. Dönüş: eklenen yollar."""
    from . import islem, olay
    from .sira import dosyalar, korunan_mu

    if not ihlal or not dosyalar(m) or any(korunan_mu(y, ayar.korunan) for y in ihlal):
        return []
    kayit = yazi_kaydi(ayar, m.id)
    if len(ihlal) > GENISLEME_SINIRI or (kayit is not None and not set(ihlal) <= set(kayit)):
        return []
    if any(k.get("olay") == "kos_genislet" and k.get("id") == m.id for k in olay.oku(ayar.durum_dizini)):
        return []
    islem._alan(ayar, m.id, "dosyalar", ", ".join([*dosyalar(m), *ihlal]))
    olay.yaz(ayar.durum_dizini, "kos_genislet", id=m.id, dosyalar=ihlal[:20])
    return ihlal


KISI_KAPILARI = ("kapı: kişi", "kapı: korunan yol")
ELLE_KAPI = "kapı: kişi (elle oturum)"  # sira.kapi(otomatik=True) metni


def askiya_al(ayar: Ayar) -> list[str]:
    """Koşu (sohbet de gece de) soruda durmaz: kişi / korunan yol / kişi kategorisi kapısında bekleyen hazır maddeler
    `[?]` olur (soru kişiye, sabah `yh sor bekleyen_sorular`). Yürüyen `[/]` madde korunur. Cevaplanmış (`karar::`)
    madde yeniden sorulmaz. Ekip kipinde kapı sorusunu yalnız ana makine yazar (2026-12-08: iki makine aynı maddeye ayrı
    S-/K- numaralı aynı soruyu yazıyor, laptop dalı not çakışmasıyla birleşmiyordu); üyede kapıdaki madde zaten seçilmez,
    soru ana dal üstünden gelir. Dönüş: askıya alınan kodlar."""
    from . import ekip_kos, islem
    from .sira import bekleme_nedeni, kapi
    from .suzgec import eksik_doldur, kapi_sorusu, soru_alanlari_yaz

    if ekip_kos.rol(ayar.kok) == "uye":
        return []
    h = Harita.yukle(ayar)
    adaylar = []  # yürüyen `[/]` madde aday olamaz (kutu " " şart): askıya yalnız o korunur, öbürleri alınır
    for m in h.maddeler.values():
        if m.kutu != " " or m.deger("karar") or bekleme_nedeni(h, m, otomatik=True, kapilar=False) is not None:
            continue
        neden = kapi(h, m, otomatik=True)
        if neden and neden.startswith(KISI_KAPILARI):
            adaylar.append((m.id, neden))
    kodlar = []
    for kimlik, neden in adaylar:
        m = Harita.yukle(ayar).madde(kimlik)
        soru, secenek, oneri = kapi_sorusu(m, neden)
        islem.sorun(ayar, kimlik, soru, "karar", belirti=f"gözetimsiz koşu {neden} nedeniyle atladı")
        soru_alanlari_yaz(ayar, kimlik, "", secenek, oneri)
        kodlar.append(m.kod)
    eksik_doldur(ayar)
    if kodlar:
        from . import olay

        olay.yaz(ayar.durum_dizini, "kos_askiya", maddeler=", ".join(kodlar))
    return kodlar


def sonraki(
    ayar: Ayar,
    baslat: bool = True,
    gozetimsiz: bool = False,
    saat: Callable[[], float] = time.time,
    baglam_denetle: bool = True,
    oturum: str = "",
    grupla: int = 1,
    zorla: bool = False,
) -> str:
    """Sıradaki maddenin paketi ya da `DUR <neden>`. `baslat` ise madde `[/]` olur. `gozetimsiz`: kişi / onay gereken hazır
    maddeler `[?]`'ye alınıp atlanır, zincir başka hazır maddeyle sürer; DUR yalnız hazır madde kalmayınca.
    `grupla` > 1: aynı alan + aynı kademe + küçük (boyut S / boş) + ayrık dosyalı hazır maddeler tek pakette (en çok
    GRUP_SINIRI); uygun eş yoksa çıktı tek paketle aynıdır."""
    from .eko import koordinator

    # P22: yeni iş başlatılırken puanı en yüksek düğüme bırakılır (başka çevrim içi düğüm yoksa bağlam kapalı)
    if _surucu_mu(ayar):  # MOT-HRT-48b: seçim sürerken panel "sıradaki seçiliyor" görür
        from . import yuva

        with yuva.asama(ayar, "secim", saat), koordinator.yerlestirme(ayar, baslat and not zorla):
            return _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla)
    with koordinator.yerlestirme(ayar, baslat and not zorla):
        p = _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla)
    # MOT-KOS-116: sohbet koşusu `DUR` ile biter; başka zincirin yürüyen notuna dokunulmaz
    if baslat and p.startswith("DUR") and (zorla or not baska_zincir(ayar, saat)):
        _surucusuz_not_kapat(ayar, p, saat)
    return p


def _engel_eki(neden: str) -> str:
    if "başka makinede" in neden:  # `--zorla` uzak sahipliği zaten geçmez; ekip_terk kendiliğinden bakar
        return " · o makinenin koşusu durduysa kendiliğinden geçilir"
    return " · sahibi kapandıysa: yh kos sonraki --zorla"


def _odunc_sec(ayar: Ayar, h: Harita, uzak: list[Any] | None, isaretle: bool) -> tuple[Harita, Madde | None]:
    """Kapsam dışından ödünç iş (MOT-KOS-132). `isaretle`: ağsız sürücünün ssh denetimi kapsam dışı maddelere de uygulanır."""
    from . import sahiplik
    from .sira import genis_kapsam, odunc_acik

    if not odunc_acik(h):
        return h, None
    if isaretle:
        with genis_kapsam():
            _ssh_elle_isaretle(ayar)
        h = Harita.yukle(ayar)
    return h, sahiplik.odunc_sec(ayar, h, uzak)


def _odunc_mu(ayar: Ayar, kimlik: str) -> bool:
    """Madde bu makinede ödünç seçildi mi (`kos_odunc`, yerel günlük); canlı kayda ve durum satırına yazılır."""
    from . import olay

    return any(k.get("olay") == "kos_odunc" and k.get("id") == kimlik for k in olay.oku(ayar.durum_dizini))


def _sonraki(
    ayar: Ayar,
    baslat: bool,
    gozetimsiz: bool,
    saat: Callable[[], float],
    baglam_denetle: bool,
    oturum: str,
    grupla: int,
    zorla: bool,
    ekip_deneme: int = 0,
) -> str:
    from . import islem
    from .sira import bekleme_nedeni, genis_kapsam, kapi

    odunc = False
    if not zorla and (baska := baska_zincir(ayar, saat)):
        return _dur(baska + " · sahibi kapandıysa: yh kos sonraki --zorla")
    if baslat and ekip_deneme == 0:  # MOT-EKP-3a: `uye` dal açacak; önceki iş commit'lenmiş olmalı
        from .ekip_kos import on_kosul

        if neden_t := on_kosul(ayar):
            return _dur(neden_t)
    from . import yedek_motor

    _motor_ad = str(ayar.ham.get("kos", {}).get("motor", "oto")).strip().lower() or "oto"
    if _motor_ad == "claude" and (dolu := limit_doldu(ayar, saat())) and not yedek_motor.yedek_motor(ayar):
        return limit_dur_metni(ayar, dolu)  # P04: yedek motor veya çoklu motor açıksa Claude limiti durdurmaz
    if baslat:  # P27: günlük bütçe dolduysa yeni iş başlamaz; kişiye günde tek soru (ayar yoksa hiçbir şey yapmaz)
        from .katman import butce_kapisi

        if butce := butce_kapisi(ayar):
            return _dur(butce)
    # sürücü: her madde yeni oturum, ana sohbetin bağlamı ilgisiz. Pencere bilinmiyorsa yüzde None: DEVRET yok (R-05)
    bag, bag_kaynak = baglam_durumu(ayar) if baglam_denetle else (None, "")
    if bag is not None and bag >= esik(ayar):
        return (
            f"DEVRET {baglam_metni(bag, bag_kaynak)} ≥ %{esik(ayar)}: yh kos devret (gece sürücüsü ayrı süreçte, "
            "her madde yeni oturum)"
        )
    from . import suzgec

    if baslat and gozetimsiz and not oturum:  # MOT-KOS-127: sürücünün işçisinde ağ yok
        _ssh_elle_isaretle(ayar)
    suzgec.olumsuz_cevap_uygula(ayar)  # MOT-KOS-40: son kişi cevabı olumsuzsa eski onayla alınmaz, yeniden sorulur
    if baslat:  # MOT-BEY-13: bekleyen kritik olmayan sorular her seçimde, modelsiz cevaplanır
        from . import vekil

        vekil.surucu_gecisi(ayar)
    askiya_al(ayar)  # MOT-KOS-35a: sohbet koşusu da kişi kapısında durmaz; `gozetimsiz` yalnız eski imza

    suzgec.onden_uygula(ayar)  # MOT-KOS-34b: ön cevaplı kişi kapıları süzgeçten CEVAP alır, madde beklemeye düşmez
    suzgec.kapi_cevabi_uygula(ayar)  # cevaplanmış kapı sorusu: onay cevabı `onay::` olur (eski takılı cevaplar da)
    h = Harita.yukle(ayar)
    from . import sorgu

    if kritik := sorgu.kritik_metni(ayar):  # MOT-SRG-1f: yanlış karar üstüne kod yazılmaz
        return _dur(f"sorgu: {kritik}")
    from . import ekip_kos, sahiplik

    if baslat and not zorla:  # P22: makine yuvası doluysa yeni iş başlamaz (bu oturumun süren işi sürer)
        from . import yuva

        if dolu_y := yuva.yuva_dolu(ayar, h):
            return _dur(dolu_y)
    uzak_s, ekip_rol = None, ekip_kos.rol(ayar.kok) if baslat else ""
    if ekip_rol:  # MOT-EKP-3a: fetch, kapanmışların sahipliği kalkar, seçim başka makinelerin sahipliğini sayar
        uzak_s, neden_e = ekip_kos.hazirla(ayar)
        if neden_e:
            return _dur(neden_e)
        if uzak_s:  # P22: nabzı kesik düğümün işi için devral önerisi (ya da `[ekip] hizli_devral`)
            from .eko import koordinator

            with contextlib.suppress(Exception):
                if koordinator.devral_onerisi(ayar, h, uzak_s):
                    uzak_s, _ = ekip_kos.hazirla(ayar)
    m, oturum_engeli = sahiplik.sec(ayar, h, otomatik=True, devral=zorla, uzak=uzak_s)  # EKL-KUR-3d
    if oturum_engeli and not zorla and sahiplik.kilitli_birak(ayar, h, saat=saat):  # koşu durmaz, kilitli iş soruya gider
        h = Harita.yukle(ayar)
        m, oturum_engeli = sahiplik.sec(ayar, h, otomatik=True, devral=zorla, uzak=uzak_s)
    if m is None:  # MOT-KOS-132: kapsamda alınabilir iş yok, başka alandan ödünç
        h, m = _odunc_sec(ayar, h, uzak_s, isaretle=baslat and gozetimsiz and not oturum)
        odunc = m is not None
        oturum_engeli = None if odunc else oturum_engeli
    faz_es = False
    if m is None and (m := sahiplik.faz_esnek_sec(ayar, h, uzak_s)) is not None:
        # 2026-12-11 (kişi: "bekleme olmasın"): alınabilir iş yok, sonraki fazdan bağımlılığı bitmiş iş (`bosta_faz_ac`)
        faz_es, oturum_engeli = True, None
    if oturum_engeli:
        if "başka makinede" in oturum_engeli:  # sıradaki tek uygun iş öbür makinede: neden ve kalanlar görünsün
            from . import engel_iz

            ozet = bekleme_ozeti(h)
            kor = engel_iz.metin(ayar)  # 2026-12-11: öbür makinenin dalı alınamıyorsa sebebi burada da görünsün
            return _dur(
                "bu makineye hazır iş yok: " + oturum_engeli + (f" · kalan: {ozet}" if ozet else "")
                + (f" · koruma: {kor}" if kor else "")
            )
        return _dur(oturum_engeli + _engel_eki(oturum_engeli))
    if m is None:
        soru = _bekleyen_soru(h)
        from .sira import dalda_mi, havuzda, kapsam

        dallar = kapsam(h)  # `[kos] yalniz`: kapsam bitince "plan bitti", dışındaki açık iş sayılmaz
        acik = sum(  # havuzdaki (henüz plana alınmamış) yaprak sayılmaz: 2026-12-08 "82 açık" derken gerçek 18'di
            1 for x in h.maddeler.values()
            if x.yaprak and h.etkin(x) not in BITMIS and dalda_mi(h, x, dallar) and not havuzda(h, x)
        )
        atlanan = _atlanan_sayi(h)
        if soru:
            return _dur(f"kişi: {soru} soru bekliyor · {atlanan} madde atlandı (yh sor bekleyen_sorular)")
        if not acik:
            from .sira import genis_kapsam, odunc_acik

            if odunc_acik(h):
                # 2026-12-10: laptop yalnız kendi kapsamı bittiği için "plan bitti" yazıyordu; kişi koşu bitti sandı.
                # Ödünç de bir şey bulamadı: bütün projede neyin beklendiği görünsün (sürücü uyanık bekler).
                with genis_kapsam():
                    ozet = bekleme_ozeti(h, hepsi=True)
                metin = "plan bitti (bu makinenin kapsamı); ödünç alınacak hazır iş yok"
                return _dur(metin + (f" · kalan: {ozet}" if ozet else ""))
            return _dur("plan bitti")
        from . import engel_iz

        ozet = bekleme_ozeti(h)
        kor = engel_iz.metin(ayar)
        return _dur(
            f"sırada hazır madde yok ({acik} açık yaprak kapı / bekleme arkasında)" + (f" · {ozet}" if ozet else "")
            + (f" · koruma: {kor}" if kor else "")
        )
    from .sira import faz_esnek

    with genis_kapsam(odunc), faz_esnek(faz_es):
        neden = kapi(h, m, otomatik=True) or bekleme_nedeni(h, m, otomatik=True)
    if neden and baslat and m.kutu == "/" and neden.startswith("bekliyor:"):
        # Bağımlılığı açıkken [/] kalmış madde sırayı kilitler (aynı alan tek [/]); geri bırak, yeniden seç.
        from . import olay

        islem._kutu(ayar, m.id, " ")
        olay.yaz(ayar.durum_dizini, "kos_geri_birakildi", id=m.id, neden=neden)
        h = Harita.yukle(ayar)
        m, oturum_engeli = sahiplik.sec(ayar, h, otomatik=True, devral=zorla, uzak=uzak_s)
        odunc = False
        if m is None:
            h, m = _odunc_sec(ayar, h, uzak_s, isaretle=gozetimsiz and not oturum)
            odunc = m is not None
            oturum_engeli = None if odunc else oturum_engeli
        if oturum_engeli:
            return _dur(oturum_engeli + _engel_eki(oturum_engeli))
        if m is None:
            return _dur("sırada hazır madde yok")
        with genis_kapsam(odunc):
            neden = kapi(h, m, otomatik=True) or bekleme_nedeni(h, m, otomatik=True)
    if ekip_rol == "uye" and ekip_kos.kapali_mi(ayar, m.id):
        # Ana dalda kapanmış ama yerel haritada açık: harita eski (2026-12-07). Eşitle, yeniden seç.
        if ekip_deneme + 1 >= ekip_kos.SECIM_DENEME:
            return _dur(f"ekip: {m.kod} {ekip_kos.ana_dal(ayar)} dalında kapalı, yerel harita eşitlenemedi")
        try:
            ekip_kos.uye_esitle(ayar)
        except YhHata as hata_s:
            return _dur(str(hata_s)[:240])
        return _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla, ekip_deneme + 1)
    if neden and baslat and m.kutu == "/" and ekip_deneme + 1 < ekip_kos.SECIM_DENEME:
        # 2026-12-07: `[/]` kalmış elle oturumlu madde her seçimde dönüp gece koşusunu DUR ile bitiriyor, alanını (ekipte
        # öbür makineyi de) kilitliyordu. Seçim kişinin canlı oturumundaki işi zaten atlar; buraya gelen sahipsiz ya da
        # bizimdir: geri bırak, sahipliği kaldır, sıra başka maddeyle sürsün. Madde elle oturuma kalır.
        # 2026-12-09: son evre maddesi de (işçi yeni madde açınca kapısı kapandı) aynı biçimde iki makineyi bekletti.
        # 2026-12-10 (kişi: "engelde durmasın"): kapısı kapalı her `[/]` madde (kişi onayı, faz kapısı, duraklatılan)
        # aynı yoldan bırakılır; kişi kapısındaki madde sonraki seçimde soruya (`[?]`) döner, koşu başka işle sürer.
        from . import olay

        islem._kutu(ayar, m.id, " ")
        olay.yaz(ayar.durum_dizini, "kos_geri_birakildi", id=m.id, neden=neden)
        if ekip_rol:
            from . import ekip

            with contextlib.suppress(YhHata):
                ekip.birak(ayar.kok, m.id)
        return _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla, ekip_deneme + 1)
    if neden:
        return _dur(f"{m.kod}: {neden}")
    if (yk := yedek_motor.karar(ayar, m, saat(), baslat)) is not None and not yk.yedek:
        return yedek_motor.dur_metni(ayar, m, yk, saat())  # P04: L/XL ya da uygun olmayan iş Claude limitini bekler
    if ekip_rol:  # MOT-EKP-3a: uzak sahiplik; başka makine önce davrandıysa yeniden seç
        from . import ekip

        try:
            ekip_kos.sahiplen(ayar, m.id, uzak_s or [])
        except ekip.SahipVar:
            if ekip_deneme + 1 >= ekip_kos.SECIM_DENEME:
                return _dur(f"ekip: {ekip_kos.SECIM_DENEME} seçimde de başka makine önce davrandı")
            return _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla, ekip_deneme + 1)
        except YhHata as hata_e:
            return _dur(f"ekip: {m.kod} sahiplenilemedi: {hata_e}"[:240])
        if ekip_rol == "uye":
            try:
                ekip_kos.dal_ac(ayar, m.id)
                dal_kaydet(ayar, saat)
            except YhHata as hata_d:
                with contextlib.suppress(YhHata):
                    ekip.birak(ayar.kok, m.id)
                return _dur(str(hata_d)[:240])
            h = Harita.yukle(ayar)  # dal değişti: harita o dalın notlarından
            m = h.madde(m.id)
    if odunc and baslat:
        from . import olay

        olay.yaz(ayar.durum_dizini, "kos_odunc", id=m.id, kod=m.kod)
    if faz_es and baslat:
        from . import olay

        olay.yaz(ayar.durum_dizini, "kos_faz_esnek", id=m.id, kod=m.kod, neden="bu makinede alınabilir iş yok")
    if denemeler(ayar, m.id) >= DENEME_SINIRI:
        tdurum, _ = teshis_durumu(ayar, m.id)
        if tdurum == "yapildi":
            # 2026-12-10 (kişi: "engelde durmasın"): teşhisi yapılmış ama yine seçilen madde makineyi DUR döngüsünde
            # kilitliyordu. Madde `[!]` olur (sorun açık), sıra başka maddeyle sürer.
            if not baslat or ekip_deneme + 1 >= ekip_kos.SECIM_DENEME:
                return _dur(f"{m.kod}: {DENEME_SINIRI} deneme kapanmadı (yh sorunlar)")
            from . import olay

            if m.kutu != "!":
                with contextlib.suppress(YhHata, OSError):
                    islem.sorun(
                        ayar, m.id, f"yh kos: {DENEME_SINIRI} deneme kapanmadı", "engel",
                        belirti="teşhis yapıldı, madde yine seçildi; koşu bu maddeyi atlayıp sürdü",
                    )
            olay.yaz(ayar.durum_dizini, "kos_engel_atla", id=m.id, neden=f"{DENEME_SINIRI} deneme kapanmadı, teşhis yapıldı")
            if ekip_rol:
                from . import ekip

                with contextlib.suppress(YhHata):
                    ekip.birak(ayar.kok, m.id)
            return _sonraki(ayar, baslat, gozetimsiz, saat, baglam_denetle, oturum, grupla, zorla, ekip_deneme + 1)
        if not tdurum:  # MOT-KOS-43: DUR yerine teşhis turu; aynı paketin yinelenmesi yeni olay yazmaz
            from . import olay

            olay.yaz(ayar.durum_dizini, "kos_teshis_paket", id=m.id)
            _teshis_tabani_al(ayar, m.id)
        model, efor, _ = _tekrar_kademe(ayar, h, m)
        if baslat:  # yalnız bakış (bekçi, --baslatma) canlı kayıt yazmaz: panel sahte "çalışıyor" göstermez
            canli_madde(ayar, m, model, efor, "bu sohbet" if oturum and oturum.lower() == model else "alt ajan", saat)
        return teshis_paketi(ayar, h, m, oturum)
    if nedeni := bol_nedeni(ayar, m):  # büyük yaprak önce bölünür; alt ajan yalnız alt madde yazar
        from . import olay

        olay.yaz(ayar.durum_dizini, "kos_bol", id=m.id, neden=nedeni)
        taban_al(ayar, m.id)
        model, efor = model_efor(efor_sec(ayar, h, m).kademe)
        if baslat:  # yalnız bakış (bekçi, --baslatma) canlı kayıt yazmaz: panel sahte "çalışıyor" göstermez
            canli_madde(ayar, m, model, efor, "bu sohbet" if oturum and oturum.lower() == model else "alt ajan", saat)
        return bol_paketi(ayar, h, m, nedeni, oturum)
    if baslat and (m.kutu == " " or sahiplik.devralinacak(ayar, h, m) is not None):
        with genis_kapsam(odunc), faz_esnek(faz_es):
            m = islem.basla(ayar, m.id, otomatik=True, devral=zorla and not odunc)
        h = Harita.yukle(ayar)
        m = h.madde(m.id)
    taban_al(ayar, m.id)
    e = efor_sec(ayar, h, m)
    model, efor = model_efor(e.kademe)
    ana = ana_oturum_gerekir(ayar, m) or (oturum and (kucuk_mu(ayar, m) or oturum.lower() == model))
    yer = "bu sohbet" if ana else "alt ajan"
    es = grup_esleri(ayar, h, m, min(grupla, GRUP_SINIRI) - 1) if grupla > 1 else []
    if baslat:  # yalnız bakış canlı kayıt yazmaz (MOT-HRT-38)
        canli_madde(ayar, m, model, efor, yer, saat)
        _canli_grup(ayar, [m.id, *[x.id for x in es]], saat)
    if not es:
        return paket(ayar, h, m, oturum)
    paketler = [paket(ayar, h, m, oturum)]
    for x in es:
        taban_al(ayar, x.id)
        h = Harita.yukle(ayar)
        paketler.append(paket(ayar, h, h.madde(x.id), oturum))
    kodlar = ", ".join([str(m.kod), *[str(x.kod) for x in es]])
    ust = f"GRUP {len(paketler)} paket: {kodlar} · tek alt ajan, sırayla; her biri ayrı `yh bitti` + `yh kos kaydet <ID>`"
    return ust + "\n\n" + "\n---\n".join(paketler)


GRUP_SINIRI = 3


def _canli_grup(ayar: Ayar, kimlikler: list[str], saat: Callable[[], float] = time.time) -> None:
    """Birlikte yürüyen maddeler: biri kapanırken öbürünün dosyaları yazma sınırı ihlali sayılmaz."""
    v = canli_oku(ayar)
    if kimlikler[1:] or v.get("grup"):
        v["grup"] = kimlikler if kimlikler[1:] else []
        _canli_kaydet(ayar, v, saat())


def grup_esleri(ayar: Ayar, h: Harita, m: Madde, en_cok: int) -> list[Madde]:
    """`m` ile tek ajana verilebilecek küçük maddeler: aynı alan, aynı kademe, boyut S / boş, ayrık `dosyalar`."""
    from .sira import bekleme_nedeni, dosyalar, kapi, sirala

    def kucuk(x: Madde) -> bool:
        return x.deger("boyut") in (None, "", "S") and bool(dosyalar(x)) and not ssh_gerekir(x)

    if en_cok < 1 or not kucuk(m) or bol_nedeni(ayar, m):
        return []
    kademe = efor_sec(ayar, h, m).kademe
    kullanilan = set(dosyalar(m))
    es: list[Madde] = []
    for x in sirala(h, otomatik=True):
        if len(es) >= en_cok:
            break
        if x.id == m.id or x.alan is not m.alan or not x.yaprak or x.kutu != " " or not kucuk(x):
            continue
        if kapi(h, x, otomatik=True) or bekleme_nedeni(h, x, otomatik=True) or denemeler(ayar, x.id) or bol_nedeni(ayar, x):
            continue
        if efor_sec(ayar, h, x).kademe != kademe or kullanilan & set(dosyalar(x)):
            continue
        kullanilan |= set(dosyalar(x))
        es.append(x)
    return es


OLCULEMEDI = "ölçülemedi"
OLCUM_ALANLARI = ("arac", "token", *(ad for ad, _ in BILESENLER), "model", "skill")  # skill: MOT-KOS-64a


def _depo_yolu(kok: Path, aday: str) -> str | None:
    """Aday yolu köke göreli `/` biçimine çevirir; depoda dosya değilse ya da kök dışındaysa None. `/c/...` (Git Bash) de."""
    if m := re.match(r"^/([A-Za-z])/(.*)$", aday):
        aday = f"{m.group(1)}:/{m.group(2)}"
    try:
        p = Path(aday)
        g = (p if p.is_absolute() else kok / p).resolve().relative_to(kok.resolve()).as_posix()
    except (OSError, ValueError):
        return None
    return g if g != "." and (kok / g).is_file() else None


def paket_isabeti(ayar: Ayar, m: Madde, adaylar: list[str], ek: list[str] | None = None) -> dict[str, object]:
    """Paketin önerdiği yollar (`dosyalar::`, klasör öneki dahil; `ek`: geçmiş isabetten öğrenilen, MOT-KOS-91) ile oturumda
    okunan depo dosyaları: ortak, eksik (okundu ama önerilmedi), okunmayan (önerildi ama okunmadı). Olaya yalnız sayılar ve
    en çok 5 eksik örnek yazılır."""
    from .sira import dosyalar

    okunan = sorted({y for a in adaylar if (y := _depo_yolu(ayar.kod_kok, a))})
    oneri = sorted({d.rstrip("/") for d in [*dosyalar(m), *(ek or [])] if d.strip().rstrip("/")})

    def kapsar(d: str, y: str) -> bool:
        return y == d or y.startswith(d + "/")

    eksik = [y for y in okunan if not any(kapsar(d, y) for d in oneri)]
    okunmayan = [d for d in oneri if not any(kapsar(d, y) for y in okunan)]
    return {
        "onerilen": len(oneri),
        "okunan": len(okunan),
        "ortak": len(okunan) - len(eksik),
        "eksik": len(eksik),
        "okunmayan": len(okunmayan),
        "eksik_ornek": eksik[:5],
    }


def alt_ajan_kullanim(
    ayar: Ayar, baslangic: float | None, oturum: str | None = None, ayrinti: bool = False
) -> dict[str, Any] | None:
    """Sohbet içi alt ajan: `<oturum>/subagents/*.jsonl` (başlangıçtan sonra yazılanlar). Oturum ya da dosya yoksa None."""
    from .devir import transcript_yolu

    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "") if oturum is None else oturum
    kayit = transcript_yolu(ayar, sid) if sid else None
    if kayit is None:
        return None
    try:
        dosyalar = [
            d
            for d in sorted((kayit.parent / kayit.stem / "subagents").glob("*.jsonl"))
            if baslangic is None or d.stat().st_mtime >= baslangic
        ]
    except OSError:
        return None
    if not dosyalar:
        return None

    def satirlar() -> Iterator[object]:
        for d in dosyalar:
            with contextlib.suppress(OSError):
                yield from _json_satirlari(d.read_text(encoding="utf-8", errors="replace"))

    return _kullanim_topla(satirlar(), ayrinti)


def _olcum_alani(kullanim: dict[str, Any] | None) -> dict[str, object]:
    if not kullanim or "arac" not in kullanim or "token" not in kullanim:
        return {"olcum": OLCULEMEDI}
    return {k: kullanim[k] for k in OLCUM_ALANLARI if k in kullanim}


def olcum_metni(o: dict[str, Any]) -> str:
    """Eski olay (yalnız `arac` + `token`) eski metni verir; bileşenli olayda döküm eklenir (MOT-VRM-2a)."""
    if "arac" not in o or "token" not in o:
        return OLCULEMEDI
    metin = f"{o['arac']} araç çağrısı · {o['token']} girdi token'ı"
    if "cikti" in o:
        metin += f" (yeni {o.get('girdi', 0)} · önbellek okuma {o.get('cache_okuma', 0)}"
        metin += f" · önbellek yazma {o.get('cache_yazma', 0)} · çıktı {o['cikti']}"
        metin += (f" · {o['model']}" if o.get("model") else "") + ")"
    return metin


def _bu_kademe(ayar: Ayar, h: Harita, m: Madde, onceki: int) -> str:
    """Bu denemenin kademesi: ilk deneme `efor_sec`, sonrakiler `_tekrar_kademe` (+1) ile aynı kural."""
    if onceki <= 0:
        return efor_sec(ayar, h, m).kademe
    model, efor, _ = _tekrar_kademe(ayar, h, m)
    return f"{model}-{efor}"


OZET_ALANLARI = ("girdi", "cache_okuma", "cache_yazma", "cikti", "token", "arac", "sure")
ESKI_GRUP = "kademe yok (eski olay)"


def _dagilim(degerler: list[float]) -> str:
    """`medyan (Q1–Q3)`; tek değerde yalnız o değer."""
    import statistics

    if len(degerler) < 2:
        return f"{int(degerler[0])}"
    q1, q2, q3 = statistics.quantiles(degerler, n=4, method="inclusive")
    return f"{int(q2)} ({int(q1)}–{int(q3)})"


def olcum_ozeti(ayar: Ayar, olaylar: list[dict[str, Any]] | None = None) -> str:
    """`yh kos olcum` (MOT-VRM-2c): ölçülmüş `kos_kaydet` / `kos_deneme` olayları kademe başına: sayı, sonuç dağılımı, bileşen
    medyanı ve IQR. Alanı olmayan olay o alanın hesabına girmez (eski olaylar yalnız `token` / `arac` ile sayılır). ≤ 3 KB."""
    from collections import Counter

    from . import olay

    kayit = olaylar if olaylar is not None else olay.oku(ayar.durum_dizini)
    gruplar: dict[str, list[dict[str, Any]]] = {}
    olculemedi = 0
    for k in kayit:
        if k.get("olay") not in ("kos_kaydet", "kos_deneme"):
            continue
        if "token" not in k:
            olculemedi += 1
            continue
        gruplar.setdefault(str(k.get("kademe") or ESKI_GRUP), []).append(k)
    if not gruplar:
        return f"ölçüm yok ({olculemedi} olay ölçülemedi)" if olculemedi else "ölçüm yok"
    satirlar = [f"ölçüm: {sum(map(len, gruplar.values()))} olay · {olculemedi} ölçülemedi · medyan (Q1–Q3)"]
    for ad in sorted(gruplar, key=lambda g: (g == ESKI_GRUP, g)):
        g = gruplar[ad]
        sonuc = Counter(str(k.get("sonuc") or ("kapanmadi" if k.get("olay") == "kos_deneme" else "?")) for k in g)
        satirlar.append(f"- {ad}: {len(g)} olay · " + ", ".join(f"{s} {n}" for s, n in sonuc.most_common()))
        parca = []
        for alan in OZET_ALANLARI:
            d = [float(k[alan]) for k in g if isinstance(k.get(alan), int | float)]
            if d:
                parca.append(f"{alan} {_dagilim(d)}" + (f" [n={len(d)}]" if len(d) != len(g) else ""))
        satirlar.append("  " + " · ".join(parca))
        modeller = Counter(str(k["model"]) for k in g if k.get("model"))
        if modeller:
            satirlar.append("  model: " + ", ".join(f"{m} {n}" for m, n in modeller.most_common(3)))
    from . import olcum as olcum_mod

    if sk := olcum_mod.skill_metni(olcum_mod.skill_sagligi(kayit)):  # MOT-KOS-64a
        satirlar.append(sk)
    metin = "\n".join(satirlar)
    b = metin.encode("utf-8")
    return metin if len(b) <= 3072 else b[:3068].decode("utf-8", errors="ignore") + " …"


def son_olcum(ayar: Ayar) -> tuple[str, dict[str, Any]] | None:
    """Son ölçülen (ya da ölçülemeyen) `kos_kaydet` / `kos_deneme` olayı: (madde kimliği, olay)."""
    from . import olay


    def bul(kayit: list[dict[str, Any]]) -> tuple[str, dict[str, Any]] | None:
        for k in reversed(kayit):
            if k.get("olay") in ("kos_kaydet", "kos_deneme") and ("arac" in k or "olcum" in k):
                return str(k.get("id", "")), k
        return None

    return olay.oku_son(ayar.durum_dizini, bul)


def _bolme_sonucu(ayar: Ayar, h: Harita, m: Madde, ozet: str, olcum: dict[str, object]) -> str | None:
    """Bölme paketinin sonucu (son `kos_bol` sonrası kayıt yok): alt madde yazıldıysa BÖLÜNDÜ, yazılmadıysa BÖLÜNMEDİ
    (deneme sayılmaz; sonraki paket maddenin kendisi). Bölme turu değilse None."""
    from . import olay

    bekleyen = False
    onceki = ""  # son bölme sonucu (bolundu / bolunmedi), arada başla ya da başka kayıt yoksa
    for k in olay.oku(ayar.durum_dizini):
        if k.get("id") != m.id:
            continue
        if k.get("olay") == "kos_bol":
            bekleyen, onceki = True, ""
        elif k.get("olay") == "kos_kaydet" and k.get("sonuc") in ("bolundu", "bolunmedi"):
            bekleyen, onceki = False, str(k.get("sonuc"))
        elif k.get("olay") in ("kos_kaydet", "kos_deneme", "basla"):
            bekleyen, onceki = False, ""
    if h.etkin(m) in BITMIS:
        return None
    if onceki:  # aynı bölme turunun ikinci kaydı (işçi + sürücü): yeniden yazılmaz, deneme sayılmaz (MOT-KOS-42)
        if onceki == "bolunmedi":
            return f"BÖLÜNMEDİ {m.kod}: zaten kaydedildi; sonraki paket maddenin kendisi"
        cocuklar = ", ".join(c.kod for c in h.maddeler.values() if c.ust is m)
        return f"BÖLÜNDÜ {m.kod} · alt maddeler: {cocuklar or '-'} (zaten kaydedildi)"
    if not bekleyen:
        return None
    ozet = " ".join(ozet.split())[:400]
    v = _taban_oku(ayar)
    if v.pop(m.id, None) is not None:
        _taban_yaz(ayar, v)
    if m.yaprak:
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="bolunmedi", ozet=ozet or None, **olcum)
        return f"BÖLÜNMEDİ {m.kod}: alt madde yazılmadı; sonraki paket maddenin kendisi"
    cocuklar = ", ".join(c.kod for c in h.maddeler.values() if c.ust is m)
    olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="bolundu", ozet=ozet or None, **olcum)
    return f"BÖLÜNDÜ {m.kod} · alt maddeler: {cocuklar or '-'}"


def _teshis_anahtari(kimlik: str) -> str:
    return f"{kimlik}#teshis"


def _teshis_tabani_al(ayar: Ayar, kimlik: str) -> None:
    """Teşhis turunun kendi tabanı: tur boyunca değişen dosya = işçi yazdı (teşhis kod yazmaz)."""
    a = _anlik(ayar)
    if a is None:
        return
    v = _taban_oku(ayar)
    v[_teshis_anahtari(kimlik)] = a
    _taban_yaz(ayar, v)


def _teshis_degisenleri(ayar: Ayar, kimlik: str) -> list[str]:
    """Teşhis tabanından beri değişen dosyalar (harita klasörü ve editör / durum dosyaları hariç); taban silinir."""
    v = _taban_oku(ayar)
    taban = v.pop(_teshis_anahtari(kimlik), None)
    if taban is None:
        return []
    _taban_yaz(ayar, v)
    simdi = _anlik(ayar)
    if simdi is None:
        return []
    harita = _harita_goreli(ayar)
    return [
        yol
        for yol, oz in sorted(simdi.items())
        if taban.get(yol) != oz and not yol.startswith(harita) and not any(s in f"/{yol}" for s in DENETIM_DISI)
    ]


def _bagla_hedefi(h: Harita, m: Madde, deger: str) -> Madde | None:
    """Teşhisin `bagla:` maddesi: var, açık, maddenin kendisi / soyu değil, döngü kurmaz. Uygun değilse None."""
    kimlik = deger.split()[0].strip("`.,;") if deger.split() else ""
    d = h.maddeler.get(kimlik.lower())
    if d is None or d is m or h.etkin(d) in BITMIS or d in h.atalar(m) or m in h.atalar(d):
        return None
    kenar = h.kenarlar()
    gorulen, yigin = {d.id}, [d.id]
    while yigin:
        x = yigin.pop()
        if x == m.id:
            return None
        for y in kenar.get(x, []):
            if y not in gorulen:
                gorulen.add(y)
                yigin.append(y)
    return d


_BIRLESMEDI_DESENI = re.compile(r"birleşme(?:di|miş|m[ei]ş|yen)|ana dal(?:da)? (?:henüz )?yok", re.IGNORECASE)
_KOD_DESENI = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)*-\d+[a-z]*\b")


def _bayat_dallar(ayar: Ayar, m: Madde, neden: str) -> list[str]:
    """EKO-KSF-34: neden "dal birleşmedi" diyor ama adı geçen işlerin dalı ana dalda eşdeğer yamayla duruyorsa o dallar.
    Adı geçen dallardan biri bile gerçekten birleşmemişse (ya da hiç dal yoksa) boş: engel gerçek sayılır. Madde başına
    bir kez: aynı teşhis yinelenirse olağan yol işler (döngü olmasın)."""
    from . import birlestir, is_agaci, is_birlestir, olay

    if not _BIRLESMEDI_DESENI.search(neden):
        return []
    if any(k.get("olay") == "kos_bayat_dal" and k.get("id") == m.id for k in olay.oku(ayar.durum_dizini)):
        return []
    kodlar = list(dict.fromkeys(_KOD_DESENI.findall(neden))) or [str(m.kod)]
    ana = birlestir.ana_dal(ayar) or "HEAD"
    var = ("rev-parse", "-q", "--verify")
    dallar = [d for d in map(is_agaci.dal, kodlar) if is_birlestir._g(ayar.kok, *var, f"refs/heads/{d}")[0] == 0]
    return dallar if dallar and all(is_birlestir.yama_esdeger(ayar.kok, ana, d) for d in dallar) else []


def _teshis_sonucu(ayar: Ayar, h: Harita, m: Madde, ozet: str, olcum: dict[str, object]) -> str:
    """Teşhis turunun sonucu (MOT-KOS-43): sınıf sorun kaydına yazılır, işlem motorca: kapı = kişiye soru ([?]),
    bağımlılık = bagla (çözüm o madde), büyük = bölmeye alınır, dış = dış bekleme, hata = P0 çözüm maddesi. Tanınmazsa
    ya da işçi dosya yazdıysa eski yol: engel sorunu + DUR."""
    from . import islem, olay
    from .suzgec import kapi_sorusu, soru_alanlari_yaz

    degisen = _teshis_degisenleri(ayar, m.id)
    v = _taban_oku(ayar)
    if v.pop(m.id, None) is not None:  # sonraki deneme taze tabanla başlar (çözüm maddesi araya girer)
        _taban_yaz(ayar, v)
    tek = " ".join(ozet.split())
    t = teshis_ayikla(tek)
    n = denemeler(ayar, m.id)
    gecmis = " | ".join(_deneme_ozetleri(ayar, m.id))[:300]

    def yaz(sinif: str | None, sonuc: str, **ek: object) -> None:
        olay.yaz(ayar.durum_dizini, "kos_teshis", id=m.id, sinif=sinif, sonuc=sonuc, ozet=tek[:300] or None, **ek, **olcum)

    engel = f"teşhis turu dosya yazdı ({', '.join(degisen[:5])})" if degisen else "" if t else "teşhis satırı tanınmadı"
    if engel:
        if m.kutu != "!":
            islem.sorun(
                ayar, m.id, f"yh kos: {n} deneme kapanmadı", "engel", belirti=f"{engel}. {tek[:200]} · denemeler: {gecmis}"
            )
        yaz(None, engel)
        return _dur(f"{m.kod}: {n} deneme kapanmadı, {engel}; sorun açıldı (yh sorunlar)")
    assert t is not None
    sinif, neden = t["sinif"], t["neden"] or "neden yazılmadı"
    if sinif in ("bagimlilik", "hata") and (bayat := _bayat_dallar(ayar, m, neden)):
        from . import ara

        yaz(sinif, "bayat_dal")
        olay.yaz(ayar.durum_dizini, "kos_bayat_dal", id=m.id, dallar=bayat)  # deneme sayacı sıfırlanır
        ad = ", ".join(bayat)
        ara.ekle(
            ayar, m.id, str(m.kod), f"engel sahte: {ad} bayat, yaması ana dalda eşdeğer (git cherry)",
            sirada="dalı birleşmemiş sayma, işi ana daldaki kodla sürdür",
        )
        return f"TEŞHİS {m.kod} sahte engel: {ad} yaması ana dalda · sorun açılmadı · zincir sürer"
    hedef = _bagla_hedefi(h, m, t.get("bagla", "")) if sinif == "bagimlilik" else None
    not_ = ""
    if (sinif == "bagimlilik" and hedef is None) or (sinif == "buyuk" and not m.yaprak):
        not_ = " (bağlanacak uygun açık madde yok)" if sinif == "bagimlilik" else " (yaprak değil)"
        sinif = "hata"  # işlem kurulamadı: çözüm maddesi her durumda bir yol açar
    ad = TESHIS_SINIFLARI[sinif]
    baslik = f"yh kos teşhis ({ad}): {neden}"[:120]
    belirti = f"teşhis: {ad}{not_} · {neden} · denemeler: {gecmis}"[:600]
    if sinif == "kapi":
        varsayilan, secenek, oneri = kapi_sorusu(m, f"kapı: kişi ({neden[:60]})")
        soru = t.get("soru") or varsayilan
        if t.get("secenek"):
            secenek = [x.strip() for x in t["secenek"].split("|") if x.strip()][:3] or secenek
            oneri = t.get("oneri") or secenek[0]
        r = islem.sorun(ayar, m.id, soru, "karar", belirti=belirti, sinif=sinif)
        soru_alanlari_yaz(ayar, m.id, "", secenek, oneri)
        yaz(sinif, "kisi", sorun=r["sorun"])
        return _dur(f"kişi: {m.kod} teşhis: kapı · {neden[:80]} (yh sor bekleyen_sorular)")
    if sinif == "bagimlilik":
        assert hedef is not None
        r = islem.sorun(ayar, m.id, baslik, "engel", cozum=hedef.id, belirti=belirti, sinif=sinif)
        yaz(sinif, "bagla", sorun=r["sorun"], bagla=hedef.id)
        return f"TEŞHİS {m.kod} bağımlılık: önce {hedef.kod} (sorun {r['sorun']}) · zincir sürer"
    if sinif == "buyuk":
        r = islem.sorun(ayar, m.id, baslik, "engel", belirti=belirti, sinif=sinif)
        islem.kapat(ayar, r["sorun"], not_="teşhis: büyük, madde bölmeye alındı")
        yaz(sinif, "bol", sorun=r["sorun"])
        return f"TEŞHİS {m.kod} büyük: bölmeye alındı (sorun {r['sorun']}) · sonraki paket bölme"
    if sinif == "dis":
        bekle = t.get("bekle") or neden
        r = islem.sorun(ayar, m.id, baslik, "dis", belirti=belirti, bekle=bekle[:120], sinif=sinif)
        yaz(sinif, "dis", sorun=r["sorun"])
        return f"TEŞHİS {m.kod} dış: bekliyor ({bekle[:80]}) · sorun {r['sorun']} · zincir sürer"
    r = islem.sorun(ayar, m.id, baslik, "engel", cozum="yeni", belirti=belirti, sinif="hata")
    yaz("hata", "cozum", sorun=r["sorun"], cozum=r.get("cozum"))
    return f"TEŞHİS {m.kod} hata: çözüm maddesi {r.get('cozum')} (P0, sorun {r['sorun']}){not_} · zincir sürer"


def toplam_token(olcum: dict[str, Any]) -> int | None:
    """Denemenin toplam token'ı: `token` (girdi + önbellek okuma + yazma) + `cikti`; ölçülemediyse None."""
    t = olcum.get("token")
    if not isinstance(t, int):
        return None
    c = olcum.get("cikti")
    return t + (c if isinstance(c, int) else 0)


def _maliyet_kaydet(ayar: Ayar, kimlik: str, olcum: dict[str, Any], canli: dict[str, Any], bas: object) -> None:
    """P27: ölçülen denemenin iş satırı (`maliyet.jsonl`). Ölçülemeyen deneme yazılmaz; aynı deneme (madde + başlangıç)
    ikinci kez kaydedilirse satır eklenmez. Kayıt hatası koşuyu bozmaz."""
    if not isinstance(olcum.get("token"), int):
        return
    from .katman import is_maliyeti_yaz

    model = str(olcum.get("model") or canli.get("model") or "")
    cikti = olcum.get("cikti")
    anahtar = f"{kimlik}:{bas}" if isinstance(bas, int | float) else ""
    with contextlib.suppress(Exception):
        is_maliyeti_yaz(
            ayar, model, kimlik, int(olcum["token"]), cikti if isinstance(cikti, int) else 0,
            float(olcum.get("sure") or 0), motor="claude", anahtar=anahtar,
        )


def kaydet(
    ayar: Ayar, kimlik: str, ozet: str = "", kullanim: dict[str, Any] | None = None, agacta: bool = False
) -> str:
    """`_kaydet` sonucu; deneme toplam token'ı `TOKEN_TAVANI`nı aştıysa sonuna ayrı satır UYARI (MOT-VRM-2d, K-0185:
    2,5 M'de uyar, durdurma yok). İlk satır ve `model: … · efor: …` biçimi değişmez: sürücü onu okur."""
    tavan: list[str] = []
    sonuc = _kaydet(ayar, kimlik, ozet, kullanim, tavan, agacta)
    from . import ekip_kos, yedek_motor

    try:  # P04: yedekte doğrulaması düşen madde claude_bekler olur, bir daha yedeğe gitmez
        tavan += yedek_motor.sonuc_isle(ayar, kimlik, sonuc)
    except Exception as e:  # noqa: BLE001  yedek kaydı kaydı bozmaz
        tavan.append(f"UYARI yedek motor kaydı işlenemedi: {e}"[:200])

    if not agacta and ekip_kos.rol(ayar.kok):  # MOT-EKP-3b: commit, dal itilir, PR; dönen madde sahipliği bırakır
        try:
            m = Harita.yukle(ayar).madde(kimlik)
            tavan += ekip_kos.kapat(ayar, m.id, str(m.kod), m.baslik, m.kutu)
        except Exception as e:  # noqa: BLE001  kapanış kaydı bozmaz
            tavan.append(f"UYARI ekip kapanışı olmadı: {e}"[:200])
    from . import olcum as olcum_mod

    try:  # MOT-KOS-64a: skill sağlığı eşiği aşıldıysa sorun + süzgeçli soru; hata kaydı bozmaz
        tavan += olcum_mod.skill_denetle(ayar)
        tavan += olcum_mod.uretim_oner(ayar)  # MOT-KOS-64b
    except Exception as e:  # noqa: BLE001
        tavan.append(f"UYARI skill sağlığı ölçülemedi: {e}"[:160])
    return sonuc + "".join(f"\n{u}" for u in tavan)


def _yetenek_kaydet(
    ayar: Ayar,
    m: Madde,
    canli: object,
    olcum: Mapping[str, Any],
    *,
    basarili: bool,
) -> None:
    """`yh kos` bitiş sonucunu ortak `yh_ajan.YetenekDefteri`'ne (EMA başarı defteri) kaydeder."""
    with contextlib.suppress(Exception):
        from yh_ajan import AjanIstegi, YetenekDefteri, YonlendirmePolitikasi, gorev_profili_cikar

        from . import yedek_motor

        canli_d = canli if isinstance(canli, dict) and canli.get("id") == m.id else {}
        yedek_k = yedek_motor._oku(ayar).get("maddeler", {}).get(m.id)
        yedek_d = yedek_k if isinstance(yedek_k, dict) else {}
        motor_ad = str(canli_d.get("motor") or yedek_d.get("motor") or "").strip().lower()
        if not motor_ad:
            return
        model_ad = str(
            canli_d.get("model")
            or yedek_d.get("model")
            or olcum.get("model")
            or ""
        ).strip()
        profil = gorev_profili_cikar(
            AjanIstegi(
                istem=f"görev: {m.baslik}\nkod: {m.kod}",
                calisma_dizini=ayar.kod_kok,
                boyut=str(m.deger("boyut") or "M"),
                yerel_siniflandirici=False,
            ),
            YonlendirmePolitikasi(yerel_siniflandirici=False),
        )
        YetenekDefteri().sonuc_kaydet(
            motor_ad,
            model_ad,
            profil.is_turu,
            basarili=basarili,
            sure_sn=float(olcum.get("sure") or 0.0),
        )


def _kaydet(
    ayar: Ayar, kimlik: str, ozet: str, kullanim: dict[str, Any] | None, tavan: list[str], agacta: bool = False
) -> str:
    """Alt ajanın işini doğrular: madde kanıtla kapandıysa TAMAM. Değilse deneme sayılır (efor sonraki denemede +1,
    `devir.efor_sec`); ikinci başarısızlıkta TEŞHİS: sonraki paket teşhis turu, sonucu `_teshis_sonucu` işler (MOT-KOS-43).
    Teşhis bu sorun döngüsünde yapıldıysa engel sorunu açılır ve DUR. Soru açıldıysa ([?]) DUR.
    MOT-VRM-2a: olaya ölçümün yanında bu denemenin kademesi, sırası ve süresi (sn, canlı kayıttan) yazılır.
    MOT-VRM-2d: toplam token tavanı aştıysa olaya `tavan` alanı, `tavan` listesine uyarı satırı.
    `agacta` (MOT-PRJ-14): iş kendi iş ağacında yürüdü; ana kökteki fark başkasınındır, sınır denetimine yalnız işçi
    yazı kaydındaki dosyalar girer."""
    from . import islem, olay

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    canli = canli_oku(ayar).get("madde")
    bas = canli.get("baslangic") if isinstance(canli, dict) and canli.get("id") == m.id else None
    if kullanim is None:  # sürücü kendi ölçümünü verir; sohbet içi alt ajan kaydı subagents/*.jsonl'den
        kullanim = alt_ajan_kullanim(ayar, float(bas) if isinstance(bas, int | float) else None, ayrinti=True)
    olcum = _olcum_alani(kullanim)
    onceki = denemeler(ayar, m.id)
    olcum.update(kademe=_bu_kademe(ayar, h, m, onceki), deneme=onceki + 1)
    if kullanim and isinstance(kullanim.get("okunan"), list):  # MOT-VRM-2b: paket isabeti
        from . import dosya_ogren

        olcum["isabet"] = paket_isabeti(ayar, m, [str(x) for x in kullanim["okunan"]], dosya_ogren.ogren(ayar, h, m))
    if isinstance(bas, int | float):
        olcum["sure"] = max(0, round(time.time() - float(bas)))
    _maliyet_kaydet(ayar, m.id, olcum, canli if isinstance(canli, dict) else {}, bas)
    if (toplam := toplam_token(olcum)) is not None and toplam > TOKEN_TAVANI:
        olcum["tavan"] = TOKEN_TAVANI
        tavan.append(
            f"UYARI {m.kod}: bu deneme {f'{toplam / 1e6:.1f}'.replace('.', ',')} M token, tavan "
            f"{f'{TOKEN_TAVANI / 1e6:.1f}'.replace('.', ',')} M (K-0185; durdurulmadı)"
        )
    ozet, bayrak, bayrak_notu = bayrak_ayir(ozet)  # MOT-KOS-63a: bayrak olay günlüğüne, özet temiz kalır
    if bayrak:
        olcum["bayrak"] = bayrak
        if bayrak_notu:
            olcum["bayrak_not"] = bayrak_notu
    canli_temizle(ayar, kod=m.kod)
    bolme = _bolme_sonucu(ayar, h, m, ozet, olcum)
    if bolme:
        return bolme
    tdurum, tson = teshis_durumu(ayar, m.id)
    # aynı teşhis turunun ikinci kaydı (işçi + sürücü): yeniden işlenmez. Sahte engelden sonra (`tdurum` boş) yalnız
    # teşhis satırı yinelenmiş sayılır; sonraki denemenin kaydı sayaca girer (EKO-KSF-34)
    if tson and h.etkin(m) not in BITMIS and (tdurum or teshis_ayikla(" ".join(ozet.split()))):
        return f"TEŞHİS {m.kod}: zaten kaydedildi (yh sorunlar)"
    if tdurum == "bekliyor":
        if h.etkin(m) not in BITMIS and m.kutu != "?":
            return _teshis_sonucu(ayar, h, m, ozet, olcum)
        v = _taban_oku(ayar)  # işçi teşhis yerine kapattı / soru açtı: teşhis tabanı artık gereksiz
        if v.pop(_teshis_anahtari(m.id), None) is not None:
            _taban_yaz(ayar, v)
    ozet = " ".join(ozet.split())[:OZET_SINIRI]
    durum = h.etkin(m)
    if durum not in ("x", "-"):
        from . import ara

        with contextlib.suppress(Exception):  # MOT-KOS-52b: sürücü değişen dosyaları ara kayda mekanik yazar
            ara.mekanik(ayar, m.id, m.kod, yazi_kaydi(ayar, m.id) or [])
    ihlal = yazma_ihlali(ayar, m, agacta) if durum in ("x", "/", " ") else []
    if ihlal and (genis := _sinir_genislet(ayar, m, ihlal)):  # MOT-KOS-91 (K-0234): bir kez genişlet, yeniden denetle
        ozet = f"yazma sınırı genişletildi: {', '.join(genis[:8])}. {ozet}".strip()[:OZET_SINIRI * 2]
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        ihlal = yazma_ihlali(ayar, m, agacta)
    if not ihlal and durum in ("x", "-"):
        v = _taban_oku(ayar)
        if v.pop(m.id, None) is not None:
            _taban_yaz(ayar, v)
        yazi_kaydi(ayar, m.id, sil=True)
    if ihlal:
        dis = ", ".join(ihlal[:8]) + (f" (+{len(ihlal) - 8})" if len(ihlal) > 8 else "")
        ozet = f"yazma sınırı aşıldı, maddenin dosyaları dışında: {dis}. {ozet}".strip()[:OZET_SINIRI * 2]
        olay.yaz(ayar.durum_dizini, "kos_deneme", id=m.id, sonuc="yazma_siniri", ozet=ozet, **olcum)
        _yetenek_kaydet(ayar, m, canli, olcum, basarili=False)
        n = denemeler(ayar, m.id)
        if n < DENEME_SINIRI:
            model, efor, devam = _tekrar_kademe(ayar, h, m)
            return f"TEKRAR {m.kod} ({n}. deneme: yazma sınırı aşıldı: {dis}) · model: {model} · efor: {efor} · devam: {devam}"
        if m.kutu != "!":
            islem.sorun(ayar, m.id, f"yh kos: yazma sınırı aşıldı ({dis})", "engel", belirti=ozet)
        return _dur(f"{m.kod}: yazma sınırı aşıldı ({dis}), sorun açıldı (yh sorunlar)")
    if durum in ("x", "-"):
        from . import ara

        ara.sil(ayar, m.id)  # MOT-KOS-52a: TAMAM kayıtta ara kayıt silinir (döndü / duraklat tutar)
    if durum == "x":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="tamam", ozet=ozet or None, **olcum)
        _yetenek_kaydet(ayar, m, canli, olcum, basarili=True)
        ek = ""
        if bayrak:  # MOT-AG-2c: bulgu bayrağı sınanmış kilometreyi bütünsel yeniden sınamaya alır
            from .kmkapi import bayrak_sinamasi

            with contextlib.suppress(Exception):
                ek = bayrak_sinamasi(ayar, m.id, bayrak)
        return f"TAMAM {m.kod} · kanıt: {str(m.deger('kanit') or '-')[:160]}" + (f"\n{ek}" if ek else "")
    if durum == "-":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="iptal", ozet=ozet or None, **olcum)
        return f"TAMAM {m.kod} iptal: {m.deger('iptal') or '-'}"
    if m.kutu == "?":
        v = _taban_oku(ayar)
        if v.pop(m.id, None) is not None:  # cevap günler sürebilir: aradaki başka iş sonraki denemede ihlal sayılmasın
            _taban_yaz(ayar, v)
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="soru", ozet=ozet or None, **olcum)
        return _dur(f"kişi: {m.kod} soru bekliyor (yh sor bekleyen_sorular)")
    olay.yaz(ayar.durum_dizini, "kos_deneme", id=m.id, sonuc="kapanmadi", ozet=ozet or None, **olcum)
    _yetenek_kaydet(ayar, m, canli, olcum, basarili=False)
    n = denemeler(ayar, m.id)
    if n < DENEME_SINIRI:
        model, efor, devam = _tekrar_kademe(ayar, h, m)
        return f"TEKRAR {m.kod} ({n}. deneme kapanmadı) · model: {model} · efor: {efor} · devam: {devam}"
    if not tdurum and m.kutu != "!":  # MOT-KOS-43: DUR yerine teşhis turu (işçi kod yazmaz, nedeni sınıflar)
        return f"TEŞHİS {m.kod}: {n} deneme kapanmadı · sonraki paket teşhis (kod yazılmaz; sınıfa göre işlem motorca)"
    if m.kutu != "!":
        islem.sorun(
            ayar,
            m.id,
            f"yh kos: {n} deneme kapanmadı",
            "engel",
            belirti=ozet or "alt ajan maddeyi kapatamadı",
        )
    return _dur(f"{m.kod}: {n} deneme kapanmadı, sorun açıldı (yh sorunlar)")


def _yuva_satirlari(ayar: Ayar, saat: Callable[[], float]) -> list[str]:
    from . import yuva

    return yuva.satirlar(ayar, saat)


def _yuva_ozeti(ayar: Ayar) -> str:
    from . import yuva

    return yuva.ozet(ayar)


def canli_metni(ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None) -> str:
    """`kos_canli.json`dan (durum satırıyla AYNI dosya) sürücü canlı mı, şu anki madde, süre; kayıt yoksa boş."""
    v = canli_oku(ayar)
    if not v:
        return ""
    neden = canli_bayat(ayar, saat, canli)
    if neden:
        return f"sürücü durdu ({neden})" if isinstance(v.get("surucu"), dict) else f"canlı kayıt bayat ({neden})"
    s = v.get("surucu")
    m = v.get("madde")
    durum = "sürücü canlı" if isinstance(s, dict) else "canlı kayıt"
    from . import yuva

    asamalar = "".join(f" · {a}" for a in yuva.asama_satirlari(ayar, saat()))
    if not isinstance(m, dict):
        if y := _yuva_satirlari(ayar, saat):
            return durum + f" · {len(y)} yuva" + asamalar
        if b := v.get("bekliyor"):  # MOT-KOS-128a: sürekli koşu boşta bekliyor, kapanmadı
            return durum + f" · bekliyor ({str(b)[:120]}), 5 dk'da bir yeniden bakar" + asamalar
        return durum + (asamalar or " · madde arası")
    try:
        sure = _sure(saat() - float(m.get("baslangic") or saat()))
    except (TypeError, ValueError):
        sure = "?"
    odunc = f" · ödünç iş: {m.get('kod') or m.get('id')}" if m.get("odunc") else ""  # MOT-KOS-132
    motor_ek = f" · motor {m.get('motor')}" if m.get("motor") else ""
    neden_ek = f" ({m.get('secim_neden')})" if m.get("secim_neden") else ""
    return f"{durum} · madde {m.get('kod') or m.get('id')} · {sure}{motor_ek}{neden_ek}{odunc}{asamalar}"


ACIKLAMA_BASI = re.compile(r"^\s*durum:\s*bitti\s*[·:;,—–-]*\s*", re.I)


BAYRAK_RE = re.compile(r"\s*[·;,—–-]*\s*bayrak:\s*(bulgu|uyum)(?!\w)[\s:·;,—–-]*(.*)$", re.I | re.S)
BAYRAK_NOT_SINIRI = 80


def bayrak_ayir(ozet: str) -> tuple[str, str, str]:
    """MOT-KOS-63a (F-0044): çıkış satırındaki isteğe bağlı `bayrak: bulgu|uyum <not>` (not en çok 80 karakter).
    (bayraksız özet, bayrak, not); bayrak yoksa özet aynen, öteki ikisi boş. Eski satır biçimi değişmez."""
    e = BAYRAK_RE.search(ozet or "")
    if not e:
        return ozet, "", ""
    return ozet[: e.start()].rstrip(), e.group(1).lower(), " ".join(e.group(2).split())[:BAYRAK_NOT_SINIRI]


def aciklama(ozet: str) -> str:
    """İşçinin `durum: bitti · <açıklama>` satırından açıklama (MOT-KOS-38); yalnız `durum: bitti` ise boş."""
    return ACIKLAMA_BASI.sub("", ozet or "", count=1).strip()


def biten_aciklamalari(h: Harita, kayit: list[dict[str, Any]]) -> list[str]:
    """Kayıt dilimindeki her TAMAM madde için `KOD: açıklama` (açıklama yoksa maddenin `sade`i, o da yoksa başlığı)."""
    st: list[str] = []
    for k in kayit:
        if k.get("olay") != "kos_kaydet" or k.get("sonuc") != "tamam":
            continue
        m = h.maddeler.get(str(k.get("id")))
        kod = m.kod if m else str(k.get("id"))
        metin = aciklama(str(k.get("ozet") or "")) or (m and (m.deger("sade") or m.baslik)) or "-"
        st.append(f"{kod}: {' '.join(str(metin).split())[:OZET_SINIRI]}")
    return st


def kurulum_uyarilari(ayar: Ayar) -> list[str]:
    """MOT-HRT-36a: yh kurulumu eksik / eski hesaplar (`[kos] hesaplar`, yoksa girişli tüm `~/.claude*`). Kurulum yoksa boş."""
    depo = Path(__file__).resolve().parents[2]
    if not (depo / "kur_kullanici.py").is_file():
        return []
    uygun, _ = hesap_dizinleri(ayar)
    sys.path.insert(0, str(depo))
    try:
        import kur_kullanici

        return kur_kullanici.hesap_uyarilari(depo, uygun or None)
    finally:
        sys.path.remove(str(depo))


_ESKI_KURULUM = re.compile(r"hesapta yh eksik / eski \((.+?)\): ")


def kurulum_tazele(ayar: Ayar) -> list[str]:
    """MOT-KOS-128b (kişi isteği 2026-12-07): eski / eksik yh kurulumu olan her hesapta `kur_kullanici --guncelle`
    (ayrı süreç, soru sormaz). Sürücü her seçimden sonra çağırır; iki makinede de kendi hesapları güncellenir, öbür
    makineden çekilen kod da kapsanır. Hiç kurulmamış hesaba kurmaz. `[kos] kurulum_tazele = false` kapatır.
    Dönüş: hesap başına sonuç satırı; bir şey yapıldıysa `kurulum_tazele` olayı."""
    from . import olay, surum

    if ayar.ham.get("kos", {}).get("kurulum_tazele", True) is False:
        return []
    depo = Path(__file__).resolve().parents[2]
    satirlar: list[str] = []
    for u in kurulum_uyarilari(ayar):
        m = _ESKI_KURULUM.match(u)
        if m is None:
            continue
        adim = surum._kullanici_adimi(depo, Path(m.group(1)))
        satirlar.append(f"{adim['durum']}: {adim['ayrinti']}"[:200])
    if satirlar:
        olay.yaz(ayar.durum_dizini, "kurulum_tazele", satirlar=satirlar)
    return satirlar


def durum_metni(ayar: Ayar, saat: Callable[[], float] = time.time, canli: Callable[[int], bool] | None = None) -> str:
    from .sira import imlec

    h = Harita.yukle(ayar)
    bag, bag_kaynak = baglam_durumu(ayar)
    m = imlec(h, otomatik=True)
    ana = (
        f"kos · {baglam_metni(bag, bag_kaynak)} (eşik %{esik(ayar)}) · "
        f"bekleyen soru {_bekleyen_soru(h)} · sıradaki {m.kod if m else '-'}"
        + (f" · {cm}" if (cm := canli_metni(ayar, saat, canli)) else "")
        + (f" · son çıkış: {son_cikis(ayar)}" if son_cikis(ayar) else "")
        + (
            f" · son ölçüm {h.maddeler[so[0]].kod if so[0] in h.maddeler else so[0]}: {olcum_metni(so[1])}"
            if (so := son_olcum(ayar))
            else ""
        )
    )
    from . import olay
    from .yapilanlar import aralik, bayrakli

    son_kayit = aralik(olay.oku(ayar.durum_dizini), tum=False)
    biten = biten_aciklamalari(h, son_kayit)
    bayraklar = [f"bayrak {b}" for b in bayrakli(h, son_kayit)]  # MOT-KOS-63b
    cs = istek.cozumsuz_satiri(h)
    limitler = [f"limit {x}" for x in limit_satirlari(ayar, saat())]
    sonu = sonu_bolumleri(sonu_ozeti(ayar, h=h))  # MOT-KOS-48c
    try:  # F-0005: kurulu komut / skill depodakinden eskiyse koşu eski sözleşmeyle sürer; kişi görsün
        kurulum = [f"kurulum {u}" for u in kurulum_uyarilari(ayar)]
    except (OSError, ImportError):
        kurulum = []
    yuvalar = _yuva_satirlari(ayar, saat) if not canli_bayat(ayar, saat, canli) else []  # MOT-KOS-71b
    if yuvalar and (oz := _yuva_ozeti(ayar)):  # MOT-KOS-77a
        yuvalar = [f"ajan {oz}", *yuvalar]
    tam = [t] if (t := tam_takim_satiri(ayar)) else []  # MOT-KOS-92
    from . import denetci

    try:  # MOT-KOS-93d: denetleyicinin bu koşudaki işi
        dnt = [d] if (d := denetci.rapor_satiri(ayar)) else []
    except (OSError, ValueError):
        dnt = []
    from . import engel_iz

    koruma = [f"koruma {k}"] if (k := engel_iz.metin(ayar)) else []  # 2026-12-11: sessiz korumanın sebebi
    satirlar = [
        ana, *koruma, *yuvalar, *dnt, *tam, *limitler, *kurulum, *([f"sorun {cs}"] if cs else []),
        *(f"biten {b}" for b in biten[-10:]), *bayraklar, *sonu,
    ]
    return "\n".join(satirlar)


LIMIT_DESENI = re.compile(r"hit your limit|usage limit|rate limit|limit reached|limit_reached|too many requests", re.I)
SOZLESME = (
    "## Alt ajan sözleşmesi\n\n"
    "- Giriş: paket. Bütün planı okuma; gerekirse yalnız `yh goster <ID>` / `yh kaynak <ID>`.\n"
    "- İş: maddeyi yap, testini yaz / çalıştır (paketteki `test` satırı: etkilenen testler; tam takımı koşma, sürücü "
    'koşar), kanıtla kapat: `yh bitti <ID> --kanit "…"`. Kanıt uydurulmaz.\n'
    "- Yasak: commit, push, ağ, paket kurulumu, korunan yollar, maddenin dosyaları dışına yazma, başka ajan başlatma, "
    'kişiye soru (gerekirse `yh sor --kisiye "<soru>" --dugum <ID> --secenek "<A>" --secenek "<B>" [--secenek "<C>"] '
    '--oneri "<A>"`; `OTONOM` / `CEVAP` gelirse durma, o cevapla sür; yalnız `SOR` gelirse dur. Vekil kuralı: '
    "`beyin.md`; seçenekler bu sorunun gerçek cevapları, kalıp \"Şimdi yap / Bekle\" değil; kişi kendi "
    "cevabını ayrıca yazabilir).\n"
    "- Git: `git stash` (list / show dışında), `git checkout -- …`, `git restore`, `git reset --hard`, `git clean -f` "
    "yasak: ağaç paylaşılır, başka işi siler (K-0141). Önceden var olan test hatası için `yh kos onceki-test`.\n"
    "- İş ağacı (paralel koşu, `[kos] paralel` > 1): kökte `.yh-yuva` işareti varsa kendi git iş ağacındasın (`.yh-is/<kod>`, "
    "dal `yh/is/<KOD>`); yalnız orada yaz, ana köke ve öteki iş ağaçlarına dokunma. Commit sürücünün işidir, sen etme; sürücü "
    "birleştirir. Harita komutları (`yh bitti`, `yh ara` …) kasaya ana kökten yazar, aynen çalıştır.\n"
    "- Önceki iz: pakette `önceki iz` varsa önce doğrula; iş zaten yapılmışsa yeniden yazma, testle kanıtla kapat.\n"
    "- Ara kayıt: pakette `ara kayıt` satırı varsa o işi yeniden yapma, `sırada:` adımından sür. Her anlamlı adımdan sonra "
    '`yh ara <KOD> "<yapılan>" --sirada "<sıradaki>"` de (dosya + test sonucu kısaca).\n'
    '- Yeni iş: `yh ekle <alan> "başlık" --bulundu <ID> --sade "<düz cümle>" --dosyalar "<yol,yol>"` '
    "(dosya listesi ver; vermezsen yalnız tahmin çıkar).\n"
    "- Güvenlik açığı (MOT-BAS-37c): yolda görülen açık, maddeyle ilgisiz olsa da, geçilmez, hemen kaydedilir: "
    '`yh sorun <ID> --tur guvenlik --ciddiyet kritik|yuksek|orta|dusuk --baslik "…" --belirti "<yer: nasıl>"`. '
    "Gizli değer (anahtar, parola) kayda yazılmaz. Öteki ciddiyetler yalnız kayıt, iş sürer; `kritik` maddeyi "
    "durdurur: kapatma, `durum: kapanmadı` + açığın adı.\n"
    "- Okuma: fikir / alan notu cat edilmez (`yh goster`); önce `grep -n`, sonra en çok 60 satır `sed`; "
    "300 satırdan büyük dosya bütün okunmaz; test çıktısı `-q | tail -20`.\n"
    "- Çıkış TEK satır: `durum: bitti | kapanmadı | soru` + gerekiyorsa en çok 100 karakter neden / engel; plan varsayımını "
    "değiştiren bulgu ya da başka işi etkileyen değişiklik varsa sona `· bayrak: bulgu|uyum <en çok 80 karakter not>`. "
    "Kanıt `yh bitti`de, dosyalar yazma sınırı denetiminde: çıkışa yazılmaz.\n"
    "- Bitince açıklama: `durum: bitti · <ne yapıldı, ne kazandırdı>`; düz Türkçe, kod bilmeyen anlar, en çok 140 karakter, "
    "madde kodu / dosya yolu / fonksiyon adı yok."
)


def claude_komutu(ayar: Ayar) -> list[str]:
    """`YH_CLAUDE` ortam değişkeni > `[kos] claude` ayarı > `claude` (ayrıştırma sağlayıcıda)."""
    return _claude_komutu(None, str(ayar.ham.get("kos", {}).get("claude", "claude")))


def hesap_dizinleri(ayar: Ayar) -> tuple[list[Path], list[str]]:
    """`[kos] hesaplar` (config dizin listesi): kullanılabilir olanlar sırayla + atlananlar için uyarılar.
    Dizin ya da içinde `.credentials.json` yoksa hesap atlanır. Ayar yoksa boş (tek hesap: bugünkü davranış)."""
    ham = ayar.ham.get("kos", {}).get("hesaplar")
    if not isinstance(ham, list):
        return [], []
    uygun: list[Path] = []
    uyari: list[str] = []
    for g in ham:
        d = Path(str(g)).expanduser()
        if not d.is_dir():
            uyari.append(f"hesap atlandı (dizin yok): {d}")
        elif not (d / ".credentials.json").is_file():
            uyari.append(f"hesap atlandı (.credentials.json yok): {d}")
        else:
            uygun.append(d)
    return uygun, uyari


def hesap_sec(ayar: Ayar) -> Path | None:
    """Alt oturumun `CLAUDE_CONFIG_DIR`i: listedeki ilk kullanılabilir hesap; liste yoksa ya da hiçbiri uygun değilse None
    (None = claude kendi varsayılanıyla, bugünkü gibi). Atlanan hesaplar stderr'e uyarı yazar."""
    uygun, uyari = hesap_dizinleri(ayar)
    for u in uyari:
        print(f"UYARI {u}", file=sys.stderr)
    if not uygun:
        return None
    simdi = time.time()
    for d in uygun:  # MOT-KOS-22c: limiti dolmamış ilk hesap; hepsi doluysa ilki
        if limit_doldu(ayar, simdi, _etiket(d.name)) is None:
            return d
    return uygun[0]


def hafif_bayraklari(ayar: Ayar) -> list[str]:
    """`[kos] hafif` (varsayılan true): hafif bayraklar sağlayıcıdan."""
    return _hafif_bayraklari(bool(ayar.ham.get("kos", {}).get("hafif", True)))


def duraklat_bekcisi(ayar: Ayar, p: Any, bitti: Any, aralik: float = 1.0, saat: Callable[[], float] = time.time) -> bool:
    """MOT-HRT-37c: canlı maddeye duraklat işareti konunca `[kos] duraklat_sn` (varsayılan 60) beklenir. Kanca (37b) işçiyi
    kendi durdurur; kancasız hesapta süre dolunca işçi sonlanır ve ara kayda mekanik satır yazılır. Sonlandırdıysa True."""
    from . import duraklat

    sure = float(ayar.ham.get("kos", {}).get("duraklat_sn", 60))
    gorulen: float | None = None
    while not bitti.wait(aralik):
        m = canli_oku(ayar).get("madde")
        kimlik = str(m.get("id")) if isinstance(m, dict) and m.get("id") else ""
        if not kimlik or not duraklat.duraklatildi_mi(ayar, kimlik):
            gorulen = None
            continue
        if gorulen is None:
            gorulen = saat()
        if saat() - gorulen < sure:
            continue
        duraklat.mekanik_ara(ayar, kimlik, str(m.get("kod") or kimlik) if isinstance(m, dict) else kimlik, gorulen)
        with contextlib.suppress(OSError):
            p.kill()
        return True
    return False


# MOT-PRJ-5a (F-0062): başka proje oturumundan `yh --kok <motor> kos`. Bu değişkenler çağıran oturumun projesini gösterir;
# hedefe taşınırsa işçinin `yh` komutları ve kancaları sürücünün haritasına bakar.
CAGIRAN_PROJE_ORTAMI = ("YH_KOK", "CLAUDE_PROJECT_DIR")


def hedef_ortami(temel: dict[str, str]) -> dict[str, str]:
    """Hedef kökte açılan sürücü / işçi ortamı: çağıran projeyi gösteren değişkenler düşer; motor kodu `PYTHONPATH`in
    sonuna eklenir (hedefte kurulu olmasa da `-m yolharitasi` bulunur, hedefin kendi girdileri önce gelir)."""
    ortam = {k: v for k, v in temel.items() if k not in CAGIRAN_PROJE_ORTAMI}
    motor = str(Path(__file__).resolve().parents[1])
    yollar = [y for y in ortam.get("PYTHONPATH", "").split(os.pathsep) if y]
    if motor not in yollar:
        ortam["PYTHONPATH"] = os.pathsep.join([*yollar, motor])
    return ortam


# MOT-DVR-19a (F-0071): büyük iş kapanmadan salt okuma denetçi (`yh-denetci`) diff'i bağımsız gözle inceler.
DENETIM_BOYUTLARI = ("L", "XL")
DENETIM_AJANI = "yh-denetci"
DENETIM_ARACLARI = "Read,Grep,Glob"
DENETIM_DIFF_SINIRI = 60_000


def denetim_gerekli(ayar: Ayar, m: Any) -> bool:
    """Maddenin ya da bir üstünün `boyut::`u L / XL ise True (bölünen büyük işin yaprağı da büyük iştir).
    `[kos] kapanis_denetimi = false` kapatır."""
    if not bool(ayar.ham.get("kos", {}).get("kapanis_denetimi", True)):
        return False
    while m is not None:
        if m.deger("boyut") in DENETIM_BOYUTLARI:
            return True
        m = m.ust
    return False


def denetim_koku(ayar: Ayar, kod: str) -> Path:
    """Diff'in okunacağı ağaç: maddenin iş ağacı varsa o (paralel koşu), yoksa kod kökü."""
    from . import is_agaci

    wt = is_agaci.yol(ayar.kod_kok, kod)
    return wt if wt.is_dir() else ayar.kod_kok


def denetim_diff(ayar: Ayar, m: Any) -> str:
    """Maddenin commit'lenmemiş farkı: `dosyalar::` yolları (yoksa bütün ağaç), harita kasası hariç, yeni dosyalar dahil.
    Git yoksa ya da fark yoksa boş."""
    from .sira import dosyalar

    kok = denetim_koku(ayar, m.kod)
    yollar = [y.replace("\\", "/") for y in dosyalar(m)] or ["."]
    harita = _harita_goreli(ayar).rstrip("/")
    if harita:
        yollar.append(f":(exclude){harita}")

    def git(*argv: str) -> tuple[int, str]:
        r = subprocess.run(  # noqa: S603
            ["git", "-C", str(kok), "-c", "core.quotepath=false", *argv],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        return r.returncode, r.stdout

    rc, fark = git("diff", "HEAD", "--no-ext-diff", "--", *yollar)
    if rc != 0:
        return ""
    parca = [fark]
    rc, yeni = git("ls-files", "--others", "--exclude-standard", "-z", "--", *yollar)
    for ad in (y for y in yeni.split("\0") if y and rc == 0):
        try:
            metin = (kok / ad).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # ikili dosya incelenmez
        parca.append(f"yeni dosya: {ad}\n" + "".join(f"+{s}\n" for s in metin.splitlines()))
    return "\n".join(p for p in parca if p.strip())


def denetim_istemi(m: Any, diff: str) -> str:
    kesik = len(diff) > DENETIM_DIFF_SINIRI
    return (
        f"Kapanış denetimi: {m.kod} {m.baslik}\n"
        f"kabul: {m.deger('kabul') or '-'}\n"
        "Aşağıdaki diff'te hata, gerileme ve yanıltıcı belge ara. Yalnız JSON liste döndür, bulgu yoksa [].\n"
        '[{"ozet": "...", "kanit": "dosya:satır", "oneri": "...", "guven": 0}]\n'
        + ("Diff kesildi; kalan değişiklikleri dosyalardan oku.\n" if kesik else "")
        + f"\n<diff>\n{diff[:DENETIM_DIFF_SINIRI]}\n</diff>\n"
    )


def denetci_calistir(ayar: Ayar, istem: str, kok: Path) -> tuple[int, str]:
    """Salt okuma `claude -p` oturumu: `yh-denetci` ajanı, yalnız Read / Grep / Glob."""
    model = str(ayar.ham.get("kos", {}).get("denetim_model", "sonnet"))
    komut = [*claude_komutu(ayar), "-p", "--agent", DENETIM_AJANI, "--model", model]
    komut += ["--strict-mcp-config", "--disable-slash-commands", "--tools", DENETIM_ARACLARI]
    sn = int(ayar.ham.get("kos", {}).get("denetim_sn", 540))
    try:
        r = subprocess.run(  # noqa: S603
            komut, input=istem, capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=kok, env=hedef_ortami(oturum_ortami(hesap_sec(ayar))), timeout=sn, check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, f"zaman aşımı ({sn} sn)"
    except OSError as e:
        return 127, f"claude başlatılamadı: {e}"
    return r.returncode, r.stdout or r.stderr


def denetim_bulgulari(cikti: str, kok: Path) -> list[dict[str, Any]] | None:
    """Denetçi çıktısından kapanışı tutan bulgular: güven ≥ 80 ve `dosya:satır` kanıtı dosyada var.
    Çıktıda JSON liste yoksa None."""
    from .sorgu_paket import guvenli_mi

    coz = json.JSONDecoder()
    liste: list[Any] | None = None
    i = cikti.find("[")
    while i >= 0:
        try:
            veri, son = coz.raw_decode(cikti, i)
        except ValueError:
            i = cikti.find("[", i + 1)
            continue
        if isinstance(veri, list) and all(isinstance(b, dict) for b in veri):
            liste = veri
        i = cikti.find("[", son)
    if liste is None:
        return None

    def kanitli(b: dict[str, Any]) -> bool:
        yol, _, satir = str(b.get("kanit", "")).strip().rpartition(":")
        satir = satir.split("-")[0]
        if not yol or not satir.isdigit():
            return False
        dosya = (kok / yol).resolve()
        if not dosya.is_relative_to(kok.resolve()):
            return False
        try:
            n = len(dosya.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeDecodeError):
            return False
        return 1 <= int(satir) <= n

    return [b for b in liste if str(b.get("ozet", "")).strip() and guvenli_mi(b) and kanitli(b)]


def _tek_motor_calistir(
    ayar: Ayar,
    motor: Any,
    istem: str,
    model: str,
    efor: str,
    yuva: int | None = None,
) -> tuple[int, str, str]:
    """Tek bir motorla işçi oturumu yürütür. Dönüş: `(rc, cikti, hata_sinifi)`."""
    from . import ajan_motoru

    try:
        komut = motor.komut(ayar, istem, model, efor)
    except YhHata as e:
        return 2, f"işçi başlatılamadı: {e}", "ayar"
    sn = int(ayar.ham.get("kos", {}).get("oturum_sn", 3600))
    if yuva is not None:  # MOT-KOS-71b: yuva başına oturum kimliği (sahiplik `yuva-K`)
        from . import yuva as yuva_modeli

        ortam = oturum_ortami(yuva_modeli.hesap_al(yuva) or hesap_sec(ayar))  # MOT-KOS-72c: yuvanın hesabı
        ortam["CLAUDE_CODE_SESSION_ID"] = yuva_modeli.oturum_adi(yuva)
    else:
        ortam = oturum_ortami(hesap_sec(ayar))
    ortam = hedef_ortami(ortam)
    from . import yalitim

    isci: yalitim.Isci | None = None
    gecici: Path | None = None
    akis: dict[str, Any] = {"stdin": subprocess.PIPE, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "text": True,
                            "encoding": "utf-8", "errors": "replace", "cwd": ayar.kod_kok}
    try:
        if yalitim.acik(ayar):  # P37: iş ağacına yazar, süre / bellek / süreç sınırlı; kurulamazsa işçi başlamaz
            isci, gecici = yalitim.baslat(ayar, komut, sn, ortam, **akis)
            p = isci.surec
        else:
            p = subprocess.Popen(komut, env=ortam, **akis)  # noqa: S603
    except YhHata as e:  # yalıtım reddi: başka motora geçmek çare değil, neden aynen kişiye gider
        return 2, f"{motor.ad} başlatılamadı: {e}", "yalitim"
    except OSError as e:
        return 127, f"{motor.ad} başlatılamadı: {e}", "erisim"
    if yuva is not None:  # MOT-KOS-96: sağlık turu ölü / takılan işçiyi bu pid'le bulur
        with contextlib.suppress(OSError, ValueError):
            yuva_modeli.pid_yaz(ayar, yuva, p.pid)
    asildi = threading.Event()

    def kes() -> None:
        asildi.set()
        if isci is not None:  # P37: bütün süreç ağacı (Job Object / süreç grubu)
            isci.sonlandir(f"zaman aşımı ({sn} sn)")
        with contextlib.suppress(OSError):
            p.kill()

    def girdi() -> None:
        with contextlib.suppress(OSError, ValueError):
            assert p.stdin is not None
            if motor.istem_stdin:
                p.stdin.write(istem)
            p.stdin.close()

    sayac = threading.Timer(sn, kes)
    sayac.start()
    threading.Thread(target=girdi, daemon=True).start()
    bitti = threading.Event()
    threading.Thread(target=duraklat_bekcisi, args=(ayar, p, bitti), daemon=True).start()  # MOT-HRT-37c
    threading.Thread(target=isci_nabzi, args=(ayar, p.pid, bitti, yuva), daemon=True).start()  # panel sessiz kalmasın
    satirlar: list[str] = []
    terminal: set[str] = set()  # EKO-KPT-21: sonucu beklenen terminal çağrıları
    olay_durum: dict[str, Any] = {}
    assert p.stdout is not None
    for satir in p.stdout:  # canlı: tüm motorların araç çağrıları kos_canli.json'a akar
        satirlar.append(satir)
        if motor.ad == "claude":
            for arac, ayrinti in _satir_adimlari(satir):
                if yuva is None:
                    canli_arac(ayar, arac, ayrinti=ayrinti)
                else:
                    from . import yuva as yuva_modeli

                    yuva_modeli.arac(ayar, yuva, arac, ayrinti)
            cikti = _satir_ciktisi(satir, terminal)
            if _satir_sonuc_mu(satir):
                if yuva is None:
                    canli_arac_bitti(ayar, cikti=cikti)
                else:
                    from . import yuva as yuva_modeli

                    yuva_modeli.arac_bitti(ayar, yuva, cikti=cikti)
        else:
            for ev in motor.satir_olaylari(satir, olay_durum):
                if ev.tur == "tool_start" and ev.arac:
                    if yuva is None:
                        canli_arac(ayar, ev.arac, ayrinti=ev.ayrinti)
                    else:
                        from . import yuva as yuva_modeli

                        yuva_modeli.arac(ayar, yuva, ev.arac, ev.ayrinti)
                elif ev.tur == "tool_end":
                    if yuva is None:
                        canli_arac_bitti(ayar, cikti=list(ev.cikti))
                    else:
                        from . import yuva as yuva_modeli

                        yuva_modeli.arac_bitti(ayar, yuva, cikti=list(ev.cikti))
    p.stdout.close()
    rc = p.wait()
    bitti.set()
    sayac.cancel()
    if isci is not None:
        isci.kapat()
        if gecici is not None:
            shutil.rmtree(gecici, ignore_errors=True)
    if asildi.is_set():
        return 124, f"zaman aşımı ({sn} sn)", "zaman_asimi"
    if isci is not None and isci.neden:
        return yalitim.CIKIS_YALITIM, f"yalıtım işi durdurdu: {isci.neden}", "yalitim"
    ham = "".join(satirlar)
    sinif = ""
    # Ortak kota defterini (Varez + YH) güncelle
    with contextlib.suppress(Exception):
        from yh_ajan import KotaDefteri
        from yh_ajan.adaptorler import hata_sinifla

        kd = KotaDefteri()
        if rc == 0:
            kd.basari_kaydet(motor.ad)
        else:
            sinif = hata_sinifla(rc, ham[-500:])
            if sinif in ("limit", "erisim"):
                kd.hata_kaydet(motor.ad, sinif, ham[-240:])
    if motor.ad == "claude":
        return rc, ham, sinif
    return rc, ajan_motoru.claude_bicimi(motor.cikti_ayikla(ham), ham), sinif


def claude_calistir(ayar: Ayar, istem: str, model: str, efor: str, yuva: int | None = None) -> tuple[int, str]:
    """İşçi oturumu. Motor `ajan_motoru.motor_sec` (`[kos] motor = claude | gemini | codex | opencode | oto`).

    `oto` kipinde kota/erişim hatasında `motor_sirasi` içindeki sıradaki uygun sağlayıcıya otomatik geçer.
    Tüm motorların canlı araç adımları `kos_canli.json`'a akar; çıktı Claude stream-json sözleşmesine döner.
    """
    from . import ajan_motoru, olay, yedek_motor

    oto_kip = (
        str(ayar.ham.get("kos", {}).get("motor", ajan_motoru.VARSAYILAN_MOTOR)).strip().lower()
        or ajan_motoru.VARSAYILAN_MOTOR
    ) == "oto"
    yedek_oto = yedek_motor.yedek_motor(ayar) == "oto"
    try:
        motor, secili_model, secim_neden = yedek_motor.isci_motoru_ayrinti(ayar, istem, model)
    except YhHata as e:
        return 2, f"işçi başlatılamadı: {e}"

    def _canli_motor_guncelle(m_ad: str, m_model: str, m_neden: str = "") -> None:
        if yuva is not None:
            return
        with contextlib.suppress(Exception):
            v = canli_oku(ayar)
            if isinstance(v.get("madde"), dict):
                v["madde"]["motor"] = m_ad
                if m_neden:
                    v["madde"]["secim_neden"] = m_neden[:120]
                if m_ad != "claude":
                    v["madde"]["hesap"] = m_ad
                    if m_model:
                        v["madde"]["model"] = m_model
                _canli_kaydet(ayar, v, time.time())

    if not (oto_kip or yedek_oto):
        _canli_motor_guncelle(motor.ad, secili_model, secim_neden)
        rc, cikti, _ = _tek_motor_calistir(ayar, motor, istem, secili_model, efor, yuva)
        return rc, cikti

    denenen: list[str] = []
    if motor.ad != "claude" and limit_doldu(ayar, time.time(), esik=yedek_motor.esik(ayar)):
        denenen.append("claude")
    son_rc, son_cikti = 2, "uygun motor bulunamadı"
    for _ in range(4):
        _canli_motor_guncelle(motor.ad, secili_model, secim_neden)
        rc, cikti, sinif = _tek_motor_calistir(ayar, motor, istem, secili_model, efor, yuva)
        son_rc, son_cikti = rc, cikti
        if rc == 0 or sinif not in ("limit", "erisim", "ayar"):
            return rc, cikti
        denenen.append(motor.ad)
        try:
            siradaki, sira_model, sira_neden = ajan_motoru.oto_motor_sec_karar(
                ayar, dislanan=tuple(denenen), istem=istem
            )
        except YhHata as e:
            return 2, str(e)
        if siradaki.ad in denenen:
            return rc, cikti
        with contextlib.suppress(Exception):
            olay.yaz(ayar.durum_dizini, "motor_gecis", motor=siradaki.ad, onceki=motor.ad, neden=f"{motor.ad} {sinif}")
        motor = siradaki
        secili_model = model or sira_model
        secim_neden = sira_neden or f"{denenen[-1]} {sinif} → {siradaki.ad}"
    return son_rc, son_cikti


def _satir_araci(satir: str) -> str | None:
    """stream-json `assistant` olayındaki son `tool_use` adı; başka satır None."""
    adimlar = _satir_adimlari(satir)
    return adimlar[-1][0] if adimlar else None


def _arac_ayrintisi(girdi: object) -> str:
    """Aracın ne yaptığı, tek kısa parça: Bash açıklaması, dosya adı, arama deseni ya da komutun başı (≤ 80)."""
    if not isinstance(girdi, dict):
        return ""
    for anahtar in ("description", "file_path", "pattern", "path", "command", "prompt"):
        d = girdi.get(anahtar)
        if isinstance(d, str) and d.strip():
            d = d.strip().splitlines()[0]
            if anahtar in ("file_path", "path"):
                d = d.replace("\\", "/").rsplit("/", 1)[-1] or d
            return d if len(d) <= 80 else d[:79] + "…"
    return ""


def _satir_adimlari(satir: str) -> list[tuple[str, str]]:
    """stream-json `assistant` olayındaki her `tool_use`: (ad, kısa ayrıntı); başka satır boş liste."""
    t = satir.strip()
    if not t.startswith("{") or '"tool_use"' not in t:
        return []
    try:
        o = json.loads(t)
    except ValueError:
        return []
    icerik = o.get("message", {}).get("content") if isinstance(o, dict) and o.get("type") == "assistant" else None
    if not isinstance(icerik, list):
        return []
    return [
        (str(c["name"]), _arac_ayrintisi(c.get("input")))
        for c in icerik
        if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name")
    ]


def _satir_sonuc_mu(satir: str) -> bool:
    """stream-json `user` olayı `tool_result` taşıyor mu (araç bitti: test / komut beklemesi sona erdi)."""
    t = satir.strip()
    if not t.startswith("{") or '"tool_result"' not in t:
        return False
    try:
        o = json.loads(t)
    except ValueError:
        return False
    icerik = o.get("message", {}).get("content") if isinstance(o, dict) and o.get("type") == "user" else None
    return isinstance(icerik, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in icerik)


TERMINAL_ARACLARI = ("Bash", "PowerShell")


def _satir_ciktisi(satir: str, terminal: set[str]) -> list[str]:
    """EKO-KPT-21: stream-json satırındaki terminal çıktısı (son dolu satırlar, maskeli). `assistant` satırındaki terminal
    çağrılarının kimliği `terminal`e eklenir; yalnız onların `tool_result` metni alınır (okunan dosya içeriği kayda girmez).
    Başka satırda ya da metinsiz sonuçta boş liste."""
    t = satir.strip()
    if not t.startswith("{") or '"tool_' not in t:
        return []
    try:
        o = json.loads(t)
        icerik = o["message"]["content"]
    except (ValueError, KeyError, TypeError):
        return []
    parca: list[str] = []
    for c in icerik if isinstance(icerik, list) else []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "tool_use" and c.get("name") in TERMINAL_ARACLARI:
            terminal.add(str(c.get("id")))
        elif c.get("type") == "tool_result" and str(c.get("tool_use_id")) in terminal:
            terminal.discard(str(c.get("tool_use_id")))
            govde = c.get("content")
            if isinstance(govde, str):
                parca.append(govde)
            elif isinstance(govde, list):
                parca += [str(x.get("text") or "") for x in govde if isinstance(x, dict) and x.get("type") == "text"]
    if not parca:
        return []
    from .gizlilik import gizli_maskele
    from .operasyon import cikti_satirlari

    return cikti_satirlari(gizli_maskele("\n".join(parca)))  # önce bütün metin: çok satırlı özel anahtar


def cikti_ekle(kayit: dict[str, object], yeni: list[str]) -> None:
    """Ajan kaydındaki çıktı halkası: son `operasyon.CIKTI_SATIR` satır kalır; yeni satır yoksa kayda dokunmaz."""
    if not yeni:
        return
    from .operasyon import CIKTI_SATIR

    eski = kayit.get("cikti")
    kayit["cikti"] = [*(eski if isinstance(eski, list) else []), *yeni][-CIKTI_SATIR:]


def _sonuc_metni(cikti: str) -> str:
    """stream-json ise `result` olayının metni (+ JSON olmayan satırlar); değilse çıktı olduğu gibi."""
    parca: list[str] = []
    for satir in cikti.splitlines():
        t = satir.strip()
        if t.startswith("{"):
            try:
                o = json.loads(t)
            except ValueError:
                parca.append(satir)
                continue
            if isinstance(o, dict) and o.get("type") == "result" and isinstance(o.get("result"), str):
                parca.append(o["result"])
            continue
        parca.append(satir)
    return "\n".join(parca)


def _ozet(cikti: str) -> str:
    satir = [s.strip() for s in _sonuc_metni(cikti).splitlines() if s.strip()]
    return satir[-1] if satir else ""


GECE_DALI = "yh/gece-"


def _git(ayar: Ayar, *a: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", *a], cwd=ayar.kod_kok, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, (r.stdout or r.stderr).decode("utf-8", errors="replace").strip()


DAL_PENCERE = 86400  # bundan eski dal açılışı olay yapılmaz (ilk koşuda eski dallar akışı doldurmasın)


def _acilan_dallar(kok: Path, taban: float) -> list[tuple[str, str]]:
    """Git'in ref günlüğünden `taban`dan sonra açılmış yerel dallar: (dal, açılış zamanı). Günlüğün ilk satırı sıfır
    sha'dan başlıyorsa dal o anda açılmıştır; budanmış günlük ve `yh-sina/` geçici sınama dalları sayılmaz."""
    try:
        r = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=kok, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []
    heads = kok / r.stdout.decode("utf-8", errors="replace").strip() / "logs" / "refs" / "heads"
    sonuc = []
    for yol in heads.rglob("*"):
        try:
            if not yol.is_file() or yol.stat().st_mtime < taban:
                continue
            with yol.open(encoding="utf-8", errors="replace") as f:
                ilk = f.readline()
        except OSError:
            continue
        m = re.match(r"0{40,} \S+ .*> (\d+) [+-]\d{4}", ilk)
        dal = yol.relative_to(heads).as_posix()
        if m and int(m[1]) >= taban and not dal.startswith("yh-sina/"):
            sonuc.append((dal, datetime.fromtimestamp(int(m[1])).astimezone().isoformat(timespec="seconds")))
    return sorted(sonuc, key=lambda x: x[1])


def dal_kaydet(ayar: Ayar, saat: Callable[[], float] = time.time) -> None:
    """EKO-KPT-19: yeni açılan yerel dalları bir kez `dal_acildi` olayı yapar (gece dalı, üye dalı, iş ağacı dalı).
    Kaynak git'in kendi kaydıdır (`_acilan_dallar`). Hata koşuyu durdurmaz."""
    from . import olay

    with contextlib.suppress(Exception):  # kayıt yan iş: sürücüyü düşürmemeli
        yeni = [x for kok in dict.fromkeys((ayar.kok, ayar.kod_kok)) for x in _acilan_dallar(kok, saat() - DAL_PENCERE)]
        for arsiv in (False, True):  # arşiv yalnız canlı günlükte bulunmayan dal varsa okunur
            if not yeni:
                return
            eski = {(o.get("dal"), o.get("acildi")) for o in olay.oku(ayar.durum_dizini, arsiv=arsiv)
                    if o.get("olay") == "dal_acildi"}
            yeni = [x for x in dict.fromkeys(yeni) if x not in eski]
        for dal, zaman in yeni:
            olay.yaz(ayar.durum_dizini, "dal_acildi", dal=dal, acildi=zaman)


def gece_dali(ayar: Ayar, saat: Callable[[], float] = time.time) -> str | None:
    """MOT-KOS-13 (K-0036): sürücü işi `yh/gece-TARİH` dalında yürütür. Zaten gece dalındaysa orada kalır; ad doluysa
    `-2`, `-3` … Değişmemiş iş ağacı dala taşınır (`git switch -c`, kayıp yok). Git yok / ayar kapalı / hata: None."""
    from . import olay

    if not ayar.ham.get("kos", {}).get("gece_dali", True) or _anlik(ayar) is None:
        return None
    from . import ekip_kos

    if ekip_kos.rol(ayar.kok):  # ekip (F-0067, K-0323): üye maddenin dalında, ana `main`'de yürütür ve iter
        return None
    rc, dal = _git(ayar, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0:
        return None
    if dal.startswith(GECE_DALI):
        return dal
    taban = GECE_DALI + datetime.fromtimestamp(saat()).strftime("%Y-%m-%d")
    ad, n = taban, 2
    while _git(ayar, "rev-parse", "--verify", "--quiet", f"refs/heads/{ad}")[0] == 0:
        ad, n = f"{taban}-{n}", n + 1
    rc, hata = _git(ayar, "switch", "-c", ad)
    if rc != 0:
        olay.yaz(ayar.durum_dizini, "kos_dal_hata", dal=ad, hata=hata[:300])
        return None
    olay.yaz(ayar.durum_dizini, "kos_dal", dal=ad, onceki=dal)
    dal_kaydet(ayar, saat)
    return ad


def madde_degisenleri(ayar: Ayar, kimlik: str) -> list[str]:
    """Madde tabanından (başladığı an) bu yana değişen / silinen / yeni dosyalar (kök-göreli). Taban ya da git yoksa boş."""
    taban = _taban_oku(ayar).get(kimlik)
    simdi = _anlik(ayar)
    if taban is None or simdi is None:
        return []
    yollar = {y for y, o in simdi.items() if taban.get(y) != o} | {y for y in taban if y not in simdi}
    return sorted(y for y in yollar if not any(d in f"/{y}" for d in DENETIM_DISI))


YAZI_KAYDI = "kos_yazi.json"


def yazi_kaydet(ayar: Ayar, kimlik: str, yol: str) -> None:
    """MOT-KOS-32a (F-0014): işçinin yazma kancası dokunduğu yolu (kök-göreli, / ayraçlı) maddenin kaydına ekler."""
    dosya = ayar.durum_dizini / YAZI_KAYDI
    try:
        v = json.loads(dosya.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        v = {}
    if not isinstance(v, dict):
        v = {}
    liste = v.setdefault(kimlik, [])
    if yol not in liste:
        liste.append(yol)
    with contextlib.suppress(OSError):
        dosya.write_text(json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def yazi_kaydi(ayar: Ayar, kimlik: str, sil: bool = False) -> list[str] | None:
    """Maddenin işçi yazı kaydı; kayıt yoksa None (fark yöntemi sürer). `sil`: kaydı kaldırır."""
    dosya = ayar.durum_dizini / YAZI_KAYDI
    try:
        v = json.loads(dosya.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(v, dict) or kimlik not in v:
        return None
    liste = [str(y) for y in v[kimlik]] if isinstance(v[kimlik], list) else []
    if sil:
        del v[kimlik]
        with contextlib.suppress(OSError):
            dosya.write_text(json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    return liste or None


def commit_yollari(ayar: Ayar, kimlik: str, degisen: list[str], sil: bool = False) -> list[str]:
    """Madde commit'ine girecek yollar: işçi yazı kaydı varsa yalnız kaydın ve farkın kesişimi (aynı aralıkta başka sohbetin
    yazdığı dosya girmez); kayıt yoksa bugünkü fark yöntemi."""
    kayit = yazi_kaydi(ayar, kimlik, sil)
    if kayit is None:
        return degisen
    kume = set(kayit)
    return [y for y in degisen if y in kume]


def harita_commit(ayar: Ayar, m: Madde, onek: str = "yh gece") -> str | None:
    """EKO-CKR-6c: harita kasası kod deposundan ayrı bir depodaysa (`[proje] kod_dizini`), kasadaki değişiklik o depoya
    ayrı commit olur; kod commit'i kod deposuna gider. Tek depoda ya da iş ağacında None (kod commit'i kasayı alır)."""
    from . import koruma
    from .git import ayri_depo, commitlenmemis

    if ayar.is_agaci or ayar.kod_dizini is None or not koruma.acik_mi(ayar):
        return None
    if not ayri_depo(ayar.kok, ayar.kod_kok):
        return None
    kasa = koruma.kasa_yollari(ayar, commitlenmemis(ayar.kok))
    yollar = sorted({y for y in kasa if not koruma.gizli_mi(y) and not koruma._disarida(y)})
    if not yollar:
        return None
    rc, hata = koruma._git(ayar.kok, "add", "-A", "--", *yollar)
    if rc == 0:
        rc, hata = koruma._git(
            ayar.kok, "commit", "--no-edit", "--no-verify", "-m", koruma.madde_mesaji(m, onek), "--only", "--", *yollar
        )
    from . import olay

    if not koruma.indeksi_esitle(ayar.kok, yollar):
        olay.yaz(ayar.durum_dizini, "kos_indeks_esitlenemedi", id=m.id, dosya=yollar[:10], depo="harita")
    if rc != 0:
        olay.yaz(ayar.durum_dizini, "kos_commit_hata", id=m.id, hata=f"harita: {hata[:280]}")
        return None
    sha = koruma._git(ayar.kok, "rev-parse", "--short", "HEAD")[1].strip()
    olay.yaz(ayar.durum_dizini, "kos_commit", id=m.id, sha=sha, dosya=len(yollar), onek=onek, depo="harita")
    return sha


def sinama_kuyruguna_ekle(ayar: Ayar, sha: str | None) -> bool:
    """MOT-KOS-137d: ana dala gelen her commit (elle olsa da) sınama kuyruğuna girir. Kuyruk durum dizininde
    `sinama_kuyruk.json` dosyasında durur; aynı sha ikinci kez eklenmez. Hata sürücüyü durdurmaz (False)."""
    if not sha:
        return False
    from . import olay
    from .sinama import SinamaKuyrugu

    dosya = ayar.durum_dizini / "sinama_kuyruk.json"
    try:
        try:
            k = SinamaKuyrugu.dict_ten(json.loads(dosya.read_text(encoding="utf-8")))
        except FileNotFoundError:
            k = SinamaKuyrugu()
        eklendi = k.ekle(sha)
        if eklendi:
            dosya.parent.mkdir(parents=True, exist_ok=True)
            dosya.write_text(json.dumps(k.dict_e(), ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
            olay.yaz(ayar.durum_dizini, "sinama_kuyruk_ekle", sha=sha)
        return eklendi
    except (OSError, ValueError, KeyError, AttributeError) as e:
        with contextlib.suppress(Exception):
            olay.yaz(ayar.durum_dizini, "sinama_kuyruk_hata", sha=sha, neden=f"{type(e).__name__}: {e}"[:200])
        return False


def _commit_eylemi(ayar: Ayar, m: Madde, shalar: list[str]) -> None:
    """P29: madde commit'leri eylem kaydına; ters `git revert --no-edit` (yeniden eskiye). Kayıt hatası koşuyu durdurmaz."""
    if not shalar:
        return
    from . import eylem, olay

    try:
        eylem.kaydet(ayar, "commit", {"madde": m.kod, "sha": shalar}, [["git", "revert", "--no-edit", s] for s in shalar])
    except (YhHata, OSError) as e:
        olay.yaz(ayar.durum_dizini, "eylem_kayit_hata", id=m.id, neden=str(e)[:200])


def madde_commit(ayar: Ayar, m: Madde, yollar: list[str], onek: str = "yh gece") -> str | None:
    """Sürücünün madde commit'i (MOT-KOS-13, MOT-KOS-50e): madde sırasında değişen yollar + harita kasası; gizli dosya
    girmez, push yok. Gündüz koşusunda da çalışır (K-0139), açık dala (K-0140). Dönüş kısa sha ya da None."""
    from . import koruma

    sha = koruma.oto_commit(ayar, m, yollar, onek)
    harita_sha = harita_commit(ayar, m, onek)
    _commit_eylemi(ayar, m, [s for s in (harita_sha, sha) if s])  # P29: yh geri-al bu commit'leri revert eder
    sha = sha or harita_sha
    sha_bitir(ayar, m.id, sha)
    sinama_kuyruguna_ekle(ayar, sha)
    if onek in ("yh gece", "yh kos"):  # MOT-KOS-92: N işte bir tam takım; commit'ten sonra: HEAD işi içerir
        try:
            tam_takim_turu(ayar, onek == "yh gece", m.id)
        except Exception as e:  # noqa: BLE001  tam takım sürücüyü durdurmaz
            from . import olay

            olay.yaz(ayar.durum_dizini, "kos_tam_takim", sonuc="hata", neden=f"{type(e).__name__}: {e}"[:200])
    return sha


def gorunum_yenile(ayar: Ayar) -> None:
    """Harita görünümlerini yeniden üretir (MOT-HRT-38). Koşu madde bitince commit'ler ve durur; bunlar durum değişikliği
    olmadığından `ag` tüketicisi çalışmaz, harita eski kalırdı. Üretim hatası koşuyu durdurmaz."""
    from . import gorunum

    dal_kaydet(ayar)  # EKO-KPT-19: iş ağacı dalı birleşip silinmeden önce kaydedilir
    try:
        gorunum.uret(ayar)
    except Exception as e:  # noqa: BLE001 - görünüm hatası sürücüyü düşürmemeli
        with contextlib.suppress(Exception):
            from . import olay

            olay.yaz(ayar.durum_dizini, "gorunum_hata", hata=str(e)[:300])


def sur(ayar: Ayar, *args: Any, **kw: Any) -> str:
    """Gece sürücüsü (`_sur`); `[kos] hesaplar` varsa limit kaydı da seçili hesabın etiketiyle tutulsun diye
    `CLAUDE_CONFIG_DIR` süreç boyunca o hesaba ayarlanır. MOT-KOS-116: sürücü hatayla (ya da Ctrl+C ile) çıkarsa da
    kendi canlı kaydını ve notunu kapatır."""
    ses = kw.pop("uyku_engeli_cagri", None)
    hesap = hesap_sec(ayar)
    with uyku_engeli(ses):
        try:
            if hesap is None:
                return _sur(ayar, *args, **kw)
            with _ortam_gecici("CLAUDE_CONFIG_DIR", str(hesap)):
                return _sur(ayar, *args, **kw)
        except BaseException as e:
            s = canli_oku(ayar).get("surucu")
            if isinstance(s, dict) and s.get("pid") == os.getpid():  # başka sürücünün kaydı silinmez
                canli_bitir(ayar, f"sürücü hatayla durdu: {type(e).__name__}")
            raise


def ntfy_konu(ayar: Ayar) -> str:
    """`[kos] ntfy_konu`: boşsa telefon bildirimi kapalı (ağ yalnız kişi konuyu yazınca açılır, MOT-KOS-20e)."""
    return str(ayar.ham.get("kos", {}).get("ntfy_konu", "") or "").strip()


def ntfy_gonder(ayar: Ayar, baslik: str, metin: str) -> bool:
    """Konuya kısa ileti gönderir (`[kos] ntfy_sunucu`, varsayılan https://ntfy.sh). Konu yoksa sessiz, hata sessiz."""
    konu = ntfy_konu(ayar)
    if not konu:
        return False
    sunucu = str(ayar.ham.get("kos", {}).get("ntfy_sunucu", "https://ntfy.sh")).rstrip("/")
    try:
        import urllib.parse
        import urllib.request

        if urllib.parse.urlparse(sunucu).scheme not in ("http", "https"):
            return False
        istek = urllib.request.Request(  # noqa: S310
            f"{sunucu}/{urllib.parse.quote(konu)}",
            data=metin.encode("utf-8"),
            headers={"Title": baslik.encode("utf-8").decode("latin-1", "ignore") or "yh"},
            method="POST",
        )
        with urllib.request.urlopen(istek, timeout=10):  # noqa: S310
            pass
        return True
    except Exception:  # noqa: BLE001
        return False


def _bildir(ayar: Ayar, gonder: Callable[[str, str], object] | None, baslik: str, metin: str) -> None:
    """Bildirimi gönderir; konu yoksa (gerçek gönderici) sessiz, hata sürücüyü bozmaz. `gonder` testte sahte."""
    try:
        if gonder is not None:
            if ntfy_konu(ayar):
                gonder(baslik, metin[:200])
        else:
            ntfy_gonder(ayar, baslik, metin[:200])
    except Exception:  # noqa: BLE001
        pass


_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001


def _durum_ayarla(bayrak: int) -> int:
    """Windows `SetThreadExecutionState`; başka sistemde ya da hata olursa 0 döner, iş durmaz."""
    if sys.platform != "win32":
        return 0
    try:
        import ctypes

        return int(ctypes.windll.kernel32.SetThreadExecutionState(bayrak))
    except Exception:  # noqa: BLE001
        return 0


@contextlib.contextmanager
def uyku_engeli(cagri: Callable[[int], int] | None = None) -> Iterator[None]:
    """`kos sur` boyunca sistem uykusunu engeller, çıkışta (hata dahil) bırakır (MOT-KOS-20d).
    `cagri` testte sahte çağrıdır; boşsa gerçek Windows çağrısı."""
    cagri = cagri or _durum_ayarla
    cagri(_ES_CONTINUOUS | _ES_SYSTEM_REQUIRED)
    try:
        yield
    finally:
        cagri(_ES_CONTINUOUS)


@contextlib.contextmanager
def _ortam_gecici(ad: str, deger: str) -> Iterator[None]:
    eski = os.environ.get(ad)
    os.environ[ad] = deger
    try:
        yield
    finally:
        if eski is None:
            os.environ.pop(ad, None)
        else:
            os.environ[ad] = eski


def kod_izi(dizin: Path | None = None) -> str:
    """Motor kodunun izi: sürücü başlarken ve her tur sonunda karşılaştırır (MOT-KOS-20b). Git deposunda HEAD'deki
    motor ağacı (`yolharitasi` + varsa kardeş `yh_ajan`): commit'lenmemiş yarım iş sürücüyü yeniden başlatmaz (I-0021).
    Depo değilse dosya adı, boyut, zaman."""
    import hashlib

    from .ekip_kos import _git as git_kok

    dizin = dizin or Path(__file__).resolve().parent
    kardes = dizin.parent / "yh_ajan"
    dizinler = [dizin, kardes] if kardes.is_dir() and kardes != dizin else [dizin]
    agaclar: list[str] = []
    for d in dizinler:
        kod, agac, _ = git_kok(d, "rev-parse", "HEAD:./", zaman=20)
        if kod == 0:
            agaclar.append(agac)
        elif d == dizin:
            agaclar.clear()
            break
    if agaclar:
        return ":".join(agaclar)
    h = hashlib.sha1()  # noqa: S324
    for d in dizinler:
        for f in sorted(d.glob("*.py")):
            st = f.stat()
            h.update(f"{d.name}/{f.name}:{st.st_size}:{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


KIPLER = ("kos", "gece")


def dur_isareti(ayar: Ayar) -> Path:
    """Dur isteği işaret dosyası (`yh kos dur` yazar, MOT-KOS-36b); kos kipi madde arasında bakar."""
    return ayar.durum_dizini / "kos_dur_istegi"


def dur_iste(ayar: Ayar, kisi: bool = False) -> str:
    """`yh kos dur`: işaret yazar; sürücü madde arasında görür, eldeki maddeyi bitirip durur (MOT-KOS-36b).
    `kisi` (`--kisi`, MOT-HRT-31a): işaret "kisi" yazar, gece kipi de madde arasında durur; eldeki madde kesilmez."""
    isaret = dur_isareti(ayar)
    isaret.parent.mkdir(parents=True, exist_ok=True)
    isaret.write_text("kisi" if kisi else "dur", encoding="utf-8")
    if kisi:
        return "dur isteği yazıldı (kişi): koşu gece kipinde de eldeki maddeyi bitirip durur"
    return "dur isteği yazıldı: koşu eldeki maddeyi bitirip durur (gece kipi yok sayar)"


def _kisi_isareti(isaret: Path) -> bool:
    """İşaret `--kisi` ile mi yazıldı (gece kipini de durdurur)."""
    try:
        return isaret.read_text(encoding="utf-8").strip() == "kisi"
    except OSError:
        return False


def _sur(
    ayar: Ayar,
    calistir: Callable[[Ayar, str, str, str], tuple[int, str]] | None = None,
    azami: int = 100,
    uyku: Callable[[float], None] = time.sleep,
    saat: Callable[[], float] = time.time,
    bekle: bool = True,
    dal_ac: bool = True,
    iz: Callable[[], str] = kod_izi,
    baslat: Callable[[list[str], Path], int] | None = None,
    bildir: Callable[[str, str], object] | None = None,
    kip: str = "gece",
    tazele: Callable[[Ayar], object] | None = None,
    surekli: bool = False,
) -> str:
    """Gece sürücüsü: sonraki -> claude -p -> kaydet döngüsü. Dönüş `DUR <neden>`; neden olaya da yazılır.
    `tazele` (MOT-KOS-128b): her seçimden sonra çağrılır; CLI `kurulum_tazele` verir (eski yh kurulumu kendiliğinden yenilenir).
    `surekli` (MOT-KOS-128a): gece kipinde soru / sorgu / hazır iş yokken çıkmaz, bekleyip yeniden seçer; CLI açar.
    `dal_ac`: iş gece dalında yürür, her TAMAM madde tek commit (MOT-KOS-13, K-0036); push yok.
    `kip` (MOT-KOS-36a): `gece` = gece dalı, limitte bekler, dur isteğini yok sayar; `kos` = dal yok, limitte durur,
    dur isteğinde eldeki maddeyi bitirip durur; `dur --kisi` gece kipini de madde arasında durdurur. İkisi de rapor yazar."""
    from . import olay, yedek_motor

    if kip not in KIPLER:
        raise YhHata(f"kos sur: kip {kip!r} yok ({' | '.join(KIPLER)})")
    gece = kip == "gece"
    if not gece:
        dal_ac = bekle = False
    isaret = dur_isareti(ayar)
    son_cikis: dict[str, Any] = next((o for o in reversed(olay.oku(ayar.durum_dizini)) if o.get("olay") == "kos_sur_bitti"), {})
    if not str(son_cikis.get("neden") or "").startswith("motor kodu değişti"):
        with contextlib.suppress(OSError):
            isaret.unlink()  # eski koşudan kalan istek yeni koşuyu durdurmasın
    # kod değişince yeniden başlayan süreç aynı koşudur: o arada basılan Durdur silinmez, ilk turda durdurur

    calistir = calistir or claude_calistir
    baslangic = len(olay.oku(ayar.durum_dizini))
    olay.yaz(ayar.durum_dizini, "kos_sur_basla", kip=kip)  # yh yapilanlar aralığı (MOT-GOR-4a)
    sonuc = _dur("azami tur doldu")
    tekrar: dict[str, tuple[str, str]] = {}
    ekip_beklenen = 0.0
    dal = gece_dali(ayar, saat) if dal_ac else None
    canli_surucu(ayar, os.getpid(), saat, kip)
    ilk_iz = iz()
    # 2026-12-10: boşta / ekip bekleyişi kör 5 dk değil; cevap, yeni iş, öbür makinenin bitirdiği iş gelince hemen uyanır
    bekle_uyku = uyanik_uyku(ayar, uyku, dur=lambda: iz() != ilk_iz) if uyku is time.sleep else uyku
    from . import denetci

    acilis_n, acilis_neden = denetci.acilis_genisligi(ayar)  # MOT-KOS-93d: sınama geçmeden ikinci yuva açılmaz
    if acilis_neden.startswith("açılış kapısı:"):
        olay.yaz(ayar.durum_dizini, "acilis_kapisi", neden=acilis_neden[:200])
    elif acilis_neden.startswith(denetci.SINAMASIZ):
        olay.yaz(ayar.durum_dizini, "acilis_sinamasiz", neden=acilis_neden[:200])
    paralel = acilis_n > 1
    if paralel:  # MOT-KOS-71c: N yuvada eşzamanlı döngü; yürütme esdongu'da
        from . import esdongu
        from . import koruma as koruma_modulu

        def _yuva_calistir(a: Ayar, istem: str, mdl: str, efr: str, k: int) -> tuple[int, str]:
            from . import yuva
            from .eko import yineleme

            ozgun = calistir is claude_calistir
            istem = yineleme.surucu_eki(a, istem)  # EKO-IDX-10: `surucu::` komutu işçiden önce koşar
            if ozgun:
                from .eko.yurutme import claude_adapter

                sonuc = claude_adapter(claude_calistir, a, istem, mdl, efr, k)
            else:
                sonuc = calistir(a, istem, mdl, efr)
            # MOT-HRT-48b: işçi döndü, sıra sürücüde; iş ağacındaki iş birleştirilir. Yuva kapanınca aşama gider.
            yuva.asama_yaz(ayar, "birlestirme" if a.kod_kok != ayar.kod_kok else "kayit", saat, k=k)
            return sonuc

        sonuc = esdongu.surdur(
            ayar, _yuva_calistir, azami, uyku, saat, bekle, bool(dal) or koruma_modulu.acik_mi(ayar), gece,
            lambda: isaret.exists() and (not gece or _kisi_isareti(isaret)), bildir, tazele=tazele, surekli=surekli,
        )
    for tur in range(0 if paralel else azami):
        if isaret.exists() and (not gece or _kisi_isareti(isaret)):  # madde arası: eldeki bitti, yenisi başlamaz
            sonuc = _dur("dur isteği (kişi döndü)")
            break
        p = sonraki(ayar, gozetimsiz=True, saat=saat, baglam_denetle=False)
        # öbür makine zinciri tutuyorsa gece koşusu çıkmaz, bekleyip yeniden seçer (tur saymaz, en çok 12 saat).
        # MOT-KOS-128a: gece kipi kişi durdurana kadar sürer; soru / sorgu / hazır iş yokluğunda da bekleyip yeniden seçer.
        bosta_neden: str | None = None
        while p.startswith("DUR") and bekle and (
            (ekip_beklenen < EKIP_BEKLE_AZAMI_SN and ekip_bekler_mi(ayar, p)) or (surekli and bosta_bekler_mi(p))
        ):
            if isaret.exists() and _kisi_isareti(isaret):
                break
            if ekip_beklenen < EKIP_BEKLE_AZAMI_SN and ekip_bekler_mi(ayar, p):
                ekip_bekle(ayar, p, bekle_uyku, dur=lambda: iz() != ilk_iz)
                ekip_beklenen += EKIP_BEKLE_SN
            else:
                bosta_neden = bosta_bekle(ayar, p, bekle_uyku, bosta_neden, dur=lambda: iz() != ilk_iz)
            if iz() != ilk_iz:
                break  # motor kodu değişti (elle commit ya da birleşen ekip dalı): aşağıda yeni süreçte yeniden başlar
            if tazele is not None:
                tazele_cagir(ayar, tazele)  # öbür makineden çekilen kod da kurulumu eskitir
            p = sonraki(ayar, gozetimsiz=True, saat=saat, baglam_denetle=False)
        kisi_dur = isaret.exists() and _kisi_isareti(isaret)
        if p.startswith("DUR") and not kisi_dur and iz() != ilk_iz:
            # 2026-12-10: bekleyen sürücü motor değişikliğini yalnız madde bitince görüyordu; madde alamayan sürücü eski
            # kodla saatlerce ekip dalı sınadı, düzeltme devreye girmedi.
            olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
            canli_bitir(ayar, "motor kodu değişti: sürücü yeniden başlıyor")
            return "YENİDEN " + devret(ayar, azami=azami - tur, baslat=baslat, kip=kip)
        if p.startswith("DUR") and kisi_dur:
            sonuc = _dur("dur isteği (kişi döndü)")
            break
        if bosta_neden is not None:
            bekleyis_bitti(ayar)
        if tazele is not None and p.startswith("PAKET "):
            tazele_cagir(ayar, tazele)  # önceki maddenin commit'i ve ekip çekişi kurulumu eskitmiş olabilir
        if p.startswith("DUR limit") and bekle and (d := yedek_motor.bekleme_limiti(ayar, saat())) and d[1]:
            _limit_bekle(ayar, d, uyku, saat)  # kayıt yok: madde [/] kalır, sıfırlanınca ilk o sürer
            continue
        if p.startswith("DUR"):
            sonuc = p
            break
        kod = p.split(None, 2)[1] if p.startswith("PAKET ") else ""
        mm = re.search(r"model: (\w+) · efor: (\w+)", p)
        model, efor = (mm.group(1), mm.group(2)) if mm else ("sonnet", "medium")
        h = Harita.yukle(ayar)
        m = next((x for x in h.maddeler.values() if x.kod == kod), None)
        if m is None:
            if surekli:  # 2026-12-10: harita o an yeniden yazılıyor olabilir; koşu durmaz, kısa bekleyip yeniden seçer
                olay.yaz(ayar.durum_dizini, "kos_paket_yok", kod=kod or p[:80])
                uyku(KISA_BEKLE_SN)
                continue
            sonuc = _dur(f"paket maddesi bulunamadı: {kod}")
            break
        model, efor = tekrar.get(m.id, (model, efor))
        canli_yer(ayar, "sürücü", saat)
        from . import duraklat, koruma

        git_once = koruma.git_durumu(ayar)
        koruma_ref = koruma.nokta(ayar, f"{m.kod} öncesi", saat())  # ağaca dokunmaz; kayıpta dönüş noktası
        with _ortam_gecici("YH_KOS_SURUCU", "1"):  # işçinin `yh bitti`si elle commit atmasın: commit'i sürücü atar
            from .eko import yineleme

            istek = yineleme.surucu_eki(ayar, p)  # EKO-IDX-10: `surucu::` komutu işçiden önce koşar
            if calistir is claude_calistir:
                from .eko.yurutme import claude_adapter

                rc, cikti = claude_adapter(calistir, ayar, f"[ctx:atla]\n{istek}\n\n{SOZLESME}", model, efor)
            else:
                rc, cikti = calistir(ayar, f"[ctx:atla]\n{istek}\n\n{SOZLESME}", model, efor)
        from . import yuva

        yuva.asama_yaz(ayar, "kayit", saat)  # MOT-HRT-48b: işçi döndü; denetim, kayıt, commit sürücüde
        from .sira import dosyalar as _bildirilen

        isci_dosya = {*(yazi_kaydi(ayar, m.id) or []), *_bildirilen(m)}  # başka oturumun ilgisiz commit'i durdurmaz
        if ihlal := koruma.ihlal_izi(ayar, git_once, isci_dosya):  # MOT-KOS-50b: kanca kaçırırsa da dur, kayıt yapma
            olay.yaz(ayar.durum_dizini, "kos_git_ihlal", id=m.id, iz=ihlal, ref=koruma_ref)
            metin = (
                f"git ihlali: {m.kod} işçisi sırasında {ihlal}; çalışma ağacının önceki hâli "
                f"{koruma_ref or 'yok (ağaç temizdi)'} adıyla duruyor; geri dönüş kişiye sorulur"
            )
            if surekli:  # 2026-12-10 kişi isteği "koşu engelde durmasın": madde `[!]` + sorun, sıra sürer
                ihlal_atla(ayar, m, metin)
                yuva.asama_sil(ayar, "kayit", saat)
                _bildir(ayar, bildir, "yh: git ihlali, madde atlandı", f"{m.kod}: {ihlal[:120]}")
                continue
            sonuc = _dur(metin.replace("; çalışma", "; madde [/] kalır, çalışma", 1))
            break
        limit_yaz(ayar, limit_ayikla(cikti), saat())
        dolu = limit_doldu(ayar, saat())
        _motor_ayari = str(ayar.ham.get("kos", {}).get("motor", "oto")).strip().lower() or "oto"
        _claude_calisti = (not yedek_motor.yedekte_mi(ayar, m.id)) and _motor_ayari in ("claude", "oto")
        _limit_hatasi = bool(LIMIT_DESENI.search(cikti))
        _yk = yedek_motor.karar(ayar, m, saat(), baslat=False)
        _yedek_acik = bool(_yk and _yk.yedek)
        _claude_limit = _claude_calisti and (dolu or _limit_hatasi)
        _diger_limit = (not _claude_calisti) and _limit_hatasi and not _yedek_acik
        if rc != 0 and (_claude_limit or _diger_limit):
            olay.yaz(
                ayar.durum_dizini,
                "kos_limit",
                id=m.id,
                limit=dolu[0] if dolu else None,
                sifirlanma=dolu[1] if dolu else None,
                ozet=_ozet(cikti)[:300] or None,
            )
            _sahiplik_birak(ayar, m.id)
            if dolu and dolu[1] and bekle:
                _limit_bekle(ayar, dolu, uyku, saat)
                continue
            sonuc = (
                limit_dur_metni(ayar, dolu) + f" · {m.kod} madde [/] kalır"
                if dolu
                else _dur(f"limit: {m.kod} oturumu limite takıldı, madde [/] kalır (sonra yh kos sur)")
            )
            _devir_karti(ayar)
            break
        if duraklat.duraklatildi_mi(ayar, m.id):  # MOT-HRT-37c: duraklatılan işçi deneme sayılmaz, kayıt yapılmaz, sürücü durur
            canli_temizle(ayar)
            olay.yaz(ayar.durum_dizini, "kos_duraklat", id=m.id, madde=m.kod)
            if surekli:  # 2026-12-10: Duraklat yalnız o maddeyi bekletir; koşu öteki işlerle sürer (devam edince sıraya döner)
                yuva.asama_sil(ayar, "kayit", saat)
                continue
            sonuc = _dur(f"duraklatıldı: {m.kod} (madde [/] kalır; yh devam {m.kod})")
            break
        # kaydet tabanı siler: önce al
        oto = bool(dal) or koruma.acik_mi(ayar)  # MOT-KOS-50e: gündüz koşusu da commit'ler (K-0139)
        degisen = commit_yollari(ayar, m.id, madde_degisenleri(ayar, m.id)) if oto else []
        ozet = _ozet(cikti) if rc == 0 else f"claude çıkış {rc}: {_ozet(cikti)}"
        k = kaydet(ayar, m.id, ozet, kullanim_ayikla(cikti, ayrinti=True))
        if oto and k.startswith("TAMAM"):
            yollar = sorted(set(degisen) | set(koruma.kasa_yollari(ayar, koruma.degisenler(ayar))))
            madde_commit(ayar, Harita.yukle(ayar).madde(m.id), yollar, "yh gece" if gece else "yh kos")
            from . import ekip_kos

            if itildi := ekip_kos.ana_it(ayar):  # K-0323: ana biten işi hemen iter; üye görür, sahiplik kalkar
                olay.yaz(ayar.durum_dizini, "ekip_ana_it", id=m.id, sonuc=itildi[:200])
            # 2026-12-10 kişi kararı: hazır iş varken laptop dalı sınanmaz. Commit'ten sonra sınırsız dal sınaması (dal
            # başı ~15 dk) masaüstünü C diski işinden alıkoydu. Dallar yalnız boşta / limit beklerken alınır (bosta_bekle,
            # ekip_bekle, _limit_uyku, ekip dinle).
        olay.yaz(ayar.durum_dizini, "kos_sur_tur", id=m.id, sonuc=k.split(None, 1)[0])
        gorunum_yenile(ayar)  # MOT-HRT-38: madde bitince harita commit ve sıradaki işle güncel
        _kuyruk_uygula(ayar)  # madde arası: sohbetten gelen yazılar sırayla (MOT-KOS-32b)
        _istek_uygula(ayar)  # madde arası: panel istekleri ilgili alanda madde olur (MOT-KOS-37b)
        _cozulen_sorunlari_kapat(ayar)  # çözüm maddesi bittiği hâlde açık kalan sorun panelde kalmasın
        yuva.asama_sil(ayar, "kayit", saat)
        if tm := re.search(r"model: (\w+) · efor: (\w+)", k):
            tekrar[m.id] = (tm.group(1), tm.group(2))
        if k.startswith("DUR"):
            if Harita.yukle(ayar).madde(m.id).kutu == "?":
                _bildir(ayar, bildir, "yh: soru açıldı", f"{m.kod}: {k[:150]}")
                continue  # soru: madde [?] kalır, zincir başka hazır maddeyle sürer (MOT-KOS-19)
            if surekli and engelde_surer(ayar, m.id, k):
                _bildir(ayar, bildir, "yh: madde engellendi", f"{m.kod}: {k[:150]}")
                continue  # MOT-KOS-128d: sorunla kapanan madde [!] kalır, sürekli koşu sıradakiyle sürer
            sonuc = k
            break
        dur_var = isaret.exists() and (not gece or _kisi_isareti(isaret))
        if iz() != ilk_iz and azami - tur - 1 > 0 and not dur_var:  # motor kodu değişti: yeni süreçte yeniden başla
            # dur isteği varsa yeniden başlatma yok: yeni süreç işareti siler, kişinin Durdur'u kaybolurdu
            olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
            canli_bitir(ayar, "motor kodu değişti: sürücü yeniden başlıyor")
            return "YENİDEN " + devret(ayar, azami=azami - tur - 1, baslat=baslat, kip=kip)
    olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden=sonuc)
    canli_bitir(ayar, sonuc)
    with contextlib.suppress(OSError):
        isaret.unlink()
    gorunum_yenile(ayar)  # MOT-HRT-38: koşu durunca kokpit "çalışmıyor" ve son çıkışı gösterir
    _kuyruk_uygula(ayar)  # bitişte kalanlar (canlı dosya kalktı: yeni yazılar doğrudan gider)
    if bool(dal) or koruma_acik(ayar):  # MOT-KOS-92: N'ye varmamış birikmiş işler de koşu sonunda tam takımı görür
        try:  # gece kipinde sonuç beklenir: rapora girer
            tam_takim_turu(ayar, gece, son=True)
        except Exception as e:  # noqa: BLE001
            olay.yaz(ayar.durum_dizini, "kos_tam_takim", sonuc="hata", neden=f"{type(e).__name__}: {e}"[:200])
    rapor_yaz(ayar, baslangic, sonuc)
    _bildir(ayar, bildir, "yh: kos sur durdu", sonuc)
    return sonuc


def _kuyruk_uygula(ayar: Ayar) -> list[str]:
    """Yazma kuyruğunu uygular; hata sürücüyü durdurmaz (olaya yazılır). Dönüş: uygulanan kayıtlar."""
    from . import kuyruk, olay

    try:
        return kuyruk.uygula(ayar)
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "kos_kuyruk_hata", dosya="", neden=f"{type(e).__name__}: {e}"[:200])
        return []


def _bekleyis_yazilari(ayar: Ayar) -> bool:
    """Boşta / ekip bekleyişinde kuyruk ve istekler uygulanır. Eskiden yalnız madde bitince uygulanıyordu: iş yokken
    eklenen madde kuyrukta kalıyor, koşu sonsuza dek boş bekliyordu (2026-12-09). Kuyruktan yazı geldiyse True."""
    yapilan = _kuyruk_uygula(ayar)
    _istek_uygula(ayar)
    return bool(yapilan)


def _cozulen_sorunlari_kapat(ayar: Ayar) -> None:
    """Çözüm maddesi biten açık sorunları yeniden kapatmayı dener; hata sürücüyü durdurmaz (olaya yazılır)."""
    from . import islem, olay

    try:
        islem.cozulenleri_kapat(ayar)
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "kos_sorun_kapat_hata", neden=f"{type(e).__name__}: {e}"[:200])


def _istek_uygula(ayar: Ayar) -> None:
    """İstekleri madde yapar; hata sürücüyü durdurmaz (olaya yazılır)."""
    from . import olay

    try:
        istek.uygula(ayar)
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "kos_istek_hata", neden=f"{type(e).__name__}: {e}"[:200])


def devret_gunlugu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "kos_devret.log"


def _surucu_baslat(komut: list[str], gunluk: Path) -> int:
    """Sürücüyü bu sohbetten bağımsız süreçte başlat (sohbet kapansa da sürer)."""
    import sys

    ortam = hedef_ortami(dict(os.environ))
    ortam.pop("CLAUDE_CODE_SESSION_ID", None)  # sürücü ana sohbetin oturumu değil; alt oturumlar kendi kimliğini alır
    ortam["YH_KOS_SURUCU"] = "1"
    ortam["PYTHONPATH"] = str(Path(__file__).resolve().parents[1]) + os.pathsep + ortam.get("PYTHONPATH", "")
    ek: dict[str, object] = {}
    if os.name == "nt":
        # Gizli konsol, çocuklara (claude, git) miras kalır; DETACHED_PROCESS'te her çocuk kendi penceresini açar
        ek["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        ek["start_new_session"] = True
    with gunluk.open("ab") as g:
        s = subprocess.Popen(  # noqa: S603
            [sys.executable, "-P", *komut],  # -P: hedef kökteki dosyalar motorun modüllerini gölgelemez
            cwd=komut[komut.index("--kok") + 1] if "--kok" in komut else None,  # sürücü hedef kökte (MOT-PRJ-5a)
            stdin=subprocess.DEVNULL,
            stdout=g,
            stderr=subprocess.STDOUT,
            env=ortam,
            **ek,  # type: ignore[call-overload]
        )
    return int(s.pid)


def yasiyor(pid: int) -> bool:
    """Süreç hâlâ çalışıyor mu (Windows: OpenProcess + GetExitCodeProcess; POSIX: kill 0)."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        k = ctypes.windll.kernel32
        tut = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not tut:
            return False
        try:
            kod = wintypes.DWORD()
            return bool(k.GetExitCodeProcess(tut, ctypes.byref(kod))) and kod.value == 259  # STILL_ACTIVE
        finally:
            k.CloseHandle(tut)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def surec_dogumu(pid: int) -> float | None:
    """Sürecin başlama zamanı (yalnız Windows; bilinmiyorsa None). Pid yeniden kullanılmış mı diye bakılır."""
    if os.name != "nt" or pid <= 0:
        return None
    import ctypes
    from ctypes import wintypes

    k = ctypes.windll.kernel32
    tut = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not tut:
        return None
    try:
        z = [wintypes.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(tut, *(ctypes.byref(x) for x in z)):
            return None
        return float(((z[0].dwHighDateTime << 32) + z[0].dwLowDateTime) / 1e7 - 11644473600)
    finally:
        k.CloseHandle(tut)


def _agac_oldur(pid: int) -> None:
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)


TAKILI_PAY_SN = 1800  # işçi süresi (`[kos] oturum_sn`) dolduktan sonra sürücüye tanınan pay
DOGUM_PAY_SN = 120


def takili(ayar: Ayar, kayit: dict[str, Any], saat: Callable[[], float] = time.time,
           dogum: Callable[[int], float | None] = surec_dogumu) -> str:
    """Pid'i yaşayan sürücü gerçekten çalışıyor mu. `baska`: pid artık başka sürecin (sürücü ölmüş); `takildi`: canlı
    kayıt işçi süresi + paydan uzun süredir yazılmadı, limit / duraklatma da yok; "" = çalışıyor. Sürecin kimliği
    doğrulanamıyorsa "" (yanlış süreç kapatılmaz)."""
    d = dogum(int(kayit.get("pid") or 0))
    try:
        basladi = datetime.fromisoformat(str(kayit.get("zaman"))).timestamp()
    except ValueError:
        return ""
    if d is None:
        return ""
    if abs(d - basladi) > DOGUM_PAY_SN:
        return "baska"
    from . import duraklat

    if duraklat.duraklatildi_mi(ayar):  # kişi duraklattı: sessizlik beklenir
        return ""
    v, simdi = canli_oku(ayar), saat()
    a = v.get("asama")
    son = max(basladi, float(v.get("guncelleme") or 0), float(a.get("bitis") or 0) if isinstance(a, dict) else 0.0)  # type: ignore[arg-type]
    return "takildi" if simdi - son > int(ayar.ham.get("kos", {}).get("oturum_sn", 3600)) + TAKILI_PAY_SN else ""


def devret(
    ayar: Ayar,
    azami: int = 100,
    zorla: bool = False,
    baslat: Callable[[list[str], Path], int] | None = None,
    canli: Callable[[int], bool] = yasiyor,
    kip: str = "gece",
    dogum: Callable[[int], float | None] = surec_dogumu,
    oldur: Callable[[int], None] = _agac_oldur,
) -> str:
    """K-0024: bağlam eşiğinde zincir durmaz; gece sürücüsü (`kos sur`) ayrı süreçte başlar. Aynı anda tek sürücü;
    kayıttaki sürücü ölmüşse (çöktü, bilgisayar kapandı) `--zorla` gerekmez (MOT-KOS-20c); takılmışsa da gerekmez:
    eski süreç kapatılır, yenisi başlar. S-0149: bakma + başlatma + kayıt tek kilit altında; sürücünün kendi yeniden başlatması
    ile bekçi aynı anda gelirse ikincisi kilidi bekler, birincinin `kos_devret` kaydını görür ve ZATEN SÜRÜYOR döner."""
    from . import olay

    with olay.Kilit(ayar.durum_dizini, bekle=120.0, ad="kos_devret.kilit"):
        return _devret_kilitli(ayar, azami, zorla, baslat, canli, kip, dogum, oldur)


def _devret_kilitli(
    ayar: Ayar,
    azami: int,
    zorla: bool,
    baslat: Callable[[list[str], Path], int] | None,
    canli: Callable[[int], bool],
    kip: str,
    dogum: Callable[[int], float | None],
    oldur: Callable[[int], None],
) -> str:
    from . import hazirla, olay

    olaylar = olay.oku(ayar.durum_dizini)
    son = next((o for o in reversed(olaylar) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None)
    if son and son.get("olay") == "kos_devret" and not zorla:
        pid = int(son.get("pid") or 0)
        hal = takili(ayar, son, dogum=dogum) if canli(pid) else "yok"
        if hal == "takildi":
            oldur(pid)
        if not hal or (hal == "takildi" and canli(pid)):
            bek = olaylar[-1] if olaylar[-1].get("olay") == "kos_ekip_bekle" else {}
            ek = f" · bekliyor: {str(bek.get('neden')).removeprefix('DUR ')}" if bek else ""
            ek += " · takılmış, kapatılamadı" if hal else ""
            return f"ZATEN SÜRÜYOR pid {pid} · günlük {devret_gunlugu(ayar)} (yh kos durum){ek}"
        ne = "takılmıştı, kapatıldı" if hal == "takildi" else "yaşamıyor"
        olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden=f"ölü sürücü: pid {pid} {ne} (devret yeniden başlattı)")
    # MOT-KOS-62d: sürücüden önce sorun + ders maddeleri, sonra sıra düzenle; MOT-KOS-113: hedef maddeler sınırda kalır
    azami, hazir = hazirla.sinirli_baslangic(ayar, azami)
    komut = ["-m", "yolharitasi", "--kok", str(ayar.kok), "kos", "sur", "--kip", kip, "--azami", str(azami)]
    pid = (baslat or _surucu_baslat)(komut, devret_gunlugu(ayar))
    olay.yaz(ayar.durum_dizini, "kos_devret", pid=pid, azami=azami, kip=kip)
    son_satir = f"DEVREDİLDİ pid {pid} · günlük {devret_gunlugu(ayar)} · rapor {rapor_yolu(ayar)}"
    return f"{son_satir}\n{hazir}" if hazir else son_satir


# Sürücü bu nedenlerle durduysa yeniden başlamak doğru: çökme, limit, tur sınırı, kod değişimi. Plan bitti / soru / dur isteği /
# sorun açılan madde gibi kişi kararı isteyen çıkışlarda bekçi başlatmaz.
_BEKCI_YENIDEN = ("azami tur", "limit", "ölü sürücü", "motor kodu değişti")


def bekci(
    ayar: Ayar,
    azami: int = 100,
    baslat: Callable[[list[str], Path], int] | None = None,
    canli: Callable[[int], bool] = yasiyor,
    dogum: Callable[[int], float | None] = surec_dogumu,
) -> str:
    """MOT-KOS-36f: ölü gece sürücüsünü yeniden başlatır (Windows görevi / cron düzenli çağırır). Başlatmaz: sürücü
    yaşıyorsa, hiç gece koşusu başlamadıysa, kos kipiydi, çıkış kişi kararı istiyorsa (plan bitti, soru, dur isteği, sorun),
    ya da hazır iş kalmadıysa. Çıktı tek satır: `BAŞLATILDI …` | `SÜRÜYOR …` | `BAŞLATMADI <neden>`."""
    from . import olay

    kayit = olay.oku(ayar.durum_dizini)
    son = next((o for o in reversed(kayit) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None)
    if son is None:
        return "BAŞLATMADI: hiç koşu başlamamış (önce yh kos devret)"
    devret_kaydi = next((o for o in reversed(kayit) if o.get("olay") == "kos_devret"), None)
    if devret_kaydi is None or devret_kaydi.get("kip", "gece") != "gece":
        return "BAŞLATMADI: son koşu gece kipi değil"
    if son.get("olay") == "kos_devret":
        pid = int(son.get("pid") or 0)
        if canli(pid) and not takili(ayar, son, dogum=dogum):
            return f"SÜRÜYOR pid {pid}"
    else:
        neden = str(son.get("neden", ""))
        if not any(a in neden for a in _BEKCI_YENIDEN):
            return f"BAŞLATMADI: çıkış kişi kararı istiyor ({neden[:100]})"
    if dur_isareti(ayar).exists():
        return "BAŞLATMADI: dur isteği var (kişi döndü)"
    hazir = sonraki(ayar, baslat=False, gozetimsiz=False, baglam_denetle=False)
    if not (hazir.startswith("PAKET") or hazir.startswith("DUR limit")):
        return f"BAŞLATMADI: hazır iş yok ({hazir[:100]})"
    sonuc = devret(ayar, azami=azami, baslat=baslat, canli=canli, kip="gece", dogum=dogum)
    if sonuc.startswith("ZATEN SÜRÜYOR"):
        return "SÜRÜYOR " + sonuc.removeprefix("ZATEN SÜRÜYOR ")
    olay.yaz(ayar.durum_dizini, "kos_bekci", sonuc=sonuc[:120])
    return "BAŞLATILDI " + sonuc


def yeniden_baslanir(ayar: Ayar) -> bool:
    """Son koşu kişi kararı istemeden mi durdu (ölü sürücü, limit, tur sınırı, kod değişimi)?"""
    from . import olay

    kayit = olay.oku(ayar.durum_dizini)
    son = next((o for o in reversed(kayit) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None)
    if son is None or son.get("olay") == "kos_devret":  # bitiş yazmadan yok olan sürücü
        return True
    return any(a in str(son.get("neden", "")) for a in _BEKCI_YENIDEN)


def suruyor(ayar: Ayar, canli: Callable[[int], bool] | None = None) -> bool:
    """Projede koşu yürüyor mu: yaşayan zincir ya da az önce devredilmiş, henüz canlı kaydını yazmamış sürücü."""
    from . import olay

    canli = canli or yasiyor
    if baska_zincir(ayar, canli=canli):
        return True
    kayit = olay.oku(ayar.durum_dizini)
    son = next((o for o in reversed(kayit) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None)
    return bool(son and son.get("olay") == "kos_devret" and canli(int(son.get("pid") or 0)))


# Kutu işareti -> dış ajanın okuduğu durum adı
_IZLEM_DURUMU = {"x": "bitti", "-": "iptal", "/": "suruyor", "?": "soru", "!": "engel"}


def izle(ayar: Ayar, kodlar: list[str], canli: Callable[[int], bool] | None = None) -> dict[str, Any]:
    """Verilen maddelerin (yalnız yapraklar) koşudaki durumu, JSON'a hazır (MOT-BAS-135b)."""
    h = Harita.yukle(ayar)
    yapraklar = [m for k in kodlar if k.lower() in h.maddeler and (m := h.madde(k)).yaprak]
    maddeler = [{"kod": m.kod, "durum": _IZLEM_DURUMU.get(m.kutu, "bekliyor")} for m in yapraklar]
    return {
        "maddeler": maddeler,
        "toplam": len(maddeler),
        "biten": sum(x["durum"] in ("bitti", "iptal") for x in maddeler),
        "calisiyor": suruyor(ayar, canli),
        "son_cikis": son_cikis(ayar) or "",
    }


def _devir_karti(ayar: Ayar) -> None:
    from . import devir

    with contextlib.suppress(Exception):  # kart yazılamasa da sürücü durumu kaybolmasın
        devir.kart(ayar)


EKIP_BEKLE_SN = 300
EKIP_BEKLE_AZAMI_SN = 12 * 3600
KISA_BEKLE_SN = 15  # uyanık bekleyişin adımı: yeni iş / cevap / Durdur bu kadar sürede görülür
UZAK_BAKIS_SN = 60  # uyanık bekleyişte uzak (ekip merkezi) ref'lerine bakma aralığı
# Bekleyen sürücüyü erken uyandıran olaylar: kişinin cevabı, yeni / biten / açılan iş, panel isteği, kuyruk.
UYANDIRAN = frozenset({
    "cevap", "karar", "onden_cevap", "kapi_onay", "ekle", "bitti", "iptal", "sorun_kapandi", "yeniden_acildi", "devam",
    "istek_ekle", "istek_madde", "kos_kuyruk_ekle", "ajan_baslat", "fikir_yerlesti", "plan", "faz_tasindi", "kisi_commit",
})


class Uyandirici:
    """Uyanık bekleyişin değişiklik sezicisi (2026-12-10 kişi isteği: koşu boşta 5 dk kör beklemesin). Yerelde: olay
    günlüğüne eklenen `UYANDIRAN` olay, alan notlarının değişmesi (kişi Obsidian'da kutu işaretledi). Ekipte
    `UZAK_BAKIS_SN`'de bir: ekip merkezinin ana dalı ve sahiplik ref'leri (öbür makine işi bitirdi / bıraktı)."""

    def __init__(self, ayar: Ayar, saat: Callable[[], float] = time.time) -> None:
        self.ayar, self.saat = ayar, saat
        self.yol = ayar.durum_dizini / "olaylar.jsonl"
        self.konum = self._boy()
        self.notlar = self._not_imzasi()
        self.uzak_zaman = saat()
        self.uzak = self._uzak_imzasi() if self._ekipte() else ""

    def _boy(self) -> int:
        try:
            return self.yol.stat().st_size
        except OSError:
            return 0

    def _ekipte(self) -> bool:
        from . import ekip_kos

        try:
            return bool(ekip_kos.rol(self.ayar.kok))
        except Exception:  # noqa: BLE001
            return False

    def _not_imzasi(self) -> tuple[int, float]:
        d = self.ayar.harita / "alanlar"
        try:
            zamanlar = [p.stat().st_mtime for p in d.rglob("*.md")]
        except OSError:
            return (0, 0.0)
        return (len(zamanlar), max(zamanlar, default=0.0))

    def _uzak_imzasi(self) -> str:
        from . import ekip

        try:
            uzak = ekip.uzak_adi(self.ayar.kok)
            kod, cikti, _ = ekip._git(self.ayar.kok, "ls-remote", uzak, "refs/heads/*", ekip.ONEK + "*")
        except Exception:  # noqa: BLE001  ağ yoksa uzak bakış yalnız susar
            return self.uzak if hasattr(self, "uzak") else ""
        return cikti if kod == 0 else (self.uzak if hasattr(self, "uzak") else "")

    def _yeni_olay(self) -> bool:
        boy = self._boy()
        if boy == self.konum:
            return False
        if boy < self.konum:  # günlük arşivlendi / kısaldı
            self.konum = boy
            return True
        try:
            with self.yol.open("rb") as f:
                f.seek(self.konum)
                ek = f.read(boy - self.konum)
        except OSError:
            return False
        self.konum = boy
        for satir in ek.decode("utf-8", errors="replace").splitlines():
            try:
                k = json.loads(satir)
            except ValueError:
                continue
            if isinstance(k, dict) and k.get("olay") in UYANDIRAN:
                return True
        return False

    def degisti(self) -> str:
        """Bekleyiş bitmeli mi: neden ("" = değişiklik yok)."""
        if self._yeni_olay():
            return "olay"
        n = self._not_imzasi()
        if n != self.notlar:
            self.notlar = n
            return "not"
        if self.uzak and self.saat() - self.uzak_zaman >= UZAK_BAKIS_SN:
            self.uzak_zaman = self.saat()
            u = self._uzak_imzasi()
            if u and u != self.uzak:
                self.uzak = u
                return "uzak"
        return ""


def uyanik_uyku(
    ayar: Ayar, uyku: Callable[[float], None], dur: Callable[[], bool] | None = None, adim: float = KISA_BEKLE_SN,
) -> Callable[[float], None]:
    """Sürücünün boşta / ekip bekleyişi için uyku: `KISA_BEKLE_SN` adımlarla uyur; kişinin Durdur'u, motor kodu
    değişimi ya da `Uyandirici` değişikliği görünce erken döner (sonraki seçim hemen olur). Panel bekleyiş boyunca
    canlı kaydın `nabiz`ını tazeler: sürücü sessiz sanılmaz."""
    def bekle(sn: float) -> None:
        u = Uyandirici(ayar)
        kalan = float(sn)
        while kalan > 0:
            t = min(adim, kalan)
            uyku(t)
            kalan -= t
            canli_nabiz(ayar)
            if (dur and dur()) or dur_isareti(ayar).exists():
                return
            if neden := u.degisti():
                with contextlib.suppress(OSError):
                    from . import olay

                    olay.yaz(ayar.durum_dizini, "kos_uyandi", neden=neden)
                return

    return bekle


def ekip_bekler_mi(ayar: Ayar, p: str) -> bool:
    """Gece kipinde öbür makineyi beklemek doğru mu (kişi isteği 2026-12-06: iki makine aynı zinciri dönüşümlü sürer):
    seçim başka makinenin sahipliğine takıldı ya da hazır iş yok ama başka makine canlı bir işi tutuyor."""
    if "başka makinede" in p:  # sahipli madde, sıra zinciri ya da bağımlılık
        return True
    if not p.startswith("DUR sırada hazır madde yok"):
        return False
    from . import ekip, ekip_kos

    if not ekip_kos.rol(ayar.kok):
        return False
    try:
        liste = ekip.liste(ayar.kok)
    except YhHata:
        return False
    biz = ekip.makine_adi(ayar.kok)
    return any(s.makine != biz and not ekip.bayat(s) for s in liste)


def _oto_al(ayar: Ayar, dur: Callable[[], bool] | None) -> list[str]:
    """Bekleyişte ekip dallarını al (yalnız ana makinede iş yapar). Sınama sürerken panel "laptop dalı alınıyor" görür:
    2026-12-10'a dek bu ~15 dk'lık iş canlı kayda yazılmıyor, panel "takılmış olabilir" diyordu. Hata bekleyişi bozmaz."""
    from . import ekip_kos, olay, yuva

    try:
        with yuva.asama(ayar, "ekip_al"):
            alinan = ekip_kos.oto_al(ayar, dur=dur)
    except Exception as e:  # noqa: BLE001  oto al hatası bekleyişi bozmaz
        alinan = [f"ekip oto al hatası: {type(e).__name__}: {e}"[:200]]
    if alinan:
        olay.yaz(ayar.durum_dizini, "kos_ekip_oto_al", satirlar=alinan[:10])
    return alinan


def ekip_bekle(
    ayar: Ayar, p: str, uyku: Callable[[float], None], dur: Callable[[], bool] | None = None
) -> None:
    """Ana makinede `[ekip] oto_al` açıksa önce bekleyen ekip dalları alınır (sınama + birleşim + push); bir dal
    birleştiyse ya da uzak ana dal alındıysa (`bosta_esitle`) uyunmaz, zincir hemen yeniden seçilir. Canlı kayıt bu
    bekleyişin nedenini taşır: laptop 2026-12-08'de burada bekliyordu, ana dalı hiç almadı, durum satırı da eski
    "1 soru bekliyor" nedenini gösterdi. `dur()` doğruysa (motor kodu değişti) sıradaki dal sınanmaz, uyunmaz."""
    from . import ekip_kos, olay

    alinan = _oto_al(ayar, dur)
    if dur and dur():
        return
    if any("birleşti" in s for s in alinan) or ekip_kos.bosta_esitle(ayar):
        return
    if _bekleyis_yazilari(ayar):  # kuyruktan yeni iş gelmiş olabilir: beklemeden yeniden seç
        return
    olay.yaz(ayar.durum_dizini, "kos_ekip_bekle", neden=p[:200], sn=EKIP_BEKLE_SN)
    if _surucu_mu(ayar):  # bekleyen sürücü takılmış sayılmasın; panel / durum güncel nedeni görsün
        v = canli_oku(ayar)
        v["bekliyor"] = (p[4:].strip() if p.startswith("DUR ") else p)[:200]
        _canli_kaydet(ayar, v, time.time())
    uyku(EKIP_BEKLE_SN)


# MOT-KOS-128a: bu çıkışlar kişi kararı ya da kurtarma ister; sürekli koşu da durur. Ötekilerde bekleyip yeniden seçer.
SERT_DUR = (
    "git ihlali", "paket maddesi bulunamadı", "duraklatıldı", "kesildi", "motor kodu değişti", "başlatılamadı",
    "dur isteği",
)


def bosta_bekler_mi(p: str) -> bool:
    """Kişi isteği 2026-12-07 (MOT-KOS-128a): gece kipi kişi durdurana kadar sürer. Soru bekliyor, sorgu, hazır iş yok,
    başka oturumdaki madde gibi `DUR` çıkışlarında sürücü kapanmaz; bekler, yeniden seçer. Limit kendi yolunda bekler."""
    return p.startswith("DUR") and not p.startswith("DUR limit") and not any(s in p for s in SERT_DUR)


def ihlal_atla(ayar: Ayar, m: Madde, metin: str) -> None:
    """Git ihlali sürekli koşuyu durdurmaz (2026-12-10 kişi isteği): madde `[!]` olur, sorun geri dönüşü kişiye sorar
    (çalışma ağacının önceki hâli koruma ref'inde), ekipte sahiplik bırakılır; sıra başka maddeyle sürer."""
    from . import ekip, ekip_kos, islem, olay

    try:
        if Harita.yukle(ayar).madde(m.id).kutu != "!":
            islem.sorun(ayar, m.id, f"{m.kod}: git ihlali, işçi sırasında ağaç değişti", "engel", belirti=metin[:600])
    except (YhHata, OSError) as e:
        olay.yaz(ayar.durum_dizini, "kos_ihlal_sorun_hata", id=m.id, neden=f"{type(e).__name__}: {e}"[:200])
    if ekip_kos.rol(ayar.kok):
        with contextlib.suppress(YhHata):
            ekip.birak(ayar.kok, m.id)
    olay.yaz(ayar.durum_dizini, "kos_engel_atla", id=m.id, neden=metin[:200])


def engelde_surer(ayar: Ayar, kimlik: str, k: str) -> bool:
    """MOT-KOS-128d: madde sorunla kapandı (`[!]`, sorun açıldı) ve çıkış sert değil: sürekli koşu durmaz, olay yazar."""
    from . import olay

    if any(s in k for s in SERT_DUR) or Harita.yukle(ayar).madde(kimlik).kutu != "!":
        return False
    olay.yaz(ayar.durum_dizini, "kos_engel_atla", id=kimlik, neden=k[4:204])
    return True


def bosta_bekle(
    ayar: Ayar,
    p: str,
    uyku: Callable[[float], None],
    onceki: str | None,
    dur: Callable[[], bool] | None = None,
) -> str:
    """Boşta bekleyiş: neden değişince bir olay (`kos_bosta_bekle`), ana makinede ekip dalları alınır, canlı kayıt
    tazelenir (bekçi takılı saymasın), `EKIP_BEKLE_SN` uyunur. Dönüş: bu bekleyişin nedeni (sonraki çağrıya `onceki`).
    `dur()` doğruysa (motor kodu değişti) sıradaki dal sınanmaz, uyunmaz."""
    from . import ekip_kos, olay

    neden = p[4:].strip()[:200] if p.startswith("DUR ") else p[:200]
    if neden != onceki:
        olay.yaz(ayar.durum_dizini, "kos_bosta_bekle", neden=neden, sn=EKIP_BEKLE_SN)
    if ekip_kos.rol(ayar.kok):
        alinan = _oto_al(ayar, dur)
        if dur and dur():
            return neden
        if any("birleşti" in s for s in alinan) or ekip_kos.bosta_esitle(ayar):
            return neden  # yeni iş gelmiş olabilir: beklemeden yeniden seç
    if _bekleyis_yazilari(ayar):
        return neden
    if _surucu_mu(ayar):
        v = canli_oku(ayar)
        v["bekliyor"] = neden
        _canli_kaydet(ayar, v, time.time())
        from . import yuva

        with yuva.asama(ayar, "bosta"):  # panel "ajan arası" değil "boşta" göstersin
            uyku(EKIP_BEKLE_SN)
        return neden
    uyku(EKIP_BEKLE_SN)
    return neden


def bekleyis_bitti(ayar: Ayar) -> None:
    """Boşta bekleyiş bitti: canlı kayıttaki `bekliyor` silinir (durum satırı yeniden maddeyi gösterir)."""
    v = canli_oku(ayar)
    if v.pop("bekliyor", None) is not None:
        _canli_kaydet(ayar, v, time.time())


def tazele_cagir(ayar: Ayar, tazele: Callable[[Ayar], object]) -> None:
    """Kurulum tazeleme koşuyu hiçbir zaman düşürmez (MOT-KOS-128b)."""
    from . import olay

    try:
        tazele(ayar)
    except Exception as e:  # noqa: BLE001
        with contextlib.suppress(OSError):
            olay.yaz(ayar.durum_dizini, "kurulum_tazele_hata", hata=f"{type(e).__name__}: {e}"[:300])


def _sahiplik_birak(ayar: Ayar, id_: str) -> None:
    """Ekip kipinde artık yürütülmeyen (limitte bekleyen / durdurulan) maddenin sahipliğini bırakır."""
    from . import ekip, ekip_kos

    if ekip_kos.rol(ayar.kok):
        with contextlib.suppress(YhHata):
            ekip.birak(ayar.kok, id_)


def _limit_uyku(ayar: Ayar, sn: float, uyku: Callable[[float], None], saat: Callable[[], float]) -> bool:
    """Limit bekleyişi. Kişinin Durdur'u (ekip kipinde de, tek makinede de) beklenmeden görülür.
    Ekip kipinde arada öbür makinenin dalları alınır, bekleyen sorular modelsiz cevaplanır.
    Döner: süre doldu mu (False = kişi durdurdu)."""
    from . import ekip_kos, olay, vekil

    ekip_acik = bool(ekip_kos.rol(ayar.kok))
    isaret = dur_isareti(ayar)
    if not ekip_acik:
        if isaret.exists() and _kisi_isareti(isaret):
            return False
        if uyku is time.sleep:
            uyanik_uyku(ayar, uyku)(sn)
        else:
            uyku(sn)
        return not (isaret.exists() and _kisi_isareti(isaret))
    adim_uyku = uyanik_uyku(ayar, uyku) if uyku is time.sleep else uyku
    bitis = saat() + sn
    while sn > 0 and saat() < bitis:
        if isaret.exists() and _kisi_isareti(isaret):
            return False
        vekil.surucu_gecisi(ayar)
        try:
            alinan = ekip_kos.oto_al(ayar)
        except Exception as e:  # noqa: BLE001  oto al hatası bekleyişi bozmaz
            alinan = [f"ekip oto al hatası: {type(e).__name__}: {e}"[:200]]
        if alinan:
            olay.yaz(ayar.durum_dizini, "kos_ekip_oto_al", satirlar=alinan[:10])
        adim_uyku(min(sn, EKIP_BEKLE_SN))
        sn -= EKIP_BEKLE_SN
    return not (isaret.exists() and _kisi_isareti(isaret))


def _limit_bekle(ayar: Ayar, dolu: tuple[str, float | None], uyku: Callable[[float], None], saat: Callable[[], float]) -> None:
    """Önce dolmamış öbür hesaba geç (`kos_hesap_gecis`, bekleme yok). Hepsi doluysa devir kartı + olay, sonra en erken
    resetsAt'e kadar bekle; o hesabın o limiti sıfırlanmış sayılır ve sürücü o hesaba geçer."""
    from . import olay

    simdi = saat()
    uygun, _ = hesap_dizinleri(ayar)
    sira = [(d, _etiket(d.name)) for d in uygun]
    su = hesap_etiketi()
    for d, et in sira:
        if et != su and limit_doldu(ayar, simdi, et) is None:
            _hesap_gec(ayar, su, et, d, dolu[0])
            return
    ad, sifirla = dolu
    et_bekle = su
    for _d, et in sira:  # en erken sıfırlanan hesap
        o = limit_doldu(ayar, simdi, et)
        if o and o[1] and (sifirla is None or o[1] < sifirla):
            ad, sifirla, et_bekle = o[0], o[1], et
    olay.yaz(ayar.durum_dizini, "kos_limit_bekle", limit=ad, sifirlanma=sifirla, hesap=et_bekle)
    _devir_karti(ayar)
    from . import yuva

    with yuva.asama(ayar, "limit", saat, bitis=sifirla):  # MOT-HRT-48b
        if not _limit_uyku(ayar, max(0.0, (sifirla or 0) - saat()) + 5, uyku, saat):
            return  # kişi durdurdu: limit dolu kalır, sürücü döngüsü dur isteğini görür
    limit_yaz(ayar, {ad: {"utilization": 0.0, "resetsAt": None}}, saat(), et_bekle)
    if et_bekle != su:
        _hesap_gec(ayar, su, et_bekle, next(d for d, et in sira if et == et_bekle), ad)


def _hesap_gec(ayar: Ayar, kimden: str, kime: str, dizin: Path, limit: str) -> None:
    from . import olay

    olay.yaz(ayar.durum_dizini, "kos_hesap_gecis", kimden=kimden, kime=kime, limit=limit)
    os.environ["CLAUDE_CONFIG_DIR"] = str(dizin)  # sur() süreç sonunda eski değeri geri koyar
    _devir_karti(ayar)


def sen_yokken(ayar: Ayar) -> str | None:
    """MOT-KOS-36d: sürücü durduktan sonra kişinin ilk isteğinde bir kez kısa özet: biten, açılan soru, kapanmayan.
    Canlı sürücü varken, yeniden başlayan çıkışta (kod değişti / ölü sürücü) ve aynı bitiş ikinci kez: None."""
    from . import olay

    if (v := canli_oku(ayar).get("surucu")) and isinstance(v, dict) and not canli_bayat(ayar):
        return None
    kayit = olay.oku(ayar.durum_dizini)
    son = next((i for i in range(len(kayit) - 1, -1, -1) if kayit[i].get("olay") == "kos_sur_bitti"), None)
    if son is None:
        return None
    neden = str(kayit[son].get("neden", ""))
    zaman = str(kayit[son].get("zaman", ""))
    isaret = ayar.durum_dizini / "sen_yokken_gorulen"
    if neden.startswith(("motor kodu değişti", "ölü sürücü")):
        return None
    with contextlib.suppress(OSError):
        if isaret.is_file() and isaret.read_text(encoding="utf-8").strip() == zaman:
            return None
    bas = next((i for i in range(son - 1, -1, -1) if kayit[i].get("olay") == "kos_sur_basla"), 0)
    dilim = kayit[bas:son]
    h = Harita.yukle(ayar)

    def kod(k: object) -> str:
        return h.maddeler[str(k)].kod if str(k) in h.maddeler else str(k)

    biten = [kod(k["id"]) for k in dilim if k.get("olay") == "kos_sur_tur" and k.get("sonuc") == "TAMAM"]
    sorular = sorted({kod(k["id"]) for k in dilim if k.get("olay") == "kos_sur_tur" and k.get("sonuc") == "DUR"
                      and str(k.get("id")) in h.maddeler and h.maddeler[str(k["id"])].kutu == "?"})
    kapanmayan = sorted({kod(k["id"]) for k in dilim if k.get("olay") == "kos_deneme"} - set(biten) - set(sorular))
    with contextlib.suppress(OSError):
        isaret.write_text(zaman, encoding="utf-8", newline="\n")
    return (
        f"Sen yokken: {len(biten)} madde bitti" + (f" ({', '.join(biten[:5])}{' …' if len(biten) > 5 else ''})" if biten else "")
        + f" · {len(sorular)} soru açıldı" + (f" ({', '.join(sorular[:5])})" if sorular else "")
        + f" · kapanmayan: {', '.join(kapanmayan[:5]) or '-'}"
        + f" · çıkış: {neden[:100] or '-'}"
    )


def rapor_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "gece_raporu.md"


def _ilk_oturum_satiri(kayit: list[dict[str, Any]], kod: Callable[[str], str]) -> list[str]:
    """MOT-BAS-22: ilk oturumun bulduğu sıradaki iş + girdi token'ı (son ölçüm)."""
    ilk = next((k for k in kayit if k.get("olay") == "ilk_oturum"), None)
    if ilk is None:
        return []
    olc = next((k for k in reversed(kayit) if k.get("olay") == "ilk_oturum_olcum" and k.get("oturum") == ilk.get("oturum")), None)
    sira = kod(str(ilk["id"])) if ilk.get("id") else "-"
    return [f"- İlk oturum: sıradaki {sira} · " + (f"{olc['token']} girdi token'ı" if olc else OLCULEMEDI)]


def sonu_ozeti(ayar: Ayar, kayit: list[dict[str, Any]] | None = None, h: Harita | None = None) -> dict[str, Any]:
    """Koşu sonu özeti verisi (MOT-KOS-48a, F-0025): rapor, durum çıktısı ve devir kartı aynı veriyi okur. Yan etkisiz.
    `commit`: git'in commit'lenmemiş dosyaları madde başına (`maddeler`) ve sahipsiz (`sahipsiz`); `yolda`: koşuda açılan
    sorun, ret, commit hatası, soru. `kayit` verilmezse son koşunun (`kos_sur_basla`'dan beri) olayları. Her satır Türkçe
    tek cümle: `metin` + `ne_yapmali` + (varsa) `kod`."""
    from . import git, gonder, olay

    h = h or Harita.yukle(ayar)
    if kayit is None:
        tum = olay.oku(ayar.durum_dizini)
        bas = next((i for i in range(len(tum) - 1, -1, -1) if tum[i].get("olay") == "kos_sur_basla"), 0)
        kayit = tum[bas:]

    def kod(k: object) -> str | None:
        m = h.maddeler.get(str(k or "").lower()) or h.maddeler.get(str(k or ""))
        return m.kod if m else None

    def ad(k: object) -> str:
        m = h.maddeler.get(str(k or "").lower()) or h.maddeler.get(str(k or ""))
        return (m.deger("sade") or m.baslik)[:80] if m else "bir iş"

    degisen = [y for y in git.commitlenmemis(ayar.kok) if not any(d in f"/{y}" for d in DENETIM_DISI)]
    # MOT-HRT-43: commit düğmesiyle aynı gruplama: bir dosya tek işe, harita kasası ayrı (satır yok), gizli ayrı satır
    oneri = gonder.oner(ayar, h, degisen)
    madde_dosya: dict[str, list[str]] = {g.id: list(g.yollar) for g in oneri.gruplar}
    sahipsiz = list(oneri.sahipsiz)
    for kim in sorted({str(k.get("id")) for k in kayit if k.get("id")}):  # koşuda bu işin yazdığı sahipsiz dosya
        for y in yazi_kaydi(ayar, kim) or []:
            if y in sahipsiz:
                sahipsiz.remove(y)
                madde_dosya.setdefault(kim, []).append(y)
    maddeler = {kod(i) or i: sorted(v) for i, v in madde_dosya.items() if v}
    satirlar: list[dict[str, Any]] = []

    def ekle(tur: str, metin: str, ne: str, k: str | None = None, dosyalar: list[str] | None = None) -> None:
        s: dict[str, Any] = {"tur": tur, "metin": metin, "ne_yapmali": ne, "kod": k}
        if dosyalar:  # panel satırı açınca dosyaları listeler, tık dosyayı editörde açar
            s["dosyalar"] = sorted(dosyalar)
        satirlar.append(s)

    for kim, v in sorted(madde_dosya.items()):
        if v:
            ekle("commit", f"{ad(kim)}: {len(v)} dosya commit'lenmemiş.", "Bakıp commit'le ya da geri al.", kod(kim), v)
    if sahipsiz:
        ekle("commit", f"Hiçbir işe bağlı olmayan {len(sahipsiz)} dosya commit'lenmemiş.", "Hangi işe ait olduğuna bak.",
             dosyalar=sahipsiz)
    if oneri.gizli:
        yol, neden = oneri.gizli[0]
        ek = f" ve {len(oneri.gizli) - 1} dosya daha" if len(oneri.gizli) > 1 else ""
        ekle("commit", f"Kişisel bilgi var, commit düğmesi atlar: {yol}{ek} ({neden}).", "Bilgiyi çıkar ya da elle commit'le.",
             dosyalar=[y for y, _ in oneri.gizli])
    def madde(k: object) -> Madde | None:
        return h.maddeler.get(str(k or "").lower()) or h.maddeler.get(str(k or ""))

    def kapandi(k: object) -> bool:  # ret sonradan düzeltilip kapandıysa satır eskidir
        m = madde(k)
        return m is not None and h.etkin(m) in BITMIS

    gorulen: set[str] = set()
    for k in kayit:
        o, kid = k.get("olay"), k.get("id")
        if o == "sorun":
            ekle("sorun", f"Koşuda sorun açıldı: {str(k.get('neden') or '')[:80]}", "Sorunu çöz ya da kapat.", kod(kid))
        elif o == "bitti_reddi" and not kapandi(kid) and str(kid) not in gorulen:
            gorulen.add(str(kid))
            neden = str(k.get("neden") or "")[:60]
            ekle("ret", f"{ad(kid)}: kanıt reddedildi ({neden}).", "Kanıtı düzeltip yeniden kapat.", kod(kid))
        elif o == "kos_commit_hata":
            ekle("commit_hata", f"{ad(kid)}: commit atılamadı ({str(k.get('hata') or '')[:60]}).", "Elle commit'le.", kod(kid))
        elif o == "kos_kaydet" and k.get("sonuc") == "soru" and f"soru:{kid}" not in gorulen:
            gorulen.add(f"soru:{kid}")
            m = madde(kid)
            if m is not None and m.kutu != "?":  # cevaplandı ya da kapandı: artık beklemiyor
                continue
            ekle("soru", f"{ad(kid)}: kişiden cevap bekleniyor.", "Soruyu cevapla.", kod(kid))
    return {
        "commit": {"sayi": len(degisen), "maddeler": maddeler, "sahipsiz": sahipsiz},
        "yolda": [s for s in satirlar if s["tur"] != "commit"],
        "satirlar": satirlar,
    }


def sonu_bolumleri(ozet: dict[str, Any]) -> list[str]:
    """Koşu sonu özetinin iki bölümü (MOT-KOS-48c): rapor, durum çıktısı ve komut sonu aynı satırları basar."""
    cikti: list[str] = []
    bolumler = (
        ("Commit'lenmemiş değişiklikler", ("commit",)),
        ("Yolda çıkanlar", ("sorun", "ret", "commit_hata", "soru")),
    )
    for baslik, turler in bolumler:
        sat = [s for s in ozet["satirlar"] if s["tur"] in turler]
        if sat:
            cikti += ["", f"## {baslik}", ""]
            for s in sat:
                kod = f" ({s['kod']})" if s["kod"] else ""
                cikti.append(f"- {s['metin']} Ne yapmalı: {s['ne_yapmali']}{kod}")
    return cikti


def rapor_yaz(ayar: Ayar, baslangic: int, sonuc: str) -> str:
    """Gece raporu: bu koşuda biten / askıya alınan / kapanmayan maddeler + sabah soruları (tek tur)."""
    from . import olay
    from .beyin import bekleyen_sorular
    from .yapilanlar import bayrakli

    kayit = olay.oku(ayar.durum_dizini)[baslangic:]
    h = Harita.yukle(ayar)

    def kod(k: str) -> str:
        return h.maddeler[k].kod if k in h.maddeler else k

    biten = [kod(str(k["id"])) for k in kayit if k.get("olay") == "kos_sur_tur" and k.get("sonuc") == "TAMAM"]
    kapanmayan = sorted({kod(str(k["id"])) for k in kayit if k.get("olay") == "kos_deneme"} - set(biten))
    askida = [str(k.get("maddeler")) for k in kayit if k.get("olay") == "kos_askiya"]
    sorular = [m for m in h.maddeler.values() if m.kutu == "?"]
    ilk = f" · ilk: {sorular[0].kod}: {sorular[0].deger('soru') or sorular[0].baslik}" if sorular else ""
    from . import soruyas

    bekleme = soruyas.toplam_metni(  # MOT-VRM-20b: raporda bekleme süresi
        soruyas.hesapla(olay.oku(ayar.durum_dizini)), {m.id: m.kod for m in sorular}, datetime.now().astimezone()
    )
    ozet = sonu_ozeti(ayar, kayit, h)

    st = [
        f"Bekleyen soru: {len(sorular)}{f' · {bekleme}' if bekleme else ''}{ilk}",
        "",
        "# Gece raporu",
        "",
        f"- Çıkış: {sonuc}",
        f"- Biten ({len(biten)}): {', '.join(biten) or '-'}",
        *(f"  - {b}" for b in biten_aciklamalari(h, kayit)),
        f"- Kapanmayan: {', '.join(kapanmayan) or '-'}",
        f"- Kişi için askıya alınan: {', '.join(askida) or '-'}",
        *(f"- Limit {x}" for x in limit_satirlari(ayar, time.time())),
        *(f"- Gece dalı: {k['dal']} (push yok; incele, birleştir)" for k in kayit if k.get("olay") == "kos_dal"),
        *(  # MOT-KOS-92
            f"- Tam takım ({k.get('sha')}): {k.get('sonuc')} · {k.get('test')} test, {k.get('basarisiz')} başarısız, "
            f"{k.get('sure')} sn" for k in kayit if k.get("olay") == "kos_tam_takim" and "test" in k
        ),
        *(
            f"- Ölçüm {kod(str(k['id']))}: {olcum_metni(k)}"
            for k in kayit
            if k.get("olay") in ("kos_kaydet", "kos_deneme") and ("arac" in k or "olcum" in k)
        ),
        *(f"- Bayrak {b}" for b in bayrakli(h, kayit)),  # MOT-KOS-63b
        *_ilk_oturum_satiri(olay.oku(ayar.durum_dizini), kod),
        *(f"- Commit: {k.get('sha')} {kod(str(k['id']))}" for k in kayit if k.get("olay") == "kos_commit"),
        *(f"- Commit atılamadı: {kod(str(k['id']))}: {k.get('hata')}" for k in kayit if k.get("olay") == "kos_commit_hata"),
        *sonu_bolumleri(ozet),
        "",
        "## Sabah: kişiye sorular (tek tur)",
        "",
        bekleyen_sorular(ayar, h, ""),
    ]
    metin = "\n".join(st) + "\n"
    rapor_yolu(ayar).write_text(metin, encoding="utf-8", newline="\n")
    return metin


def son_cikis(ayar: Ayar) -> str:
    from . import olay

    for k in reversed(olay.oku(ayar.durum_dizini)):
        if k.get("olay") == "kos_sur_bitti":
            neden = str(k.get("neden", ""))
            return "" if _cikis_bayat(ayar, neden) else neden
    return ""


def _cikis_bayat(ayar: Ayar, neden: str) -> bool:
    """Çıkış nedeni kaynağın şimdiki hâliyle çelişiyor mu (MOT-AG-1e): anılan madde sonradan bitti / iptal oldu ya da
    `plan bitti` / `hazır madde yok` dendi ama sırada iş var."""
    from .sira import imlec

    h = Harita.yukle(ayar)
    if (a := re.match(r"DUR (\S+?):", neden)) and (m := next((x for x in h.maddeler.values() if x.kod == a.group(1)), None)):
        return m.kutu in ("x", "-")
    if neden.startswith(("DUR plan bitti", "DUR sırada hazır madde yok")):
        return imlec(h, otomatik=True) is not None
    return False

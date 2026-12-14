"""MOT-KOS-71b: sürücü yuva modeli (F-0052). Paralel koşuda her iş kendi yuvasında (K = 1..N) yürür.

- adım halkası (MOT-HRT-48a): `yuvalar["K"].adimlar` son `ADIM_HALKASI` aracı (saat, araç, ayrıntı) tutar; CANLI.md yuva
  başına bölümle (`## Yuva K: KOD · model`) bu kayıttan baştan yazılır. İlk satır tek madde kipindeki biçimdedir.
- yuva başına oturum: `yuva-K`; `basla` / `devral` olaylarındaki `oturum` alanı bu olur, sahiplik (`sahiplik.sahipler`) maddeyi
  yuvaya bağlar. İşçi sürecine `CLAUDE_CODE_SESSION_ID=yuva-K` verilir (`oturum_ortami`).
- uzak yuva (MOT-KOS-104a): oturum `<makine>-yuva-K`; K yerel yuvalarla ortak sayılır, sahiplik / çakışma kuralı aynıdır.
- `kos_canli.json` içinde `yuvalar: {"K": {madde alanları + oturum}}`. Tek madde bölümü (`madde`) paralel = 1 iken eskisi gibi
  yazılır; yuva yazılmazsa dosya biçimi ve durum satırları bugünküyle aynıdır.
- sürücü aşaması (MOT-HRT-48b): `asama: {ad, metin, baslangic, bitis?}`. Üst düzeyde sürücünün ajan arası işi (`secim`,
  `limit`, `tam_test`, `kayit`); yuvada işçisi dönmüş maddenin işi (`birlestirme`, `kayit`). `tam_takim: {baslangic, sha}`:
  arka planda yürüyen tam test. Sürücü kaydı (ya da yuva) yoksa hiçbiri yazılmaz.
- Yazanlar farklı iş parçacıklarıdır: oku-değiştir-yaz tek kilit altında."""

from __future__ import annotations

import contextlib
import json
import os
import re
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from . import kos
from .ayar import Ayar
from .bicim import Madde
from .makine import AD_BICIMI

ONEK = "yuva-"
ADIM_HALKASI = 8  # MOT-HRT-48a: yuva başına saklanan son araç sayısı
_KILIT = threading.RLock()
_HESAP: dict[int, Path] = {}  # MOT-KOS-72c: yuvanın şu anki işçisinin hesabı (CLAUDE_CONFIG_DIR)


def oturum_adi(k: int, makine: str = "") -> str:
    """Yuva K'nın oturum kimliği (sahiplikte `oturum` alanı): yerelde `yuva-K`, uzakta `<makine>-yuva-K` (MOT-KOS-104a)."""
    if not makine:
        return f"{ONEK}{int(k)}"
    if not AD_BICIMI.fullmatch(makine):
        raise ValueError(f"makine adı geçersiz: {makine!r}")
    return f"{makine}-{ONEK}{int(k)}"


def _ayir(oturum: str) -> tuple[str, int] | None:
    """Oturum adı → (makine, K); yerelde makine boş. Yuva adı değilse None."""
    bas, ayrac, s = oturum.rpartition(ONEK)
    if not ayrac or not s.isdigit():
        return None
    if not bas:
        return "", int(s)
    if not bas.endswith("-") or not AD_BICIMI.fullmatch(bas[:-1]):
        return None
    return bas[:-1], int(s)


def yuva_no(oturum: str) -> int | None:
    """`yuva-K` ya da `<makine>-yuva-K` ise K, değilse None."""
    a = _ayir(oturum)
    return None if a is None else a[1]


def yuva_makinesi(oturum: str) -> str | None:
    """Uzak yuvada makine adı, yerel yuvada boş; yuva adı değilse None."""
    a = _ayir(oturum)
    return None if a is None else a[0]


OTO_TAVAN = 3  # `[kos] paralel = "oto"` iken varsayılan tavan (`[kos] tavan` ile değişir)


HIZ_DOSYASI = "kos_hiz.json"  # MOT-KOS-75b: `yh kos hiz` ile kişinin anlık seçimi; `[kos] paralel`ın önüne geçer
HIZ_DEGERLERI = ("1", "2", "3", "oto")
HIZ_AZAMI = 3  # en büyük sayı değeri


def hiz_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / HIZ_DOSYASI


def hiz_oku(ayar: Ayar) -> str | None:
    """`yh kos hiz` ile yazılan değer (`1` `2` `3` `oto`); yoksa / bozuksa None (`[kos] paralel` geçerli)."""
    try:
        v = json.loads(hiz_yolu(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    d = str(v.get("hiz", "")).strip().lower() if isinstance(v, dict) else ""
    return d if d in HIZ_DEGERLERI else None


def hiz_yaz(ayar: Ayar, deger: str, saat: Callable[[], float] = time.time) -> str:
    """Hızı yaz; koşu sürerken sürücü bir sonraki dolumda okur. Dönüş: kişiye kısa satır. Geçersiz değerde ValueError."""
    d = str(deger).strip().lower()
    if d not in HIZ_DEGERLERI:
        raise ValueError(f"hız {', '.join(HIZ_DEGERLERI)} olmalı: {deger!r}")
    yol = hiz_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"hiz": d, "zaman": saat()}, ensure_ascii=False) + "\n", encoding="utf-8")
    n, neden = genislik_neden(ayar)
    return f"hız: {d} · şu an {n} ajan ({neden}) · koşu sürüyorsa sonraki dolumda geçerli"


def _paralel(ayar: Ayar) -> str:
    """Geçerli paralel değeri: önce `yh kos hiz`, yoksa `[kos] paralel`; ikisi de yoksa "oto" (MOT-KOS-77b)."""
    h = hiz_oku(ayar)
    return h if h is not None else str(ayar.ham.get("kos", {}).get("paralel", "oto")).strip().lower()


def oto_mu(ayar: Ayar) -> bool:
    """`[kos] paralel = "oto"` ya da `yh kos hiz oto`: yuva sayısını motor seçer (MOT-KOS-75a/b)."""
    return _paralel(ayar) == "oto"


def _tavan(ayar: Ayar) -> int:
    try:
        return max(1, int(ayar.ham.get("kos", {}).get("tavan", OTO_TAVAN)))
    except (TypeError, ValueError):
        return OTO_TAVAN


TAVAN_ESIGI = 80  # MOT-KOS-75c: 5 saatlik kullanım bu yüzdeyi geçince oto tavan 1 (`[kos] tavan_esigi`)
HAFTA = 7 * 24 * 3600


def _tavan_esigi(ayar: Ayar) -> float:
    try:
        return float(ayar.ham.get("kos", {}).get("tavan_esigi", TAVAN_ESIGI))
    except (TypeError, ValueError):
        return float(TAVAN_ESIGI)


def limit_tavani(ayar: Ayar, tavan: int, simdi: float | None = None, etiket: str = "") -> tuple[int, str]:
    """MOT-KOS-75c: limit duyarlı tavan. İki pencere (şu anki hesap, `limit.json`):
    - 5 saat: kullanım eşiği (vars. %80) geçtiyse ve pencere sıfırlanmadıysa tavan 1;
    - hafta: harcanan / geçen süre hızı, kalan bütçe / kalan süre hızının önündeyse tavan bir iner (en az 1).
    Pencere sıfırlanınca (resetsAt geçti) o pencere yok sayılır: tavan geri gelir. Bilgi yoksa tavan aynen."""
    from . import kos

    t = time.time() if simdi is None else simdi
    tum = kos._limit_dosyasi(ayar).get(etiket, {}) if etiket else kos._limit_oku(ayar)

    def _pencere(ad: str) -> tuple[float, float] | None:
        d = tum.get(ad) or {}
        u, r = d.get("utilization"), d.get("resetsAt")
        if not isinstance(u, (int, float)) or not isinstance(r, (int, float)) or r <= t:
            return None  # bilgi yok ya da pencere sıfırlandı
        return float(u), float(r)

    bes = _pencere("five_hour")
    if bes is not None and bes[0] >= _tavan_esigi(ayar) and tavan > 1:
        return 1, f"5 saat %{bes[0]:.0f} ≥ %{_tavan_esigi(ayar):.0f}"
    hafta = _pencere("seven_day")
    if hafta is not None and tavan > 1:
        u, r = hafta
        kalan = r - t
        gecen = HAFTA - kalan
        if gecen > 0 and kalan > 0 and u / gecen > (100.0 - u) / kalan:
            return tavan - 1, f"hafta %{u:.0f}, hız bütçenin önünde"
    return tavan, ""


def kota_notu(ayar: Ayar, simdi: float | None = None) -> str:
    """SSH uzak ajan yuvası kaldırıldı (MOT-EKP-5a); tam takım uzak için `kos.tam_takim_makinesi` yeter."""
    return ""


def genislik_neden(ayar: Ayar) -> tuple[int, str]:
    """`genislik_taban` + uzak makine açıksa kota notu (MOT-KOS-104e)."""
    n, neden = genislik_taban(ayar)
    kota = kota_notu(ayar)
    return n, f"{neden} · {kota}" if kota else neden


def makine_yuvasi(ayar: Ayar) -> int | None:
    """P22: `[kos.makine.<bu makine>] yuva = N` (en az 1); yazılmamışsa ya da geçersizse None (bugünkü davranış)."""
    kos_t = ayar.ham.get("kos", {})
    tablolar = kos_t.get("makine", {}) if isinstance(kos_t, dict) else {}
    if not isinstance(tablolar, dict) or not tablolar:
        return None  # tablo yoksa git'e makine adı sorulmaz
    from . import ekip

    t = tablolar.get(ekip.makine_adi(ayar.kok))
    v = t.get("yuva") if isinstance(t, dict) else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 1 else None


def yuva_dolu(ayar: Ayar, h: Any, oturum: str | None = None) -> str | None:
    """P22: makine yuvası doluysa neden metni. Bu oturumun zaten süren işi sayılmaz (onu sürdürmek yeni iş değil);
    yuva ayarı yoksa hep None."""
    from . import sahiplik

    n = makine_yuvasi(ayar)
    if n is None or sahiplik.benim(ayar, h, oturum) is not None:
        return None
    suren = sahiplik.yapilanlar(h)
    if len(suren) < n:
        return None
    return f"yuva dolu: bu makinede {len(suren)} iş yürüyor (yuva = {n}): {', '.join(str(m.kod) for m in suren[:5])}"


def genislik_taban(ayar: Ayar) -> tuple[int, str]:
    """(yuva sayısı, neden). Makine yuvası (`[kos.makine.<ad>] yuva`, P22) varsa üst sınırdır."""
    n, neden = _genislik_ham(ayar)
    if (sinir := makine_yuvasi(ayar)) is not None and n > sinir:
        return sinir, f"{neden} · makine yuvası {sinir}"
    return n, neden


def _genislik_ham(ayar: Ayar) -> tuple[int, str]:
    """(yuva sayısı, neden). Açık sayı kişinin seçimidir, sınamasız da geçerli. Oto: sınama geçtiyse tavan (limit
    duyarlı, MOT-KOS-75c), yoksa 1."""
    if not oto_mu(ayar):
        try:
            return max(1, int(_paralel(ayar))), "kişinin seçimi"
        except (TypeError, ValueError):
            return 1, "kişinin seçimi"
    from . import paralel_sinama

    ok, neden = paralel_sinama.gecti(ayar)
    if ok:
        n, kisit = limit_tavani(ayar, _tavan(ayar))
        if kisit:
            return n, f"oto: tavan {n}, limit ({kisit})"
        return n, f"oto: tavan {n} ({neden})"
    return 1, f"oto: tavan 1, sınama yok / geçmedi ({neden})"


def genislik(ayar: Ayar) -> int:
    """`[kos] paralel` (en az 1) ya da oto kipte tavan / 1."""
    return genislik_taban(ayar)[0]


def _yuvalar(v: dict[str, Any]) -> dict[str, Any]:
    y = v.get("yuvalar")
    if not isinstance(y, dict):
        y = {}
        v["yuvalar"] = y
    return y


def ac(
    ayar: Ayar, k: int, m: Madde, model: str, efor: str, yer: str, saat: Callable[[], float] = time.time, makine: str = ""
) -> None:
    """Yuva K'ya madde yerleştir. Aynı madde sürerse başlangıç ve adım sayısı korunur. `makine`: uzak yuva (MOT-KOS-104a)."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        y = _yuvalar(v)
        onceki = y.get(str(k))
        simdi = saat()
        ayni = isinstance(onceki, dict) and onceki.get("id") == m.id
        if not ayni and not makine:
            kos.sha_basla(ayar, m.id)  # EKO-KPT-18
        y[str(k)] = {
            "yuva": int(k),
            "id": m.id,
            "kod": m.kod,
            "baslik": m.baslik,
            "model": model,
            "efor": efor,
            "yer": yer,
            "oturum": oturum_adi(k, makine),
            **({"makine": makine} if makine else {}),
            "hesap": kos.hesap_etiketi(),
            "baslangic": onceki.get("baslangic", simdi) if ayni and isinstance(onceki, dict) else simdi,
            "adim": int(onceki.get("adim") or 0) if ayni and isinstance(onceki, dict) else 0,
            "surucu_pid": os.getpid(),  # MOT-KOS-93b: yuvanın sahibi süreç; ölürse sağlık turu yuvayı boşaltır
            "adimlar": list(onceki.get("adimlar") or []) if ayni and isinstance(onceki, dict) else [],
        }
        if ayni and isinstance(onceki, dict) and onceki.get("cikti"):
            y[str(k)]["cikti"] = onceki["cikti"]
        if isinstance(s := v.get("surucu"), dict):
            s.pop("cikti", None)  # EKO-KPT-21: tek sürücüden kalan çıktı yuvaya görünmesin
        if ayni and isinstance(onceki, dict) and onceki.get("pid"):
            y[str(k)]["pid"] = onceki["pid"]
        kos._canli_kaydet(ayar, v, simdi)
        _not_yaz(ayar, y)


def pid_yaz(ayar: Ayar, k: int, pid: int, saat: Callable[[], float] = time.time) -> None:
    """MOT-KOS-93b: yuvanın işçi sürecinin pid'i (sağlık turu ölü işçiyi bununla bulur)."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        yk = _yuvalar(v).get(str(k))
        if not isinstance(yk, dict):
            return
        simdi = saat()
        yk["pid"] = int(pid)
        kos._canli_kaydet(ayar, v, simdi)


def arac(ayar: Ayar, k: int, ad: str, ayrinti: str = "", saat: Callable[[], float] = time.time) -> None:
    """Yuvanın işçisinin son aracı; yuvanın adım sayısı artar, adım halkasına ve CANLI.md'ye işlenir."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        yk = _yuvalar(v).get(str(k))
        if not isinstance(yk, dict):
            return
        simdi = saat()
        yk.update({"arac": ad, "arac_zaman": simdi, "ayrinti": ayrinti, "adim": int(yk.get("adim") or 0) + 1})
        yk.pop("arac_bitti", None)
        halka = [*(yk.get("adimlar") or []), {"saat": simdi, "arac": ad, "ayrinti": ayrinti}]
        yk["adimlar"] = halka[-ADIM_HALKASI:]
        kos._canli_kaydet(ayar, v, simdi)
        _not_yaz(ayar, _yuvalar(v))


def arac_bitti(
    ayar: Ayar, k: int, saat: Callable[[], float] = time.time, cikti: list[str] | None = None
) -> None:
    with _KILIT:
        v = kos.canli_oku(ayar)
        yk = _yuvalar(v).get(str(k))
        if isinstance(yk, dict) and yk.get("arac"):
            simdi = saat()
            yk["arac_bitti"] = simdi
            kos.cikti_ekle(yk, cikti or [])  # EKO-KPT-21
            kos._canli_kaydet(ayar, v, simdi)


ASAMALAR = {
    "secim": "sıradaki seçiliyor",
    "birlestirme": "birleştiriyor",
    "kayit": "kaydediyor",
    "tam_test": "tam test koşuyor",
    "limit": "limit bekleniyor",
    "bosta": "yeni iş ya da cevap bekliyor",
    "ekip_al": "laptop dalı alınıyor (sınama)",
}


def _hedef(v: dict[str, Any], k: int | None) -> dict[str, Any] | None:
    """Aşamanın yazılacağı bölüm: yuva K, K yoksa üst düzey (yalnız sürücü kaydı varken)."""
    if k is None:
        return v if isinstance(v.get("surucu"), dict) else None
    y = v.get("yuvalar")
    x = y.get(str(k)) if isinstance(y, dict) else None
    return x if isinstance(x, dict) else None


def asama_yaz(
    ayar: Ayar, ad: str, saat: Callable[[], float] = time.time, k: int | None = None, bitis: float | None = None
) -> None:
    """MOT-HRT-48b: sürücünün (ya da yuva K'nın) şu anki aşaması. `bitis`: beklenen bitiş (limit sıfırlanması)."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        x = _hedef(v, k)
        if x is None:
            return
        simdi = saat()
        metin = ASAMALAR.get(ad, ad)
        if bitis:
            metin += " " + time.strftime("%H:%M", time.localtime(bitis))
        x["asama"] = {"ad": ad, "metin": metin, "baslangic": simdi, **({"bitis": bitis} if bitis else {})}
        kos._canli_kaydet(ayar, v, simdi)
        if k is not None:
            _not_yaz(ayar, _yuvalar(v))


def asama_sil(ayar: Ayar, ad: str, saat: Callable[[], float] = time.time) -> None:
    """Üst düzey aşama `ad` ise kalkar (başka aşamaya dokunmaz)."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        a = v.get("asama")
        if isinstance(a, dict) and a.get("ad") == ad:
            del v["asama"]
            kos._canli_kaydet(ayar, v, saat())


@contextlib.contextmanager
def asama(ayar: Ayar, ad: str, saat: Callable[[], float] = time.time, bitis: float | None = None) -> Iterator[None]:
    asama_yaz(ayar, ad, saat, bitis=bitis)
    try:
        yield
    finally:
        asama_sil(ayar, ad, saat)


def tam_takim_yaz(ayar: Ayar, kayit: dict[str, Any] | None, saat: Callable[[], float] = time.time) -> None:
    """Arka planda yürüyen tam testi canlı kayda işler; `kayit` None ise kaldırır."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        if not isinstance(v.get("surucu"), dict):
            return
        yeni = {"baslangic": kayit.get("baslangic"), "sha": kayit.get("sha")} if kayit else None
        if v.get("tam_takim") == yeni:
            return
        if yeni:
            v["tam_takim"] = yeni
        else:
            v.pop("tam_takim", None)
        kos._canli_kaydet(ayar, v, saat())


def asama_metni(a: object, simdi: float) -> str:
    """`birleştiriyor 3 dk`; bitişi belli aşamada (`limit bekleniyor 06:20`) süre eklenmez. Kayıt yoksa boş."""
    if not isinstance(a, dict) or not a.get("metin"):
        return ""
    if a.get("bitis"):
        return str(a["metin"])
    try:
        sn = simdi - float(a.get("baslangic") or simdi)
    except (TypeError, ValueError):
        return str(a["metin"])
    return f"{a['metin']} {int(sn // 60)} dk" if sn >= 60 else str(a["metin"])


def asama_satirlari(ayar: Ayar, simdi: float) -> list[str]:
    """Sürücünün aşaması ve arka plandaki tam test; yoksa boş."""
    v = kos.canli_oku(ayar)
    t = v.get("tam_takim")
    a = v.get("asama")
    sonuc = [m] if (m := asama_metni(a, simdi)) else []
    if isinstance(t, dict) and not (isinstance(a, dict) and a.get("ad") == "tam_test"):
        sonuc.append(asama_metni({"metin": ASAMALAR["tam_test"], "baslangic": t.get("baslangic")}, simdi))
    return sonuc


def kapat(ayar: Ayar, k: int, saat: Callable[[], float] = time.time) -> None:
    """Yuva boşalır (madde bitti ya da döndü); başka yuvalar ve sürücü bölümü kalır."""
    with _KILIT:
        v = kos.canli_oku(ayar)
        y = _yuvalar(v)
        if str(k) not in y:
            return
        eski = y.pop(str(k))
        if not y:
            v.pop("yuvalar", None)
        simdi = saat()
        kos._canli_kaydet(ayar, v, simdi)
        if y:
            _not_yaz(ayar, y)
        elif isinstance(eski, dict):
            _not_yaz(ayar, {str(k): eski}, bitti=simdi)


def _sirali(y: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted((x for x in y.values() if isinstance(x, dict)), key=lambda x: int(x.get("yuva") or 0))


def _bolum(x: dict[str, Any]) -> str:
    """CANLI.md'de bir yuvanın bölümü: başlık, yer · model · başlama saati, son adımlar."""
    bas = f"## Yuva {x.get('yuva')}: {x.get('kod')} · {x.get('model') or '?'}"
    bilgi = f"{x.get('yer') or '?'} · {x.get('efor') or '?'} · başladı {kos._saat(float(x.get('baslangic') or 0))}"
    satir = []
    for a in x.get("adimlar") or []:
        ek = f" · {a['ayrinti']}" if a.get("ayrinti") else ""
        satir.append(f"- {kos._saat(float(a.get('saat') or 0))} **{a.get('arac')}**{ek}")
    a = x.get("asama")
    surucu = f"Sürücü: {a['metin']}" if isinstance(a, dict) and a.get("metin") else ""
    return "\n\n".join(p for p in (bas, str(x.get("baslik") or ""), bilgi, surucu, "\n".join(satir)) if p)


def _not_yaz(ayar: Ayar, y: dict[str, Any], bitti: float | None = None) -> None:
    """MOT-HRT-48a: CANLI.md yuvalardan baştan yazılır. `bitti`: son yuva boşaldı, not "Son yürüyen" olur."""
    yuvalar = _sirali(y)
    if not yuvalar:
        return
    kodlar = " · ".join(str(x.get("kod")) for x in yuvalar)
    if bitti is None:
        ilk, alt = f"{kos._YURUYEN}{kodlar}", f"{len(yuvalar)} ajan çalışıyor"
    else:
        ilk, alt = f"{kos._SON}{kodlar} — bitti {kos._saat(bitti)} (yuva boşaldı)", "çalışan ajan yok"
    govde = "\n\n".join([ilk, alt, *(_bolum(x) for x in yuvalar)])
    with contextlib.suppress(OSError):  # gösterge: yazılamasa da koşu aksamaz
        kos.adim_notu_yolu(ayar).write_text(govde + "\n", encoding="utf-8", newline="\n")


def liste(ayar: Ayar) -> list[dict[str, Any]]:
    """Canlı kayıttaki yuvalar, yuva numarasına göre. Yuva yoksa boş."""
    y = kos.canli_oku(ayar).get("yuvalar")
    return _sirali(y) if isinstance(y, dict) else []


def _bos_nedeni(son: str) -> str:
    """Sürücünün boş yuva için aldığı dönüşten (`BEKLE …` / `DUR …`) kısa düz neden."""
    son = re.sub(r"^(BEKLE|DUR)\s*", "", son.strip())
    return son[:80]


def ozet_yaz(
    ayar: Ayar, n: int, neden: str, calisan: int, bos: str = "", saat: Callable[[], float] = time.time
) -> None:
    """MOT-KOS-77a: sürücü her dolumda kaç ajanın çalıştığını ve nedenini canlı kayda yazar. `bos`: yuva boş kaldıysa
    sürücünün dönüşü (çakışmasız hazır iş yok, seri iş …)."""
    kota = kota_notu(ayar, saat())
    if kota:  # MOT-KOS-104e: not ayrı alanda; uzun tavan nedeni onu kırpmaz
        neden = neden.split(" · uzak ", 1)[0]
    kayit = {"n": int(n), "calisan": int(calisan), "neden": neden[:120], "bos": _bos_nedeni(bos) if bos else ""}
    if kota:
        kayit["kota"] = kota[:200]
    with _KILIT:
        v = kos.canli_oku(ayar)
        if v.get("genislik") == kayit:
            return
        v["genislik"] = kayit
        kos._canli_kaydet(ayar, v, saat())


def ozet(ayar: Ayar) -> str:
    """`2/3 ajan · oto: tavan 3 (…)`; yuva boşsa `· boş: neden`. Kayıt yoksa boş."""
    g = kos.canli_oku(ayar).get("genislik")
    if not isinstance(g, dict):
        return ""
    try:
        n, c = int(g.get("n") or 0), int(g.get("calisan") or 0)
    except (TypeError, ValueError):
        return ""
    p = [f"{c}/{n} ajan"]
    if g.get("neden"):
        p.append(str(g["neden"]))
    if c < n and g.get("bos"):
        p.append(f"boş: {g['bos']}")
    if g.get("kota"):
        p.append(str(g["kota"]))
    return " · ".join(p)


def satirlar(ayar: Ayar, saat: Callable[[], float] = time.time) -> list[str]:
    """Durum satırı başına bir yuva: `yuva K · KOD · yer model · süre · son araç`. Yuva yoksa boş."""
    simdi = saat()
    sonuc = []
    for x in liste(ayar):
        try:
            sure = kos._sure(simdi - float(x.get("baslangic") or simdi))
        except (TypeError, ValueError):
            sure = "?"
        yer_model = f"{x.get('yer') or '?'} {x.get('model') or ''}".strip()
        p = [f"yuva {x.get('yuva')}", str(x.get("kod") or x.get("id")), yer_model, sure]
        if m := asama_metni(x.get("asama"), simdi):
            p.append(m)
        elif x.get("arac"):
            p.append(str(x["arac"]))
        sonuc.append(" · ".join(p))
    return sonuc


def hesap_ata(ayar: Ayar, k: int, simdi: float) -> Path | None:
    """MOT-KOS-72c: yuva K için hesap. `[kos] hesaplar` yuvalara sırayla dağılır (K-1 mod hesap sayısı); tercih edilen hesabın
    limiti doluysa sıradaki dolmamış hesap alınır, hepsi doluysa tercih edilen. Hesap listesi yoksa None (tek hesap)."""
    uygun, _ = kos.hesap_dizinleri(ayar)
    with _KILIT:
        if not uygun:
            _HESAP.pop(k, None)
            return None
        n = len(uygun)
        secilen = uygun[(k - 1) % n]
        for i in range(n):
            d = uygun[(k - 1 + i) % n]
            if kos.limit_doldu(ayar, simdi, kos._etiket(d.name)) is None:
                secilen = d
                break
        _HESAP[k] = secilen
        return secilen


def hesap_al(k: int) -> Path | None:
    with _KILIT:
        return _HESAP.get(k)


def baska_hesap_var(ayar: Ayar, doldu: str, simdi: float) -> str | None:
    """`doldu` etiketli hesap dışında limiti dolmamış hesabın etiketi; yoksa None."""
    uygun, _ = kos.hesap_dizinleri(ayar)
    for d in uygun:
        et = kos._etiket(d.name)
        if et != doldu and kos.limit_doldu(ayar, simdi, et) is None:
            return et
    return None

"""Plan yürütücü (F-0003, MOT-KOS): `yh kos sonraki` iş paketi ya da DUR, `yh kos kaydet <ID>` sonucu doğrular.

Motor yalnız ne yapılacağını söyler ve sonucu kanıttan doğrular; işi orkestratörün başlattığı alt ajan yapar
(`skills/yh/reference/kos.md`). Kapılar `sira.kapi(otomatik=True)` + `bekleme_nedeni`; yeni kapı yazılmaz.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from .ayar import Ayar
from .bicim import BITMIS, Madde
from .devir import KADEMELER, baglam_oku, efor_sec
from .harita import Harita

PAKET_SINIRI = 2048
DENEME_SINIRI = 2


def esik(ayar: Ayar) -> int:
    return int(ayar.ham.get("kos", {}).get("baglam_esigi", 70))


def limit_esigi(ayar: Ayar) -> int:
    return int(ayar.ham.get("kos", {}).get("limit_esigi", 99))


LIMIT_ADI = {"five_hour": "5 saat", "seven_day": "hafta"}
Limitler = dict[str, dict[str, float | None]]


def _zaman(v: object) -> float | None:
    """resetsAt: epoch saniye / milisaniye ya da ISO metin -> epoch saniye (okunamazsa None)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) / 1000 if v > 1e11 else float(v)
    if isinstance(v, str):
        try:
            return _zaman(float(v))
        except ValueError:
            pass
        try:
            d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
        return (d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()
    return None


def _limit_bul(o: object, bulunan: Limitler) -> None:
    if isinstance(o, dict):
        ad = o.get("rateLimitType") or o.get("rate_limit_type") or o.get("type")
        u = o.get("utilization")
        if ad in LIMIT_ADI and isinstance(u, (int, float)) and not isinstance(u, bool):
            bulunan[str(ad)] = {
                "utilization": float(u) * 100 if u <= 1 else float(u),
                "resetsAt": _zaman(o.get("resetsAt", o.get("resets_at"))),
            }
        for v in o.values():
            _limit_bul(v, bulunan)
    elif isinstance(o, list):
        for v in o:
            _limit_bul(v, bulunan)


def limit_ayikla(cikti: str) -> Limitler:
    """stream-json çıktısındaki rate_limit_event satırlarından five_hour / seven_day. Alan yoksa sessiz boş döner."""
    bulunan: Limitler = {}
    for satir in cikti.splitlines():
        satir = satir.strip()
        if not satir.startswith("{") or "rate_limit" not in satir:
            continue
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("type") == "rate_limit_event":
            _limit_bul({k: v for k, v in o.items() if k != "type"}, bulunan)
    return bulunan


def _limit_oku(ayar: Ayar) -> Limitler:
    try:
        tum = json.loads((ayar.durum_dizini / "limit.json").read_text(encoding="utf-8")).get("limitler", {})
    except (OSError, ValueError, AttributeError):
        return {}
    return tum if isinstance(tum, dict) else {}


def limit_yaz(ayar: Ayar, yeni: Limitler, simdi: float) -> None:
    """`_durum/limit.json`: son bilinen değerler (yeni olay eskinin üstüne yazar)."""
    if not yeni:
        return
    yol = ayar.durum_dizini / "limit.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    veri = {"okundu": simdi, "limitler": {**_limit_oku(ayar), **yeni}}
    yol.write_text(json.dumps(veri, indent=1) + "\n", encoding="utf-8", newline="\n")


def limit_doldu(ayar: Ayar, simdi: float) -> tuple[str, float | None] | None:
    """Eşiği (`[kos] limit_esigi`, %99) aşan ve sıfırlanmamış limit: (ad, resetsAt). Yoksa None."""
    tum = _limit_oku(ayar)
    for ad in ("five_hour", "seven_day"):
        d = tum.get(ad) or {}
        sifirla, u = d.get("resetsAt"), d.get("utilization")
        if not isinstance(u, (int, float)) or u < limit_esigi(ayar):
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

    return sum(1 for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "kos_deneme" and k.get("id") == kimlik)


def _dur(neden: str) -> str:
    return f"DUR {neden}"


def _bekleyen_soru(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.kutu == "?")


def model_efor(kademe: str) -> tuple[str, str]:
    """`sonnet-medium` -> (`sonnet`, `medium`)."""
    model, _, efor = kademe.partition("-")
    return model, efor or "medium"


def yurut_satiri(model: str, efor: str, oturum: str = "") -> str:
    """K-0024: model bu sohbetinkiyle aynıysa madde sohbette yapılır (alt ajan yok, token tasarrufu); değilse alt ajan."""
    if oturum and oturum.lower() == model:
        return "yürüt: bu sohbet"
    return f"yürüt: alt ajan · model: {model} · efor: {efor}"


def yurut(ayar: Ayar, kimlik: str, oturum: str) -> str:
    """`/yh` için: maddeyi bu sohbet mi yapar, alt ajan mı (tek satır)."""
    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    model, efor = model_efor(efor_sec(ayar, h, m).kademe)
    return f"{m.kod} {yurut_satiri(model, efor, oturum)}"


def paket(ayar: Ayar, h: Harita, m: Madde, oturum: str = "") -> str:
    from .katman import dersler
    from .sira import dosyalar

    e = efor_sec(ayar, h, m)
    model, efor = model_efor(e.kademe)
    st = [
        f"PAKET {m.kod}",
        f"model: {model} · efor: {efor} ({e.neden})",
        yurut_satiri(model, efor, oturum),
        f"görev: {m.baslik}",
        f"yer: {h.yol_adi(m)} · not: {m.alan.yol.relative_to(ayar.kok).as_posix()}#^{m.blok or m.id}",
    ]
    if amac := next((s for s in m.alan.satirlar[: m.alan.govde_basi + 3] if s.startswith("Amaç")), ""):
        st.append(amac[:200])
    for ad in ("kabul", "dosyalar", "dogrulama", "kaynak", "plan", "not", "boyut"):
        for v in m.alanlar.get(ad, []):
            st.append(f"{ad}: {v}")
    for d in dersler(ayar, dosyalar(m)):
        st.append(f"ders: {d}")
    tarif = ayar.ham.get("tarif", {})
    if tarif:
        st.append("komutlar: " + " · ".join(f"{k}: {v}" for k, v in tarif.items()))
    n = denemeler(ayar, m.id)
    if n:
        st.append(f"deneme: {n + 1}. (önceki kapanmadı; nedenini çöz)")
    st.append(f'kapanış: yh bitti {m.kod} --kanit "…" (sözleşme: skills/yh/reference/kos.md)')
    metin = "\n".join(st)
    b = metin.encode("utf-8")
    return metin if len(b) <= PAKET_SINIRI else b[: PAKET_SINIRI - 4].decode("utf-8", errors="ignore") + " …"


TABAN_DOSYASI = "kos_taban.json"
DENETIM_DISI = (".obsidian/", ".vscode/", "__pycache__/", ".git/")


def _anlik(ayar: Ayar) -> dict[str, str] | None:
    """Git'in değişmiş / izlenmeyen dosyalarının {kök-göreli yol: içerik özeti}. Git yoksa ya da depo değilse None.
    Yalnız okuma komutları (rev-parse, status)."""
    import hashlib

    def git(*a: str) -> str | None:
        try:
            r = subprocess.run(["git", *a], cwd=ayar.kok, capture_output=True, timeout=30)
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
            gor = yol.relative_to(ayar.kok).as_posix()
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


def _harita_goreli(ayar: Ayar) -> str:
    try:
        return ayar.harita.relative_to(ayar.kok).as_posix().rstrip("/") + "/"
    except ValueError:
        return "\0"


def yazma_ihlali(ayar: Ayar, m: Madde) -> list[str]:
    """Taban alındıktan sonra değişen, maddenin `dosyalar` listesi dışındaki dosyalar. Yeni test dosyası, motorun durum
    dosyaları (harita klasörü) ve editör klasörleri serbest. Taban ya da git yoksa boş."""
    from .sira import dosyalar

    izinli = [d.rstrip("/") for d in dosyalar(m)]
    taban = _taban_oku(ayar).get(m.id)
    simdi = _anlik(ayar)
    if taban is None or simdi is None or not izinli:
        return []
    harita = _harita_goreli(ayar)
    ihlal = []
    for yol, ozet in sorted(simdi.items()):
        if taban.get(yol) == ozet or yol.startswith(harita) or any(s in f"/{yol}" for s in DENETIM_DISI):
            continue
        if any(yol == d or yol.startswith(d + "/") for d in izinli):
            continue
        ad = yol.rsplit("/", 1)[-1]
        if yol not in taban and ozet.startswith("?") and ad.startswith("test") and ad.endswith(".py"):
            continue  # yeni test dosyası
        ihlal.append(yol)
    return ihlal


KISI_KAPILARI = ("kapı: kişi", "kapı: korunan yol")


def askiya_al(ayar: Ayar) -> list[str]:
    """Gözetimsiz kip: yalnız kişi / korunan yol / kişi kategorisi kapısında bekleyen hazır maddeler `[?]` olur (soru
    kişiye, sabah `yh sor bekleyen_sorular`). Cevaplanmış (`karar::`) madde yeniden sorulmaz. Dönüş: askıya alınan kodlar."""
    from . import islem
    from .sira import bekleme_nedeni, kapi

    h = Harita.yukle(ayar)
    if any(m.kutu == "/" and m.yaprak for m in h.maddeler.values()):
        return []
    adaylar = []
    for m in h.maddeler.values():
        if m.kutu != " " or m.deger("karar") or bekleme_nedeni(h, m, otomatik=True, kapilar=False) is not None:
            continue
        neden = kapi(h, m, otomatik=True)
        if neden and neden.startswith(KISI_KAPILARI):
            adaylar.append((m.id, neden))
    kodlar = []
    for kimlik, neden in adaylar:
        m = Harita.yukle(ayar).madde(kimlik)
        islem.sorun(
            ayar,
            kimlik,
            f"{m.kod} kişi onayı bekliyor ({neden}); verilirse maddeye `onay:: kisi` yazılır",
            "karar",
            belirti=f"gözetimsiz koşu {neden} nedeniyle atladı",
        )
        kodlar.append(m.kod)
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
) -> str:
    """Sıradaki maddenin paketi ya da `DUR <neden>`. `baslat` ise madde `[/]` olur. `gozetimsiz`: kişi / onay gereken hazır
    maddeler `[?]`'ye alınıp atlanır, zincir başka hazır maddeyle sürer; DUR yalnız hazır madde kalmayınca."""
    from . import islem
    from .sira import bekleme_nedeni, imlec, kapi

    if dolu := limit_doldu(ayar, saat()):
        return limit_dur_metni(ayar, dolu)
    bag = baglam_oku(ayar) if baglam_denetle else None  # sürücü: her madde yeni oturum, ana sohbetin bağlamı ilgisiz
    if bag is not None and bag >= esik(ayar):
        return f"DEVRET bağlam %{bag} ≥ %{esik(ayar)}: yh kos devret (gece sürücüsü ayrı süreçte, her madde yeni oturum)"
    if gozetimsiz:
        askiya_al(ayar)
    h = Harita.yukle(ayar)
    m = imlec(h, otomatik=True)
    if m is None:
        soru = _bekleyen_soru(h)
        acik = sum(1 for x in h.maddeler.values() if x.yaprak and h.etkin(x) not in BITMIS)
        if soru:
            return _dur(f"kişi: {soru} soru bekliyor (yh sor bekleyen_sorular)")
        return _dur("plan bitti" if not acik else f"sırada hazır madde yok ({acik} açık yaprak kapı / bekleme arkasında)")
    neden = kapi(h, m, otomatik=True) or bekleme_nedeni(h, m, otomatik=True)
    if neden:
        return _dur(f"{m.kod}: {neden}")
    if denemeler(ayar, m.id) >= DENEME_SINIRI:
        return _dur(f"{m.kod}: {DENEME_SINIRI} deneme kapanmadı (yh sorunlar)")
    if baslat and m.kutu == " ":
        m = islem.basla(ayar, m.id, otomatik=True)
        h = Harita.yukle(ayar)
        m = h.madde(m.id)
    taban_al(ayar, m.id)
    return paket(ayar, h, m, oturum)


def kaydet(ayar: Ayar, kimlik: str, ozet: str = "") -> str:
    """Alt ajanın işini doğrular: madde kanıtla kapandıysa TAMAM. Değilse deneme sayılır; ikinci başarısızlıkta engel sorunu
    açılır (efor sonraki denemede +1, `devir.efor_sec`) ve DUR. Soru açıldıysa ([?]) DUR."""
    from . import islem, olay

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    ozet = " ".join(ozet.split())[:400]
    durum = h.etkin(m)
    ihlal = yazma_ihlali(ayar, m) if durum in ("x", "/", " ") else []
    if not ihlal and durum in ("x", "-"):
        v = _taban_oku(ayar)
        if v.pop(m.id, None) is not None:
            _taban_yaz(ayar, v)
    if ihlal:
        dis = ", ".join(ihlal[:8]) + (f" (+{len(ihlal) - 8})" if len(ihlal) > 8 else "")
        ozet = f"yazma sınırı aşıldı, maddenin dosyaları dışında: {dis}. {ozet}".strip()[:400]
        olay.yaz(ayar.durum_dizini, "kos_deneme", id=m.id, ozet=ozet)
        n = denemeler(ayar, m.id)
        if n < DENEME_SINIRI:
            e = efor_sec(ayar, h, m)
            i = min(KADEMELER.index(e.kademe) + 1, len(KADEMELER) - 1)
            model, efor = model_efor(KADEMELER[i])
            return f"TEKRAR {m.kod} ({n}. deneme: yazma sınırı aşıldı: {dis}) · model: {model} · efor: {efor}"
        if m.kutu != "!":
            islem.sorun(ayar, m.id, f"yh kos: yazma sınırı aşıldı ({dis})", "engel", belirti=ozet)
        return _dur(f"{m.kod}: yazma sınırı aşıldı ({dis}), sorun açıldı (yh sorunlar)")
    if durum == "x":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="tamam", ozet=ozet or None)
        return f"TAMAM {m.kod} · kanıt: {str(m.deger('kanit') or '-')[:160]}"
    if durum == "-":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="iptal", ozet=ozet or None)
        return f"TAMAM {m.kod} iptal: {m.deger('iptal') or '-'}"
    if m.kutu == "?":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="soru", ozet=ozet or None)
        return _dur(f"kişi: {m.kod} soru bekliyor (yh sor bekleyen_sorular)")
    olay.yaz(ayar.durum_dizini, "kos_deneme", id=m.id, ozet=ozet or None)
    n = denemeler(ayar, m.id)
    if n < DENEME_SINIRI:
        e = efor_sec(ayar, h, m)
        i = min(KADEMELER.index(e.kademe) + 1, len(KADEMELER) - 1)
        model, efor = model_efor(KADEMELER[i])
        return f"TEKRAR {m.kod} ({n}. deneme kapanmadı) · model: {model} · efor: {efor}"
    if m.kutu != "!":
        islem.sorun(
            ayar,
            m.id,
            f"yh kos: {n} deneme kapanmadı",
            "engel",
            belirti=ozet or "alt ajan maddeyi kapatamadı",
        )
    return _dur(f"{m.kod}: {n} deneme kapanmadı, sorun açıldı (yh sorunlar)")


def durum_metni(ayar: Ayar) -> str:
    from .sira import imlec

    h = Harita.yukle(ayar)
    bag = baglam_oku(ayar)
    m = imlec(h, otomatik=True)
    return (
        f"kos · bağlam {'%' + str(bag) if bag is not None else 'bilinmiyor'} (eşik %{esik(ayar)}) · "
        f"bekleyen soru {_bekleyen_soru(h)} · sıradaki {m.kod if m else '-'}"
        + (f" · son çıkış: {son_cikis(ayar)}" if son_cikis(ayar) else "")
    )


LIMIT_DESENI = re.compile(r"usage limit|rate limit|limit reached|limit_reached|too many requests", re.I)
SOZLESME = (
    "## Alt ajan sözleşmesi\n\n"
    "- Giriş: paket. Bütün planı okuma; gerekirse yalnız `yh goster <ID>` / `yh kaynak <ID>`.\n"
    '- İş: maddeyi yap, testini yaz / çalıştır, kanıtla kapat: `yh bitti <ID> --kanit "…"`. Kanıt uydurulmaz.\n'
    "- Yasak: commit, push, ağ, paket kurulumu, korunan yollar, maddenin dosyaları dışına yazma, başka ajan başlatma, "
    "kişiye soru (gerekirse `yh sor --kisiye … --dugum <ID>` ve dur).\n"
    '- Yeni iş: `yh ekle <alan> "başlık" --bulundu <ID>`.\n'
    "- Çıkış en çok 5 satır: `durum: bitti | kapanmadı | soru`, değişen dosyalar, kanıt, bulunan iş / engel."
)


def claude_komutu(ayar: Ayar) -> list[str]:
    """`YH_CLAUDE` ortam değişkeni > `[kos] claude` ayarı > `claude`."""
    ham = os.environ.get("YH_CLAUDE") or str(ayar.ham.get("kos", {}).get("claude", "claude"))
    parca = [p.strip('"') for p in shlex.split(ham, posix=os.name != "nt")]
    if len(parca) == 1 and (bulunan := shutil.which(parca[0])):
        parca[0] = bulunan
    return parca


def claude_calistir(ayar: Ayar, istem: str, model: str, efor: str) -> tuple[int, str]:
    """Yeni bir `claude -p` oturumu: istem stdin'den, model ve efor paketten."""
    komut = [*claude_komutu(ayar), "-p", "--output-format", "stream-json", "--verbose", "--model", model, "--effort", efor]
    sn = int(ayar.ham.get("kos", {}).get("oturum_sn", 3600))
    try:
        r = subprocess.run(
            komut,
            input=istem,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=ayar.kok,
            timeout=sn,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, f"zaman aşımı ({sn} sn)"
    except OSError as e:
        return 127, f"claude başlatılamadı: {e}"
    return r.returncode, (r.stdout or "") + ("\n" + r.stderr if r.stderr else "")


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
    return " | ".join(satir[-5:])


def sur(
    ayar: Ayar,
    calistir: Callable[[Ayar, str, str, str], tuple[int, str]] | None = None,
    azami: int = 100,
    uyku: Callable[[float], None] = time.sleep,
    saat: Callable[[], float] = time.time,
    bekle: bool = True,
) -> str:
    """Gece sürücüsü: sonraki -> claude -p -> kaydet döngüsü. Dönüş `DUR <neden>`; neden olaya da yazılır."""
    from . import olay

    calistir = calistir or claude_calistir
    baslangic = len(olay.oku(ayar.durum_dizini))
    sonuc = _dur("azami tur doldu")
    tekrar: dict[str, tuple[str, str]] = {}
    for _ in range(azami):
        p = sonraki(ayar, gozetimsiz=True, saat=saat, baglam_denetle=False)
        if p.startswith("DUR limit") and bekle and (d := limit_doldu(ayar, saat())) and d[1]:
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
            sonuc = _dur(f"paket maddesi bulunamadı: {kod}")
            break
        model, efor = tekrar.get(m.id, (model, efor))
        rc, cikti = calistir(ayar, f"[ctx:atla]\n{p}\n\n{SOZLESME}", model, efor)
        limit_yaz(ayar, limit_ayikla(cikti), saat())
        dolu = limit_doldu(ayar, saat())
        if rc != 0 and (dolu or LIMIT_DESENI.search(cikti)):
            olay.yaz(
                ayar.durum_dizini,
                "kos_limit",
                id=m.id,
                limit=dolu[0] if dolu else None,
                sifirlanma=dolu[1] if dolu else None,
                ozet=_ozet(cikti)[:300] or None,
            )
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
        k = kaydet(ayar, m.id, _ozet(cikti) if rc == 0 else f"claude çıkış {rc}: {_ozet(cikti)}")
        olay.yaz(ayar.durum_dizini, "kos_sur_tur", id=m.id, sonuc=k.split(None, 1)[0])
        if tm := re.search(r"model: (\w+) · efor: (\w+)", k):
            tekrar[m.id] = (tm.group(1), tm.group(2))
        if k.startswith("DUR"):
            sonuc = k
            break
    olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden=sonuc)
    rapor_yaz(ayar, baslangic, sonuc)
    return sonuc


def devret_gunlugu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "kos_devret.log"


def _surucu_baslat(komut: list[str], gunluk: Path) -> int:
    """Sürücüyü bu sohbetten bağımsız süreçte başlat (sohbet kapansa da sürer)."""
    import sys

    ortam = dict(os.environ)
    ortam["PYTHONPATH"] = str(Path(__file__).resolve().parents[1]) + os.pathsep + ortam.get("PYTHONPATH", "")
    ek: dict[str, object] = {}
    if os.name == "nt":
        ek["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        ek["start_new_session"] = True
    with gunluk.open("ab") as g:
        s = subprocess.Popen(  # noqa: S603
            [sys.executable, *komut], stdin=subprocess.DEVNULL, stdout=g, stderr=subprocess.STDOUT, env=ortam, **ek  # type: ignore[call-overload]
        )
    return int(s.pid)


def devret(
    ayar: Ayar, azami: int = 100, zorla: bool = False, baslat: Callable[[list[str], Path], int] | None = None
) -> str:
    """K-0024: bağlam eşiğinde zincir durmaz; gece sürücüsü (`kos sur`) ayrı süreçte başlar. Aynı anda tek sürücü."""
    from . import olay

    olaylar = olay.oku(ayar.durum_dizini)
    son = next((o for o in reversed(olaylar) if o.get("olay") in ("kos_devret", "kos_sur_bitti")), None)
    if son and son.get("olay") == "kos_devret" and not zorla:
        return f"ZATEN SÜRÜYOR pid {son.get('pid')} · günlük {devret_gunlugu(ayar)} (yh kos durum; takıldıysa --zorla)"
    komut = ["-m", "yolharitasi", "--kok", str(ayar.kok), "kos", "sur", "--azami", str(azami)]
    pid = (baslat or _surucu_baslat)(komut, devret_gunlugu(ayar))
    olay.yaz(ayar.durum_dizini, "kos_devret", pid=pid, azami=azami)
    return f"DEVREDİLDİ pid {pid} · günlük {devret_gunlugu(ayar)} · rapor {rapor_yolu(ayar)}"


def _devir_karti(ayar: Ayar) -> None:
    from . import devir

    with contextlib.suppress(Exception):  # kart yazılamasa da sürücü durumu kaybolmasın
        devir.kart(ayar)


def _limit_bekle(
    ayar: Ayar, dolu: tuple[str, float | None], uyku: Callable[[float], None], saat: Callable[[], float]
) -> None:
    """Devir kartı + olay, sonra resetsAt'e kadar bekle; o limit sıfırlanmış sayılır."""
    from . import olay

    ad, sifirla = dolu
    olay.yaz(ayar.durum_dizini, "kos_limit_bekle", limit=ad, sifirlanma=sifirla)
    _devir_karti(ayar)
    uyku(max(0.0, (sifirla or 0) - saat()) + 5)
    limit_yaz(ayar, {ad: {"utilization": 0.0, "resetsAt": None}}, saat())


def rapor_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "gece_raporu.md"


def rapor_yaz(ayar: Ayar, baslangic: int, sonuc: str) -> str:
    """Gece raporu: bu koşuda biten / askıya alınan / kapanmayan maddeler + sabah soruları (tek tur)."""
    from . import olay
    from .beyin import bekleyen_sorular

    kayit = olay.oku(ayar.durum_dizini)[baslangic:]
    h = Harita.yukle(ayar)

    def kod(k: str) -> str:
        return h.maddeler[k].kod if k in h.maddeler else k

    biten = [kod(str(k["id"])) for k in kayit if k.get("olay") == "kos_sur_tur" and k.get("sonuc") == "TAMAM"]
    kapanmayan = sorted({kod(str(k["id"])) for k in kayit if k.get("olay") == "kos_deneme"} - set(biten))
    askida = [str(k.get("maddeler")) for k in kayit if k.get("olay") == "kos_askiya"]
    st = [
        "# Gece raporu",
        "",
        f"- Çıkış: {sonuc}",
        f"- Biten ({len(biten)}): {', '.join(biten) or '-'}",
        f"- Kapanmayan: {', '.join(kapanmayan) or '-'}",
        f"- Kişi için askıya alınan: {', '.join(askida) or '-'}",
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
            return str(k.get("neden", ""))
    return ""

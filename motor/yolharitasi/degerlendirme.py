"""P32: model değerlendirme (`yh eval`). Hangi motor + model işçi olarak iş görür, ölçerek söyler.

Görevler deponun `degerlendirme/` klasöründe, her biri bir klasör:

- `gorev.toml`: `tur = "kod" | "arac"`, `boy = "kucuk" | "orta" | "arac"`, `kaynak` (görevin alındığı commit / madde),
  isteğe bağlı `sure` (sn) ve `kabul` (kabul komutu; `{python}` bu Python'a çevrilir).
- `istem.md`: işçiye giden istem.
- `baslangic/`: geçici çalışma ağacına kopyalanan başlangıç dosyaları.
- `kabul/`: kabul testleri. İşçi bitince ağaca kopyalanır (işçi görmez, değiştiremez), sonra kabul komutu koşar.
- `cozum/`: başvuru çözümü; yalnız görev setinin doğrulanması için (çözülebilir mi, başlangıçta düşüyor mu).

Her görev kendi geçici ağacında koşar; zaman aşımı görevi `kaldı` yapar, koşu durmaz. Araç görevinde düz metin araç
çağrısı, boş çıktı ya da hiç araç kullanmamak `kaldı`dır. Sonuç `<önbellek>/eval/<tarih>-<motor>.json`
(önbellek: `katman.onbellek_dizini`, varsayılan `.yolharitasi/onbellek`). `yeterlilik`: araç görevlerinde en az 9/10 ve
kod görevlerinde en az %70 geçen model `eval/yeterli.json`'a yazılır; yedek motor (P04) yalnız oradaki modeli kullanır.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import ajan_motoru
from .ayar import DEPO_KOKU
from .hata import YhHata

if TYPE_CHECKING:
    from .ayar import Ayar

GOREV_KOKU = DEPO_KOKU / "degerlendirme"
TURLER = ("kod", "arac")
BOYLAR = ("kucuk", "orta", "arac")
VARSAYILAN_SURE = 600.0
KABUL_SURESI = 120.0
VARSAYILAN_KABUL = "{python} -m unittest discover -s kabul -q"
VARSAYILAN_MODEL = "sonnet"
VARSAYILAN_EFOR = "medium"
ARAC_EN_AZ = 10  # yeterlilik: en az bu kadar araç görevi koşmuş olmalı
ARAC_ESIGI = 9 / 10
KOD_ESIGI = 0.70
YETERLI = "yeterli.json"
SURUM = 1

# Araç çağrısını gerçekten yapmak yerine metin olarak yazan modelin izleri
DUZ_ARAC_DESENI = re.compile(
    r"<\|?tool_call\|?>|</tool_call>|<function=|<invoke\s+name=|\"tool_calls\"\s*:"
    r"|\{\s*\"(?:name|tool)\"\s*:\s*\"[\w.\-]+\"\s*,\s*\"(?:arguments|parameters|input|args)\"\s*:"
    r"|```(?:tool_code|tool_call|tool)\b",
    re.IGNORECASE,
)

# komut, çalışma dizini, stdin (None: yok), süre -> (dönüş kodu; None = zaman aşımı, çıktı)
Calistirici = Callable[[list[str], Path, str | None, float], tuple[int | None, str]]


@dataclass(frozen=True)
class Gorev:
    ad: str
    dizin: Path
    tur: str
    boy: str
    istem: str
    kabul: str
    sure: float
    kaynak: str = ""


def _gorev_oku(d: Path) -> Gorev:
    try:
        with (d / "gorev.toml").open("rb") as f:
            t = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise YhHata(f"değerlendirme görevi okunamadı: {d.name}/gorev.toml ({e})") from e
    tur, boy = str(t.get("tur", "")), str(t.get("boy", ""))
    if tur not in TURLER or boy not in BOYLAR:
        raise YhHata(f"değerlendirme görevi {d.name}: tur {TURLER} / boy {BOYLAR} olmalı (tur={tur!r}, boy={boy!r})")
    istem_yolu = d / "istem.md"
    istem = istem_yolu.read_text(encoding="utf-8").strip() if istem_yolu.is_file() else ""
    if not istem:
        raise YhHata(f"değerlendirme görevi {d.name}: istem.md yok ya da boş")
    if not (d / "kabul").is_dir():
        raise YhHata(f"değerlendirme görevi {d.name}: kabul/ klasörü yok")
    return Gorev(d.name, d, tur, boy, istem, str(t.get("kabul", VARSAYILAN_KABUL)), float(t.get("sure", VARSAYILAN_SURE)),
                 str(t.get("kaynak", "")))


def gorevleri_yukle(kok: Path | None = None, sec: list[str] | None = None) -> list[Gorev]:
    """`kok` altındaki görev klasörleri (adına göre sıralı). `sec`: yalnız bu adlarla başlayanlar."""
    kok = kok or GOREV_KOKU
    if not kok.is_dir():
        raise YhHata(f"değerlendirme klasörü yok: {kok}")
    gorevler = [_gorev_oku(d) for d in sorted(kok.iterdir()) if (d / "gorev.toml").is_file()]
    if sec:
        gorevler = [g for g in gorevler if any(g.ad == s or g.ad.startswith(s) for s in sec)]
    if not gorevler:
        raise YhHata(f"değerlendirme görevi bulunamadı: {kok}" + (f" (seçim: {', '.join(sec)})" if sec else ""))
    return gorevler


def calisma_agaci(g: Gorev) -> Path:
    """Görevin geçici çalışma ağacı: `baslangic/` kopyası. Çağıran siler."""
    agac = Path(tempfile.mkdtemp(prefix=f"yh-eval-{g.ad}-"))
    if (g.dizin / "baslangic").is_dir():
        shutil.copytree(g.dizin / "baslangic", agac, dirs_exist_ok=True)
    return agac


def _oldur(p: subprocess.Popen[bytes]) -> None:
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=30)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    with contextlib.suppress(OSError):
        p.kill()


def surec(komut: list[str], cwd: Path, girdi: str | None, sure: float) -> tuple[int | None, str]:
    """Varsayılan çalıştırıcı. Zaman aşımında süreç ağacı öldürülür, dönüş kodu None."""
    try:
        p = subprocess.Popen(
            komut, cwd=cwd, stdin=subprocess.PIPE if girdi is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=os.name != "nt",
        )
    except OSError as e:
        return 127, f"başlatılamadı: {e}"
    try:
        cikti, _ = p.communicate(girdi.encode("utf-8") if girdi is not None else None, timeout=sure)
    except subprocess.TimeoutExpired:
        _oldur(p)
        try:
            cikti, _ = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            cikti = b""
        return None, (cikti or b"").decode("utf-8", errors="replace")
    return p.returncode, (cikti or b"").decode("utf-8", errors="replace")


def tara(ham: str) -> tuple[str, int]:
    """İşçi çıktısındaki model metni ve araç çağrısı sayısı. Claude, Codex, Gemini/agy, OpenCode ve düz metin tanınır."""
    metin: list[str] = []
    arac = 0
    for satir in ham.splitlines():
        t = satir.strip()
        if not t:
            continue
        try:
            o = json.loads(t) if t.startswith("{") else None
        except ValueError:
            o = None
        if not isinstance(o, dict):
            metin.append(t)
            continue
        if o.get("type") == "assistant" and isinstance(o.get("message"), dict):
            icerik = o["message"].get("content")
            for b in icerik if isinstance(icerik, list) else []:
                if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str):
                    metin.append(b["text"])
                elif isinstance(b, dict) and b.get("type") == "tool_use":
                    arac += 1
            continue
        if o.get("type") == "result":
            continue  # son metnin tekrarı
        # Codex JSONL (`item.started` / `item.completed`)
        tur_ham = str(o.get("type") or "")
        item = o.get("item") if isinstance(o.get("item"), dict) else {}
        itur = str(item.get("type") or "")
        if tur_ham in ("item.started", "item.updated") and itur in ("command_execution", "file_change", "mcp_tool_call"):
            arac += 1
            continue
        if tur_ham == "item.completed" and itur == "agent_message" and isinstance(item.get("text"), str):
            metin.append(item["text"])
            continue
        # Antigravity `agy` native event şeması
        ev_ad = str(o.get("event") or "")
        if ev_ad == "step_update" and isinstance(o.get("step_update"), dict):
            su = o["step_update"]
            if su.get("step_type") == "tool" and str(su.get("state") or "").upper() == "ACTIVE":
                arac += 1
            elif su.get("step_type") == "agent_response" and isinstance(su.get("text_delta"), str):
                metin.append(su["text_delta"])
            continue
        if ev_ad in ("init", "result"):
            continue
        # Resmi gemini-cli
        if tur_ham == "message" and o.get("role") == "assistant" and isinstance(o.get("content"), str):
            metin.append(o["content"])
            continue
        # OpenCode NDJSON (`type`, `part`)
        p = o.get("part") if isinstance(o.get("part"), dict) else o
        tur = tur_ham
        if tur in ("", "part", "message.part.updated"):
            tur = str(p.get("type") or "")
        tur = tur.replace("-", "_")
        if tur == "text" and isinstance(p.get("text"), str):
            metin.append(p["text"])
        elif tur == "tool_use" or (tur == "tool" and isinstance(p.get("state"), dict)):
            arac += 1
    return "\n".join(metin), arac


def duz_metin_arac_mi(metin: str) -> bool:
    return bool(DUZ_ARAC_DESENI.search(metin))


def kabul_kos(g: Gorev, agac: Path, sure: float = KABUL_SURESI) -> tuple[bool, str]:
    """`kabul/` taze kopyalanır (işçinin değiştirdiği kabul geçmez), kabul komutu ağaçta koşar."""
    hedef = agac / "kabul"
    if hedef.is_dir():
        shutil.rmtree(hedef, ignore_errors=True)
    elif hedef.exists():
        hedef.unlink()
    shutil.copytree(g.dizin / "kabul", hedef)
    komut = [sys.executable if p == "{python}" else p for p in shlex.split(g.kabul)]
    rc, cikti = surec(komut, agac, None, sure)
    return rc == 0, cikti


def _son_satir(metin: str) -> str:
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    return satirlar[-1][:200] if satirlar else ""


def gorev_kos(ayar: Ayar, motor: ajan_motoru.AjanMotoru, g: Gorev, model: str, efor: str,
              calistir: Calistirici = surec, sure: float | None = None) -> dict[str, Any]:
    """Tek görev: geçici ağaç, işçi, kabul. Hiçbir durumda istisna atmaz; sonuç `gecti` / `neden` taşır."""
    s: dict[str, Any] = {"ad": g.ad, "tur": g.tur, "boy": g.boy, "gecti": False, "neden": "", "sure": 0.0,
                         "token": 0, "girdi": 0, "cikti": 0, "arac": 0, "rc": None}
    sinir = sure if sure is not None else g.sure
    agac = calisma_agaci(g)
    try:
        try:
            komut = motor.komut(ayar, g.istem, model, efor)
        except YhHata as e:
            s["neden"] = f"işçi başlatılamadı: {e}"
            return s
        bas = time.monotonic()
        rc, ham = calistir(komut, agac, g.istem if motor.istem_stdin else None, sinir)
        s["sure"] = round(time.monotonic() - bas, 2)
        s["rc"] = rc
        c = motor.cikti_ayikla(ham)
        k = c.kullanim or {}
        s.update(token=int(k.get("token", 0)), girdi=int(k.get("girdi", 0)), cikti=int(k.get("cikti", 0)))
        if c.model:
            s["gercek_model"] = c.model
        metin, sayi = tara(ham)
        s["arac"] = max(sayi, len(c.araclar), int(k.get("arac", 0)))
        if rc is None:
            s["neden"] = f"zaman aşımı ({sinir:g} sn)"
            return s
        if g.tur == "arac":
            if not metin.strip() and not s["arac"]:
                s["neden"] = "boş çıktı"
            elif duz_metin_arac_mi(metin):
                s["neden"] = "araç çağrısı düz metin olarak yazıldı"
            elif not s["arac"]:
                s["neden"] = "araç kullanılmadı"
            if s["neden"]:
                return s
        gecti, kabul_ciktisi = kabul_kos(g, agac)
        s["gecti"] = gecti
        if not gecti:
            s["neden"] = "kabul düştü: " + _son_satir(kabul_ciktisi)
        return s
    except OSError as e:  # ağaç / kopya hatası koşuyu durdurmaz
        s["neden"] = f"görev koşulamadı: {e}"
        return s
    finally:
        shutil.rmtree(agac, ignore_errors=True)


def _oran(gecti: int, toplam: int) -> float:
    return round(gecti / toplam, 3) if toplam else 0.0


def ozet(gorevler: list[dict[str, Any]]) -> dict[str, Any]:
    o: dict[str, Any] = {}
    for ad, alan in (("arac", "tur"), ("kod", "tur"), ("kucuk", "boy"), ("orta", "boy")):
        alt = [g for g in gorevler if g[alan] == ad]
        gecti = sum(1 for g in alt if g["gecti"])
        o[ad] = {"gecti": gecti, "toplam": len(alt), "oran": _oran(gecti, len(alt))}
    o["sure"] = round(sum(float(g.get("sure") or 0) for g in gorevler), 2)
    o["token"] = sum(int(g.get("token") or 0) for g in gorevler)
    o["cikti"] = sum(int(g.get("cikti") or 0) for g in gorevler)
    return o


def motor_al(ayar: Ayar, ad: str | None) -> ajan_motoru.AjanMotoru:
    return ajan_motoru.motor_adla(ad) if ad else ajan_motoru.motor_sec(ayar)


def eval_dizini(ayar: Ayar) -> Path:
    from .katman import onbellek_dizini

    return onbellek_dizini(ayar) / "eval"


def kaydet(ayar: Ayar, sonuc: dict[str, Any], simdi: datetime | None = None) -> Path:
    d = eval_dizini(ayar)
    d.mkdir(parents=True, exist_ok=True)
    kok = f"{(simdi or datetime.now()):%Y%m%d-%H%M%S}-{sonuc['motor']}"
    yol, n = d / f"{kok}.json", 2
    while yol.exists():
        yol, n = d / f"{kok}-{n}.json", n + 1
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return yol


def degerlendir(ayar: Ayar, motor_ad: str | None = None, model: str = "", efor: str = VARSAYILAN_EFOR,
                gorevler: list[Gorev] | None = None, calistir: Calistirici = surec, sure: float | None = None,
                bildir: Callable[[dict[str, Any]], None] | None = None, simdi: datetime | None = None,
                yaz: bool = True) -> dict[str, Any]:
    """Bütün görevleri sırayla koşar. Bir görevin düşmesi ya da zaman aşımı koşuyu durdurmaz."""
    motor = motor_al(ayar, motor_ad)
    model = model or VARSAYILAN_MODEL
    motor.komut(ayar, "deneme", model, efor)  # model eşlemesi yoksa görev koşmadan YhHata
    gorevler = gorevler if gorevler is not None else gorevleri_yukle()
    an = simdi or datetime.now()
    sonuclar = []
    for g in gorevler:
        s = gorev_kos(ayar, motor, g, model, efor, calistir, sure)
        sonuclar.append(s)
        if bildir is not None:
            bildir(s)
    sonuc: dict[str, Any] = {"surum": SURUM, "tarih": an.isoformat(timespec="seconds"), "motor": motor.ad,
                             "model": model, "efor": efor, "gorevler": sonuclar, "ozet": ozet(sonuclar)}
    gercek = next((str(g["gercek_model"]) for g in sonuclar if g.get("gercek_model")), "")
    if gercek:
        sonuc["gercek_model"] = gercek
    if yaz:
        sonuc["dosya"] = kaydet(ayar, sonuc, an).name
    return sonuc


def kalibre_yaz(sonuc: dict[str, Any]) -> str:
    """`yh eval --kalibre` ile ölçülen kod/araç oranlarını ortak `yh_ajan.YetenekDefteri`'ne yazar."""
    from yh_ajan import YetenekDefteri

    o = sonuc.get("ozet") or ozet(list(sonuc.get("gorevler", [])))
    motor_ad = str(sonuc.get("motor") or "").strip().lower()
    model_ad = str(sonuc.get("gercek_model") or sonuc.get("model") or "").strip()
    if motor_ad == "codex" and model_ad in ("haiku", "sonnet", "opus"):
        model_ad = ""
    kod_oran = float(o["kod"]["oran"]) if o["kod"]["toplam"] > 0 else 0.75
    arac_oran = float(o["arac"]["oran"]) if o["arac"]["toplam"] > 0 else kod_oran
    YetenekDefteri().eval_aktar(motor_ad, model_ad, kod_orani=kod_oran, arac_orani=arac_oran)
    etiket = f"{motor_ad}/{model_ad}" if model_ad else motor_ad
    return f"kalibrasyon kaydedildi: {etiket} · araç %{round(arac_oran * 100)} · kod %{round(kod_oran * 100)}"


def yeterli_mi(sonuc: dict[str, Any]) -> tuple[bool, str]:
    o = sonuc.get("ozet") or ozet(list(sonuc.get("gorevler", [])))
    a, k = o["arac"], o["kod"]
    gerekce = f"araç {a['gecti']}/{a['toplam']}, kod {k['gecti']}/{k['toplam']} (%{round(k['oran'] * 100)})"
    if a["toplam"] < ARAC_EN_AZ:
        return False, f"{gerekce}: en az {ARAC_EN_AZ} araç görevi gerekir"
    if k["toplam"] == 0:
        return False, f"{gerekce}: kod görevi koşmadı"
    ok = a["oran"] >= ARAC_ESIGI - 1e-9 and k["oran"] >= KOD_ESIGI - 1e-9
    esik = f"eşik: araç ≥ %{round(ARAC_ESIGI * 100)}, kod ≥ %{round(KOD_ESIGI * 100)}"
    return ok, f"{gerekce}; {esik}"


def yeterli_oku(ayar: Ayar) -> dict[str, dict[str, Any]]:
    """`eval/yeterli.json` modelleri: {model: {motor, tarih, arac, kod, dosya}}. Yoksa ya da bozuksa boş."""
    yol = eval_dizini(ayar) / YETERLI
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    m = veri.get("modeller") if isinstance(veri, dict) else None
    return {str(k): v for k, v in m.items() if isinstance(v, dict)} if isinstance(m, dict) else {}


def yeterli_modeller(ayar: Ayar, motor: str | None = None) -> list[str]:
    return [m for m, v in yeterli_oku(ayar).items() if motor is None or v.get("motor") == motor]


def yeterlilik_yaz(ayar: Ayar, sonuc: dict[str, Any]) -> tuple[bool, str]:
    """Son ölçüm geçerli: yeterliyse modeli yazar ya da günceller, değilse (varsa) çıkarır; ortak YetenekDefteri'ni de besler."""
    ok, gerekce = yeterli_mi(sonuc)
    o = sonuc.get("ozet") or ozet(list(sonuc["gorevler"]))
    with contextlib.suppress(Exception):
        from yh_ajan import YetenekDefteri

        YetenekDefteri().eval_aktar(
            str(sonuc.get("motor") or ""),
            str(sonuc.get("model") or ""),
            kod_orani=float(o["kod"]["oran"]),
            arac_orani=float(o["arac"]["oran"]),
        )
    modeller = yeterli_oku(ayar)
    model = str(sonuc["model"])
    if ok:
        modeller[model] = {"motor": sonuc["motor"], "tarih": sonuc["tarih"],
                           "arac": f"{o['arac']['gecti']}/{o['arac']['toplam']}", "kod": o["kod"]["oran"],
                           "dosya": sonuc.get("dosya", "")}
    elif model not in modeller:
        return ok, gerekce
    else:
        del modeller[model]
    d = eval_dizini(ayar)
    d.mkdir(parents=True, exist_ok=True)
    (d / YETERLI).write_text(json.dumps({"surum": SURUM, "modeller": modeller}, ensure_ascii=False, indent=1) + "\n",
                             encoding="utf-8", newline="\n")
    return ok, gerekce


def sonuc_oku(ayar: Ayar, ad: str) -> dict[str, Any]:
    """Yol, `eval/` içindeki dosya adı ya da adın başı (tarih) kabul edilir."""
    aday = [Path(ad)]
    d = eval_dizini(ayar)
    aday += [d / ad, d / f"{ad}.json"]
    yol = next((y for y in aday if y.is_file()), None)
    if yol is None and d.is_dir():
        eslesen = sorted(y for y in d.glob(f"{ad}*.json") if y.name != YETERLI)
        if len(eslesen) > 1:
            raise YhHata(f"eval sonucu belirsiz: {ad} ({', '.join(y.name for y in eslesen)})")
        yol = eslesen[0] if eslesen else None
    if yol is None:
        raise YhHata(f"eval sonucu bulunamadı: {ad}")
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise YhHata(f"eval sonucu okunamadı: {yol} ({e})") from e
    if not isinstance(veri, dict) or not isinstance(veri.get("gorevler"), list):
        raise YhHata(f"eval sonucu değil: {yol}")
    veri["dosya"] = yol.name
    return veri


def _durum(g: dict[str, Any] | None) -> str:
    return "—" if g is None else ("geçti" if g["gecti"] else "kaldı")


def ozet_satiri(s: dict[str, Any]) -> str:
    o = s.get("ozet") or ozet(list(s["gorevler"]))
    return (f"araç {o['arac']['gecti']}/{o['arac']['toplam']} · kod {o['kod']['gecti']}/{o['kod']['toplam']} "
            f"(%{round(o['kod']['oran'] * 100)}) · {o['sure']:g} sn · {o['token']} token")


def karsilastir(a: dict[str, Any], b: dict[str, Any]) -> str:
    ga = {g["ad"]: g for g in a["gorevler"]}
    gb = {g["ad"]: g for g in b["gorevler"]}
    adlar = sorted(set(ga) | set(gb))
    gen = max([len(x) for x in adlar] + [5])
    satirlar = [f"A: {a.get('dosya', '')} · {a.get('motor')} · {a.get('model')}",
                f"   {ozet_satiri(a)}",
                f"B: {b.get('dosya', '')} · {b.get('motor')} · {b.get('model')}",
                f"   {ozet_satiri(b)}", "", f"{'görev'.ljust(gen)}  A      B"]
    yalniz_a: list[str] = []
    yalniz_b: list[str] = []
    for ad in adlar:
        x, y = ga.get(ad), gb.get(ad)
        isaret = ""
        if x and y and x["gecti"] != y["gecti"]:
            isaret = "  ←" if x["gecti"] else "  →"
            (yalniz_a if x["gecti"] else yalniz_b).append(ad)
        satirlar.append(f"{ad.ljust(gen)}  {_durum(x).ljust(5)}  {_durum(y)}{isaret}")
    satirlar.append("")
    satirlar.append(f"yalnız A geçti: {', '.join(yalniz_a) or 'yok'}")
    satirlar.append(f"yalnız B geçti: {', '.join(yalniz_b) or 'yok'}")
    return "\n".join(satirlar)


def gorev_satiri(g: dict[str, Any]) -> str:
    ek = f" · {g['neden']}" if g["neden"] else ""
    return f"{g['ad']}: {_durum(g)} · {g['sure']:g} sn · {g['token']} token · {g['arac']} araç{ek}"


def metin(sonuc: dict[str, Any]) -> str:
    satirlar = [f"yh eval · {sonuc['motor']} · {sonuc['model']} · {sonuc['tarih']}"]
    satirlar += [gorev_satiri(g) for g in sonuc["gorevler"]]
    satirlar.append(ozet_satiri(sonuc))
    if sonuc.get("dosya"):
        satirlar.append(f"kayıt: eval/{sonuc['dosya']}")
    return "\n".join(satirlar)

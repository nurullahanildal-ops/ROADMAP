"""P38: yerel model yönlendiricisi. Küçük, kalıplı işler önce betikle, olmazsa yerel modelle (LM Studio), o da olmazsa
üst motorla çözülür.

Sıra: betik (belirlenimci çözüm) > yerel (OpenAI uyumlu `POST <adres>/chat/completions`, `temperature: 0`,
`response_format: json_schema`) > şema denetimi (uymazsa bir kez yeniden sorulur) > üst motor (çağıranın verdiği
işlev; yoksa sonuç `ust` kaynağıyla boş döner, iş çağırana kalır). Doğruluğu ölçülmemiş ya da eşiğin altında kalan
sınıfta yerel atlanır. Sunucu kapalıysa, zaman aşımı ya da HTTP hatası olursa çökmez, üste geçer.

Sınıflar deponun `yerel/siniflar/<ad>/` klasöründe: `ayar.md` (durum, model, eşik, doğruluk, gerekçe), `istem.md`,
`sema.json`, `ornekler.jsonl` (10), `sinav.jsonl` (50). `basit_kod` iskelet: yerel çağrılmaz.

Adres makineye özeldir: `YH_YEREL_ADRES` > `~/.yolharitasi/kisi.toml` `[yerel] adres` > aynı dosyada
`[yerel_servis] yerel_qwen_adres` > `lm_studio_adres` (+ `/v1`) > `http://127.0.0.1:8091/v1`.
Kip: `[yerel] kip` (kisi.toml, sonra proje ayarı) `json_schema` (varsayılan) ya da `yalniz_json` (sunucu şemalı yanıtı
desteklemiyorsa: istemde şema, yanıt JSON olarak ayıklanır, şema yine denetlenir).

Geçmiş ve düzeltmeler önbellekte (`katman.onbellek_dizini`/yerel; varsayılan `.yolharitasi/onbellek/yerel`):
`gecmis.jsonl` her çağrı, `duzeltmeler.jsonl` kişinin düzelttiği yanıtlar (sonraki istemlere örnek olarak girer).
Kaçış oranı (üste giden / betikle çözülemeyen) %20 ve üstündeyse `yh saglik` uyarır (`saglik_uyarisi`;
`yh doktor` P31 ile gelince aynı işlevi çağırır).
"""

from __future__ import annotations

import http.client
import json
import os
import re
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .ayar import DEPO_KOKU, KISI_AYAR_ADI, Ayar
from .hata import YhHata

SINIFLAR = ("komut_coz", "ozetle", "sinifla", "bilgi_cikar", "durum_anlat", "metin_donustur")
ISKELET = ("basit_kod",)
SINIF_KOKU = DEPO_KOKU / "yerel" / "siniflar"
VARSAYILAN_ADRES = "http://127.0.0.1:8091/v1"  # yerel Qwen4-35B-A3B (localhost IPv6'ya çözülüp beklemesin)
ADRES_ORTAMI = "YH_YEREL_ADRES"
KIPLER = ("json_schema", "yalniz_json")
DUSUNME = ("kapali", "acik")  # P39: kapali iken istekte `reasoning_effort: "none"` (Gemma 4 ölçümü: ~3 sn → 0,6 sn)
ZAMAN_ASIMI = 120.0  # bir istek; yerel model ilk yüklemede yavaş olabilir
YOKLAMA_SURESI = 3.0  # `durum`: sunucu ayakta mı
KACIS_ESIGI = 0.20
KACIS_EN_AZ = 10  # bundan az kayıtla oran uyarısı verilmez
KACIS_PENCERE = 500  # son kayıtlar
DUZELTME_ORNEK = 5  # istemde en çok bu kadar düzeltme
OLCULMEDI = "ölçülmedi"
MADDE = re.compile(r"^\s*- \[(.)\] \*\*([^*]+)\*\* ")
ONEK = re.compile(r"^(yh elle|yh gece|yh kos|yh): ")
DUSUNCE = re.compile(r"<think>.*?</think>", re.DOTALL)


class YerelHata(Exception):
    """Sunucuya ulaşılamadı ya da yanıt okunamadı (üste geçilir)."""


@dataclass
class Sinif:
    ad: str
    dizin: Path
    durum: str = "etkin"
    model: str = ""
    esik: float = 0.9
    dogruluk: float | None = None
    gerekce: str = ""
    istem: str = ""
    sema: dict[str, Any] = field(default_factory=dict)
    ornekler: list[dict[str, Any]] = field(default_factory=list)
    sinav: list[dict[str, Any]] = field(default_factory=list)

    @property
    def etkin(self) -> bool:
        return self.durum == "etkin"

    @property
    def esik_ustu(self) -> bool:
        return self.dogruluk is not None and self.dogruluk >= self.esik


@dataclass
class Sonuc:
    sinif: str
    kaynak: str  # betik | yerel | ust
    cikti: Any = None
    model: str = ""
    deneme: int = 0
    neden: str = ""
    sure: float = 0.0
    no: int = 0


# --- sınıf dosyaları ---------------------------------------------------------------------------------------------


def ayar_oku(yol: Path) -> dict[str, str]:
    """`ayar.md` içindeki `- anahtar: değer` satırları."""
    sonuc: dict[str, str] = {}
    for satir in yol.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^- ([a-z_]+): (.*)$", satir.strip()):
            sonuc[m.group(1)] = m.group(2).strip()
    return sonuc


def ayar_yaz(yol: Path, **degerler: str) -> None:
    """`ayar.md` içinde verilen anahtarları günceller; olmayanı sona ekler, öteki satırlara dokunmaz."""
    satirlar = yol.read_text(encoding="utf-8").splitlines()
    kalan = dict(degerler)
    for i, satir in enumerate(satirlar):
        if (m := re.match(r"^- ([a-z_]+): ", satir)) and m.group(1) in kalan:
            satirlar[i] = f"- {m.group(1)}: {kalan.pop(m.group(1))}"
    satirlar += [f"- {k}: {v}" for k, v in kalan.items()]
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")


def _jsonl(yol: Path) -> list[dict[str, Any]]:
    if not yol.is_file():
        return []
    sonuc: list[dict[str, Any]] = []
    for s in yol.read_text(encoding="utf-8", errors="replace").splitlines():
        if not s.strip():
            continue
        try:
            k = json.loads(s)
        except ValueError:
            continue  # bozuk (yarım kalmış) satır atlanır
        if isinstance(k, dict):
            sonuc.append(k)
    return sonuc


def _sayi(deger: str) -> float | None:
    try:
        return float(deger)
    except ValueError:
        return None


def sinif_yukle(ad: str, kok: Path | None = None) -> Sinif:
    d = (kok or SINIF_KOKU) / ad
    if not (d / "ayar.md").is_file():
        raise YhHata(f"yerel sınıf yok: {ad} (sınıflar: {', '.join(SINIFLAR + ISKELET)})")
    a = ayar_oku(d / "ayar.md")
    model = a.get("model", "")
    return Sinif(
        ad=ad,
        dizin=d,
        durum=a.get("durum", "etkin"),
        model="" if model == OLCULMEDI else model,
        esik=_sayi(a.get("esik", "")) or 0.9,
        dogruluk=_sayi(a.get("dogruluk", "")),
        gerekce=a.get("gerekce", ""),
        istem=(d / "istem.md").read_text(encoding="utf-8") if (d / "istem.md").is_file() else "",
        sema=json.loads((d / "sema.json").read_text(encoding="utf-8")) if (d / "sema.json").is_file() else {},
        ornekler=_jsonl(d / "ornekler.jsonl"),
        sinav=_jsonl(d / "sinav.jsonl"),
    )


def siniflar(kok: Path | None = None) -> list[Sinif]:
    return [sinif_yukle(a, kok) for a in SINIFLAR + ISKELET if ((kok or SINIF_KOKU) / a / "ayar.md").is_file()]


# --- şema denetimi -----------------------------------------------------------------------------------------------

_TUR: dict[str, Callable[[Any], bool]] = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def sema_hatasi(deger: Any, sema: dict[str, Any], yol: str = "$") -> str | None:
    """JSON şemasının küçük bir alt kümesi: type, properties, required, additionalProperties: false, items, enum,
    minLength, maxLength. Uyuyorsa None, uymuyorsa ilk hatanın kısa açıklaması."""
    tur = sema.get("type")
    if isinstance(tur, str) and not _TUR.get(tur, lambda _v: True)(deger):
        return f"{yol}: {tur} olmalı"
    if "enum" in sema and deger not in sema["enum"]:
        return f"{yol}: şunlardan biri olmalı: {', '.join(map(str, sema['enum']))}"
    if isinstance(deger, str):
        if len(deger) > sema.get("maxLength", len(deger)):
            return f"{yol}: en çok {sema['maxLength']} karakter"
        if len(deger) < sema.get("minLength", 0):
            return f"{yol}: en az {sema['minLength']} karakter"
    if isinstance(deger, dict):
        ozellik = sema.get("properties", {})
        for k in sema.get("required", []):
            if k not in deger:
                return f"{yol}: '{k}' eksik"
        if sema.get("additionalProperties") is False and (fazla := sorted(set(deger) - set(ozellik))):
            return f"{yol}: fazla alan {', '.join(fazla)}"
        for k, alt in ozellik.items():
            if k in deger and (h := sema_hatasi(deger[k], alt, f"{yol}.{k}")):
                return h
    if isinstance(deger, list) and isinstance(sema.get("items"), dict):
        for i, v in enumerate(deger):
            if h := sema_hatasi(v, sema["items"], f"{yol}[{i}]"):
                return h
    return None


def json_ayikla(metin: str) -> Any:
    """Model yanıtından JSON: düşünce etiketi ve kod çiti atılır; olmazsa ilk `{` ile son `}` arası denenir."""
    metin = DUSUNCE.sub("", metin).strip()
    metin = re.sub(r"^```(?:json)?\s*|\s*```$", "", metin).strip()
    try:
        return json.loads(metin)
    except ValueError:
        bas, son = metin.find("{"), metin.rfind("}")
        if 0 <= bas < son:
            return json.loads(metin[bas : son + 1])
        raise


# --- betik katmanı ------------------------------------------------------------------------------------------------


def _ilk_buyuk(s: str) -> str:
    return (("İ" if s[0] == "i" else s[0].upper()) + s[1:]) if s else s


def komut_yardimlari() -> dict[str, str]:
    """`yh` alt komutları: ad → yardım metni."""
    import argparse

    from . import cli

    p = cli._ayristirici()
    alt = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
    return {c.dest: (c.help or "").strip() for c in alt._choices_actions}


def betik(sinif: str, girdi: str) -> dict[str, Any] | None:
    """Belirlenimci çözüm; çözemezse None."""
    g = girdi.strip()
    if sinif == "bilgi_cikar" and (m := MADDE.match(g)) and (kimlik := re.search(r"\[id:: ([^\]]+)\]", g)):
        bag = re.search(r"\[dependsOn:: ([^\]]+)\]", g)
        return {"kutu": m.group(1), "no": m.group(2).strip(), "id": kimlik.group(1).strip(),
                "bagimlilar": [b.strip() for b in bag.group(1).split(",")] if bag else []}
    if sinif == "metin_donustur" and ONEK.match(g):
        return {"metin": _ilk_buyuk(ONEK.sub("", g).strip())}
    if sinif == "komut_coz":
        yardim = komut_yardimlari()
        if (m := re.fullmatch(r"yh ([a-z][a-z-]*)", g)) and m.group(1) in yardim:
            return {"komut": g}
        tam = [ad for ad, h in yardim.items() if h and h == g]
        if len(tam) == 1:
            return {"komut": f"yh {tam[0]}"}
    return None


# --- ayar ve sunucu -----------------------------------------------------------------------------------------------


def _kisi_yerel() -> tuple[dict[str, Any], str]:
    """(`[yerel]` bölümü, `[yerel_servis]` adresi: önce yerel Qwen4, sonra LM Studio)."""
    ev = os.environ.get("YH_EV")
    yol = (Path(ev) if ev else Path.home() / ".yolharitasi") / KISI_AYAR_ADI
    try:
        ham = tomllib.loads(yol.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}, ""
    except (OSError, ValueError) as e:
        raise YhHata(f"{yol} okunamadı: {e}") from e
    b = ham.get("yerel", {})
    servis = ham.get("yerel_servis", {})
    if isinstance(servis, dict):
        ham = servis.get("yerel_qwen_adres") or servis.get("qwen_adres") or servis.get("lm_studio_adres")
        adr = str(ham or "").strip().rstrip("/")
    else:
        adr = ""
    if adr and not adr.endswith("/v1"):  # REST kökü yazılmış: OpenAI uyumlu uç /v1 altında
        adr += "/v1"
    return (b if isinstance(b, dict) else {}), adr


def ayarlar(ayar: Ayar) -> dict[str, Any]:
    """adres, kip, model (varsayılan), dusunme_eki, dusunme. Kişi dosyası proje ayarından önce gelir."""
    kisi, lms = _kisi_yerel()
    proje = ayar.ham.get("yerel", {})
    proje = proje if isinstance(proje, dict) else {}

    def al(k: str, v: str) -> str:
        return str(kisi.get(k) or proje.get(k) or v).strip()

    kip = al("kip", "json_schema")
    if kip not in KIPLER:
        raise YhHata(f"[yerel] kip {kip!r}: {' | '.join(KIPLER)} olmalı")
    dusunme = al("dusunme", "kapali")
    if dusunme not in DUSUNME:
        raise YhHata(f"[yerel] dusunme {dusunme!r}: {' | '.join(DUSUNME)} olmalı")
    adres = os.environ.get(ADRES_ORTAMI, "").strip() or str(kisi.get("adres") or lms or VARSAYILAN_ADRES)
    return {"adres": adres.rstrip("/"), "kip": kip, "model": al("model", ""), "dusunme_eki": al("dusunme_eki", ""),
            "dusunme": dusunme}


def _acici(adres: str) -> urllib.request.OpenerDirector:
    yerel = urllib.parse.urlsplit(adres).hostname in ("localhost", "127.0.0.1", "::1")
    return urllib.request.build_opener(urllib.request.ProxyHandler({})) if yerel else urllib.request.build_opener()


def istek(adres: str, yol: str, govde: dict[str, Any] | None = None, zaman_asimi: float = ZAMAN_ASIMI) -> Any:
    """GET (govde yoksa) ya da JSON POST. Her ağ / HTTP / JSON hatası `YerelHata` olur."""
    veri = json.dumps(govde, ensure_ascii=False).encode("utf-8") if govde is not None else None
    try:
        r = urllib.request.Request(  # noqa: S310 (adres kişinin ayarı; yalnız http/https)
            f"{adres}{yol}", data=veri, headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST" if veri is not None else "GET",
        )
        if urllib.parse.urlsplit(adres).scheme not in ("http", "https"):
            raise YerelHata(f"desteklenmeyen adres: {adres}")
        with _acici(adres).open(r, timeout=zaman_asimi) as y:
            return json.loads(y.read(16 * 1024 * 1024).decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        govde_metni = e.read(2000).decode("utf-8", errors="replace") if e.fp else ""
        raise YerelHata(f"HTTP {e.code}: {govde_metni[:300]}") from e
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise YerelHata(f"ulaşılamadı: {getattr(e, 'reason', e)}") from e
    except http.client.HTTPException as e:
        raise YerelHata(f"yanıt bozuk: {type(e).__name__}: {e}") from e
    except ValueError as e:
        raise YerelHata(f"adres ya da yanıt geçersiz: {e}") from e


def modeller(ayar: Ayar, zaman_asimi: float = YOKLAMA_SURESI) -> list[str]:
    """Sunucunun bildirdiği modeller (`GET /models`); ulaşılamazsa `YerelHata`."""
    v = istek(ayarlar(ayar)["adres"], "/models", zaman_asimi=zaman_asimi)
    veri = v.get("data") if isinstance(v, dict) else None
    return [str(m.get("id")) for m in veri if isinstance(m, dict) and m.get("id")] if isinstance(veri, list) else []


# --- yerel çağrı --------------------------------------------------------------------------------------------------


def mesajlar(s: Sinif, girdi: str, duzeltme: list[dict[str, Any]] | None = None, ek: str = "",
             kip: str = "json_schema", dusunme_eki: str = "") -> list[dict[str, str]]:
    istem = s.istem
    if "{komutlar}" in istem:
        istem = istem.replace("{komutlar}", ", ".join(sorted(komut_yardimlari())))
    sistem = istem.strip() + "\n\nYanıt yalnız şu JSON şemasına uyan tek bir JSON nesnesi olsun:\n"
    sistem += json.dumps(s.sema, ensure_ascii=False)
    if kip == "yalniz_json":
        sistem += "\nAçıklama, kod çiti ya da başka metin yazma."
    m = [{"role": "system", "content": sistem}]
    for o in s.ornekler + (duzeltme or [])[-DUZELTME_ORNEK:]:
        m.append({"role": "user", "content": str(o["girdi"])})
        m.append({"role": "assistant", "content": json.dumps(o["cikti"], ensure_ascii=False)})
    m.append({"role": "user", "content": girdi + ek + (f" {dusunme_eki}" if dusunme_eki else "")})
    return m


def govde(s: Sinif, model: str, mesaj: list[dict[str, str]], kip: str, dusunme: str = "kapali") -> dict[str, Any]:
    g: dict[str, Any] = {"model": model, "messages": mesaj, "temperature": 0, "stream": False}
    if dusunme == "kapali":
        g["reasoning_effort"] = "none"
    if kip == "json_schema":
        g["response_format"] = {"type": "json_schema", "json_schema": {"name": s.ad, "strict": True, "schema": s.sema}}
    return g


def _model_sec(ayar: Ayar, s: Sinif, model: str = "") -> str:
    secim = model or s.model or ayarlar(ayar)["model"]
    if secim:
        return secim
    yuklu = modeller(ayar)
    if not yuklu:
        raise YerelHata("sunucuda model yok")
    return yuklu[0]


def yerel_dene(ayar: Ayar, s: Sinif, girdi: str, model: str = "", duzeltme: list[dict[str, Any]] | None = None,
               zaman_asimi: float = ZAMAN_ASIMI) -> tuple[Any, str, int, str]:
    """(çıktı ya da None, model, deneme sayısı, neden). Şemaya uymayan yanıt bir kez yeniden sorulur."""
    a = ayarlar(ayar)
    try:
        secilen = _model_sec(ayar, s, model)
    except YerelHata as e:
        return None, model, 0, f"sunucu: {e}"
    ek, hata = "", ""
    for deneme in (1, 2):
        mesaj = mesajlar(s, girdi, duzeltme, ek, a["kip"], a["dusunme_eki"])
        try:
            yanit = istek(a["adres"], "/chat/completions", govde(s, secilen, mesaj, a["kip"], a["dusunme"]),
                          zaman_asimi)
        except YerelHata as e:
            return None, secilen, deneme, f"sunucu: {e}"
        try:
            icerik = yanit["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            return None, secilen, deneme, "sunucu: yanıtta choices[0].message.content yok"
        try:
            veri = json_ayikla(str(icerik))
            hata = sema_hatasi(veri, s.sema) or ""
        except ValueError:
            veri, hata = None, "JSON değil"
        if not hata:
            return veri, secilen, deneme, ""
        ek = f"\n\n(Önceki yanıt şemaya uymadı: {hata}. Yalnız şemaya uyan JSON ver.)"
    return None, secilen, 2, f"şema: {hata}"


# --- geçmiş ve düzeltme -------------------------------------------------------------------------------------------


def dizin(ayar: Ayar) -> Path:
    from .katman import onbellek_dizini

    return onbellek_dizini(ayar) / "yerel"


def gecmis(ayar: Ayar, son: int | None = None) -> list[dict[str, Any]]:
    kayit = _jsonl(dizin(ayar) / "gecmis.jsonl")
    return kayit[-son:] if son else kayit


def _ekle(ayar: Ayar, ad: str, kayit: dict[str, Any]) -> dict[str, Any]:
    from .olay import Kilit

    d = dizin(ayar)
    d.mkdir(parents=True, exist_ok=True)
    with Kilit(d, ad=".yerel_kilit"):
        yol = d / ad
        if ad == "gecmis.jsonl":
            onceki = _jsonl(yol)
            kayit = {"no": (onceki[-1]["no"] + 1) if onceki else 1, **kayit}
        with yol.open("a", encoding="utf-8", newline="\n") as f:
            if yol.stat().st_size and not yol.read_bytes().endswith(b"\n"):
                f.write("\n")  # yarım kalmış son satırın yanına yapışmasın
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit


def _gunluge(**kayit: Any) -> None:
    """Ortak model iş günlüğü (`varez_beyin` kuruluysa)."""
    try:
        from varez_beyin import gunluk
    except ImportError:
        return
    gunluk.ekle(**kayit)


def _kaydet(ayar: Ayar, s: Sonuc, girdi: str) -> Sonuc:
    if ayar.salt_okuma:
        return s
    k = _ekle(ayar, "gecmis.jsonl", {"zaman": datetime.now().astimezone().isoformat(timespec="seconds"),
                                     **{x: y for x, y in asdict(s).items() if x != "no"}, "girdi": girdi[:4000]})
    s.no = int(k["no"])
    if s.kaynak != "betik":
        _gunluge(is_adi=s.sinif, motor="qwen4", model=s.model, okudu=girdi, sonuc=s.cikti or "", ok=s.kaynak == "yerel",
                 sure_sn=s.sure, proje=ayar.ad, not_="" if s.kaynak == "yerel" else f"üst motora devredildi: {s.neden}")
    return s


def duzeltmeler(ayar: Ayar, sinif: str) -> list[dict[str, Any]]:
    return [{"girdi": d["girdi"], "cikti": d["cikti"]} for d in _jsonl(dizin(ayar) / "duzeltmeler.jsonl")
            if d.get("sinif") == sinif]


def duzelt(ayar: Ayar, no: int, dogru: Any, kok: Path | None = None) -> dict[str, Any]:
    """Geçmişteki `no` kaydının doğru yanıtını yazar. Doğru yanıt sınıfın şemasına uymalı."""
    if ayar.salt_okuma:
        raise YhHata("salt okuma: düzeltme yazılmadı")
    kayit = next((k for k in gecmis(ayar) if k.get("no") == no), None)
    if kayit is None:
        raise YhHata(f"yerel geçmişte {no} yok (yh yerel gecmis)")
    s = sinif_yukle(str(kayit["sinif"]), kok)
    if h := sema_hatasi(dogru, s.sema):
        raise YhHata(f"düzeltme şemaya uymuyor: {h}")
    return _ekle(ayar, "duzeltmeler.jsonl", {"zaman": datetime.now().astimezone().isoformat(timespec="seconds"),
                                            "no": no, "sinif": s.ad, "girdi": kayit["girdi"], "eski": kayit.get("cikti"),
                                            "cikti": dogru})


# --- yönlendirici -------------------------------------------------------------------------------------------------


def calistir(ayar: Ayar, sinif: str, girdi: str, ust: Callable[[str, str], Any] | None = None, zorla: bool = False,
             model: str = "", kok: Path | None = None, zaman_asimi: float = ZAMAN_ASIMI) -> Sonuc:
    """Betik > yerel (eşik üstüyse ya da `zorla`) > üst motor. Her çağrı geçmişe yazılır."""
    s = sinif_yukle(sinif, kok)
    t0 = time.monotonic()
    if s.etkin and (b := betik(s.ad, girdi)) is not None and sema_hatasi(b, s.sema) is None:
        return _kaydet(ayar, Sonuc(s.ad, "betik", b, sure=round(time.monotonic() - t0, 3)), girdi)
    if not s.etkin:
        neden, deneme, secilen = f"sınıf {s.durum}", 0, ""
    elif not (zorla or s.esik_ustu):
        dg = OLCULMEDI if s.dogruluk is None else f"{s.dogruluk:.2f}"
        neden, deneme, secilen = f"eşik altı (doğruluk {dg} < {s.esik:.2f})", 0, ""
    else:
        veri, secilen, deneme, neden = yerel_dene(ayar, s, girdi, model, duzeltmeler(ayar, s.ad), zaman_asimi)
        if veri is not None:
            sonuc = Sonuc(s.ad, "yerel", veri, secilen, deneme, sure=round(time.monotonic() - t0, 3))
            return _kaydet(ayar, sonuc, girdi)
    cikti = ust(s.ad, girdi) if ust is not None else None
    return _kaydet(ayar, Sonuc(s.ad, "ust", cikti, secilen, deneme, neden, round(time.monotonic() - t0, 3)), girdi)


# --- sınav ----------------------------------------------------------------------------------------------------------


def puanla(sinif: str, veri: Any, beklenen: dict[str, Any]) -> bool:
    if not isinstance(veri, dict):
        return False
    if sinif == "ozetle":
        ozet = str(veri.get("ozet", ""))
        return len(ozet) <= int(beklenen.get("en_cok", 300)) and all(g in ozet for g in beklenen.get("gerekli", []))
    if sinif == "durum_anlat":
        metin = str(veri.get("metin", ""))
        return all(re.search(rf"(?<!\d){re.escape(g)}(?!\d)", metin) for g in beklenen.get("gerekli", []))
    if sinif == "komut_coz":
        return " ".join(str(veri.get("komut", "")).split()).lower() == str(beklenen.get("komut", "")).lower()
    if set(veri) != set(beklenen):
        return False
    return all((str(v).strip() == str(beklenen[k]).strip()) if isinstance(v, str) else v == beklenen[k]
               for k, v in veri.items())


def sinav(ayar: Ayar, sinif: str, model: str = "", sinir: int | None = None, kok: Path | None = None,
          zaman_asimi: float = ZAMAN_ASIMI) -> dict[str, Any]:
    """Sınav örneklerini yalnız yerelle (betiksiz, üstsüz, eşiksiz) koşar: şema uyumu, doğruluk, ortalama süre."""
    s = sinif_yukle(sinif, kok)
    if not s.sinav:
        raise YhHata(f"{sinif}: sınav örneği yok ({s.durum})")
    ornekler = s.sinav[:sinir] if sinir else s.sinav
    uyan = dogru = 0
    sureler: list[float] = []
    hatalar: list[dict[str, Any]] = []
    secilen = model
    sunucu_yok = ""
    for o in ornekler:
        t0 = time.monotonic()
        veri, secilen, _deneme, neden = yerel_dene(ayar, s, str(o["girdi"]), secilen, None, zaman_asimi)
        sureler.append(time.monotonic() - t0)
        if neden.startswith("sunucu:"):
            sunucu_yok = neden
            break
        uyan += veri is not None
        iyi = veri is not None and puanla(s.ad, veri, o["beklenen"])
        dogru += iyi
        if not iyi and len(hatalar) < 5:
            hatalar.append({"girdi": str(o["girdi"])[:200], "beklenen": o["beklenen"], "cikti": veri, "neden": neden})
    n = len(ornekler)
    sonuc = {
        "sinif": s.ad, "model": secilen, "kip": ayarlar(ayar)["kip"], "toplam": n,
        "dusunme": ayarlar(ayar)["dusunme"], "sema_uyumu": uyan,
        "dogru": dogru, "sema_orani": round(uyan / n, 3), "dogruluk": round(dogru / n, 3),
        "ort_sure": round(sum(sureler) / len(sureler), 2) if sureler else None, "hatalar": hatalar,
        "sunucu": sunucu_yok, "zaman": datetime.now().astimezone().isoformat(timespec="seconds"),
        "vram_mb": None if sunucu_yok else vram_mb(),  # P39: model yüklüyken ekran kartı belleği
    }
    if not ayar.salt_okuma and not sunucu_yok:
        d = dizin(ayar) / "sinav"
        d.mkdir(parents=True, exist_ok=True)
        ad = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{s.ad}-{secilen}")
        (d / f"{ad}.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        _gunluge(is_adi=f"sınav: {s.ad}", motor="qwen4", model=secilen, proje=ayar.ad, sure_sn=sum(sureler),
                 okudu=f"{n} sınav örneği (yerel/siniflar/{s.ad}/sinav.jsonl)", sonuc=f"doğru {dogru}/{n}, şema {uyan}/{n}",
                 ok=sonuc["dogruluk"] >= s.esik,
                 not_="; ".join(f"yanlış: {h['girdi'][:80]} → {h['cikti']}" for h in hatalar[:3]))
    return sonuc


def sinav_satiri(r: dict[str, Any]) -> str:
    if r["sunucu"]:
        return f"{r['sinif']}: ölçülemedi ({r['sunucu']})"
    return (f"{r['sinif']} · {r['model']} · şema {r['sema_uyumu']}/{r['toplam']} · doğru {r['dogru']}/{r['toplam']}"
            f" ({r['dogruluk']:.0%}) · ort {r['ort_sure']} sn · kip {r['kip']}")


# --- ölçüm (P39) ----------------------------------------------------------------------------------------------------

YOKLAMA_SEMASI: dict[str, Any] = {
    "type": "object", "properties": {"sayi": {"type": "integer"}}, "required": ["sayi"], "additionalProperties": False,
}


def vram_mb() -> int | None:
    """Ekran kartlarında kullanılan bellek (MB, `nvidia-smi`); okunamazsa None."""
    import subprocess

    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    sayilar = [int(s) for s in r.stdout.split() if s.strip().isdigit()]
    return sum(sayilar) if r.returncode == 0 and sayilar else None


def yokla(ayar: Ayar, model: str = "", zaman_asimi: float = ZAMAN_ASIMI) -> dict[str, Any]:
    """Sunucu ve model yeteneği: json_schema desteği, düşünme kapalı yanıt, ekran kartı belleği. Ölçülemeyen None."""
    a = ayarlar(ayar)
    sonuc: dict[str, Any] = {"adres": a["adres"], "modeller": [], "model": model, "json_schema": None,
                             "json_schema_neden": "", "dusunme": a["dusunme"], "dusunme_kapali": None,
                             "dusunme_eki": a["dusunme_eki"],
                             "vram_mb": None, "hata": ""}
    try:
        sonuc["modeller"] = modeller(ayar)
    except YerelHata as e:
        sonuc["hata"] = f"sunucu: {e}"
        return sonuc
    secilen = model or a["model"] or (sonuc["modeller"][0] if sonuc["modeller"] else "")
    if not secilen:
        sonuc["hata"] = "sunucuda model yok"
        return sonuc
    sonuc["model"] = secilen
    soru = [{"role": "user", "content": "2 ile 3'ün toplamı kaç? Yanıtı sayi alanına yaz."}]
    kapali: dict[str, Any] = {"reasoning_effort": "none"} if a["dusunme"] == "kapali" else {}
    g = {"model": secilen, "messages": soru, "temperature": 0, "stream": False, **kapali,
         "response_format": {"type": "json_schema",
                             "json_schema": {"name": "yokla", "strict": True, "schema": YOKLAMA_SEMASI}}}
    try:
        y = istek(a["adres"], "/chat/completions", g, zaman_asimi)
        icerik = str(y["choices"][0]["message"].get("content") or "")
        try:
            veri = json.loads(DUSUNCE.sub("", icerik).strip())
            hata = sema_hatasi(veri, YOKLAMA_SEMASI)
        except ValueError:
            hata = "yanıt düz JSON değil"
        sonuc["json_schema"] = hata is None
        sonuc["json_schema_neden"] = hata or ""
    except YerelHata as e:
        sonuc["json_schema"] = False if "HTTP 4" in str(e) else None
        sonuc["json_schema_neden"] = str(e)[:200]
    except (KeyError, IndexError, TypeError):
        sonuc["json_schema_neden"] = "yanıtta choices[0].message yok"
    ek = a["dusunme_eki"]
    soru2 = [{"role": "user", "content": "Tek kelimeyle yanıtla: gökyüzü ne renk?" + (f" {ek}" if ek else "")}]
    try:
        y = istek(a["adres"], "/chat/completions",
                  {"model": secilen, "messages": soru2, "temperature": 0, "stream": False, **kapali}, zaman_asimi)
        mesaj = y["choices"][0]["message"]
        ayrinti = (y.get("usage") or {}).get("completion_tokens_details") or {}
        sonuc["dusunme_kapali"] = ("<think>" not in str(mesaj.get("content") or "")
                                   and not mesaj.get("reasoning_content") and not ayrinti.get("reasoning_tokens"))
    except (YerelHata, KeyError, IndexError, TypeError) as e:
        sonuc["hata"] = f"düşünme yoklaması: {e}"[:200]
    sonuc["vram_mb"] = vram_mb()
    return sonuc


def sinav_sonuclari(ayar: Ayar) -> list[dict[str, Any]]:
    d = dizin(ayar) / "sinav"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json"))] if d.is_dir() else []


def tablo(ayar: Ayar, kok: Path | None = None) -> str:
    """Sınıf × model tablosu (markdown): şema uyumu, doğruluk, süre, ekran kartı belleği; ölçülmeyen 'ölçülmedi'."""
    sonuclar = sinav_sonuclari(ayar)
    satir = ["| Sınıf | Model | Şema uyumu | Doğruluk | Ort. süre (sn) | Ekran kartı belleği (MB) |",
             "| --- | --- | --- | --- | --- | --- |"]
    for s in siniflar(kok):
        if not s.sinav:
            satir.append(f"| {s.ad} | — | ölçülmedi (iskelet) | ölçülmedi | ölçülmedi | ölçülmedi |")
            continue
        olcum = [r for r in sonuclar if r.get("sinif") == s.ad and not r.get("sunucu")]
        if not olcum:
            satir.append(f"| {s.ad} | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi |")
        for r in olcum:
            vram = r.get("vram_mb")
            satir.append(
                f"| {s.ad} | {r['model']} | {r['sema_uyumu']}/{r['toplam']} | {r['dogru']}/{r['toplam']}"
                f" ({r['dogruluk']:.0%}) | {r['ort_sure']} | {vram if vram is not None else OLCULMEDI} |"
            )
    return "\n".join(satir)


def ayara_yaz(ayar: Ayar, r: dict[str, Any], kok: Path | None = None) -> None:
    """Sınav sonucunu sınıfın `ayar.md`'sine yazar: model, doğruluk, gerekçe. Yalnız tam sınav yazılır."""
    if ayar.salt_okuma:
        raise YhHata("salt okuma: ayar.md yazılmadı")
    s = sinif_yukle(str(r["sinif"]), kok)
    if int(r["toplam"]) < len(s.sinav):
        raise YhHata(f"{s.ad}: yarım sınav ({r['toplam']}/{len(s.sinav)}) ayar.md'ye yazılmaz (--sinir olmadan koş)")
    karar = ("yerel kullanılır" if float(r["dogruluk"]) >= s.esik
             else f"eşik {s.esik:.2f} altı, yerel atlanır (betik, sonra üst motor)")
    gerekce = (f"{r['zaman'][:10]} sınavı: doğru {r['dogru']}/{r['toplam']}, şema {r['sema_uyumu']}/{r['toplam']},"
               f" ort {r['ort_sure']} sn, kip {r['kip']}, düşünme {r.get('dusunme', 'acik')}; karar: {karar}")
    ayar_yaz(s.dizin / "ayar.md", model=str(r["model"]), dogruluk=f"{r['dogruluk']:.2f}", gerekce=gerekce)


# --- durum ve kaçış -------------------------------------------------------------------------------------------------


def kacis(ayar: Ayar) -> tuple[float | None, int, int]:
    """(oran, üste giden, betikle çözülemeyen) son `KACIS_PENCERE` kayıtta. Kayıt yoksa oran None."""
    kayit = [k for k in gecmis(ayar, KACIS_PENCERE) if k.get("kaynak") != "betik"]
    ust = sum(k.get("kaynak") == "ust" for k in kayit)
    return (round(ust / len(kayit), 3) if kayit else None), ust, len(kayit)


def saglik_uyarisi(ayar: Ayar) -> list[str]:
    oran, ust, toplam = kacis(ayar)
    if oran is None or toplam < KACIS_EN_AZ or oran < KACIS_ESIGI:
        return []
    return [f"yerel kaçış %{oran * 100:.0f} ({ust}/{toplam}; eşik %{KACIS_ESIGI * 100:.0f}): yh yerel durum"]


def durum(ayar: Ayar, kok: Path | None = None, yokla: bool = True) -> dict[str, Any]:
    a = ayarlar(ayar)
    sunucu: dict[str, Any] = {"ayakta": None, "modeller": [], "hata": ""}
    if yokla:
        try:
            sunucu["modeller"] = modeller(ayar)
            sunucu["ayakta"] = True
        except YerelHata as e:
            sunucu["ayakta"], sunucu["hata"] = False, str(e)
    kayit = gecmis(ayar)
    duz = _jsonl(dizin(ayar) / "duzeltmeler.jsonl")
    sinif_listesi = []
    for s in siniflar(kok):
        sayim = {x: sum(k.get("sinif") == s.ad and k.get("kaynak") == x for k in kayit) for x in ("betik", "yerel", "ust")}
        sinif_listesi.append({
            "ad": s.ad, "durum": s.durum, "model": s.model or OLCULMEDI, "esik": s.esik,
            "dogruluk": s.dogruluk, "esik_ustu": s.esik_ustu, "sayim": sayim,
            "duzeltme": sum(d.get("sinif") == s.ad for d in duz),
        })
    oran, ust, toplam = kacis(ayar)
    return {"adres": a["adres"], "kip": a["kip"], "sunucu": sunucu, "siniflar": sinif_listesi,
            "kacis": {"oran": oran, "ust": ust, "toplam": toplam}, "uyari": saglik_uyarisi(ayar)}


def durum_metni(d: dict[str, Any]) -> str:
    s = d["sunucu"]
    if s["ayakta"] is None:
        sunucu = "yoklanmadı"
    elif s["ayakta"]:
        sunucu = f"ayakta, {len(s['modeller'])} model" + (f" ({', '.join(s['modeller'][:4])})" if s["modeller"] else "")
    else:
        sunucu = f"kapalı ({s['hata']})"
    satir = [f"yerel: {d['adres']} · kip {d['kip']} · sunucu {sunucu}"]
    for c in d["siniflar"]:
        dg = OLCULMEDI if c["dogruluk"] is None else f"{c['dogruluk']:.0%}"
        yol = "yerel" if c["esik_ustu"] and c["durum"] == "etkin" else "üst"
        say = c["sayim"]
        satir.append(f"- {c['ad']} ({c['durum']}): model {c['model']} · doğruluk {dg} / eşik {c['esik']:.0%} · {yol}"
                     f" · betik {say['betik']} yerel {say['yerel']} üst {say['ust']} · düzeltme {c['duzeltme']}")
    k = d["kacis"]
    satir.append("kaçış: " + ("kayıt yok" if k["oran"] is None else f"%{k['oran'] * 100:.0f} ({k['ust']}/{k['toplam']})"))
    satir += [f"uyarı: {u}" for u in d["uyari"]]
    return "\n".join(satir)

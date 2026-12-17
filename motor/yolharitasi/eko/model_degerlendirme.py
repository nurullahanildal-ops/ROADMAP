"""OmniRoute modelleri için sentetik, kategori bazlı API değerlendirmeleri.

Sonuçlar proje günlüklerinin dışında `_durum/eko/model-degerlendirme.jsonl` içinde
tutulur (makineye özel, git dışı). Bu dosyanın tek yolu ve tek yazıcısı bu modüldedir
(`gunluk_yolu`, `gunluge_ekle`); yürütme/worker kayıtları da buradan yazılır.
API anahtarı yalnız Windows Kimlik Bilgisi Yöneticisi'nden okunur.
"""

from __future__ import annotations

import ast
import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from ..ayar import yerel_servis_oku
from ..hata import YhHata
from .kasa import oku as kasa_oku
from .omniroute import ANAHTAR_HEDEFI, katalog_oku

_KATEGORILER = ("kodlama", "planlama", "arastirma", "turkce", "arac", "json", "gorsel", "diger")
_MODEL_KIMLIGI = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,199}")
_HASSAS = re.compile(r"(?i)(bearer\s|api[_-]?key|token|password|secret|sk-[a-z0-9]{12,})")
_GOREV_KATEGORILERI = (
    ("arastirma", "Araştırma"), ("kodlama", "Yazılım"), ("turkce", "Araştırma"), ("json", "Yazılım"), ("arac", "Yazılım"),
)


class _Ayar(Protocol):
    @property
    def durum_dizini(self) -> Path: ...


def gunluk_yolu(ayar: _Ayar) -> Path:
    """Model, yürütme ve worker değerlendirme kayıtlarının ortak JSONL dosyası."""
    return ayar.durum_dizini / "eko" / "model-degerlendirme.jsonl"


def gunluge_ekle(ayar: _Ayar, kayit: Mapping[str, Any]) -> Path:
    """Tek satır JSON ekler. Kayıt şeması çağıranın sorumluluğundadır; bu işlev yalnız yazar."""
    yol = gunluk_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(kayit), ensure_ascii=False, sort_keys=True) + "\n")
    return yol


def _model_dogrula(model: str) -> None:
    if not _MODEL_KIMLIGI.fullmatch(model) or _HASSAS.search(model):
        raise YhHata("model kimliği geçersiz ya da hassas bilgi içeriyor; kayıt yazılmadı")


def _istek(adres: str, anahtar: str, govde: dict[str, Any], zaman_asimi: int = 75) -> dict[str, Any]:
    veri = json.dumps(govde, ensure_ascii=False).encode("utf-8")
    istek = urllib.request.Request(
        f"{adres}/v1/chat/completions",
        data=veri,
        headers={"Authorization": f"Bearer {anahtar}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
        sonuc = json.loads(yanit.read())
    if not isinstance(sonuc, dict) or not sonuc.get("choices"):
        raise ValueError("boş veya beklenmeyen API yanıtı")
    return sonuc


def _metin(sonuc: dict[str, Any]) -> str:
    mesaj = sonuc["choices"][0].get("message") or {}
    return str(mesaj.get("content") or "")


def _model_eslesir(istenen: str, gercek: str) -> bool:
    if "/" not in istenen:
        return gercek == istenen
    beklenen = istenen.split("/", 1)[1]
    return gercek in {beklenen, beklenen.rsplit("/", 1)[-1]}


def _arac_test(adres: str, anahtar: str, model: str, zaman_asimi: int) -> tuple[bool, str, dict[str, Any]]:
    araclar = [{
        "type": "function",
        "function": {
            "name": "topla",
            "description": "İki tam sayıyı topla",
            "parameters": {
                "type": "object",
                "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                "required": ["a", "b"],
                "additionalProperties": False,
            },
        },
    }]
    ilk_mesajlar: list[dict[str, Any]] = [
        {"role": "user", "content": "Call the topla tool with a=2 and b=3. Do not answer without calling it."},
    ]
    temel = {"model": model, "messages": ilk_mesajlar, "tools": araclar, "tool_choice": "required", "max_tokens": 256,
             "stream": False}
    ilk = _istek(adres, anahtar, temel, zaman_asimi)
    gercek_model = str(ilk.get("model", ""))
    if not _model_eslesir(model, gercek_model):
        return False, "dönen model kimliği istekle uyuşmadı", {"tool_call": False, "dönen_model": gercek_model}
    mesaj = ilk["choices"][0].get("message") or {}
    cagri = (mesaj.get("tool_calls") or [None])[0]
    if not cagri:
        return False, "model gerçek tool_calls üretmedi", {"tool_call": False}
    fonksiyon = cagri.get("function") or {}
    if fonksiyon.get("name") != "topla":
        return False, "beklenen araç yerine farklı araç istendi", {"tool_call": False}
    arguman = json.loads(fonksiyon.get("arguments") or "{}")
    if set(arguman) != {"a", "b"} or not all(type(arguman[k]) is int for k in ("a", "b")):
        return False, "araç argümanları şemaya uymadı", {"tool_call": True, "arguments_valid": False}
    sonuc = arguman["a"] + arguman["b"]
    takip = {
        "model": model,
        "messages": [
            *ilk_mesajlar, mesaj,
            {"role": "tool", "tool_call_id": cagri.get("id", "topla-1"), "content": str(sonuc)},
        ],
        "tools": araclar,
        "max_tokens": 256,
        "stream": False,
        "reasoning_effort": "low",
    }
    ikinci = _istek(adres, anahtar, takip, zaman_asimi)
    metin = _metin(ikinci)
    gecti = _model_eslesir(model, str(ikinci.get("model", ""))) and bool(re.search(r"\b5\b", metin))
    return gecti, "tool round-trip başarılı" if gecti else "araç sonucu modele dönmedi", {
        "tool_call": True, "arguments_valid": True, "tool_result": sonuc, "assistant_reply": bool(metin),
    }


def _turkce(s: str) -> bool:
    return "merhaba" in s.casefold()


def _planlama(s: str) -> bool:
    return len(re.findall(r"(?m)^\s*(?:\d+[.)]|[-*])\s+", s)) >= 3


def _arastirma(s: str) -> bool:
    return "429" in s and bool(s.strip())


def _diger(s: str) -> bool:
    return len(s.strip()) >= 20


def test_et(ayar: Any, model: str, kategori: str, zaman_asimi: int = 75) -> dict[str, Any]:
    """Bir kategori için gerçek OmniRoute isteği yapar ve sonucu hemen kalıcılaştırır."""
    if kategori not in _KATEGORILER:
        raise YhHata(f"kategori şu değerlerden biri olmalı: {', '.join(_KATEGORILER)}")
    if not 1 <= zaman_asimi <= 120:
        raise YhHata("zaman aşımı 1–120 saniye arasında olmalı")
    _model_dogrula(model)
    adres = yerel_servis_oku().omniroute_adres
    anahtar = kasa_oku(ANAHTAR_HEDEFI)
    if not adres or not anahtar:
        raise YhHata("OmniRoute adresi (~/.yolharitasi/kisi.toml [yerel_servis]) veya Windows kasasındaki API anahtarı eksik")
    kayit: dict[str, Any] = {
        "zaman": datetime.now(UTC).isoformat(timespec="seconds"), "model": model,
        "kategori": kategori, "durum": "failed", "sure_ms": 0, "kanit": {},
    }
    basla = time.monotonic()
    try:
        if model not in {str(m.get("id")) for m in katalog_oku(ayar)}:
            kayit.update(durum="failed", hata="model canlı OmniRoute kataloğunda bulunmuyor; API başarısı sayılmadı")
            return kayit
        if kategori == "arac":
            gecti, notu, kanit = _arac_test(adres, anahtar, model, zaman_asimi)
            kayit["durum"] = "passed" if gecti else "failed"
            kayit["not"] = notu
            kayit["kanit"] = kanit
        elif kategori == "gorsel":
            kayit.update({"durum": "not_tested", "not": "görsel yeteneği bu metin tabanlı test komutuyla ölçülmüyor"})
        else:
            istem, kabul = _istem(kategori)
            govde = {
                "model": model, "messages": [{"role": "user", "content": istem}],
                "max_tokens": 1024 if kategori == "planlama" else 512, "reasoning_effort": "low", "stream": False,
            }
            yanit = _istek(adres, anahtar, govde, zaman_asimi)
            metin = _metin(yanit)
            gercek_model = str(yanit.get("model", ""))
            gecti = _model_eslesir(model, gercek_model) and kabul(metin)
            kayit["durum"] = "passed" if gecti else "failed"
            kayit["not"] = ("kabul ölçütü ve model kimliği doğrulandı" if gecti
                            else "yanıt ölçütü veya dönen model kimliği uyuşmadı")
            kayit["kanit"] = {"http": 200, "yanit_var": bool(metin), "yanit_karakter": len(metin), "dönen_model": gercek_model}
    except TimeoutError:
        kayit.update(durum="timeout", hata="timeout")
    except urllib.error.HTTPError as e:
        kayit.update(durum="failed", hata=f"HTTP {e.code}")
    except (OSError, urllib.error.URLError, ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        kayit.update(durum="failed", hata=type(e).__name__)
    finally:
        kayit["sure_ms"] = round((time.monotonic() - basla) * 1000)
        gunluge_ekle(ayar, kayit)
    return kayit


def _istem(kategori: str) -> tuple[str, Callable[[str], bool]]:
    istemler: dict[str, tuple[str, Callable[[str], bool]]] = {
        "turkce": ("Türkçe yanıt ver. Yalnızca şu sözcüğü yaz: Merhaba", _turkce),
        "kodlama": ("Yalnız Python kodu ver. def kareler_toplami(n): fonksiyonu 1..n karelerinin toplamını döndürsün.",
                    _gecerli_kod),
        "json": ('Yalnızca geçerli JSON üret: {"durum":"basarili","adet":3}', _gecerli_json),
        "planlama": ("Bir yedekleme görevi başarısız. Açıklama ekleme; tam olarak 3 kısa, numaralı güvenli teşhis adımı yaz.",
                     _planlama),
        "arastirma": ("Aşağıdaki bilinen olguyu Türkçe, tek cümleyle özetle: HTTP 429, istemcinin çok fazla istek "
                      "gönderdiğini ve sınırlamaya takıldığını bildirir.", _arastirma),
        "diger": ("Türkçe tek cümleyle, bir model kataloğunda görünmenin neden canlı başarı kanıtı olmadığını açıkla.", _diger),
    }
    return istemler[kategori]


def _gecerli_json(metin: str) -> bool:
    bas = metin.find("{")
    if bas < 0:
        return False
    try:
        veri, _ = json.JSONDecoder().raw_decode(metin[bas:])
    except json.JSONDecodeError:
        return False
    return isinstance(veri, dict) and veri.get("durum") == "basarili" and veri.get("adet") == 3


def _gecerli_kod(metin: str) -> bool:
    """Üretilen kodu çalıştırmadan sözdizimi ve beklenen fonksiyon adına bakar."""
    kod = re.sub(r"^```(?:python)?\s*|\s*```$", "", metin.strip(), flags=re.IGNORECASE)
    try:
        agac = ast.parse(kod)
        compile(agac, "<model-output>", "exec")
    except (SyntaxError, ValueError):
        return False
    return any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "kareler_toplami" for n in ast.walk(agac))


def sonuclar(ayar: _Ayar) -> list[dict[str, Any]]:
    """Sonuç günlüğünü okur; bozuk/yarım son satırlar diğerlerini düşürmez."""
    yol = gunluk_yolu(ayar)
    if not yol.exists():
        return []
    sonuc = []
    for satir in yol.read_text(encoding="utf-8").splitlines():
        try:
            v = json.loads(satir)
        except json.JSONDecodeError:
            continue
        if isinstance(v, dict):
            sonuc.append(v)
    return sonuc


def model_sonuclari(ayar: _Ayar) -> list[dict[str, Any]]:
    """Yalnız model API kayıtları: `kayit_tipi` taşıyan yürütme/worker/ajan kayıtları model sayılmaz."""
    return [k for k in sonuclar(ayar) if not k.get("kayit_tipi")]


def ozet(ayar: Any) -> dict[str, Any]:
    """Model başına kategori bazlı son durumu ve test tarihini döndürür."""
    son: dict[tuple[str, str], dict[str, Any]] = {}
    for kayit in model_sonuclari(ayar):
        son[(str(kayit.get("model")), str(kayit.get("kategori")))] = kayit
    modeller: dict[str, dict[str, Any]] = {}
    for (model, kategori), kayit in son.items():
        m = modeller.setdefault(model, {"kategori": {}, "son_test": ""})
        m["kategori"][kategori] = {"durum": kayit.get("durum"), "zaman": kayit.get("zaman"), "sure_ms": kayit.get("sure_ms"),
                                   "not": kayit.get("not") or kayit.get("hata")}
        m["son_test"] = max(m["son_test"], str(kayit.get("zaman", "")))
    for m in modeller.values():
        for kategori in _KATEGORILER:
            m["kategori"].setdefault(kategori, {"durum": "not_tested", "zaman": None, "sure_ms": None, "not": None})
    return {"gunluk": str(gunluk_yolu(ayar).relative_to(ayar.kok)), "modeller": modeller}


def gorevler(ayar: Any) -> list[dict[str, str]]:
    """YH Araştırma/Yazılım ajanlarının üstlenebileceği bekleyen model testlerini listeler. Salt okur: dosya yazmaz.

    Aday modeller makineye özel `~/.yolharitasi/kisi.toml` `[yerel_servis] degerlendirme_modelleri` listesinden gelir.
    """
    secili = set(yerel_servis_oku().degerlendirme_modelleri)
    if not secili:
        return []
    sonlar = {(str(x.get("model")), str(x.get("kategori"))): x for x in model_sonuclari(ayar)}
    bekleyen: list[dict[str, str]] = []
    for model in katalog_oku(ayar):
        kimlik = str(model.get("id", ""))
        if kimlik not in secili:
            continue
        for kategori, ajan in _GOREV_KATEGORILERI:
            sonuc = sonlar.get((kimlik, kategori))
            if not sonuc or sonuc.get("durum") != "passed":
                bekleyen.append({"ajan": ajan, "model": kimlik, "kategori": kategori, "durum": "bekliyor",
                                 "komut": f"yh eko omniroute test {kimlik} --kategori {kategori}"})
    return bekleyen


def metin(durum: dict[str, Any]) -> str:
    satirlar = [f"Sonuç günlüğü: {durum['gunluk']}"]
    for model, kayit in sorted(durum["modeller"].items()):
        satirlar.append(f"{model} · son test {kayit['son_test'] or 'yok'}")
        satirlar.extend(f"  {kategori}: {v['durum']} · {v['zaman']}" for kategori, v in sorted(kayit["kategori"].items()))
    return "\n".join(satirlar) if len(satirlar) > 1 else "henüz kalıcı model testi yok"

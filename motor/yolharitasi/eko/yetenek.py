"""EKO-BYN-2a: skill / MCP / kanca / ajan envanterini eko kaydına döker.

Envanteri `arac_envanter` çıkarır (proje + kullanıcı düzeyi, salt okur); burada yalnız `sema` biçimine çevrilir ve
`<harita>/eko/yetenekler.toml` dosyasına yazılır. Kayda dosya yolu ve kanca komutu girmez: yalnız ad, kapsam, olay.
Eklentinin şemada türü yok, kayda alınmaz. Aynı ad iki kapsamda varsa tek kayıt olur, kapsamlar birlikte yazılır.

EKO-BYN-2b: yinelemeler `<harita>/eko/yineleme.md` raporuna yazılır. Ölçüt: aynı ad, aynı içerik (hash), aynı işlev
(skill / ajan açıklaması birebir aynı). Kancada yalnız içerik (olay + eşleştirici + komut) sayılır: kanca adı komuttan
türetilir, ayrı işler aynı adı alabilir. Hiçbir araç silinmez ya da değiştirilmez; rapor yalnız öneri verir.

EKO-BYN-5a: yayımlanan yeteneğin kayıt şeması (`yetenek_dogrula`): kimlik, sürüm, izin ve doğrulama kanıtı tek kayıtta.
Yayın koşulları (hazır sayılma) burada değil, yayın kapısındadır.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

from .. import arac_envanter
from . import sema

DOSYA = "yetenekler.toml"
RAPOR = "yineleme.md"
OLCUTLER = ("ad", "içerik", "işlev")
TUR_ESLEME = {"skill": "skill", "mcp": "mcp", "kanca": "hook", "ajan": "ajan"}  # envanter türü -> şema türü

YETENEK_TURLERI = ("skill", "mcp", "arac", "is-akisi")
YASAM_DURUMLARI = ("taslak", "deneysel", "hazir", "eskimis", "devre-disi")
DOGRULAMA_DURUMLARI = ("yok", "gecti", "kaldi")
_ZORUNLU = ("id", "proje", "tur", "surum", "izin", "durum")
_METIN = ("id", "proje", "modul", "tur", "surum", "sha256", "lisans", "durum", "ozet")
_LISTE = ("girdi", "cikti", "gerek", "donanim")
_IZIN = ("oku", "yaz", "ag", "dis_eylem")
_DOGRULAMA = ("durum", "kanit", "sha", "tarih")
_SAYI = r"(?:0|[1-9]\d*)"
_SEMVER = rf"{_SAYI}\.{_SAYI}\.{_SAYI}(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?"
_KIMLIK = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")
_KOSUL = re.compile(rf"\s*(?:>=|<=|>|<|=|\^|~)?\s*{_SEMVER}\s*")


def _metin_listesi(deger: Any) -> bool:
    return isinstance(deger, list) and all(isinstance(x, str) and x.strip() for x in deger)


def _kapsam_disi(yol: str) -> bool:
    parcalar = yol.strip().replace("\\", "/").split("/")
    return parcalar[0] in ("", "~") or ":" in parcalar[0] or ".." in parcalar


def _izin_hatalari(izin: Any) -> list[str]:
    """Dört alan da yazılır: söylenmeyen izin "yok" sayılmaz."""
    if not isinstance(izin, dict):
        return ["izin: tablo olmalı"]
    hatalar = [f"izin: bilinmeyen alan: {a}" for a in izin if a not in _IZIN]
    hatalar += [f"izin: zorunlu alan eksik: {a}" for a in _IZIN if a not in izin]
    for alan in ("oku", "yaz"):
        if alan not in izin:
            continue
        if not _metin_listesi(izin[alan]):
            hatalar.append(f"izin.{alan}: metin listesi olmalı")
        elif any(_kapsam_disi(y) for y in izin[alan]):
            hatalar.append(f"izin.{alan}: proje köküne göreli kapsam olmalı")
    hatalar += [f"izin.{a}: bool olmalı" for a in ("ag", "dis_eylem") if a in izin and not isinstance(izin[a], bool)]
    return hatalar


def _bagimlilik_hatalari(bagimlilik: Any) -> list[str]:
    """Her öğe `{id, surum}`; `surum` virgülle ayrılmış koşullardır (`>=1.0.0,<2.0.0`)."""
    if not isinstance(bagimlilik, list):
        return ["bagimlilik: liste olmalı"]
    hatalar: list[str] = []
    for i, b in enumerate(bagimlilik, 1):
        if not isinstance(b, dict) or set(b) != {"id", "surum"} or not all(isinstance(v, str) for v in b.values()):
            hatalar.append(f"bagimlilik #{i}: yalnız id ve surum metni olmalı")
            continue
        if not _KIMLIK.fullmatch(b["id"]):
            hatalar.append(f"bagimlilik #{i}: geçersiz id")
        if not all(_KOSUL.fullmatch(k) for k in b["surum"].split(",")):
            hatalar.append(f"bagimlilik #{i}: geçersiz sürüm aralığı")
    return hatalar


def _tarih_gecerli(deger: Any) -> bool:
    if isinstance(deger, date):  # TOML tarihi
        return True
    try:
        return isinstance(deger, str) and bool(date.fromisoformat(deger))
    except ValueError:
        return False


def _dogrulama_hatalari(dogrulama: Any) -> list[str]:
    """`gecti` / `kaldi` sonucu kanıtsız olmaz: kanıt, sınanan commit ve tarih birlikte yazılır."""
    if not isinstance(dogrulama, dict):
        return ["dogrulama: tablo olmalı"]
    hatalar = [f"dogrulama: bilinmeyen alan: {a}" for a in dogrulama if a not in _DOGRULAMA]
    if dogrulama.get("durum") not in DOGRULAMA_DURUMLARI:
        hatalar.append(f"dogrulama.durum: şunlardan biri olmalı: {', '.join(DOGRULAMA_DURUMLARI)}")
    elif dogrulama["durum"] != "yok":
        hatalar += [f"dogrulama: zorunlu alan eksik: {a}" for a in _DOGRULAMA if a not in dogrulama]
    kanit, sha = dogrulama.get("kanit"), dogrulama.get("sha")
    if "kanit" in dogrulama and not (isinstance(kanit, str) and kanit.strip()):
        hatalar.append("dogrulama.kanit: boş olmayan metin olmalı")
    if "sha" in dogrulama and not (isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{7,64}", sha)):
        hatalar.append("dogrulama.sha: commit özeti olmalı")
    if "tarih" in dogrulama and not _tarih_gecerli(dogrulama["tarih"]):
        hatalar.append("dogrulama.tarih: YYYY-AA-GG olmalı")
    return hatalar


def yetenek_dogrula(kayit: Any) -> list[str]:
    """Tek yetenek kaydını doğrular; hata listesi döner (boş = geçerli), istisna atmaz."""
    if not isinstance(kayit, dict):
        return ["kayıt tablo olmalı"]
    bilinen = {*_METIN, *_LISTE, "izin", "bagimlilik", "dogrulama"}
    hatalar = [f"bilinmeyen alan: {a}" for a in kayit if a not in bilinen]
    hatalar += [f"zorunlu alan eksik: {a}" for a in _ZORUNLU if a not in kayit]
    metinler = {a: kayit[a] for a in _METIN if a in kayit}
    for alan, deger in metinler.items():
        if not isinstance(deger, str) or not deger.strip():
            hatalar.append(f"{alan}: boş olmayan metin olmalı")
    for alan, kalip, ileti in (
        ("id", _KIMLIK, "küçük harf, rakam ve . _ - olmalı"),
        ("surum", re.compile(_SEMVER), "semver olmalı (1.2.3)"),
        ("sha256", re.compile(r"[0-9a-f]{64}"), "64 haneli küçük harf onaltılık olmalı"),
    ):
        if isinstance(metinler.get(alan), str) and not kalip.fullmatch(metinler[alan]):
            hatalar.append(f"{alan}: {ileti}")
    for alan, secenek in (("tur", YETENEK_TURLERI), ("durum", YASAM_DURUMLARI)):
        if alan in metinler and metinler[alan] not in secenek:
            hatalar.append(f"{alan}: şunlardan biri olmalı: {', '.join(secenek)}")
    hatalar += [f"{a}: metin listesi olmalı" for a in _LISTE if a in kayit and not _metin_listesi(kayit[a])]
    for alan, denetle in (
        ("izin", _izin_hatalari),
        ("bagimlilik", _bagimlilik_hatalari),
        ("dogrulama", _dogrulama_hatalari),
    ):
        if alan in kayit:
            hatalar += denetle(kayit[alan])
    hatalar += [f"{a}: kişisel yol olamaz" for a, d in kayit.items() if sema._kisisel_yol_var(d)]
    return hatalar


@dataclass(frozen=True)
class Dokum:
    """`kayitlar`: (şema türü, kayıt) çiftleri; `atlanan`: şemaya uymadığı için dışarıda kalanlar."""

    kayitlar: tuple[tuple[str, dict[str, str]], ...] = ()
    atlanan: tuple[str, ...] = ()
    yinelenen: tuple[Yineleme, ...] = ()


@dataclass(frozen=True)
class Yineleme:
    """Bir yineleme: şema türü, eşleşen ölçütler, kopyalar (`ad (kapsam)`) ve öneri; yol ve komut taşımaz."""

    tur: str
    olcutler: tuple[str, ...]
    kopyalar: tuple[str, ...]
    oneri: str


@dataclass(frozen=True)
class _Kopya:
    ad: str
    kapsam: str
    etiket: str
    ozet: str  # içerik hash'i; okunamadıysa boş
    islev: str  # sadeleştirilmiş açıklama; yoksa boş


def _hash(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


def _dosya_ozeti(kalem: arac_envanter.Kalem) -> str:
    """Skill için klasörün bütün dosyaları, ajan için tek dosya; satır sonu farkı sayılmaz."""
    kok = kalem.kaynak.parent
    try:
        if kalem.tur == "skill":
            dosyalar = sorted(
                (y.relative_to(kok).as_posix(), y)
                for y in kok.rglob("*")
                if y.is_file() and "__pycache__" not in y.parts
            )
        else:
            dosyalar = [("", kalem.kaynak)]
        crlf, lf = b"\r\n", b"\n"
        parcalar = [f"{ad}:{_hash(y.read_bytes().replace(crlf, lf))}" for ad, y in dosyalar]
    except OSError:
        return ""
    return _hash("\n".join(parcalar).encode("utf-8"))


def _islev(yol: Path) -> str:
    """Ön bilgideki `description:` (blok biçimi dahil), küçük harf ve tek boşlukla."""
    try:
        satirlar = yol.read_text(encoding="utf-8").split("\n")
    except (OSError, UnicodeDecodeError):
        return ""
    if not satirlar or satirlar[0].strip() != "---":
        return ""
    parcalar: list[str] = []
    icinde = False
    for satir in satirlar[1:]:
        if satir.strip() == "---":
            break
        if icinde and satir[:1] in (" ", "\t"):
            parcalar.append(satir)
            continue
        icinde = satir.startswith("description:")
        if icinde:
            deger = satir.partition(":")[2].strip()
            parcalar.append("" if re.fullmatch(r"[>|][+-]?", deger) else deger)
    return " ".join(" ".join(parcalar).split()).strip("'\"").casefold()


def _ayar_ozetleri(kalem: arac_envanter.Kalem) -> list[tuple[str, str]]:
    """MCP / kanca için (olay, hash): `Kalem.ayrinti` komutu kısalttığı için ayar dosyası yeniden okunur."""
    try:
        veri = json.loads(kalem.kaynak.read_text(encoding="utf-8"))
        if kalem.tur == "mcp":
            ayar = veri["mcpServers"][kalem.ad]
            return [("", _hash(json.dumps(ayar, sort_keys=True).encode("utf-8")))] if ayar else [("", "")]
        return [
            (olay, _hash(json.dumps([olay, kume.get("matcher", ""), h["command"]]).encode("utf-8")))
            for olay, kumeler in veri["hooks"].items()
            for kume in kumeler
            for h in kume.get("hooks", [])
            if str(h.get("command", "")).strip() and arac_envanter.kanca_adi(str(h["command"])) == kalem.ad
        ]
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return [("", "")]


def _kopyalar(kalemler: Iterable[arac_envanter.Kalem]) -> dict[str, list[_Kopya]]:
    """Şema türüne göre kopyalar. Aynı gerçek dosya (bağlantı, ev = proje) tek kaynaktır, bir kez sayılır."""
    sonuc: dict[str, list[_Kopya]] = {}
    gorulen: set[tuple[str, str, Path]] = set()
    for k in kalemler:
        tur = TUR_ESLEME.get(k.tur)
        anahtar = (k.tur, k.ad, k.kaynak.resolve())
        if tur is None or anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        ad = k.ad.strip()
        if sema.kayit_dogrula("mcp", {"ad": ad}):  # kayda giremeyen ad (yol vb.) rapora da girmez
            continue
        if tur in ("skill", "ajan"):
            yer = k.kaynak.parent.name if tur == "skill" else k.kaynak.stem
            etiket = f"{ad} ({k.kapsam})" if yer == ad else f"{ad} ({k.kapsam}, {yer})"
            kopya = _Kopya(ad, k.kapsam, etiket, _dosya_ozeti(k), _islev(k.kaynak))
            sonuc.setdefault(tur, []).append(kopya)
        elif tur == "mcp":
            ozet = _ayar_ozetleri(k)[0][1]
            sonuc.setdefault(tur, []).append(_Kopya(ad, k.kapsam, f"{ad} ({k.kapsam})", ozet, ""))
        else:
            # aynı dosyadaki her kanca ayrı kalemdir ama dosya bir kez okunur (yukarıdaki `gorulen`)
            sonuc.setdefault(tur, []).extend(
                _Kopya(ad, k.kapsam, f"{ad} ({k.kapsam}, {olay})", ozet, "") for olay, ozet in _ayar_ozetleri(k)
            )
    return sonuc


def _oneri(kopyalar: list[_Kopya]) -> str:
    ozetler = {k.ozet for k in kopyalar}
    if len(ozetler) != 1 or "" in ozetler:
        return "içerik farklı: elle karşılaştır, ortak olanı tek kaynakta topla"
    if any(k.kapsam == "kullanici" for k in kopyalar):
        return "içerik aynı: ortak kaynak kullanıcı düzeyi kalsın"
    return "içerik aynı: biri tek kaynak olarak kalsın"


def yineleme(kalemler: Iterable[arac_envanter.Kalem]) -> tuple[Yineleme, ...]:
    """Aynı ad / içerik / işlevdeki araçlar; aynı kopya kümesi tek bulguda birleşir. Salt okur."""
    sonuc: list[Yineleme] = []
    for tur, kopyalar in sorted(_kopyalar(kalemler).items()):
        kumeler: dict[tuple[int, ...], list[str]] = {}
        for olcut in OLCUTLER:
            if tur == "hook" and olcut != "içerik":
                continue
            gruplar: dict[str, list[int]] = {}
            for i, k in enumerate(kopyalar):
                deger = {"ad": k.ad.casefold(), "içerik": k.ozet, "işlev": k.islev}[olcut]
                if deger:
                    gruplar.setdefault(deger, []).append(i)
            for sira in gruplar.values():
                if len(sira) > 1:
                    kumeler.setdefault(tuple(sira), []).append(olcut)
        for kume, olcutler in kumeler.items():
            uyeler = [kopyalar[i] for i in kume]
            etiketler = tuple(sorted(k.etiket for k in uyeler))
            sonuc.append(Yineleme(tur, tuple(olcutler), etiketler, _oneri(uyeler)))
    return tuple(sorted(sonuc, key=lambda y: (y.tur, y.kopyalar)))


def rapor(yinelenen: Iterable[Yineleme]) -> str:
    """Yineleme raporunun Markdown metni."""
    satirlar = ["# Yineleme raporu", "", "`yolharitasi.eko.yetenek` üretir. Hiçbir araç silinmez; yalnız öneri.", ""]
    bulgular = [f"- **{y.tur}** · aynı {', '.join(y.olcutler)}: {' + '.join(y.kopyalar)} → {y.oneri}" for y in yinelenen]
    return "\n".join(satirlar + (bulgular or ["Yineleme yok."])) + "\n"


def dok(kalemler: Iterable[arac_envanter.Kalem]) -> Dokum:
    """Envanter kalemlerinden şemaya uyan kayıtlar; sıra tür ve ada göre sabittir."""
    kapsamlar: dict[tuple[str, str, str], set[str]] = {}
    for k in kalemler:
        tur = TUR_ESLEME.get(k.tur)
        if tur is None:
            continue
        olay = k.ayrinti.split(":", 1)[0] if tur == "hook" else ""
        kapsamlar.setdefault((tur, k.ad.strip(), olay), set()).add(k.kapsam)
    kayitlar: list[tuple[str, dict[str, str]]] = []
    atlanan: list[str] = []
    for (tur, ad, olay), kume in sorted(kapsamlar.items()):
        kapsam = ", ".join(sorted(kume))
        kayit = {"ad": ad}
        if tur == "hook":
            kayit["olay"] = olay
        kayit["kapsam" if tur == "skill" else "aciklama"] = kapsam
        hatalar = sema.kayit_dogrula(tur, kayit)
        if hatalar:
            atlanan.append(f"{tur} ({kapsam}): {'; '.join(hatalar)}")
        else:
            kayitlar.append((tur, kayit))
    return Dokum(tuple(kayitlar), tuple(atlanan))


def metin(dokum: Dokum) -> str:
    """Kayıt dosyasının TOML metni."""
    satirlar = ["# `yolharitasi.eko.yetenek` üretir; elle düzenleme sonraki yazımda kaybolur.", f"bicim = {sema.BICIM}"]
    for tur, kayit in dokum.kayitlar:
        satirlar += ["", f"[[{tur}]]"]
        satirlar += [f"{alan} = {json.dumps(deger, ensure_ascii=False)}" for alan, deger in kayit.items()]
    return "\n".join(satirlar) + "\n"


def kaydet(kok: Path, dizin: Path, ev: Path | None = None) -> Dokum:
    """`kok` projesinin ve kullanıcının envanterini `dizin` altına yazar: kayıt ve yineleme raporu (LF)."""
    kalemler = arac_envanter.envanter(kok, ev)
    dokum = replace(dok(kalemler), yinelenen=yineleme(kalemler))
    dizin.mkdir(parents=True, exist_ok=True)
    (dizin / DOSYA).write_bytes(metin(dokum).encode("utf-8"))
    (dizin / RAPOR).write_bytes(rapor(dokum.yinelenen).encode("utf-8"))
    return dokum

"""EKO-BYN-2a: skill / MCP / kanca / ajan envanterini eko kaydına döker.

Envanteri `arac_envanter` çıkarır (proje + kullanıcı düzeyi, salt okur); burada yalnız `sema` biçimine çevrilir ve
`<harita>/eko/yetenekler.toml` dosyasına yazılır. Kayda dosya yolu ve kanca komutu girmez: yalnız ad, kapsam, olay.
Eklentinin şemada türü yok, kayda alınmaz. Aynı ad iki kapsamda varsa tek kayıt olur, kapsamlar birlikte yazılır.

EKO-BYN-2b: yinelemeler `<harita>/eko/yineleme.md` raporuna yazılır. Ölçüt: aynı ad, aynı içerik (hash), aynı işlev
(skill / ajan açıklaması birebir aynı). Kancada yalnız içerik (olay + eşleştirici + komut) sayılır: kanca adı komuttan
türetilir, ayrı işler aynı adı alabilir. Hiçbir araç silinmez ya da değiştirilmez; rapor yalnız öneri verir.

EKO-BYN-4a: olay-kanca eşlemesi `<harita>/eko/kancalar.md` dosyasına yazılır: hangi olayda hangi kanca, eşleştiricisiz
araç kancaları ve yinelenenler. Komut yazılmaz, ayar dosyası değiştirilmez. Eklenti kancaları envanterde yok.

EKO-BYN-5a: yayımlanan yeteneğin kayıt şeması (`yetenek_dogrula`): kimlik, sürüm, izin ve doğrulama kanıtı tek kayıtta.
Yayın koşulları (hazır sayılma) şemada değil, yayın kapısındadır (`yayimla`).

EKO-BYN-6a: aday `<harita>/eko/yayin/<id>.toml` (kaydın kendisi), yayımlanan `yayin/yayimlanan/<id>@<sürüm>.toml`
(`durum = "hazir"`, bir daha değişmez). Alt klasör bilerek: `eko/*.toml` katalogları bu dosyaları okumaz.
Komut: `python -m yolharitasi.eko.yetenek yayimla <id> --surum X [--karar K-…]`.

EKO-BYN-6b: çağıracak taraf yeteneği yalnız `sec` ile alır; hazır olmayan ya da sürümü uymayan dönmez.

EKO-BYN-5b: `ara` hazır yetenekleri metinle arar; yalnız kimlik ve özet döner.

EKO-BYN-2c: `<harita>/eko/ajanlar.toml` ajanları skill / MCP adlarıyla eşler. `ajan_satirlari` koşu paketine yalnız işe
eşleşen ajanın kurulu adlarını koyar; dosya yoksa ya da eşleşme yoksa satır çıkmaz.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

from .. import arac_envanter
from ..ayar import yukle as ayar_yukle
from ..bilgi import Karar, kararlar
from ..hata import YhHata
from ..metin import kokler
from . import sema
from .kapi import yerel_git

DOSYA = "yetenekler.toml"
RAPOR = "yineleme.md"
AJANLAR = "ajanlar.toml"
KANCALAR = "kancalar.md"
# eşleştiricisi araç adını süzen olaylar: boş eşleştirici her araç çağrısında çalışır
ARAC_OLAYLARI = ("PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest")
OLCUTLER = ("ad", "içerik", "işlev")
YAYIN_DIZINI = "yayin"
YAYIMLANAN = "yayimlanan"
ONAY_CEVABI = "Evet, yayımla"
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


def _kanca_kayitlari(veri: Any) -> Iterator[tuple[str, str, str]]:
    """Ayar belgesindeki (olay, eşleştirici, komut) üçlüleri; komutu boş kayıt sayılmaz."""
    for olay, kumeler in veri["hooks"].items():
        for kume in kumeler:
            for h in kume.get("hooks", []):
                if str(h.get("command", "")).strip():
                    yield olay, kume.get("matcher", ""), str(h["command"])


def _ayar_ozetleri(kalem: arac_envanter.Kalem) -> list[tuple[str, str]]:
    """MCP / kanca için (olay, hash): `Kalem.ayrinti` komutu kısalttığı için ayar dosyası yeniden okunur."""
    try:
        veri = json.loads(kalem.kaynak.read_text(encoding="utf-8"))
        if kalem.tur == "mcp":
            ayar = veri["mcpServers"][kalem.ad]
            return [("", _hash(json.dumps(ayar, sort_keys=True).encode("utf-8")))] if ayar else [("", "")]
        return [
            (olay, _hash(json.dumps([olay, eslestirici, komut]).encode("utf-8")))
            for olay, eslestirici, komut in _kanca_kayitlari(veri)
            if arac_envanter.kanca_adi(komut) == kalem.ad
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


def kanca_raporu(kalemler: Iterable[arac_envanter.Kalem], yinelenen: Iterable[Yineleme]) -> str:
    """EKO-BYN-4a: olay-kanca eşlemesinin Markdown metni. Salt okur; komut ve dosya yolu yazılmaz."""
    olaylar: dict[str, dict[str, int]] = {}
    gorulen: set[Path] = set()
    for k in kalemler:
        if k.tur != "kanca" or k.kaynak.resolve() in gorulen:
            continue
        gorulen.add(k.kaynak.resolve())
        try:
            kayitlar = list(_kanca_kayitlari(json.loads(k.kaynak.read_text(encoding="utf-8"))))
        except (OSError, ValueError, LookupError, TypeError, AttributeError):
            continue
        for olay, eslestirici, komut in kayitlar:
            ad = arac_envanter.kanca_adi(komut).strip()
            if sema.kayit_dogrula("mcp", {"ad": ad}):
                continue
            satir = f"- {ad} ({k.kapsam})"
            suzgec = " ".join(str(eslestirici).split())
            if olay in ARAC_OLAYLARI and suzgec in ("", "*", ".*"):
                satir += " · eşleştirici yok: her araç çağrısında çalışır"
            elif suzgec:
                satir += f" · eşleştirici: `{suzgec}`"
            sayilar = olaylar.setdefault(olay, {})
            sayilar[satir] = sayilar.get(satir, 0) + 1
    satirlar = [
        "# Olay-kanca eşlemesi",
        "",
        "`yolharitasi.eko.yetenek` üretir. Yalnız ayar dosyalarındaki kancalar; eklenti kancaları yok.",
        "Ayar dosyası değiştirilmez: değişiklik için önce fark gösterilir, onay alınır.",
    ]
    if not olaylar:
        return "\n".join([*satirlar, "", "Kanca yok."]) + "\n"
    for olay, sayilar in sorted(olaylar.items()):
        satirlar += ["", f"## {olay}", ""]
        satirlar += [f"{s} ×{n}" if n > 1 else s for s, n in sorted(sayilar.items())]
    yinelenenler = [f"- {' + '.join(y.kopyalar)} → {y.oneri}" for y in yinelenen if y.tur == "hook"]
    satirlar += ["", "## Yinelenen", "", *(yinelenenler or ["Yineleme yok."])]
    return "\n".join(satirlar) + "\n"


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
    """`kok` projesinin ve kullanıcının envanterini `dizin` altına yazar: kayıt, yineleme raporu ve olay-kanca eşlemesi (LF)."""
    kalemler = arac_envanter.envanter(kok, ev)
    dokum = replace(dok(kalemler), yinelenen=yineleme(kalemler))
    dizin.mkdir(parents=True, exist_ok=True)
    (dizin / DOSYA).write_bytes(metin(dokum).encode("utf-8"))
    (dizin / RAPOR).write_bytes(rapor(dokum.yinelenen).encode("utf-8"))
    (dizin / KANCALAR).write_bytes(kanca_raporu(kalemler, dokum.yinelenen).encode("utf-8"))
    return dokum


def onay_komutu(kimlik: str) -> str:
    """İlk yayın için kişiye sorulacak soru; `yayımla` sözcüğü soruyu vekile kapatır."""
    return (
        f"yh sor --kisiye \"'{kimlik}' yeteneği ilk kez yayımlansın mı?\" --dugum <ID> --tur yayin "
        f'--secenek "{ONAY_CEVABI}" --secenek "Hayır, bekle" --oneri "{ONAY_CEVABI}"'
    )


def _onay_gecerli(kimlik: str, karar: str, kayitli: Iterable[Karar]) -> bool:
    """Yalnız kişinin kendi kararı sayılır (vekil / otonom değil) ve bu yeteneği adıyla sormuş olmalı."""
    return any(
        k.id == karar.strip().upper() and k.kaynak == "kisi" and f"'{kimlik}'" in k.soru and k.cevap == ONAY_CEVABI
        for k in kayitli
    )


def _yayin_engelleri(kayit: dict[str, Any], git: Callable[..., tuple[int, str, str]]) -> list[str]:
    """Hazır sayılmanın koşulları: sabit SHA'da PASS kanıtı, lisans, izin ve sha256 pin'i."""
    engeller = yetenek_dogrula(kayit)
    engeller += [f"{a} yok" for a in ("lisans", "sha256", "izin") if a not in kayit]
    dogrulama = kayit.get("dogrulama")
    if not isinstance(dogrulama, dict) or dogrulama.get("durum") != "gecti":
        engeller.append("test PASS kanıtı yok (dogrulama.durum = gecti olmalı)")
    elif not engeller and git("cat-file", "-e", f"{dogrulama['sha']}^{{commit}}")[0] != 0:
        engeller.append("dogrulama.sha: bu depoda böyle bir commit yok")
    if kayit.get("durum") in ("eskimis", "devre-disi"):
        engeller.append(f"durum {kayit['durum']}: yayımlanamaz")
    return engeller


def _toml(kayit: dict[str, Any]) -> str:
    """Doğrulanmış tek yetenek kaydının TOML metni."""

    def satirlar(tablo: dict[str, Any]) -> list[str]:
        return [
            f"{a} = {json.dumps(d.isoformat() if isinstance(d, date) else d, ensure_ascii=False)}"
            for a, d in tablo.items()
        ]

    sonuc = satirlar({a: d for a, d in kayit.items() if a not in ("izin", "dogrulama", "bagimlilik")})
    for alan in ("izin", "dogrulama"):
        sonuc += ["", f"[{alan}]", *satirlar(kayit[alan])]
    for bagimli in kayit.get("bagimlilik", []):
        sonuc += ["", "[[bagimlilik]]", *satirlar(bagimli)]
    return "\n".join(sonuc) + "\n"


def yayimla(
    dizin: Path,
    kimlik: str,
    surum: str,
    git: Callable[..., tuple[int, str, str]],
    kayitli: Iterable[Karar] = (),
    karar: str = "",
) -> Path:
    """`dizin` (`<harita>/eko`) altındaki adayı `surum` ile yayımlar; koşul eksikse `YhHata`, hiçbir şey yazılmaz."""
    if not _KIMLIK.fullmatch(kimlik):  # dosya yoluna giriyor
        raise YhHata(f"geçersiz yetenek kimliği: {kimlik}")
    if not re.fullmatch(_SEMVER, surum):
        raise YhHata(f"--surum semver olmalı (1.2.3): {surum}")
    aday = dizin / YAYIN_DIZINI / f"{kimlik}.toml"
    try:
        kayit = tomllib.loads(aday.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise YhHata(f"yetenek adayı yok: {YAYIN_DIZINI}/{aday.name}") from None
    except (OSError, ValueError) as e:
        raise YhHata(f"{aday.name} okunamadı: {type(e).__name__}") from None
    engeller = _yayin_engelleri(kayit, git)
    if kayit.get("id") != kimlik:
        engeller.append(f"id dosya adıyla aynı olmalı: {kimlik}")
    if kayit.get("surum") != surum:
        engeller.append(f"surum uyuşmuyor: aday {kayit.get('surum')}, istenen {surum}")
    if engeller:
        raise YhHata(f"yayımlanmadı: {kimlik} {surum}\n- " + "\n- ".join(engeller))
    yayimlanan = dizin / YAYIN_DIZINI / YAYIMLANAN
    hedef = yayimlanan / f"{kimlik}@{surum}.toml"
    ilk = not any(yayimlanan.glob(f"{kimlik}@*.toml"))
    if ilk and not _onay_gecerli(kimlik, karar, kayitli):
        raise YhHata(f"ilk yayın kişi onayı ister; sor, sonra --karar K-… ile yinele:\n{onay_komutu(kimlik)}")
    yayimlanan.mkdir(parents=True, exist_ok=True)
    try:
        with hedef.open("xb") as f:  # yayımlanan sürüm değişmez
            f.write(_toml({**kayit, "durum": "hazir"}).encode("utf-8"))
    except FileExistsError:
        raise YhHata(f"zaten yayımlanmış: {kimlik} {surum}; yeni sürüm ver") from None
    return hedef


def _sira(surum: str) -> tuple[tuple[int, ...], bool, tuple[tuple[bool, int, str], ...]]:
    """Semver önceliği: ön sürüm kesin sürümden küçüktür; `+yapı` eki sayılmaz."""
    cekirdek, _, on = surum.partition("+")[0].partition("-")
    parcalar = tuple((not p.isdigit(), int(p) if p.isdigit() else 0, p) for p in on.split(".") if p)
    return tuple(int(x) for x in cekirdek.split(".")), not on, parcalar


def surum_uyar(surum: str, aralik: str) -> bool:
    """`surum`, virgülle ayrılmış koşulların hepsini sağlıyor mu; boş aralık her kesin sürümdür.

    Ön sürüm yalnız aralıkta ön sürüm yazılmışsa uyar: `<2.0.0` koşulu `2.0.0-rc.1`i almaz.
    """
    kosullar = [k.strip() for k in aralik.split(",")] if aralik.strip() else []
    if not all(_KOSUL.fullmatch(k) for k in kosullar):
        raise YhHata(f"geçersiz sürüm aralığı: {aralik}")
    deger = _sira(surum)
    on_surum_istendi = False
    for kosul in kosullar:
        islec = re.match(r"[<>=^~]*", kosul).group()  # type: ignore[union-attr]
        sinir = _sira(kosul[len(islec) :].strip())
        on_surum_istendi |= not sinir[1]
        if islec in ("^", "~"):
            ana, ara, yama = sinir[0]
            if islec == "^" and ana:
                tavan = (ana + 1, 0, 0)
            elif islec == "~" or ara:
                tavan = (ana, ara + 1, 0)
            else:
                tavan = (0, 0, yama + 1)
            uydu = sinir <= deger and deger[0] < tavan
        else:
            uydu = {
                ">=": deger >= sinir,
                "<=": deger <= sinir,
                ">": deger > sinir,
                "<": deger < sinir,
            }.get(islec, deger == sinir)
        if not uydu:
            return False
    return deger[1] or on_surum_istendi


def ajan_sec(dizin: Path, sorgu: str) -> dict[str, Any] | None:
    """`sorgu` ile en çok ortak kökü olan ajan (eşitlikte dosyadaki ilk); ortak kök yoksa ya da dosya yoksa None."""
    try:
        belge = tomllib.loads((dizin / AJANLAR).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    aranan = kokler(sorgu)
    en: tuple[int, dict[str, Any] | None] = (0, None)
    kayitlar = belge.get("ajan")
    for kayit in kayitlar if isinstance(kayitlar, list) else []:
        if sema.kayit_dogrula("ajan", kayit):
            continue
        puan = len(aranan & kokler(" ".join(kayit.get(a, "") for a in ("ad", "rol", "aciklama"))))
        if puan > en[0]:
            en = (puan, kayit)
    return en[1]


def ajan_satirlari(kok: Path, dizin: Path, sorgu: str, ev: Path | None = None) -> list[str]:
    """EKO-BYN-2c: paketin ajan satırı. Eşlemedeki adlardan yalnız bu makinede kurulu skill / MCP olanlar yazılır."""
    ajan = ajan_sec(dizin, sorgu)
    if ajan is None:
        return []
    kurulu = {(k.tur, k.ad.strip()) for k in arac_envanter.envanter(kok, ev)}
    adlar = list(dict.fromkeys(ajan.get("skiller", [])))
    bolumler = [
        f"{etiket}: {', '.join(var)}"
        for tur, etiket in (("skill", "beceri"), ("mcp", "mcp"))
        if (var := [a for a in adlar if (tur, a) in kurulu])
    ]
    return [" · ".join([f"ajan: {ajan['ad']}", *bolumler])] if bolumler else []


def _hazirlar(dizin: Path, desen: str) -> Iterator[dict[str, Any]]:
    """Yayımlanmış, geçerli kayıtlar. Aday ve taslak hiç okunmaz.

    Yayım klasörüne elle konan ya da bozulan kayıt (şema, `hazir` durumu, dosya adı tutmuyorsa) dönmez.
    """
    for yol in (dizin / YAYIN_DIZINI / YAYIMLANAN).glob(desen):
        try:
            kayit = tomllib.loads(yol.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (
            not yetenek_dogrula(kayit)
            and kayit["durum"] == "hazir"
            and yol.name == f"{kayit['id']}@{kayit['surum']}.toml"
        ):
            yield kayit


def sec(dizin: Path, kimlik: str, aralik: str = "") -> dict[str, Any] | None:
    """EKO-BYN-6b: `aralik`a uyan en yüksek hazır sürümün kaydı; yoksa None."""
    if not _KIMLIK.fullmatch(kimlik):
        raise YhHata(f"geçersiz yetenek kimliği: {kimlik}")
    surum_uyar("0.0.0", aralik)  # hiç kayıt olmasa da bozuk aralık söylensin
    uyan = [
        k
        for k in _hazirlar(dizin, f"{kimlik}@*.toml")
        if k["id"] == kimlik and surum_uyar(k["surum"], aralik)
    ]
    return max(uyan, key=lambda k: _sira(k["surum"]), default=None)


def _sade(metin: str) -> str:
    """Büyük / küçük harf ve Türkçe i ayrımı aramayı etkilemez ("onarımı" = "ONARIMI")."""
    return metin.replace("İ", "i").casefold().replace("ı", "i")


def ara(dizin: Path, aranan: str) -> list[dict[str, str]]:
    """EKO-BYN-5b: her sözcüğü geçen hazır yetenekler, `{id, ozet}` olarak kimlik sırasıyla.

    Yeteneğin en yüksek kesin sürümüne bakılır (`sec` ile aynı seçim); ön sürüm aranmaz.
    """
    sozcukler = _sade(aranan).split()
    if not sozcukler:
        raise YhHata('aranan metin boş: yh eko yetenek ara "<metin>"')
    son: dict[str, dict[str, Any]] = {}
    for kayit in _hazirlar(dizin, "*@*.toml"):
        onceki = son.get(kayit["id"])
        if surum_uyar(kayit["surum"], "") and (onceki is None or _sira(kayit["surum"]) > _sira(onceki["surum"])):
            son[kayit["id"]] = kayit
    bulunan: list[dict[str, str]] = []
    for kimlik, kayit in sorted(son.items()):
        alanlar = [kayit.get(a, "") for a in ("id", "proje", "modul", "tur", "ozet")]
        yigin = _sade(" ".join([*alanlar, *kayit.get("girdi", []), *kayit.get("cikti", [])]))
        if all(s in yigin for s in sozcukler):
            bulunan.append({"id": kimlik, "ozet": kayit.get("ozet", "")})
    return bulunan


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m yolharitasi.eko.yetenek", description="yetenek yayını")
    alt = p.add_subparsers(dest="eylem", required=True)
    y = alt.add_parser("yayimla", help="kanıtlı adayı hazır olarak yayımla")
    y.add_argument("kimlik")
    y.add_argument("--surum", required=True)
    y.add_argument("--karar", default="", help="ilk yayın: kişinin onay kararı (K-…)")
    y.add_argument("--kok", type=Path, default=None, help="proje kökü (yoksa bulunulan yerden)")
    a = p.parse_args(argv)
    try:
        ayar = ayar_yukle(a.kok)
        hedef = yayimla(ayar.harita / "eko", a.kimlik, a.surum, yerel_git(ayar.kok), kararlar(ayar), a.karar)
    except YhHata as e:
        print(e, file=sys.stderr)
        return 1
    print(f"yayımlandı: {a.kimlik} {a.surum} · {hedef.name}")
    return 0


if __name__ == "__main__":
    for akis in (sys.stdout, sys.stderr):
        getattr(akis, "reconfigure", lambda **_: None)(encoding="utf-8")
    sys.exit(main())

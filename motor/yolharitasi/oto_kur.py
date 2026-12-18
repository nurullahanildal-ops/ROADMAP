"""Otomatik proje / harita / plan tespiti ve amaca göre `yh-kur` otomasyonu.

Herhangi bir proje klasöründe salt okuma olarak durum tespit edilir (`tespit`):
- `yh` kurulu mu (`.yolharitasi.toml` bu klasörde ya da üst klasörde var mı)?
- Proje yeni / boş mu, yoksa mevcut / yarım kod veya git geçmişi var mı?
- Amaç (`[proje] amac`), harita (`harita.json`) ve plan (maddeler) hazır mı, eksik mi?
- Hangi standart dosyalar (`.yolharitasi.toml`, `MOTOR.md`, `CLAUDE.md`, `README.md`) eksik?

`otomatik_kur(..., onay=False)` yalnızca planı döner (salt okur); `onay=True` ile
tespit edilen proje türüne ve amacına göre `yh-kur` akışını (init, amaç yazımı,
yeni projede `hat kur`, yarım projede salt okuma keşif + `yh yarim --hepsi` hazırlığı,
harita üretimi `gorunum.uret`) otomatik olarak yürütür.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tomllib
from pathlib import Path
from typing import Any

from . import gorunum, hat, kesif, kurulum
from .ayar import AYAR_ADI, Ayar, kimlik_coz, tek_cocuk_ayar_koku, yukle
from .bicim import not_yaz
from .harita import Harita
from .katman import ATLA, sablon_oner

KOD_UZANTILARI = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp",
    ".lua", ".scad", ".dart", ".swift", ".rb", ".php", ".html", ".css", ".vue", ".svelte",
})
MANIFEST_ADLARI = (
    "pyproject.toml", "package.json", "Cargo.toml", "go.mod", "pom.xml",
    "pubspec.yaml", "requirements.txt", "Makefile", "CMakeLists.txt", "composer.json",
)
STANDART_DOSYALAR = (AYAR_ADI, "MOTOR.md", "CLAUDE.md", "README.md")
KOD_TARAMA_TAVAN = 500

YENI_PROJE_SORULARI = (
    "Bu projenin tek cümlelik asıl amacı nedir?",
    "Hedef kullanıcı/ortam ve ilk çalışan çıktı (MVP) ne olacak?",
    "İlk öncelikler ve temel kısıtlar (bütçe, yerel/bulut, güvenlik) neler?",
)
YARIM_PROJE_SORULARI = (
    "Bugünkü asıl hedef nedir; ilk başladığındaki amaçla hâlâ aynı mı?",
    "Mevcut kod/dosyalardan hangileri asıl hedefe hizmet ediyor, hangileri sapmış veya eski deneme?",
    "Asıl hedefe ulaşmak için hangi mimari veya kapsam değişiklikleri yapılmalı?",
    "Sapmış parçalar önce `arsiv/` altına alınıp nihai yapı onaylandıktan sonra mı silinmek üzere sorulsun?",
)


def _ayar_koku_bul(bas: Path) -> Path | None:
    """`bas`, üst klasörleri veya tek çocuk sarıcı projede `.yolharitasi.toml` arar."""
    for aday in (bas, *bas.parents):
        if (aday / AYAR_ADI).is_file():
            return aday
    return tek_cocuk_ayar_koku(bas)


def _kod_ve_manifest_tara(kok: Path) -> tuple[int, list[str]]:
    """Proje kökünde hızlı ve sınırlı tarama: (kod dosyası sayısı, kök manifest adları)."""
    manifestler = [ad for ad in MANIFEST_ADLARI if (kok / ad).is_file()]
    kod_sayisi = 0
    if not kok.is_dir():
        return 0, manifestler
    for _kok_dizin, altlar, dosyalar in os.walk(kok, followlinks=False):
        altlar[:] = [
            d for d in altlar
            if d not in ATLA and not d.startswith(".") and d not in ("arsiv", "node_modules", ".venv", "venv")
        ]
        for ad in dosyalar:
            if Path(ad).suffix.lower() in KOD_UZANTILARI:
                kod_sayisi += 1
                if kod_sayisi >= KOD_TARAMA_TAVAN:
                    return kod_sayisi, manifestler
    return kod_sayisi, manifestler


def _readme_amac_adayi(kok: Path) -> str:
    """`MOTOR.md` veya `README.md` içinden ilk anlamlı tek cümlelik amaç adayını okur."""
    motor_md = kok / "MOTOR.md"
    if motor_md.is_file():
        with contextlib.suppress(OSError):
            for satir in motor_md.read_text(encoding="utf-8", errors="replace").splitlines()[:35]:
                m = re.match(r"^\s*(?:[-*]\s*)?\*\*Ama[cç]:\*\*\s*(.+)$", satir, re.IGNORECASE)
                if m and m.group(1).strip():
                    return m.group(1).strip()[:200]
                m2 = re.match(r"^\s*Ama[cç]:\s*(.+)$", satir, re.IGNORECASE)
                if m2 and m2.group(1).strip():
                    return m2.group(1).strip()[:200]
    for ad in ("README.md", "readme.md", "README.tr.md"):
        yol = kok / ad
        if not yol.is_file():
            continue
        with contextlib.suppress(OSError):
            for satir in yol.read_text(encoding="utf-8", errors="replace").splitlines()[:40]:
                s = satir.strip()
                if not s or s.startswith(("#", "![", "[!", "---", "```", "<", "|")):
                    continue
                temiz = re.sub(r"[`*_]+", "", s).strip()
                if len(temiz) >= 12:
                    return temiz[:200]
    return ""


def _ayar_amac_yaz(ayar_yolu: Path, amac: str) -> bool:
    """`.yolharitasi.toml` içinde `[proje]` altına `amac = "..."` yazar veya boşsa günceller."""
    hedef = amac.strip()
    if not hedef or not ayar_yolu.is_file():
        return False
    satirlar = ayar_yolu.read_text(encoding="utf-8").splitlines()
    yeni_satir = f"amac = {json.dumps(hedef, ensure_ascii=False)}"
    proje_bas = -1
    proje_son = len(satirlar)
    for i, s in enumerate(satirlar):
        t = s.strip()
        if t == "[proje]":
            proje_bas = i
        elif proje_bas >= 0 and t.startswith("[") and t.endswith("]"):
            proje_son = i
            break
    if proje_bas < 0:
        satirlar += ["", "[proje]", yeni_satir]
        not_yaz(ayar_yolu, satirlar)
        return True
    for i in range(proje_bas + 1, proje_son):
        if re.match(r"^\s*amac\s*=", satirlar[i]):
            satirlar[i] = yeni_satir
            not_yaz(ayar_yolu, satirlar)
            return True
    satirlar.insert(proje_son, yeni_satir)
    not_yaz(ayar_yolu, satirlar)
    return True


def _oto_eylem_ve_adimlar(
    durum: str,
    akis: str,
    kok: Path,
    amac_aday: str,
    sayim: dict[str, int],
) -> tuple[str, list[str], list[str]]:
    """Durum ve akışa göre `(oto_eylem, sorular, onerilen_adimlar)` döndürür."""
    yol_str = kok.as_posix()
    if akis == "yarim_proje_kur":
        aday_not = f" (aday amaç: {amac_aday[:100]})" if amac_aday else ""
        oto = (
            f"Yarım proje tespit edildi{aday_not}. Kullanıcıdan `/yh-kur` beklemeden önce salt okuma "
            f"`yh kur --kesif --yarim \"{yol_str}\"` çalıştır, 4 amaç kaybı sorusuyla asıl hedefi doğrula "
            "ve onaydan sonra `yh kur --otomatik --amac \"<asıl amaç>\" --onay` + `yh yarim --hepsi` ile plan/haritayı kur."
        )
        adimlar = [
            f'yh kur --kesif --yarim "{yol_str}"',
            "4 amaç kaybı sorusuyla asıl hedefi ve sapmış dosyaları doğrula",
            f'yh kur --otomatik "{yol_str}" --amac "<asıl amaç>" --onay',
            "yh yarim --hepsi",
        ]
        return oto, list(YARIM_PROJE_SORULARI), adimlar

    if akis == "yeni_proje_kur":
        oto = (
            "Yeni/boş proje tespit edildi: harita ve plan yok. Kullanıcıdan `/yh-kur` beklemeden 3 kısa amaç sorusu sor, "
            f'onayla `yh kur --otomatik "{yol_str}" --amac "<amaç>" --onay` çalıştır (init + hat kur + harita üretimi).'
        )
        adimlar = [
            "3 kısa amaç sorusuyla hedef ve MVP'yi netleştir",
            f'yh kur --otomatik "{yol_str}" --amac "<amaç>" --onay',
            "yh sor bekleyen_sorular",
        ]
        return oto, list(YENI_PROJE_SORULARI), adimlar

    if akis == "amac_netlestir":
        oto = (
            "Projede `.yolharitasi.toml` var ama `[proje] amac` boş. Kullanıcıyla tek cümlelik asıl amacı doğrula ve "
            f'`yh kur --otomatik "{yol_str}" --amac "<amaç>" --onay` ile kaydet.'
        )
        return oto, [YENI_PROJE_SORULARI[0]], [f'yh kur --otomatik "{yol_str}" --amac "<amaç>" --onay']

    if akis == "harita_uret":
        oto = "Plan maddeleri var ama harita (`harita.json`) eksik. `yh uret` ile haritayı üretip kaldığın yerden sürdür."
        return oto, [], ["yh uret"]

    if akis == "soru_coz":
        n = sayim.get("soru", 0)
        oto = f"Bekleyen {n} soru var. Kullanıcıdan `/yh` beklemeden ilk açık soruyu sade Türkçe sor ve yanıtla ilerlet."
        return oto, [], ["yh sor bekleyen_sorular"]

    if akis == "sorun_coz":
        n = sayim.get("acik_sorun", 0)
        oto = f"Açık {n} sorun var. Kullanıcıdan girdi beklemeden öncelikli sorunu ve sıradaki adımı sade Türkçe sun."
        return oto, [], ["yh sor sorunlar"]

    oto = (
        "Harita, amaç ve aktif plan hazır. Kullanıcıdan `/yh` yazmasını beklemeden "
        "sıradaki işi sade Türkçe 1 cümleyle sunup ilerlet."
    )
    return oto, [], ["yh sor kaldigimiz_yer"]


def tespit(
    kok: Path,
    *,
    ayar: Ayar | None = None,
    sayim: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Herhangi bir proje klasöründe salt okuma harita / plan / amaç / proje türü tespiti.

    Proje dosyalarına hiçbir şey yazmaz, kod veya test çalıştırmaz.
    """
    kok = kok.resolve()
    ayar_kok = ayar.kok if ayar is not None else _ayar_koku_bul(kok)
    yh_kurulu = ayar_kok is not None
    incele_kok = ayar_kok if (ayar_kok is not None and ayar_kok.is_relative_to(kok)) else kok
    git_var = (incele_kok / ".git").exists()
    kod_sayisi, manifestler = _kod_ve_manifest_tara(incele_kok)
    yarim_mi = bool(kod_sayisi > 0 or git_var or manifestler)
    sablon_oneri, sablon_neden = sablon_oner(incele_kok)
    eksik_dosyalar = [ad for ad in STANDART_DOSYALAR if not (incele_kok / ad).is_file()]
    amac_aday = _readme_amac_adayi(incele_kok)

    amac = ""
    harita_var = False
    yarim_hat_acik = False
    hat_acik = False
    s: dict[str, int] = dict(sayim) if sayim is not None else {"toplam": 0, "biten": 0, "soru": 0, "acik_sorun": 0}

    if yh_kurulu:
        try:
            a = ayar if ayar is not None else yukle(ayar_kok)  # type: ignore[arg-type]
            amac = str(a.ham.get("proje", {}).get("amac", "")).strip()
            harita_var = (a.durum_dizini / "harita.json").is_file()
            yarim_hat_acik = (a.durum_dizini / "yarim.json").is_file()
            if sayim is None:
                h = Harita.yukle(a)
                s = gorunum.sayilar(h)
                hat_acik = any(
                    m.deger("hat") in ("baslangic", "dal") and m.kutu not in ("x", "-")
                    for m in h.maddeler.values()
                )
        except Exception:  # noqa: BLE001 — bozuk ayar tespiti çökertmez; düz TOML yedek okuma
            try:
                hedef_kok = kimlik_coz(ayar_kok)  # type: ignore[arg-type]
                with (hedef_kok / AYAR_ADI).open("rb") as f:
                    ham_proje = tomllib.load(f).get("proje", {})
                amac = str(ham_proje.get("amac", "")).strip()
                dur_dizin = hedef_kok / str(ham_proje.get("harita", "yol-haritasi")) / "_durum"
                harita_var = (dur_dizin / "harita.json").is_file()
                yarim_hat_acik = (dur_dizin / "yarim.json").is_file()
            except Exception:  # noqa: BLE001
                harita_var = False

    amac_var = bool(amac)
    plan_var = int(s.get("toplam", 0)) > 0

    if not yh_kurulu:
        durum = "kurulu_degil_yarim" if yarim_mi else "kurulu_degil_yeni"
        akis = "yarim_proje_kur" if yarim_mi else "yeni_proje_kur"
    elif not amac_var and not plan_var:
        durum = "amac_ve_plan_eksik"
        akis = "yarim_proje_kur" if yarim_mi else "yeni_proje_kur"
    elif not plan_var:
        durum = "plan_eksik"
        akis = "yarim_proje_kur" if yarim_mi else "yeni_proje_kur"
    elif not amac_var:
        durum = "amac_eksik"
        akis = "amac_netlestir"
    elif not harita_var:
        durum = "harita_eksik"
        akis = "harita_uret"
    elif s.get("soru", 0) > 0:
        durum = "soru_bekliyor"
        akis = "soru_coz"
    elif s.get("acik_sorun", 0) > 0:
        durum = "sorun_acik"
        akis = "sorun_coz"
    else:
        durum = "hazir"
        akis = "surdur"

    oto_eylem, sorular, adimlar = _oto_eylem_ve_adimlar(durum, akis, kok, amac or amac_aday, s)
    return {
        "kok": kok.as_posix(),
        "ayar_kok": ayar_kok.as_posix() if ayar_kok is not None else "",
        "yh_kurulu": yh_kurulu,
        "harita_var": harita_var,
        "plan_var": plan_var,
        "amac_var": amac_var,
        "amac": amac,
        "amac_aday": amac or amac_aday,
        "proje_turu": "yarim" if yarim_mi else "yeni",
        "git_var": git_var,
        "kod_sayisi": kod_sayisi,
        "manifestler": manifestler,
        "sablon_oneri": sablon_oneri,
        "sablon_neden": sablon_neden,
        "eksik_dosyalar": eksik_dosyalar,
        "yarim_hat_acik": yarim_hat_acik,
        "hat_acik": hat_acik,
        "sayilar": {
            "toplam": int(s.get("toplam", 0)),
            "biten": int(s.get("biten", 0)),
            "soru": int(s.get("soru", 0)),
            "acik_sorun": int(s.get("acik_sorun", 0)),
        },
        "durum": durum,
        "akis": akis,
        "sorular": sorular,
        "onerilen_adimlar": adimlar,
        "oto_eylem": oto_eylem,
    }


def tespit_metni(d: dict[str, Any]) -> str:
    """`tespit()` çıktısını kısa, sade Türkçe metne çevirir."""
    satirlar = [
        f"Tespit: {Path(d['kok']).name} · tür: {d['proje_turu']} · durum: {d['durum']} · akış: {d['akis']}",
        (
            f"Harita/Plan: yh={'var' if d['yh_kurulu'] else 'yok'} · "
            f"harita={'var' if d['harita_var'] else 'yok'} · "
            f"plan={d['sayilar']['biten']}/{d['sayilar']['toplam']} · "
            f"amaç={'var' if d['amac_var'] else 'yok'}"
        ),
        (
            f"Kod/Şablon: kod={d['kod_sayisi']} · git={'var' if d['git_var'] else 'yok'} · "
            f"şablon={d['sablon_oneri']} ({d['sablon_neden']})"
        ),
    ]
    if d["amac_aday"]:
        satirlar.append(f"Amaç{' (aday)' if not d['amac_var'] else ''}: {d['amac_aday']}")
    if d["eksik_dosyalar"]:
        satirlar.append("Eksik standart dosyalar: " + ", ".join(d["eksik_dosyalar"]))
    if d["sorular"]:
        satirlar.append("Netleştirme soruları:")
        for i, q in enumerate(d["sorular"], 1):
            satirlar.append(f"  {i}. {q}")
    satirlar.append("Otomatik eylem: " + d["oto_eylem"])
    return "\n".join(satirlar)


def otomatik_kur(
    kok: Path,
    *,
    amac: str = "",
    ad: str = "",
    sablon: str = "",
    onay: bool = False,
) -> dict[str, Any]:
    """Projenin tespit edilen türü ve amacına göre `yh-kur` akışını planlar (`onay=False`) veya yürütür (`onay=True`)."""
    kok = kok.resolve()
    d = tespit(kok)
    hedef_amac = amac.strip() or d["amac_aday"]
    secili_sablon = sablon.strip() or d["sablon_oneri"]

    plan: list[str] = []
    if not d["yh_kurulu"]:
        plan.append(f"yh init (ad={ad or kok.name}, şablon={secili_sablon})")
    if hedef_amac and (not d["amac_var"] or amac.strip()):
        plan.append(f"[proje] amac yaz: {hedef_amac[:120]}")
    if d["akis"] == "yeni_proje_kur":
        plan.append("hat kur (yeni proje başlangıç plan hattı)")
    elif d["akis"] == "yarim_proje_kur":
        plan.append("yh kur --kesif (salt okuma önbellek) + yarım hat hazırlığı")
    if not d["harita_var"] or not d["yh_kurulu"] or d["akis"] in ("yeni_proje_kur", "harita_uret"):
        plan.append("yh uret (harita.json, Roadmap.md, Bitiş.md, Harita.html)")

    if not onay:
        return {
            "uygulandi": False,
            "tespit": d,
            "plan": plan,
            "sonraki": f'Onaylamak için: yh kur --otomatik "{kok.as_posix()}"'
            + (f' --amac {json.dumps(hedef_amac, ensure_ascii=False)}' if hedef_amac else "")
            + " --onay",
        }

    yapilan: list[str] = []
    if not d["yh_kurulu"]:
        olusan = kurulum.init(kok, ad=ad or kok.name, sablon=secili_sablon)
        yapilan.append(f"init tamam ({len(olusan)} dosya/klasör)")
        ayar_kok = kok
    else:
        ayar_kok = Path(d["ayar_kok"])

    if hedef_amac and (not d["amac_var"] or amac.strip()) and _ayar_amac_yaz(ayar_kok / AYAR_ADI, hedef_amac):
        yapilan.append("amaç .yolharitasi.toml içine yazıldı")

    ayar = yukle(ayar_kok)
    h = Harita.yukle(ayar)
    sonraki = "yh sor kaldigimiz_yer"
    if d["akis"] == "yeni_proje_kur" and not h.maddeler:
        alan = hat.varsayilan_alan(ayar)
        ids = hat.kur(ayar, alan)
        yapilan.append(f"yeni proje plan hattı açıldı ({ids[0]} + {len(ids) - 1} aşama)")
        sonraki = "yh sor bekleyen_sorular (ardından /yh-kos)"
    elif d["akis"] == "yarim_proje_kur":
        with contextlib.suppress(Exception):
            kesif.kesif(kok)
            yapilan.append("yarım proje keşif önbelleği oluşturuldu")
        sonraki = "yh yarim --hepsi (amaç kaybı soruları ve devralma hattı)"

    uretilen = gorunum.uret(ayar)
    yapilan.append(f"harita üretildi ({len(uretilen)} çıktı)")

    return {
        "uygulandi": True,
        "tespit_once": d,
        "tespit_sonra": tespit(kok),
        "yapilan": yapilan,
        "sonraki": sonraki,
    }


def otomatik_kur_metni(sonuc: dict[str, Any]) -> str:
    """`otomatik_kur()` sonucunu düz Türkçe özetler."""
    if not sonuc["uygulandi"]:
        satirlar = [tespit_metni(sonuc["tespit"]), "", "Planlanan adımlar (salt okuma önizleme):"]
        satirlar += [f"  - {x}" for x in sonuc["plan"]]
        satirlar.append(sonuc["sonraki"])
        return "\n".join(satirlar)
    satirlar = ["yh-kur otomatik akışı uygulandı:"]
    satirlar += [f"  ✓ {x}" for x in sonuc["yapilan"]]
    satirlar.append("Sıradaki adım: " + sonuc["sonraki"])
    return "\n".join(satirlar)

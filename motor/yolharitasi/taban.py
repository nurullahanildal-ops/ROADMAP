"""Yarım projede taban (TASARIM §22.4, §23; MOT-BAS-2c): build + test + lint + tip kişi onayıyla bir kez çalışır.

Kırmızılar ilk sorun kayıtlarıdır: komut başına bir sorun (düğüme `engel` + P0 çözüm, `etiket: taban`, "önceden var"), aynı
komut için yeniden yazılmaz (`ice:: taban:<ad>:<karma>`). Ham çıktı yalnız önbellekte (git dışı) durur; harita notuna yalnız özet,
kırmızı test adları ve dosya yolları girer. Taban bir kez alınır; yeniden almak `--yeniden` ister (kişi isteyince / kilometre
taşında).

Onaydan önce komutların yan etkisi listelenir (pre / post betiği, migration, ağ, veri riski; F-0068). Bağımlılığı kurulu
olmayan projede kalan komut "önceden kırık" değil "kurulum eksik"tir: sorun açmaz.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from . import git, koruma, olay
from .ayar import Ayar
from .harita import Harita
from .hata import YhHata
from .katman import EYLEM_ESLEME, _oku_json, _yaz_json, karma, onbellek_dizini, tarif
from .metin import sade

SIRA = ("build", "test", "lint", "tip")  # derle önce: derlenmeyen projede test kırmızısı derlemenin gölgesidir
ANAHTAR_ON = "taban:"
KIRMIZI_SINIR = 50  # önbellekte komut başına
GOSTER = 5  # çıktıda / notta gösterilen kırmızı
SON = 400  # önbellekte saklanan çıktı sonu (karakter)

UNITTEST = re.compile(r"^(?:FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M)
PYTEST = re.compile(r"^(?:FAILED|ERROR) (\S+?\.py(?:::\S+)?)(?:\s|$)", re.M)
JS_DOSYA = re.compile(r"^\s*FAIL\s+(\S+\.(?:[cm]?[jt]sx?))\b", re.M)
YER = re.compile(r"^(?:\./)?([\w./\\-]+\.[A-Za-z]{1,5}):(\d+)", re.M)
OZET = (
    re.compile(r"^=+ .*\b(?:failed|passed|error)\b.* =+$", re.M),
    re.compile(r"^(?:FAILED|OK)\b.*$", re.M),
    re.compile(r"^Found \d+ errors?\b.*$", re.M),
    re.compile(r"^Tests?:? .*\b(?:failed|passed)\b.*$", re.M),
    re.compile(r"^Ran \d+ tests?.*$", re.M),
)


def komutlar(ayar: Ayar) -> dict[str, str]:
    """Taban komutları SIRA düzeninde: tarif adı tam eşleşirse o, yoksa eylem eşlemesi (ör. `typecheck` → tip, `derle` → build).
    Sunucu başlatan (`dev`, `start`, `calistir`) komut tabana girmez."""
    from .yarim import _kod_ayari

    t = tarif(_kod_ayari(ayar))
    sonuc: dict[str, str] = {ad: t[ad]["komut"] for ad in SIRA if ad in t}
    for ad, d in t.items():
        es = next((e for desen, e in EYLEM_ESLEME if re.search(desen, sade(ad))), "")
        if es in SIRA and es not in sonuc:
            sonuc[es] = d["komut"]
    return {ad: sonuc[ad] for ad in SIRA if ad in sonuc}


# --- yan etki listesi (MOT-DVR-4a, F-0068): komut metni ve çağırdığı package.json betikleri; hiçbir şey çalışmaz ----------

BETIK_RE = re.compile(
    r"(?<![\w.-])(npm|pnpm|yarn|bun)(?:\.cmd)?(?:\s+-{1,2}[\w=-]+)*\s+(?:(run|run-script)(?:\s+-{1,2}[\w=-]+)*\s+)?([\w:.-]+)"
)
GOC_RE = re.compile(
    r"(?i)(?<![\w-])(?:migrate|makemigrations|migration:run|db:push|db:seed)(?![\w-])"
    r"|\balembic\s+(?:upgrade|downgrade)\b|\bdrizzle-kit\s+push\b|\bprisma\s+db\s+(?:push|seed)\b"
    r"|\bdotnet\s+ef\s+database\b|(?<![\w-])(?:flyway|liquibase)(?![\w-])"
)
AG_RE = re.compile(
    r"(?i)(?<![\w.-])(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|npx|bunx|uvx|pipx)(?:\.exe|\.cmd)?(?![\w.-])"
    r"|(?<![\w.-])(?:npm|pnpm|yarn|bun)(?:\.cmd)?\s+(?:install|ci|i|add|publish|audit|dlx)(?![\w:-])"
    r"|\bpip3?\s+(?:install|download)\b|\bpoetry\s+(?:install|add|update)\b|\bgo\s+(?:get|install|mod\s+download)\b"
    r"|\bcargo\s+(?:install|fetch|update)\b|\bgit\s+(?:clone|fetch|pull|push)\b"
    r"|\bdocker(?:-compose|\s+compose)?\s+(?:pull|push|up|run|build)\b|\b(?:apt-get|apt|brew|choco|winget)\s+install\b"
    r"|\b(?:composer|bundle)\s+(?:install|require|update)\b|\bdotnet\s+restore\b"
)
KURMA = frozenset(("install", "ci", "i", "add"))
KURMA_BETIKLERI = ("preinstall", "install", "postinstall", "prepare")
PAROLA_RE = re.compile(r"(://[^/\s:@]+:)[^/\s@]+@")


def _paket(kok: Path) -> dict[str, Any]:
    try:
        v = json.loads((kok / "package.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _betikler(komut: str, betikler: dict[str, Any], gorulen: set[str]) -> list[tuple[str, str]]:
    """Komutun çalıştıracağı package.json betikleri (ad, gövde): pre / asıl / post, iç içe `npm run` dahil."""
    st: list[tuple[str, str]] = []
    for m in BETIK_RE.finditer(komut):
        arac, run, ad = m.group(1), m.group(2), m.group(3)
        if not run and ad in KURMA:
            adlar: tuple[str, ...] = KURMA_BETIKLERI
        else:
            if not run and arac == "npm":
                ad = {"t": "test", "tst": "test"}.get(ad, ad)
                if ad not in ("test", "start", "stop", "restart"):
                    continue
            if ad not in betikler:
                continue
            adlar = (f"pre{ad}", ad, f"post{ad}")
        for a in adlar:
            govde = betikler.get(a)
            if isinstance(govde, str) and a not in gorulen:
                gorulen.add(a)
                st.append((a, govde))
                st += _betikler(govde, betikler, gorulen)
    return st


def _goster(komut: str) -> str:
    t = PAROLA_RE.sub(r"\1***@", " ".join(komut.split()))
    return t if len(t) <= 100 else t[:99] + "…"


def yan_etkiler(ayar: Ayar, komutlar_: dict[str, str]) -> list[str]:
    """Onaydan önce gösterilen liste: taban komutu başına pre / post betiği, migration, ağ kuran komut, veri riski."""
    betikler = _paket(ayar.kod_kok).get("scripts")
    betikler = betikler if isinstance(betikler, dict) else {}
    st: list[str] = []
    for ad, komut in komutlar_.items():
        for yer, govde in [("komut", komut), *_betikler(komut, betikler, set())]:
            turler = []
            if yer.startswith(("pre", "post")) and yer != "prepare" or yer in KURMA_BETIKLERI:
                turler.append("pre / post betiği")
            if GOC_RE.search(govde):
                turler.append("migration")
            if AG_RE.search(govde):
                turler.append("ağ")
            if risk := next((x for x in koruma.veri_riskleri(govde) if x), None):
                turler.append(f"veri riski: {risk}")
            if turler:
                st.append(f"{ad} · {', '.join(turler)} · {yer}: `{_goster(govde)}`")
    return list(dict.fromkeys(st))


# --- kurulum eksik (MOT-DVR-4a) ----------------------------------------------------------------------------------------

PY_MODUL = re.compile(r"(?:ModuleNotFoundError: No module named |^\S*python[\w.]*(?:\.exe)?: No module named )'?([\w.]+)'?", re.M)
JS_MODUL = re.compile(r"Cannot find (?:module|package) '((?![.\\/#~]|@/|[A-Za-z]:)[^'\n]+)'")
ARAC_YOK = (
    re.compile(r"'([^'\n]+)' is not recognized as an internal or external command"),
    re.compile(r"'([^'\n]+)' i. ya da d.{1,2} komut"),
    re.compile(r"(?:^|: )(?:line \d+: |\d+: )?([\w-][\w.-]*): (?:command )?not found\s*$", re.M),
)


def _yerel_modul(kok: Path, ad: str) -> bool:
    ust = ad.split(".")[0]
    return any(next(kok.glob(on + ust + son), None) is not None for on in ("", "*/", "*/*/") for son in ("", ".py"))


def _node_kurulu_degil(komut: str, kok: Path) -> bool:
    p = _paket(kok)
    if not BETIK_RE.search(komut) or not (p.get("dependencies") or p.get("devDependencies")):
        return False
    for d in (kok, *kok.parents):
        if (d / "node_modules").is_dir() or (d / ".pnp.cjs").is_file():
            return False
        if (d / ".git").exists():
            break
    return True


def kurulum_eksigi(komut: str, cikti: str, kirmizi: list[str], kok: Path) -> str:
    """Kalan komutun nedeni eksik kurulumsa kısa neden, değilse "". Eksik modül yalnız bütün kırmızıları açıklıyorsa
    sayılır; projenin kendi modülü bulunamıyorsa bu gerçek kırıktır."""
    if _node_kurulu_degil(komut, kok):
        return "node_modules yok (bağımlılıklar kurulmamış)"
    moduller = [m for m in PY_MODUL.findall(cikti) if not _yerel_modul(kok, m)] + JS_MODUL.findall(cikti)
    if moduller and len(moduller) >= len(kirmizi) and "AssertionError" not in cikti:
        return "bulunamayan paket: " + ", ".join(list(dict.fromkeys(moduller))[:GOSTER])
    if not kirmizi:
        for desen in ARAC_YOK:
            if m := desen.search(cikti):
                return f"bulunamayan araç: {m.group(1)}"
    return ""


def _calistir(komut: str, kok: Path, zaman_asimi: int) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            komut,
            shell=True,
            cwd=kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=zaman_asimi,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"zaman aşımı ({zaman_asimi} sn)"
    return r.returncode == 0, (r.stdout + "\n" + r.stderr).strip()


def _py_dosya(kok: Path, nokta: str) -> str:
    """`tests.test_a.Sinif.test_x` → `tests/test_a.py` (varsa)."""
    p = nokta.split(".")
    for i in range(len(p), 0, -1):
        g = "/".join(p[:i]) + ".py"
        if (kok / g).is_file():
            return g
    return ""


def ayristir(ad: str, cikti: str, kok: Path) -> dict[str, Any]:
    """Çıktıdan kırmızılar (test adı ya da `dosya:satır`), dosyalar ve tek satır özet."""
    kirmizi: list[str] = []
    dosyalar: list[str] = []

    def koy(liste: list[str], x: str) -> None:
        if x and x not in liste:
            liste.append(x)

    for m in UNITTEST.finditer(cikti):
        test, yer = m.group(1), m.group(2)
        tam = yer if yer.endswith("." + test) else f"{yer}.{test}"
        koy(kirmizi, tam)
        koy(dosyalar, _py_dosya(kok, tam))
    for m in PYTEST.finditer(cikti):
        koy(kirmizi, m.group(1))
        koy(dosyalar, m.group(1).split("::")[0].replace("\\", "/"))
    for m in JS_DOSYA.finditer(cikti):
        koy(kirmizi, m.group(1))
        koy(dosyalar, m.group(1).replace("\\", "/"))
    if not kirmizi:
        for m in YER.finditer(cikti):
            g = m.group(1).replace("\\", "/")
            if (kok / g).is_file():
                koy(kirmizi, f"{g}:{m.group(2)}")
                koy(dosyalar, g)
    ozet = ""
    for desen in OZET:
        bulunan = desen.findall(cikti)
        if bulunan:
            ozet = bulunan[-1].strip()
            break
    if not ozet:
        satirlar = [s.strip() for s in cikti.splitlines() if s.strip()]
        ozet = satirlar[-1] if satirlar else ""
    return {"kirmizi": kirmizi[:KIRMIZI_SINIR], "dosyalar": dosyalar[:KIRMIZI_SINIR], "ozet": ozet[:160]}


def _yol(ayar: Ayar) -> Path:
    return onbellek_dizini(ayar) / "taban.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    return _oku_json(_yol(ayar))


def al(ayar: Ayar, onay: bool, yeniden: bool = False) -> dict[str, Any]:
    """Tabanı bir kez alır. Varsa (ve `yeniden` yoksa) çalıştırmadan döner (`eski: True`). Proje kodu çalışır: yalnız `onay`la.
    Yeniden alınınca ilk taban `ilk` altında kalır: bitişte önce / sonra kıyası hep başlangıca göre yapılır (MOT-VRM-8a)."""
    v = oku(ayar)
    if v.get("sonuc") and not yeniden:
        return {**v, "eski": True}
    if not onay:
        raise PermissionError("taban build / test komutlarını çalıştırır: kişi onayıyla --onay")
    sonuc: dict[str, Any] = {}
    for ad, komut in komutlar(ayar).items():
        ok, cikti = _calistir(komut, ayar.kod_kok, ayar.zaman_asimi)
        sonuc[ad] = {"komut": komut, "ok": ok, "son": cikti[-SON:], **({} if ok else ayristir(ad, cikti, ayar.kod_kok))}
        if not ok and (eksik := kurulum_eksigi(komut, cikti, sonuc[ad]["kirmizi"], ayar.kod_kok)):
            sonuc[ad]["eksik"] = eksik
    yeni: dict[str, Any] = {"zaman": olay.simdi(), "sonuc": sonuc}
    if c := git.son_commit(ayar.kod_kok):
        yeni["sha"] = c["sha"]  # değişen dosyalar bu commit'ten bu yana sayılır
    if v.get("sonuc"):
        ilk = v.get("ilk") or {k: v[k] for k in ("zaman", "sonuc", "sha") if k in v}
        # kurulum eksikken ölçülemeyen komutun ilk ölçümü, kurulumdan sonraki ilk gerçek sonuçtur
        olculen = {a: sonuc[a] if s.get("eksik") and a in sonuc else s for a, s in ilk.get("sonuc", {}).items()}
        yeni["ilk"] = {**ilk, "sonuc": olculen}
    if sonuc:
        _yaz_json(_yol(ayar), yeni)
    return yeni


def anahtar(ad: str, komut: str) -> str:
    return f"{ANAHTAR_ON}{ad}:{karma(komut)[:8]}"


def sorunlar_yaz(ayar: Ayar, v: dict[str, Any], dugum: str, alan: str | None = None) -> dict[str, Any]:
    """Her kırmızı komut bir sorun: düğüme `engel` + P0 çözüm (`bulundu::`, `ice::`, `dosyalar::`). Var olana dokunmaz.
    Sorun kimliği tabana yazılır: sonradan kırılan "yeni", tabandaki "önceden var" (§23.4)."""
    from . import islem
    from .bulgular import Olcut

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    olc = Olcut.kur(ayar, h, h.alan_bul(alan).kod if alan else dm.alan.kod, [])
    var = {x: m.deger("sorun") or "" for m in h.maddeler.values() for x in m.alanlar.get("ice", [])}
    r: dict[str, Any] = {"sorun": 0, "var": 0, "satirlar": []}
    degisti = False
    tarih = str(v.get("zaman", ""))[:16]
    for ad, s in v.get("sonuc", {}).items():
        if s.get("ok") or s.get("eksik"):  # kurulum eksik: kırık ölçülmedi, "önceden var" sorunu açılmaz
            continue
        an = anahtar(ad, s["komut"])
        if an in var:
            r["var"] += 1
            if var[an] and s.get("sorun") != var[an]:
                s["sorun"], degisti = var[an], True
            continue
        kirmizi, dosyalar = list(s.get("kirmizi", [])), list(s.get("dosyalar", []))
        belirti = f"{s.get('ozet') or 'çıkış kodu sıfır değil'} · önceden var (taban {tarih})"
        if kirmizi:
            belirti += f" · {len(kirmizi)} kırmızı: " + ", ".join(kirmizi[:GOSTER]) + (" …" if len(kirmizi) > GOSTER else "")
        baslik = f"Taban {ad} kırmızı: {s['komut']}"
        hedef = olc.alan(dosyalar[0]) if dosyalar else olc.varsayilan
        so = islem.sorun(
            ayar, dm.id, baslik, "engel", cozum="yeni", alan=hedef, belirti=belirti, kanit=f"`{s['komut']}`", etiket="taban"
        )
        cid = Harita.yukle(ayar).madde(so["cozum"]).id
        alanlar = {"ice": an, "bulundu": dm.id, "not": "önce kırığı onar; düzelince `yh yarim taban --onay --yeniden`"}
        if dosyalar:
            alanlar["dosyalar"] = ", ".join(dosyalar[:GOSTER])
        for a, d in alanlar.items():
            islem._alan(ayar, cid, a, d)
        s["sorun"] = so["sorun"]
        r["sorun"] += 1
        r["satirlar"].append(f"sorun {so['sorun']} · çözüm {so['cozum']} (P0): {baslik}")
        var[an], degisti = so["sorun"], True
    if degisti:
        _yaz_json(_yol(ayar), {k: x for k, x in v.items() if k != "eski"})
    olay.yaz(ayar.durum_dizini, "yarim_taban", dugum=dm.id, sorun=r["sorun"], var=r["var"])
    return r


# --- önce / sonra kıyası (yarım hat bitişi, MOT-VRM-8a, R-09) -----------------------------------------------------------

BUTUN = "komut kırık"  # kırmızısı ayrışmayan kırık komutun tek bulgusu
GEREKCE_EN_AZ = 20  # karakter; ayrıca en az 3 sözcük
BOS_GEREKCE = frozenset(
    sade(x) for x in ("wontfix", "wont fix", "won't fix", "wont-fix", "yok", "gerek yok", "sonra", "iptal", "düzeltilmeyecek")
)
OTO_NOT = "çözüm maddesi bitti"  # `cozulenleri_kapat` kendi notu: kişinin gerekçesi değil


def _bulgular(s: dict[str, Any] | None) -> list[str] | None:
    """Komutun bulguları: None = koşulmadı, [] = geçti, kırmızılar; kırmızısı ayrışmayan kırık komut tek bulgu (BUTUN)."""
    if s is None or s.get("eksik"):
        return None
    if s.get("ok"):
        return []
    return list(s.get("kirmizi") or []) or [BUTUN]


def _durum(s: dict[str, Any] | None) -> str:
    if s is None:
        return "yok"
    return "geçti" if s.get("ok") else "kurulum eksik" if s.get("eksik") else "KIRIK"


def kiyas(ilk: dict[str, Any], son: dict[str, Any]) -> dict[str, Any]:
    """İlk taban ile son taban: bulgular kapanan / açık / yeni, komut başına önce → sonra. Kapandığı gösterilemeyen bulgu
    (komut sonda koşulmadı, kırmızılar bir yanda ayrışmadı) açık kalır: kanıtsız kapanış yok."""
    o_s, s_s = ilk.get("sonuc") or {}, son.get("sonuc") or {}
    r: dict[str, Any] = {"kapanan": [], "acik": [], "yeni": [], "komut": {}, "acik_komut": []}
    for ad in [a for a in SIRA if a in o_s or a in s_s] + [a for a in {**o_s, **s_s} if a not in SIRA]:
        o, s = o_s.get(ad), s_s.get(ad)
        once, sonra = _bulgular(o) or [], _bulgular(s)
        r["komut"][ad] = {
            "once": _durum(o),
            "sonra": _durum(s),
            "ozet": str((s or {}).get("ozet") or ""),
            "degisti": bool(o and s and o.get("komut") != s.get("komut")),
        }
        if sonra is None:  # sonda koşulmadı: kapandığı gösterilemez
            acik, kapanan, yeni = once, [], []
        elif not sonra or not once:
            acik, kapanan, yeni = [], once, sonra
        elif BUTUN in once or BUTUN in sonra:  # bir yanda ayrışmadı: tek tek kıyaslanamaz
            acik, kapanan, yeni = (once if BUTUN not in once else sonra), [], []
        else:
            acik = [x for x in once if x in sonra]
            kapanan = [x for x in once if x not in sonra]
            yeni = [x for x in sonra if x not in once]
        for ad_, liste in (("acik", acik), ("kapanan", kapanan), ("yeni", yeni)):
            r[ad_] += [f"{ad}: {x}" for x in liste]
        if acik:
            r["acik_komut"].append(ad)
    return r


def gerekce_gecerli(gerekce: str) -> bool:
    """Wont-fix gerekçesi: en az GEREKCE_EN_AZ karakter ve 3 sözcük; kalıp söz ("yok", "wontfix", "sonra") gerekçe değil."""
    t = " ".join(gerekce.split())
    if not t or sade(t).strip(" .-") in BOS_GEREKCE or sade(t).startswith(sade(OTO_NOT)):
        return False
    return len(t) >= GEREKCE_EN_AZ and len(t.split()) >= 3


def wontfix(ayar: Ayar, ilk: dict[str, Any], komutlar_: list[str]) -> dict[str, list[dict[str, str]]]:
    """Açık bulgusu kalan komutun taban sorunu kapanmış ya da çözüm maddesi iptal edilmişse bu bir wont-fix'tir. Gerekçe
    (iptal nedeni ya da kişinin kapanış notu) geçerliyse `kabul`, değilse `red`: reddedilen bulgu açık sayılır."""
    r: dict[str, list[dict[str, str]]] = {"kabul": [], "red": []}
    if not komutlar_:
        return r
    try:
        h = Harita.yukle(ayar)
    except (YhHata, OSError):
        return r
    ice = {x: m.deger("sorun") or "" for m in h.maddeler.values() for x in m.alanlar.get("ice", [])}
    notlar: dict[str, list[str]] = {}
    for k in olay.oku(ayar.durum_dizini):
        if k.get("olay") == "sorun_kapandi" and k.get("not_"):
            notlar.setdefault(str(k.get("sorun")), []).append(str(k["not_"]))
    for ad in komutlar_:
        s = (ilk.get("sonuc") or {}).get(ad) or {}
        sid = str(s.get("sorun") or ice.get(anahtar(ad, str(s.get("komut", "")))) or "")
        so = h.sorunlar.get(sid)
        if so is None:
            continue
        m = h.maddeler.get(so.cozum) if so.cozum else None
        iptal = m is not None and h.etkin(m) == "-"
        if so.durum != "kapali" and not iptal:
            continue  # sorun açık: iş sürüyor, wont-fix değil
        adaylar = [*([m.deger("iptal") or ""] if iptal and m is not None else []), *notlar.get(sid, [])]
        gecerli = next((g for g in adaylar if gerekce_gecerli(g)), "")
        if gecerli:
            r["kabul"].append({"komut": ad, "sorun": sid, "gerekce": " ".join(gecerli.split())})
        else:
            neden = "çözüm iptal, gerekçe yetersiz" if iptal else "kapandı ama bulgu sürüyor, gerekçe yok"
            r["red"].append({"komut": ad, "sorun": sid, "neden": neden})
    return r


def _baz_commit(ayar: Ayar, ilk: dict[str, Any]) -> str:
    """İlk tabanın commit'i; eski kayıtta yoksa ilk taban anındaki son commit."""
    if ilk.get("sha"):
        return str(ilk["sha"])
    if not ilk.get("zaman"):
        return ""
    c = git._git(ayar.kod_kok, "rev-list", "-1", f"--before={ilk['zaman']}", "HEAD")
    return c.strip() if c else ""


def degisen_dosyalar(ayar: Ayar, ilk: dict[str, Any]) -> list[str] | None:
    """İlk tabandan bu yana değişen proje dosyaları (commit'li + commit'siz); yh'nin kendi yolları sayılmaz. Git / taban
    commit'i yoksa None (ölçülemedi)."""
    from .katman import yh_yollari

    sha = _baz_commit(ayar, ilk)
    if not sha:
        return None
    c = git._git(ayar.kod_kok, "diff", "--name-only", "--relative", "-z", sha)
    if c is None:
        return None
    yh = yh_yollari(ayar)
    yollar = dict.fromkeys([*(y.replace("\\", "/") for y in c.split("\0") if y), *git.commitlenmemis(ayar.kod_kok)])
    return [y for y in yollar if not any(y == p or y.startswith(p + "/") for p in yh)]


def _kisa(liste: list[str]) -> str:
    return ", ".join(liste[:GOSTER]) + (f" … (+{len(liste) - GOSTER})" if len(liste) > GOSTER else "")


def kiyas_satirlari(ayar: Ayar, v: dict[str, Any]) -> list[tuple[str, str]]:
    """Önce / sonra kıyası (etiket, değer) satırları; `ilk` yoksa boş. Bitiş kartı ve `yh taban` çıktısı aynı satırları
    kullanır."""
    ilk = v.get("ilk") or {}
    if not ilk.get("sonuc"):
        return []
    k = kiyas(ilk, v)
    wf = wontfix(ayar, ilk, k["acik_komut"])
    st = [
        (
            "Taban",
            f"önce {str(ilk.get('zaman', ''))[:16]} → sonra {str(v.get('zaman', ''))[:16]} · "
            f"kapanan {len(k['kapanan'])} · açık {len(k['acik'])} · yeni {len(k['yeni'])}",
        )
    ]
    test = []
    for ad, d in k["komut"].items():
        p = f"{ad} {d['once']} → {d['sonra']}" + (" (komut değişti)" if d["degisti"] else "")
        test.append(p + (f" ({d['ozet']})" if ad == "test" and d["ozet"] else ""))
    st.append(("Test", " · ".join(test)))
    dosyalar = degisen_dosyalar(ayar, ilk)
    if dosyalar is None:
        st.append(("Dosya", "değişen dosyalar ölçülemedi (git ya da taban commit'i yok)"))
    else:
        kirik = list(dict.fromkeys(y for s in (ilk.get("sonuc") or {}).values() for y in s.get("dosyalar") or []))
        dokunulan = [y for y in kirik if y in dosyalar]
        ek = f" · kırık dosyalardan {len(dokunulan)} / {len(kirik)} değişti" if kirik else ""
        st.append(("Dosya", f"önceden bu yana {len(dosyalar)} dosya değişti{ek}"))
    if k["kapanan"]:
        st.append(("Kapanan", _kisa(k["kapanan"])))
    if k["acik"]:
        st.append(("Açık", _kisa(k["acik"])))
    if k["yeni"]:
        st.append(("Yeni", _kisa(k["yeni"])))
    for w in wf["kabul"]:
        st.append(("Wontfix", f"{w['sorun']} ({w['komut']}): {w['gerekce']} · bulgu açık sayılır"))
    for w in wf["red"]:
        st.append(("Red", f"{w['sorun']} ({w['komut']}) wont-fix reddedildi: {w['neden']}; bulgu açık"))
    return st


def metin(ayar: Ayar, v: dict[str, Any] | None, yazildi: dict[str, Any] | None = None, kiyasla: bool = True) -> str:
    """`kiyasla`: yeniden alınan tabanda önce / sonra bloğu. `yh yarim taban` (zincir adımı) vermez: blok adım çıktısını
    değiştirir, sonraki adımlar boşuna bayatlar; kıyas `yh taban --onay --yeniden` ve bitiş kartında (MOT-VRM-8a)."""
    st = ["# Taban (yarım proje, MOT-BAS-2c)", ""]
    if v is None:
        k = komutlar(ayar)
        if not k:
            return "\n".join([*st, "build / test komutu bulunamadı: `.yolharitasi.toml` [tarif] ile ekle."])
        st.append("Çalışacak (proje kodu çalışır; kişi onayıyla `--onay`, bir kez):")
        st += [f"- {ad}: `{komut}`" for ad, komut in k.items()]
        if etki := yan_etkiler(ayar, k):
            st += ["", "Yan etki (onaydan önce bak, F-0068):", *(f"- {x}" for x in etki)]
        return "\n".join(st)
    if not v.get("sonuc"):
        return "\n".join([*st, "build / test komutu bulunamadı: `.yolharitasi.toml` [tarif] ile ekle; taban yazılmadı."])
    if v.get("eski"):
        st.append(f"Taban zaten alınmış ({str(v.get('zaman', ''))[:16]}); çalıştırılmadı. Yeniden: `--onay --yeniden`.")
    for ad, s in v["sonuc"].items():
        if s.get("ok"):
            st.append(f"- {ad}: geçti · `{s['komut']}`")
            continue
        if s.get("eksik"):
            st.append(
                f"- {ad}: KURULUM EKSİK (önceden kırık değil) · `{s['komut']}` · {s['eksik']} · kurulum kişinin onayıyla, "
                "sonra `--onay --yeniden`"
            )
            continue
        k = s.get("kirmizi", [])
        satir = f"- {ad}: KIRIK (önceden var) · `{s['komut']}` · {s.get('ozet', '')}"
        if k:
            satir += f" · kırmızı {len(k)}: " + ", ".join(k[:GOSTER]) + (" …" if len(k) > GOSTER else "")
        if s.get("sorun"):
            satir += f" · {s['sorun']}"
        st.append(satir)
    kirik = [ad for ad, s in v["sonuc"].items() if not s.get("ok") and not s.get("eksik")]
    if kiyasla and not v.get("eski") and (kiyas_ := kiyas_satirlari(ayar, v)):
        st += ["", "## Önce / sonra (ilk tabana göre, MOT-VRM-8a)", *(f"- {e}: {d}" for e, d in kiyas_)]
        st.append("Yarım hat bittiyse bitiş kartı: `yh yarim bitis`")
    if yazildi is not None:
        st.append(f"Yazıldı: {yazildi['sorun']} sorun (engel + P0 çözüm), {yazildi['var']} zaten var")
        st += [f"- {x}" for x in yazildi["satirlar"]]
    elif kirik and any(not v["sonuc"][a].get("sorun") for a in kirik):
        st.append("Kırmızılar sorun olsun: `--uygula --dugum <ID>`.")
    from .yarim import sonraki_adim  # döngüsel içe aktarmayı önler

    st.append(f"Sıradaki: {sonraki_adim('MOT-BAS-2c')}")
    return "\n".join(st)


def calistir(ayar: Ayar, onay: bool, yeniden: bool, uygula_: bool, dugum: str | None, alan: str | None) -> str:
    if uygula_ and not dugum:
        raise YhHata("yh yarim taban --uygula: --dugum <ID> ver (sorunlar bu maddeye bağlanır)")
    v = oku(ayar)
    if not v.get("sonuc") or yeniden:
        if not onay:
            if uygula_:
                raise YhHata("taban yok: önce kişi onayıyla `yh yarim taban --onay`")
            return metin(ayar, None)
        v = al(ayar, onay, yeniden)
    else:
        v = {**v, "eski": True}
    yazildi = sorunlar_yaz(ayar, v, dugum, alan) if uygula_ and dugum else None
    return metin(ayar, v, yazildi, kiyasla=False)

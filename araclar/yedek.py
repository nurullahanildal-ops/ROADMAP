"""Yedek (P28): yol haritası, ayarlar (sırlar hariç) ve beceri listesi tarihli zip olarak `[yedek] hedefler`e alınır.

    py -3.12 araclar/yedek.py al   [--kok K] [--json]   # yedek al, hedeflere koy, saklama kuralını uygula
    py -3.12 araclar/yedek.py dene [--kok K] [--json]   # son yedeği aç, sha256 doğrula, `yh dogrula` koş, sonucu yaz

Zipin içi: harita klasörü (hafıza ve kararlar dahil; adı sır kokan dosyalar alınmaz), `.yolharitasi.toml` ve kullanıcının
`kisi.toml`'u (sır alanları satırıyla çıkarılır), `beceriler.txt` (kurulu skill adları), `SHA256SUMS` (her dosyanın
sha256'sı). Zipin yanına `<zip>.sha256` yazılır. Hedef klasör yoksa ya da yazılamıyorsa atlanır ve raporlanır; hedefte
`<hedef>/<proje>/` altına yazılır, saklama yalnız oradaki `yh-yedek-*.zip` dosyalarına dokunur: son 14 günün her günü,
son 8 haftanın her haftası, son 12 ayın her ayı için en yeni yedek kalır, öbürü silinir.

`dene` sonucu `.yolharitasi/onbellek/yedek_deneme.json`'a yazılır (`yh doktor` okur). Zamanlanmış görev için
`araclar/yedek-gorev.ps1` hazırdır; kurulmaz, kişi kendisi çalıştırır. Yalnız standart kitaplık.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import tomllib
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any

_MOTOR = Path(__file__).resolve().parents[1] / "motor"
if str(_MOTOR) not in sys.path:
    sys.path.insert(0, str(_MOTOR))

from yolharitasi.ayar import Ayar, yukle  # noqa: E402
from yolharitasi.hata import YhHata  # noqa: E402

ONEK = "yh-yedek-"
ZAMAN_BICIMI = "%Y%m%d-%H%M%S"
AD_RE = re.compile(rf"^{ONEK}(?P<proje>.+)-(?P<zaman>\d{{8}}-\d{{6}})\.zip$")
OZET_ADI = "SHA256SUMS"
BECERI_ADI = "beceriler.txt"
AYAR_ADI = ".yolharitasi.toml"
KISI_ADI = "kullanici/kisi.toml"
DENEME_ADI = "yedek_deneme.json"
SAKLAMA = {"gun": 14, "hafta": 8, "ay": 12}
ATLA_KLASOR = {".git", ".obsidian", "__pycache__", ".trash", ".yolharitasi"}

# Anahtar adı sır kokan satır alınmaz (değeri ne olursa olsun); değeri belirteç / parola biçimindeki satır da alınmaz.
SIR_ANAHTAR = re.compile(
    r"(?i)(token|secret|sifre|şifre|parola|passw|api[_-]?key|apikey|private[_-]?key|credential|cookie|ntfy|webhook"
    r"|(^|[_.-])(auth|authorization|key|pat)$)"
)
SIR_DEGER = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gh[ousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|://[^/\s:@'\"]+:[^@\s'\"]+@)"
)
SIR_DOSYA = re.compile(
    r"(?i)(^\.env(\.|$)|\.pem$|\.key$|\.p12$|\.pfx$|credentials?\.|secrets?\.|(^|[._-])tokens?\.(json|txt|env)$)"
)
ANAHTAR_SATIRI = re.compile(r"""^\s*(?:"([^"]+)"|'([^']+)'|([A-Za-z0-9_.-]+))\s*=\s*(.*)$""")


@dataclass
class Sonuc:
    zip: str = ""
    sha256: str = ""
    dosya: int = 0
    hedefler: list[str] = field(default_factory=list)
    atlanan_hedef: list[str] = field(default_factory=list)
    atlanan_dosya: list[str] = field(default_factory=list)
    silinen: list[str] = field(default_factory=list)


def sha256(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


def dosya_sha256(yol: Path) -> str:
    h = hashlib.sha256()
    with yol.open("rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


# --- sır ayıklama ----------------------------------------------------------------------------------------------------


def _cok_satir_basi(deger: str) -> str | None:
    """Değer çok satırlı bir yapı açıyorsa kapanış işareti (üç tırnak ya da `]`); yoksa None."""
    d = deger.strip()
    for uc in ('"""', "'''"):
        if d.startswith(uc):
            return uc if d.count(uc) == 1 else None
    if d.startswith("[") and d.count("[") > d.count("]"):
        return "]"
    return None


def sirsiz_toml(metin: str) -> tuple[str, list[str]]:
    """TOML metninden sır satırlarını çıkarır (çok satırlı değer bütün olarak). Döner: temiz metin, çıkarılan anahtarlar.
    Sonuç yine TOML olarak okunur ve hiçbir anahtarı sır kokmaz; değilse `YhHata` (dosya yedeğe alınmaz)."""
    cikan: list[str] = []
    satirlar = metin.splitlines(keepends=True)
    temiz: list[str] = []
    i = 0
    while i < len(satirlar):
        s = satirlar[i]
        m = ANAHTAR_SATIRI.match(s)
        if m and not s.lstrip().startswith("#"):
            anahtar = next(g for g in m.groups()[:3] if g)
            deger = m.group(4)
            kapanis = _cok_satir_basi(deger)
            son = i
            if kapanis is not None:
                while son + 1 < len(satirlar) and kapanis not in satirlar[son + 1]:
                    son += 1
                son = min(son + 1, len(satirlar) - 1)
            parca = "".join(satirlar[i : son + 1])
            if SIR_ANAHTAR.search(anahtar.split(".")[-1]) or SIR_DEGER.search(parca):
                cikan.append(anahtar)
                i = son + 1
                continue
            temiz.extend(satirlar[i : son + 1])
            i = son + 1
            continue
        if SIR_DEGER.search(s):
            cikan.append("(satır)")
        else:
            temiz.append(s)
        i += 1
    sonuc = "".join(temiz)
    try:
        belge = tomllib.loads(sonuc)
    except tomllib.TOMLDecodeError as e:
        raise YhHata(f"sırlar çıkarılınca TOML bozuldu: {e}") from e
    if kalan := [a for a in _anahtarlar(belge) if SIR_ANAHTAR.search(a.split(".")[-1])]:
        raise YhHata(f"sır anahtarı kaldı: {', '.join(kalan[:3])}")
    if SIR_DEGER.search(sonuc):
        raise YhHata("sır biçiminde değer kaldı")
    return sonuc, cikan


def _anahtarlar(belge: Any, on: str = "") -> list[str]:
    if isinstance(belge, dict):
        sonuc: list[str] = []
        for k, v in belge.items():
            ad = f"{on}.{k}" if on else str(k)
            sonuc += [ad, *_anahtarlar(v, ad)]
        return sonuc
    if isinstance(belge, list):
        return [a for v in belge for a in _anahtarlar(v, on)]
    return []


# --- içerik ------------------------------------------------------------------------------------------------------------


def _goreli(ayar: Ayar, yol: Path) -> str:
    try:
        return yol.resolve().relative_to(ayar.kok.resolve()).as_posix()
    except ValueError:
        return "harita"


def _beceriler(ayar: Ayar, ev: Path | None) -> str:
    from yolharitasi import arac_envanter

    kalem = sorted({(k.kapsam, k.ad) for k in arac_envanter.envanter(ayar.kok, ev) if k.tur == "skill"})
    return "".join(f"{kapsam}\t{ad}\n" for kapsam, ad in kalem) or "(kurulu skill yok)\n"


def _kisi_toml(ev: Path | None) -> Path:
    import os

    kok = os.environ.get("YH_EV")
    return (Path(kok) if kok else (ev or Path.home()) / ".yolharitasi") / "kisi.toml"


def icerik(ayar: Ayar, ev: Path | None = None) -> tuple[dict[str, bytes], list[str]]:
    """Zipe girecek dosyalar (zip içi yol → bayt) ve alınmayanlar (neden ile)."""
    dosyalar: dict[str, bytes] = {}
    atlanan: list[str] = []
    on = _goreli(ayar, ayar.harita)
    if ayar.harita.is_dir():
        for p in sorted(ayar.harita.rglob("*")):
            if not p.is_file() or any(parca in ATLA_KLASOR for parca in p.relative_to(ayar.harita).parts[:-1]):
                continue
            ic = str(PurePosixPath(on) / p.relative_to(ayar.harita).as_posix())
            if SIR_DOSYA.search(p.name):
                atlanan.append(f"{ic}: adı sır kokuyor")
                continue
            try:
                dosyalar[ic] = p.read_bytes()
            except OSError as e:
                atlanan.append(f"{ic}: okunamadı ({type(e).__name__})")
    for kaynak, ic in ((ayar.kok / AYAR_ADI, AYAR_ADI), (_kisi_toml(ev), KISI_ADI)):
        if not kaynak.is_file():
            continue
        try:
            temiz, _ = sirsiz_toml(kaynak.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, YhHata) as e:
            atlanan.append(f"{ic}: alınmadı ({e})"[:200])
            continue
        dosyalar[ic] = temiz.encode("utf-8")
    dosyalar[BECERI_ADI] = _beceriler(ayar, ev).encode("utf-8")
    return dosyalar, atlanan


def ozet_metni(dosyalar: dict[str, bytes]) -> str:
    return "".join(f"{sha256(v)}  {k}\n" for k, v in sorted(dosyalar.items()))


def zip_yaz(hedef: Path, dosyalar: dict[str, bytes]) -> str:
    """Zipi yazar (içinde `SHA256SUMS`), yanına `<zip>.sha256`; zipin sha256'sını döner."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_name(hedef.name + ".yaziliyor")
    with zipfile.ZipFile(gecici, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for ad, veri in sorted(dosyalar.items()):
            z.writestr(ad, veri)
        z.writestr(OZET_ADI, ozet_metni(dosyalar))
    gecici.replace(hedef)
    ozet = dosya_sha256(hedef)
    hedef.with_name(hedef.name + ".sha256").write_text(f"{ozet}  {hedef.name}\n", encoding="utf-8", newline="\n")
    return ozet


# --- hedefler ve saklama ---------------------------------------------------------------------------------------------


def proje_adi(ayar: Ayar) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", ayar.ad or ayar.kok.name).strip("-.") or "proje"


def hedefler(ayar: Ayar) -> list[Path]:
    ham = ayar.ham.get("yedek", {}).get("hedefler", [])
    if isinstance(ham, str):
        ham = [ham]
    return [Path(str(h)).expanduser() for h in ham if str(h).strip()] if isinstance(ham, list) else []


def _ulasilir(hedef: Path) -> str:
    """Boş: yazılabilir. Değilse neden. Hedefin kendisi açılmaz (takılı olmayan disk yanlış yere yazılmasın)."""
    if not hedef.is_dir():
        return "yok ya da erişilemiyor"
    try:
        with tempfile.NamedTemporaryFile(dir=hedef, prefix=".yh-yedek-yoklama-"):
            pass
    except OSError as e:
        return f"yazılamıyor ({type(e).__name__})"
    return ""


def yedek_zamani(ad: str) -> datetime | None:
    m = AD_RE.match(ad)
    if not m:
        return None
    try:
        return datetime.strptime(m.group("zaman"), ZAMAN_BICIMI)
    except ValueError:
        return None


def saklanacaklar(adlar: list[str], bugun: date, kural: dict[str, int] | None = None) -> set[str]:
    """Saklama kuralı: son `gun` günün her günü, son `hafta` ISO haftanın her haftası, son `ay` ayın her ayı için en yeni
    yedek. Adı yedek biçiminde olmayan dosya her zaman kalır (bu araç tanımadığını silmez)."""
    k = {**SAKLAMA, **(kural or {})}
    zamanlar = {a: z for a in adlar if (z := yedek_zamani(a)) is not None}
    kalan = {a for a in adlar if a not in zamanlar}
    sirali = sorted(zamanlar, key=lambda a: zamanlar[a], reverse=True)

    def en_yeni(anahtar: Any, pencere: Any) -> None:
        gorulen: set[Any] = set()
        for a in sirali:
            z = zamanlar[a].date()
            if not pencere(z):
                continue
            if (an := anahtar(z)) not in gorulen:
                gorulen.add(an)
                kalan.add(a)

    en_yeni(lambda z: z, lambda z: (bugun - z).days < k["gun"])
    hafta_bas = bugun - timedelta(days=bugun.weekday()) - timedelta(weeks=k["hafta"] - 1)
    en_yeni(lambda z: z.isocalendar()[:2], lambda z: hafta_bas <= z <= bugun)
    ay_bas = (bugun.year * 12 + bugun.month - 1) - (k["ay"] - 1)
    en_yeni(lambda z: (z.year, z.month), lambda z: ay_bas <= z.year * 12 + z.month - 1 and z <= bugun)
    return kalan


def saklama_uygula(klasor: Path, bugun: date) -> list[str]:
    """`klasor`deki yedek zipleri (ve yanlarındaki `.sha256`) kurala göre siler; silinen adları döner."""
    adlar = sorted(p.name for p in klasor.glob(f"{ONEK}*.zip") if p.is_file())
    tut = saklanacaklar(adlar, bugun)
    silinen: list[str] = []
    for ad in adlar:
        if ad in tut:
            continue
        for p in (klasor / ad, klasor / f"{ad}.sha256"):
            p.unlink(missing_ok=True)
        silinen.append(ad)
    return silinen


def al(ayar: Ayar, simdi: datetime | None = None, ev: Path | None = None) -> Sonuc:
    """Yedeği alır, erişilebilen her hedefe yazar, saklamayı uygular. Hiç hedef yoksa ya da hiçbirine yazılamadıysa
    `YhHata` (atlanan hedefler iletide)."""
    simdi = simdi or datetime.now()
    tum = hedefler(ayar)
    if not tum:
        raise YhHata("yedek: hedef yok; .yolharitasi.toml [yedek] hedefler = [\"D:/Yedek\"]")
    dosyalar, atlanan = icerik(ayar, ev)
    ad = f"{ONEK}{proje_adi(ayar)}-{simdi.strftime(ZAMAN_BICIMI)}.zip"
    s = Sonuc(zip=ad, dosya=len(dosyalar), atlanan_dosya=atlanan)
    for h in tum:
        if neden := _ulasilir(h):
            s.atlanan_hedef.append(f"{h}: {neden}")
            continue
        klasor = h / proje_adi(ayar)
        try:
            s.sha256 = zip_yaz(klasor / ad, dosyalar)
        except OSError as e:
            s.atlanan_hedef.append(f"{h}: yazılamadı ({type(e).__name__})")
            continue
        s.hedefler.append(str(klasor / ad))
        s.silinen += [str(klasor / x) for x in saklama_uygula(klasor, simdi.date())]
    if not s.hedefler:
        raise YhHata("yedek: hiçbir hedefe yazılamadı: " + "; ".join(s.atlanan_hedef))
    return s


# --- deneme ------------------------------------------------------------------------------------------------------------


def son_yedek(ayar: Ayar) -> Path | None:
    """Erişilebilen hedeflerdeki en yeni yedek (ad zamanına göre)."""
    adaylar = [
        p
        for h in hedefler(ayar)
        if (h / proje_adi(ayar)).is_dir()
        for p in (h / proje_adi(ayar)).glob(f"{ONEK}*.zip")
        if yedek_zamani(p.name) is not None
    ]
    return max(adaylar, key=lambda p: (yedek_zamani(p.name), str(p)), default=None)


def _ozet_oku(metin: str) -> dict[str, str]:
    sonuc: dict[str, str] = {}
    for s in metin.splitlines():
        parca = s.split("  ", 1)
        if len(parca) == 2 and re.fullmatch(r"[0-9a-f]{64}", parca[0]):
            sonuc[parca[1]] = parca[0]
    return sonuc


def dogrula_zip(yol: Path) -> dict[str, Any]:
    """Zipin kendi sha256'sı (`.sha256` dosyası) ve içindeki her dosya (`SHA256SUMS`). Döner: bozuk / eksik / fazla
    listeleri ve `zip_sha256` (eşleşti mi; yan dosya yoksa None)."""
    sonuc: dict[str, Any] = {"zip_sha256": None, "bozuk": [], "eksik": [], "fazla": [], "hata": ""}
    yan = yol.with_name(yol.name + ".sha256")
    if yan.is_file():
        beklenen = yan.read_text(encoding="utf-8").split()[:1]
        sonuc["zip_sha256"] = bool(beklenen) and beklenen[0] == dosya_sha256(yol)
    try:
        with zipfile.ZipFile(yol) as z:
            adlar = set(z.namelist())
            ozet_veri = _oku(z, OZET_ADI) if OZET_ADI in adlar else None
            if ozet_veri is None:
                sonuc["hata"] = f"{OZET_ADI} yok ya da okunamadı"
                return sonuc
            ozet = _ozet_oku(ozet_veri.decode("utf-8", errors="replace"))
            for ad, beklenen_sha in sorted(ozet.items()):
                if ad not in adlar:
                    sonuc["eksik"].append(ad)
                elif (veri := _oku(z, ad)) is None or sha256(veri) != beklenen_sha:
                    sonuc["bozuk"].append(ad)
            sonuc["fazla"] = sorted(adlar - set(ozet) - {OZET_ADI})
    except (zipfile.BadZipFile, OSError) as e:
        sonuc["hata"] = f"zip açılamadı: {type(e).__name__}"
    return sonuc


def _oku(z: zipfile.ZipFile, ad: str) -> bytes | None:
    """Zip içindeki dosya; CRC / sıkıştırma bozuksa None (bozuk dosya denemeyi düşürmez, listeye girer)."""
    try:
        return z.read(ad)
    except Exception:  # noqa: BLE001 — BadZipFile (CRC), zlib.error, EOFError: hepsi "bozuk" demek
        return None


def _denetle(kok: Path) -> dict[str, Any]:
    """Açılan kopyada `yh dogrula`: hata / uyarı sayısı ve ilk üç bulgu."""
    from yolharitasi.dogrula import dogrula

    try:
        bulgular = dogrula(yukle(kok))
    except Exception as e:  # noqa: BLE001 — açılan kopya yüklenemiyorsa bu da deneme sonucudur
        return {"hata": 1, "uyari": 0, "ilk": [f"yüklenemedi: {type(e).__name__}: {e}"[:200]]}
    hata = sum(1 for b in bulgular if b.seviye == "hata")
    return {"hata": hata, "uyari": len(bulgular) - hata, "ilk": [str(b)[:200] for b in bulgular[:3]]}


def dene(ayar: Ayar, simdi: datetime | None = None) -> dict[str, Any]:
    """Son yedeği geçici klasöre açar, sha256'ları doğrular, açılan kopyada `yh dogrula` koşar; sonucu
    `<onbellek>/yedek_deneme.json`'a yazar ve döner. `sonuc`: `gecti` | `kaldi` (`neden` ile)."""
    from yolharitasi.katman import onbellek_dizini

    simdi = simdi or datetime.now()
    kayit: dict[str, Any] = {"zaman": simdi.astimezone().isoformat(timespec="seconds"), "yedek": "", "sonuc": "kaldi"}
    yol = son_yedek(ayar)
    if yol is None:
        kayit["neden"] = "erişilebilen hedefte yedek yok"
    else:
        kayit["yedek"] = str(yol)
        kayit["yedek_zamani"] = yedek_zamani(yol.name).isoformat(timespec="seconds")  # type: ignore[union-attr]
        d = dogrula_zip(yol)
        kayit["sha256"] = d
        if d["hata"] or d["bozuk"] or d["eksik"] or d["zip_sha256"] is False:
            kayit["neden"] = d["hata"] or "sha256 tutmadı: " + ", ".join((d["bozuk"] + d["eksik"])[:5] or [yol.name])
        else:
            with tempfile.TemporaryDirectory(prefix="yh-yedek-deneme-") as g:
                with zipfile.ZipFile(yol) as z:
                    z.extractall(g)
                kayit["denetim"] = _denetle(Path(g))
            if kayit["denetim"]["hata"]:
                kayit["neden"] = f"açılan kopyada yh dogrula {kayit['denetim']['hata']} hata verdi"
            else:
                kayit["sonuc"] = "gecti"
    hedef = onbellek_dizini(ayar) / DENEME_ADI
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(json.dumps(kayit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return kayit


# --- komut -------------------------------------------------------------------------------------------------------------


def _al_metni(s: Sonuc) -> str:
    st = [f"yedek: {s.zip} · {s.dosya} dosya · sha256 {s.sha256[:12]}…"]
    st += [f"  yazıldı: {h}" for h in s.hedefler]
    st += [f"  atlanan hedef: {h}" for h in s.atlanan_hedef]
    st += [f"  alınmayan dosya: {d}" for d in s.atlanan_dosya]
    if s.silinen:
        st.append(f"  saklama: {len(s.silinen)} eski yedek silindi")
    return "\n".join(st)


def _dene_metni(k: dict[str, Any]) -> str:
    if k["sonuc"] == "gecti":
        d = k["denetim"]
        return f"yedek denemesi geçti: {Path(k['yedek']).name} · sha256 tuttu · yh dogrula {d['hata']} hata, {d['uyari']} uyarı"
    return f"yedek denemesi kaldı: {k.get('neden', '-')}" + (f" ({Path(k['yedek']).name})" if k["yedek"] else "")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="araclar/yedek.py", description="yol haritası yedeği (P28)")
    p.add_argument("eylem", choices=("al", "dene"))
    p.add_argument("--kok", type=Path, default=None, help="proje kökü (yoksa bulunulan yerden)")
    p.add_argument("--json", action="store_true", help="makine okur biçim")
    a = p.parse_args(argv)
    try:
        ayar = yukle(a.kok)
        if a.eylem == "al":
            s = al(ayar)
            print(json.dumps(asdict(s), ensure_ascii=False) if a.json else _al_metni(s))
            return 0
        k = dene(ayar)
        print(json.dumps(k, ensure_ascii=False) if a.json else _dene_metni(k))
        return 0 if k["sonuc"] == "gecti" else 1
    except YhHata as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

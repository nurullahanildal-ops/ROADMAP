"""yh'yi kullanıcı düzeyine kur (VS Code'da /plugin yok): komutlar (yh, yh-fikir, yh-kos, …), skill'ler, kancalar.

Var olan dosyanın üstüne yazmaz, atlar; eski (depodakinden farklı) dosyayı güncellemeyi ve depoda olmayan
yh dosyasını kaldırmayı sorar (sor yoksa yalnız bildirir). Kancalar yalnız eksikse eklenir.

Kurulum kaydı `~/.claude/yh-kurulum.json`: kurulumun yazdığı dosyalar ve klasörler, kurulumdan önceki settings.json,
sürüm ve biçim. `--kaldir` bu kayda bakarak yalnız yh'nin eklediğini siler; kullanıcı klasörü kurulum öncesine döner.
`--guncelle`: eski dosyaları sormadan yeniler, depoda olmayanları siler; biçim yükseldiyse `yh goc` yolunu söyler.
"""

import argparse
import json
import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

DEPO = Path(__file__).resolve().parent
KAYIT = "yh-kurulum.json"
KANCA = "/hooks/yh_kanca.py"
YAZMA_ESLESME = "Edit|Write|NotebookEdit"
SAGLAYICILAR = ("codex", "gemini", "opencode")

_SAGLAYICI_ADAPTOR = {"codex": "codex", "gemini": "antigravity", "opencode": "opencode"}
_SAGLAYICI_SORU = {
    "codex": "yapılandırılmış soru turu",
    "gemini": "ask_question",
    "opencode": "numaralı soru listesi",
}


def yazma_kancasi_var(ayar: dict[str, Any]) -> bool:
    """settings.json'da yh yazma kancası (PreToolUse) kayıtlı mı; başlatıcıdan bağımsız."""
    grup = ayar.get("hooks", {}).get("PreToolUse", [])
    return any(
        str(h.get("command", "")).endswith(f'{KANCA[1:]}" yazma')
        for g in grup if isinstance(g, dict)
        for h in g.get("hooks", []) if isinstance(h, dict)
    )


def baslatici(windows: bool | None = None, py_var: bool | None = None) -> str:
    """Python başlatıcısı (3.11+): Windows'ta `py -3` (yoksa `python`), Linux / macOS'ta `python3`.

    Windows'taki `python3` çoğu makinede Mağaza yönlendiricisidir; bu yüzden orada seçilmez.
    """
    windows = os.name == "nt" if windows is None else windows
    if not windows:
        return "python3"
    py_var = shutil.which("py") is not None if py_var is None else py_var
    return "py -3" if py_var else "python"


def yh_komutu(depo: Path = DEPO, py: str | None = None) -> str:
    return f"{py or baslatici()} {depo.as_posix()}/yh.py"


YH = yh_komutu()
# skills/*/SKILL.md içindeki yer tutucu (kurulumda gerçek komutla değişir)
YER_TUTUCU = "`python3 <bu skill'in iki üst klasörü>/yh.py"
WINDOWS_NOTU = " (Windows: `py -3`)"


def surum_bicim(depo: Path = DEPO) -> tuple[str, int]:
    """Motorun sürümü ve biçimi (`motor/yolharitasi/__init__.py`; içe aktarmadan okunur)."""
    metin = (depo / "motor" / "yolharitasi" / "__init__.py").read_text(encoding="utf-8")
    s = re.search(r'(?m)^__version__\s*=\s*"([^"]+)"', metin)
    b = re.search(r"(?m)^BICIM\s*=\s*(\d+)", metin)
    return (s.group(1) if s else "?"), (int(b.group(1)) if b else 0)


def kayit_oku(cl: Path) -> dict[str, Any] | None:
    yol = cl / KAYIT
    if not yol.is_file():
        return None
    try:
        d = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def yaz(hedef: Path, metin: str) -> bool:
    if hedef.exists():
        print("var, atlandı:", hedef)
        return False
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, encoding="utf-8", newline="\n")
    print("yazıldı:", hedef)
    return True


def uyarla(metin: str, yh: str = YH) -> str:
    for son in (" <komut>`", " …`"):
        metin = metin.replace(f"{YER_TUTUCU}{son}{WINDOWS_NOTU}", f"`{yh}{son}").replace(f"{YER_TUTUCU}{son}", f"`{yh}{son}")
    return metin


def beklenen(depo: Path = DEPO, py: str | None = None) -> dict[str, str]:
    """Kurulu olması gereken dosyalar: `~/.claude`a göre göreli yol (posix) -> uyarlanmış metin."""
    yh = yh_komutu(depo, py)
    sonuc: dict[str, str] = {}
    for ad in ("yh", "yh-kur"):
        kaynak = depo / "skills" / ad
        for p in sorted(kaynak.rglob("*.md")):
            sonuc[f"skills/{ad}/{p.relative_to(kaynak).as_posix()}"] = uyarla(p.read_text(encoding="utf-8"), yh)
    for p in sorted((depo / "commands").glob("yh*.md")):
        sonuc[f"commands/{p.name}"] = p.read_text(encoding="utf-8").replace(
            "`yh` skill'ini izle", f"`yh` skill'ini izle (komut: `{yh}`)"
        )
    denetci = depo / ".claude" / "agents" / "yh-denetci.md"  # MOT-DVR-17a: salt okuma denetçi her projede
    if denetci.is_file():
        sonuc["agents/yh-denetci.md"] = denetci.read_text(encoding="utf-8")
    return sonuc


def durum(
    depo: Path = DEPO, cl: Path | None = None, py: str | None = None
) -> tuple[list[Path], list[Path], list[Path]]:
    """Kurulu kopyayı depoyla karşılaştırır: (eksik, eski, fazla). Hiçbir şey yazmaz."""
    cl = cl or Path.home() / ".claude"
    bek = beklenen(depo, py)
    eksik: list[Path] = []
    eski: list[Path] = []
    for rel, metin in bek.items():
        hedef = cl / rel
        if not hedef.is_file():
            eksik.append(hedef)
        elif hedef.read_text(encoding="utf-8").splitlines() != metin.splitlines():
            eski.append(hedef)
    fazla = [p for p in sorted((cl / "commands").glob("yh*.md")) if f"commands/{p.name}" not in bek]
    for ad in ("yh", "yh-kur"):
        kok = cl / "skills" / ad
        fazla += [p for p in sorted(kok.rglob("*")) if p.is_file() and p.relative_to(cl).as_posix() not in bek]
    return eksik, eski, fazla


def kurulu_uyarisi(depo: Path = DEPO, cl: Path | None = None) -> str | None:
    """`yh saglik` için tek satır: kurulu kopya eski / eksik / fazlaysa. Hiç kurulmamışsa sessiz."""
    cl = cl or Path.home() / ".claude"
    if not ((cl / "commands" / "yh.md").is_file() or (cl / "skills" / "yh").is_dir()):
        return None
    eksik, eski, fazla = durum(depo, cl)
    if not (eksik or eski or fazla):
        return None
    return (
        f"kurulu yh kopyası güncel değil ({cl}): {len(eksik)} eksik, {len(eski)} eski, {len(fazla)} fazla "
        f"({baslatici()} {depo.as_posix()}/kur_kullanici.py --guncelle)"
    )


def hesap_uyarilari(depo: Path = DEPO, hesaplar: list[Path] | None = None) -> list[str]:
    """MOT-HRT-36a: her hesapta (`CLAUDE_CONFIG_DIR`) yh komutu, skill ve kancalar kurulu mu; eksik / eski hesap için satır.
    `hesaplar` boşsa girişli tüm `~/.claude*` hesapları. Hiçbir şey yazmaz."""
    if hesaplar is None:
        hesaplar = sorted(p.parent for p in Path.home().glob(".claude*/.credentials.json"))
    sonuc: list[str] = []
    for cl in hesaplar:
        if not (cl / "commands" / "yh.md").is_file() and not (cl / "skills" / "yh").is_dir():
            sonuc.append(f"hesapta yh kurulu değil ({cl}): {baslatici()} {depo.as_posix()}/kur_kullanici.py --hesap {cl}")
            continue
        eksik, eski, _ = durum(depo, cl)
        ayar = cl / "settings.json"
        yazmasiz = False
        try:
            metin = ayar.read_text(encoding="utf-8")
            kancasiz = KANCA not in metin
            yazmasiz = not kancasiz and not yazma_kancasi_var(json.loads(metin))
        except (OSError, ValueError):
            kancasiz = True
        if eksik or eski or kancasiz or yazmasiz:
            sonuc.append(
                f"hesapta yh eksik / eski ({cl}): {len(eksik)} eksik, {len(eski)} eski"
                + (", kanca yok" if kancasiz else "")
                + (", yazma kancası yok" if yazmasiz else "")
                + f" ({baslatici()} {depo.as_posix()}/kur_kullanici.py --hesap {cl} --guncelle)"
            )
    return sonuc


def _yeni_kayit(cl: Path) -> dict[str, Any]:
    """İlk kurulumdan önceki hâl. Kayıtsız eski bir kurulum varsa `onceki_kurulum`: kaldırma o zaman tam yapılır."""
    ayar = cl / "settings.json"
    onceki = (cl / "commands" / "yh.md").is_file() or (cl / "skills" / "yh").is_dir()
    return {
        "onceki_kurulum": onceki,
        "ayar_vardi": ayar.is_file(),
        "ayar_onceki": ayar.read_bytes().decode("utf-8") if ayar.is_file() and not onceki else None,
        "dosyalar": [],
        "dizinler": [],
    }


def kur(
    depo: Path = DEPO,
    cl: Path | None = None,
    kancalar: bool = True,
    sor: Callable[[str], bool] | None = None,
    py: str | None = None,
) -> list[Path]:
    cl = cl or Path.home() / ".claude"
    py = py or baslatici()
    yh = yh_komutu(depo, py)
    yazilan: list[Path] = []
    bek = beklenen(depo, py)
    surum, bicim = surum_bicim(depo)
    kayit = kayit_oku(cl)
    if kayit is None:
        kayit = _yeni_kayit(cl)
    else:
        if kayit.get("surum") != surum:
            print(f"sürüm: {kayit.get('surum')} -> {surum}")
        if int(kayit.get("bicim", bicim)) < bicim:
            print(f"biçim {kayit.get('bicim')} -> {bicim}: her projede önce `{yh} goc`, sonra `{yh} goc --uygula`")
    dosyalar: set[str] = set(kayit.get("dosyalar", []))
    dizinler: list[str] = list(kayit.get("dizinler", []))
    # kurulumun yaratacağı klasörler (kaldırırken boşsa silinir); kullanıcının var olan klasörü sayılmaz
    for rel in bek:
        for ust in reversed((cl / rel).parents):
            if (ust == cl or cl in ust.parents) and not ust.exists():
                r = "." if ust == cl else ust.relative_to(cl).as_posix()
                if r not in dizinler:
                    dizinler.append(r)
    if kancalar and not cl.exists() and "." not in dizinler:
        dizinler.append(".")
    for rel, metin in bek.items():
        if yaz(cl / rel, metin):
            yazilan.append(cl / rel)
            dosyalar.add(rel)
    _, eski, fazla = durum(depo, cl, py)
    if eski:
        print("ESKİ komut / skill (depodakinden farklı):")
        for h in eski:
            print("  -", h)
            if sor is not None and sor(f"Eski: {h} depodakiyle güncellensin mi?"):
                h.write_text(bek[h.relative_to(cl).as_posix()], encoding="utf-8", newline="\n")
                print("güncellendi:", h)
                yazilan.append(h)
        if sor is None:
            print("(üstüne yazılmadı; güncellemek için kur_kullanici.py --guncelle)")
    if fazla:
        print("FAZLA (depoda yok):")
        for h in fazla:
            print("  -", h)
            if sor is not None and sor(f"Depoda yok: {h} kaldırılsın mı?"):
                h.unlink()
                dosyalar.discard(h.relative_to(cl).as_posix())
                print("kaldırıldı:", h)
    if kancalar:
        ayar = cl / "settings.json"
        d = json.loads(ayar.read_text(encoding="utf-8")) if ayar.is_file() else {}
        if tasinan := yol_cevir(d, depo, yh):
            print(f"başka depo yolundaki {tasinan} yh kancası bu depoya çevrildi")
        hooks = d.setdefault("hooks", {})
        olaylar = (
            ("SessionStart", "baslangic"),
            ("Stop", "bitis"),
            ("SessionEnd", "kapanis"),
            ("UserPromptSubmit", "istek"),
        )
        for olay, arg in olaylar:
            hedef = f'"{depo.as_posix()}/hooks/yh_kanca.py" {arg}'
            komut = f"{py} {hedef}"
            liste = hooks.setdefault(olay, [])
            # başka başlatıcıyla (ör. eski `py -3.12`) kurulmuş aynı kanca da sayılır: ikinci kez eklenmez
            if any(str(h.get("command", "")).endswith(hedef) for g in liste for h in g.get("hooks", [])):
                continue
            liste.append({"hooks": [{"type": "command", "command": komut, "timeout": 20}]})
        # MOT-KOS-50b (K-0141): paylaşılan ağacı geri alan git komutu (stash, checkout --, restore, reset --hard) reddedilir
        for olay, arg, eslesme in (
            ("PreToolUse", "git", "Bash|PowerShell"),
            ("PreToolUse", "duraklat", "*"),  # MOT-HRT-37b: duraklatılmış madde varken yh ara dışı reddedilir
            ("PostToolUse", "duraklat_sonra", "Bash|PowerShell"),
            ("PostToolUse", "okuma", "Read|Grep|Bash"),  # EKO-IDX-13: okuma günlüğü (hooks.json ile aynı)
        ):
            hedef = f'"{depo.as_posix()}/hooks/yh_kanca.py" {arg}'
            liste = hooks.setdefault(olay, [])
            if any(str(h.get("command", "")).endswith(hedef) for g in liste for h in g.get("hooks", [])):
                continue
            liste.append({"matcher": eslesme, "hooks": [{"type": "command", "command": f"{py} {hedef}", "timeout": 20}]})
        # MOT-VRM-4c (R-11): yazma kancası önerilir; yalnız kişi onaylarsa yazılır, varsa ikinci kez eklenmez
        if yazma_kancasi_var(d):
            pass
        elif sor is not None and sor(
            "Yazma kancası eksik: gece zinciri başka yerde sürerken bu sohbetin aynı ağaca yazması engellensin mi? (Edit/Write)"
        ):
            hedef = f'"{depo.as_posix()}/hooks/yh_kanca.py" yazma'
            hooks.setdefault("PreToolUse", []).append(
                {"matcher": YAZMA_ESLESME, "hooks": [{"type": "command", "command": f"{py} {hedef}", "timeout": 20}]}
            )
            print("yazma kancası eklendi")
        else:
            print("yazma kancası eklenmedi (sorulmadı ya da hayır)")
        if "statusLine" in d:
            print("statusLine var, dokunulmadı (yh durum satırı için elle: yh durum-satiri komutunu çağır)")
        elif sor is not None and sor("Claude Code durum satırına yh kos canlı durumu eklensin mi? (statusLine)"):
            d["statusLine"] = {"type": "command", "command": f"{yh} durum-satiri"}
            print("statusLine eklendi")
        else:
            print("statusLine eklenmedi (sorulmadı ya da hayır)")
        ayar.parent.mkdir(parents=True, exist_ok=True)
        ayar.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("kancalar:", {k: len(v) for k, v in hooks.items()})
    kayit.update(surum=surum, bicim=bicim, depo=depo.as_posix(), dosyalar=sorted(dosyalar), dizinler=dizinler)
    cl.mkdir(parents=True, exist_ok=True)
    (cl / KAYIT).write_text(json.dumps(kayit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return yazilan


def _yh_kancasi_mi(h: Any) -> bool:
    return isinstance(h, dict) and KANCA in str(h.get("command", ""))


_KANCA_YOLU = re.compile(r'"([^"]*)' + re.escape(KANCA) + '"')


def yol_cevir(d: dict[str, Any], depo: Path, yh: str) -> int:
    """Başka depo yolunu gösteren yh kancalarını ve yh durum satırını bu depoya çevirir; çevirince aynı olayda iki kez
    duran kancayı bir kez bırakır. 2026-12-11: depo taşındı, eski kopyadan kurulum eski yolu geri ekledi, yeni kurulum
    onu silmedi; her olayda iki kopya da çalıştı, eski klasöre yazıldı. Döner: çevrilen kanca sayısı."""
    hedef = depo.as_posix()
    sayi = 0
    hooks = d.get("hooks")
    if isinstance(hooks, dict):
        for olay, liste in list(hooks.items()):
            if not isinstance(liste, list):
                continue
            gorulen: set[str] = set()
            yeni = []
            for g in liste:
                if not (isinstance(g, dict) and isinstance(g.get("hooks"), list)):
                    yeni.append(g)
                    continue
                kalan = []
                for h in g["hooks"]:
                    if _yh_kancasi_mi(h):
                        k = str(h["command"])
                        m = _KANCA_YOLU.search(k)
                        if m and m.group(1) != hedef:
                            k = k[: m.start(1)] + hedef + k[m.end(1) :]
                            h = {**h, "command": k}
                            sayi += 1
                        anahtar = (g.get("matcher"), k[m.start() :] if m else k)
                        if str(anahtar) in gorulen:
                            continue
                        gorulen.add(str(anahtar))
                    kalan.append(h)
                if kalan:
                    yeni.append({**g, "hooks": kalan})
            hooks[olay] = yeni
    if _yh_durum_satiri_mi(d) and hedef not in str(d["statusLine"].get("command", "")):
        d["statusLine"] = {**d["statusLine"], "command": f"{yh} durum-satiri"}
    return sayi


def _yh_durum_satiri_mi(d: dict[str, Any]) -> bool:
    s = d.get("statusLine")
    k = str(s.get("command", "")) if isinstance(s, dict) else ""
    return k.endswith(" durum-satiri") and "yh.py" in k


def ayar_temizle(d: dict[str, Any]) -> dict[str, Any]:
    """settings.json'dan yh kancalarını ve yh durum satırını çıkarır; boşalan grup / olay / `hooks` da gider."""
    hooks = d.get("hooks")
    if isinstance(hooks, dict):
        for olay in list(hooks):
            liste = hooks[olay]
            if not isinstance(liste, list):
                continue
            yeni = []
            for g in liste:
                if isinstance(g, dict) and isinstance(g.get("hooks"), list) and any(map(_yh_kancasi_mi, g["hooks"])):
                    g = {**g, "hooks": [h for h in g["hooks"] if not _yh_kancasi_mi(h)]}
                    if not g["hooks"]:
                        continue
                yeni.append(g)
            if yeni:
                hooks[olay] = yeni
            else:
                del hooks[olay]
        if not hooks:
            del d["hooks"]
    if _yh_durum_satiri_mi(d):
        del d["statusLine"]
    return d


def kaldir(depo: Path = DEPO, cl: Path | None = None) -> list[Path]:
    """yh'yi kullanıcı düzeyinden kaldırır; silinen dosyaları döndürür.

    Kurulum kaydı varsa yalnız kurulumun yazdığı dosyaları ve yarattığı (boş kalan) klasörleri siler, settings.json'u
    (arada başka değişiklik yoksa) kurulum öncesindeki metnine bayt bayt döndürür; kurulum yaratmışsa siler.
    Kayıt yoksa (kayıttan önceki kurulum) bütün yh dosyalarını, kancalarını ve yh durum satırını siler.
    """
    cl = cl or Path.home() / ".claude"
    kayit = kayit_oku(cl)
    tam = kayit is None or bool(kayit.get("onceki_kurulum"))
    kayitli: set[str] = set((kayit or {}).get("dosyalar", []))
    adaylar = set(beklenen(depo)) | kayitli
    if tam:
        adaylar |= {p.relative_to(cl).as_posix() for p in durum(depo, cl)[2]}
    silinen: list[Path] = []
    for rel in sorted(adaylar):
        h = cl / rel
        if not h.is_file():
            continue
        if not tam and rel not in kayitli:
            print("kurulumdan önce vardı, bırakıldı:", h)
            continue
        h.unlink()
        silinen.append(h)
        print("silindi:", h)
    ayar = cl / "settings.json"
    if ayar.is_file():
        metin = ayar.read_bytes().decode("utf-8")
        d = ayar_temizle(json.loads(metin))
        onceki = None if kayit is None or tam else kayit.get("ayar_onceki")
        if kayit is not None and not tam and not kayit.get("ayar_vardi") and d == {}:
            ayar.unlink()
            print("settings.json silindi (kurulum yaratmıştı)")
        elif isinstance(onceki, str) and json.loads(onceki) == d:
            if metin != onceki:
                ayar.write_text(onceki, encoding="utf-8", newline="")
            print("settings.json kurulum öncesine döndü")
        elif d != json.loads(metin):
            ayar.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("settings.json: yh kancaları ve durum satırı çıkarıldı")
    (cl / KAYIT).unlink(missing_ok=True)
    budanacak = [] if tam else [cl / r for r in (kayit or {}).get("dizinler", [])]
    for ad in ("yh", "yh-kur"):
        kok = cl / "skills" / ad
        if kok.is_dir():
            budanacak += [p for p in kok.rglob("*") if p.is_dir()] + [kok]
    for dz in sorted(set(budanacak), key=lambda p: len(p.parts), reverse=True):
        if dz.is_dir() and not any(dz.iterdir()):
            dz.rmdir()
    return silinen


def _adaptor_modulu(depo: Path = DEPO) -> Any:
    """Depodaki `motor/yolharitasi/adaptor.py` modülünü tek kaynak olarak yükler."""
    motor_kok = str(depo / "motor")
    if motor_kok not in sys.path:
        sys.path.insert(0, motor_kok)
    from yolharitasi import adaptor

    return adaptor


def _govde_ayir(metin: str) -> tuple[dict[str, str], str]:
    """Ön YAML bloğunu (`--- ... ---`) ve gövdeyi ayırır."""
    satirlar = metin.splitlines()
    if not satirlar or satirlar[0].strip() != "---":
        return {}, metin.strip()
    meta: dict[str, str] = {}
    son = 0
    for i in range(1, len(satirlar)):
        if satirlar[i].strip() == "---":
            son = i
            break
        if ":" in satirlar[i]:
            k, v = satirlar[i].split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    if son == 0:
        return {}, metin.strip()
    return meta, "\n".join(satirlar[son + 1 :]).strip()


def _yaml_metin(deger: str) -> str:
    return json.dumps(deger, ensure_ascii=False)


def _toml_coklu(deger: str) -> str:
    kacis = deger.replace("\\", "\\\\").replace('"""', '""\\"')
    return f'"""\n{kacis}\n"""'


def _claude_temizle(metin: str, saglayici: str, yh: str) -> str:
    """Kanonik komut / skill metninden Claude-özel primitifleri sağlayıcı eşdeğerine çevirir."""
    soru = _SAGLAYICI_SORU[saglayici]
    metin = uyarla(metin, yh)
    metin = metin.replace("`yh` skill'ini izle", f"`yh` skill'ini izle (komut: `{yh}`)")
    for eski, yeni in (
        ("`EnterPlanMode`", "salt-okuma plan incelemesi"),
        ("`ExitPlanMode`", "açık kullanıcı onayı"),
        ("EnterPlanMode", "salt-okuma plan incelemesi"),
        ("ExitPlanMode", "açık kullanıcı onayı"),
        ("AskUserQuestion", soru),
    ):
        metin = metin.replace(eski, yeni)
    return metin


def _saglayici_baslik(saglayici: str, akis: str, depo: Path, yh: str) -> tuple[str, str]:
    """(aciklama, saglayici_adaptor_blogu) üretir."""
    adaptor = _adaptor_modulu(depo)
    profil_adi = _SAGLAYICI_ADAPTOR[saglayici]
    p = adaptor.SAGLAYICILAR[profil_adi]
    bul = next(x for x in adaptor.AKISLAR if x[0] == akis)
    ad, ozet, kaynak, cli_uc = bul
    yedek_py = f"python {depo.as_posix()}/yh.py"
    blok = "\n".join(
        [
            f"# /{ad} — {p.ad}",
            "",
            f"- **CLI komutu:** `{yh}` (Windows sandbox içinde `py -3` çalışmazsa `{yedek_py}` kullan).",
            f"- **Öncelikli uçlar:** `{cli_uc}`.",
            f"- **Tek kaynak:** `{(depo / kaynak).as_posix()}` + `{(depo / 'skills/yh/SKILL.md').as_posix()}`.",
            f"- **Plan ve onay:** {p.plan_araci}",
            f"- **Soru turu:** {p.soru_araci}",
            f"- **Alt ajan:** {p.alt_ajan}",
            f"- **Yönlendirme:** {p.katman_notu} Yıkıcı git/silme/push işlemleri onaysız çalışmaz.",
        ]
    )
    return f"/{ad} — {ozet}", blok


def saglayici_hedef(saglayici: str, ev: Path | None = None) -> Path:
    """Sağlayıcının kullanıcı düzeyindeki kök dizini."""
    if saglayici not in SAGLAYICILAR:
        raise ValueError(f"bilinmeyen sağlayıcı: {saglayici}")
    ev = ev or Path.home()
    if saglayici == "codex":
        return ev / ".codex"
    if saglayici == "gemini":
        return ev / ".gemini"
    return ev / ".config" / "opencode"


def _skill_dosyalari(
    saglayici: str, depo: Path, yh: str, kok_onek: str
) -> dict[str, str]:
    """8 `/yh*` akışı için `<kok_onek>/<akis>/SKILL.md` ve `yh/reference/**/*.md` haritası."""
    adaptor = _adaptor_modulu(depo)
    sonuc: dict[str, str] = {}
    # yh referans belgeleri (tüm akışların başvuru kaynağı)
    ref_kok = depo / "skills" / "yh" / "reference"
    if ref_kok.is_dir():
        for p in sorted(ref_kok.rglob("*.md")):
            rel = p.relative_to(depo / "skills" / "yh").as_posix()
            sonuc[f"{kok_onek}/yh/{rel}"] = _claude_temizle(p.read_text(encoding="utf-8"), saglayici, yh)

    yh_skill_govde = _claude_temizle(
        _govde_ayir((depo / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8"))[1],
        saglayici,
        yh,
    )
    for akis, _, kaynak, _ in adaptor.AKISLAR:
        aciklama, blok = _saglayici_baslik(saglayici, akis, depo, yh)
        ham = (depo / kaynak).read_text(encoding="utf-8")
        _, govde = _govde_ayir(ham)
        govde = _claude_temizle(govde, saglayici, yh).replace("$ARGUMENTS", "<kullanıcı girdisi>")
        parcalar = [
            "---",
            f"name: {akis}",
            f"description: {_yaml_metin(aciklama)}",
            "---",
            "",
            blok,
            "",
            govde,
        ]
        if akis == "yh":
            parcalar += ["", "---", "", yh_skill_govde]
        sonuc[f"{kok_onek}/{akis}/SKILL.md"] = "\n".join(parcalar).rstrip() + "\n"
    return sonuc


def _md_komut_dosyalari(
    saglayici: str, depo: Path, yh: str, kok_onek: str
) -> dict[str, str]:
    """8 `/yh*` akışı için Markdown slash komutları (`$ARGUMENTS` korur; Codex prompts + OpenCode commands)."""
    adaptor = _adaptor_modulu(depo)
    sonuc: dict[str, str] = {}
    for akis, _, kaynak, _ in adaptor.AKISLAR:
        aciklama, blok = _saglayici_baslik(saglayici, akis, depo, yh)
        meta, govde = _govde_ayir((depo / kaynak).read_text(encoding="utf-8"))
        govde = _claude_temizle(govde, saglayici, yh)
        if "$ARGUMENTS" not in govde:
            govde = "Girdi: `$ARGUMENTS`\n\n" + govde
        on = ["---", f"description: {_yaml_metin(aciklama)}"]
        if hint := meta.get("argument-hint"):
            on.append(f"argument-hint: {_yaml_metin(hint)}")
        on.append("---")
        sonuc[f"{kok_onek}/{akis}.md"] = "\n".join([*on, "", blok, "", govde]).rstrip() + "\n"
    return sonuc


def _gemini_toml_komut_dosyalari(depo: Path, yh: str) -> dict[str, str]:
    """8 `/yh*` akışı için Gemini CLI `.toml` slash komutları (`{{args}}` yer tutuculu)."""
    adaptor = _adaptor_modulu(depo)
    sonuc: dict[str, str] = {}
    for akis, _, kaynak, _ in adaptor.AKISLAR:
        aciklama, blok = _saglayici_baslik("gemini", akis, depo, yh)
        _, govde = _govde_ayir((depo / kaynak).read_text(encoding="utf-8"))
        govde = _claude_temizle(govde, "gemini", yh).replace("$ARGUMENTS", "{{args}}")
        if "{{args}}" not in govde:
            govde = "Girdi: {{args}}\n\n" + govde
        istem = "\n".join([blok, "", govde]).rstrip()
        sonuc[f"commands/{akis}.toml"] = (
            f"description = {_yaml_metin(aciklama)}\n"
            f"prompt = {_toml_coklu(istem)}\n"
        )
    return sonuc


def _ajan_dosyalari(saglayici: str, depo: Path, yh: str) -> dict[str, str]:
    """Claude dışındaki sağlayıcılar için sağlayıcıdan bağımsız denetçi ve kademe ajan kartları."""
    sonuc: dict[str, str] = {}
    denetci = depo / ".claude" / "agents" / "yh-denetci.md"
    if denetci.is_file():
        metin = _claude_temizle(denetci.read_text(encoding="utf-8"), saglayici, yh)
        sonuc["agents/yh-denetci.md"] = metin.rstrip() + "\n"
    sonuc["agents/yh-kademeler.md"] = (
        f"# YH Ortak Ajan Kademeleri ve Koruma Kuralları ({saglayici})\n\n"
        f"- **Tek kaynak CLI:** `{yh}`\n"
        "- **Soyut Kademeler:** `T0_arama` (salt okuma arama) · `T1_hizli` (test/lint/özet) · "
        "`T2_standart` (S/M kod) · `T3_derin` (L/mimari/kök neden) · `T4_inceleme` (salt okuma diff inceleme).\n"
        "- **Korunan yollar:** `.claude/`, `CLAUDE.md`, `CORE_PATHS`, gizli anahtar dosyaları onaysız değiştirilmez.\n"
        "- **Kanca eşitliği:** Yazma öncesi `yh` sözleşmesine uy; yıkıcı git/push/silme işlemlerinde dur ve onay iste.\n"
    )
    return sonuc


def saglayici_beklenen(saglayici: str, depo: Path = DEPO, py: str | None = None) -> dict[str, str]:
    """Seçilen sağlayıcı (`codex`, `gemini`, `opencode`) için kurulu olması gereken dosyalar."""
    if saglayici not in SAGLAYICILAR:
        raise ValueError(f"bilinmeyen sağlayıcı: {saglayici}")
    yh = yh_komutu(depo, py)
    sonuc: dict[str, str] = {}
    if saglayici == "codex":
        sonuc.update(_skill_dosyalari("codex", depo, yh, "skills"))
        sonuc.update(_md_komut_dosyalari("codex", depo, yh, "prompts"))
        sonuc.update(_ajan_dosyalari("codex", depo, yh))
    elif saglayici == "gemini":
        sonuc.update(_gemini_toml_komut_dosyalari(depo, yh))
        sonuc.update(_skill_dosyalari("gemini", depo, yh, "skills"))
        sonuc.update(_skill_dosyalari("gemini", depo, yh, "config/skills"))
        sonuc.update(_ajan_dosyalari("gemini", depo, yh))
    elif saglayici == "opencode":
        sonuc.update(_md_komut_dosyalari("opencode", depo, yh, "commands"))
        sonuc.update(_skill_dosyalari("opencode", depo, yh, "skills"))
        sonuc.update(_ajan_dosyalari("opencode", depo, yh))
    return sonuc


def saglayici_durum(
    saglayici: str, depo: Path = DEPO, kok: Path | None = None, py: str | None = None
) -> tuple[list[Path], list[Path], list[Path]]:
    """Sağlayıcı kurulumunu depoyla karşılaştırır: (eksik, eski, fazla). Hiçbir şey yazmaz."""
    kok = kok or saglayici_hedef(saglayici)
    bek = saglayici_beklenen(saglayici, depo, py)
    eksik: list[Path] = []
    eski: list[Path] = []
    for rel, metin in bek.items():
        hedef = kok / rel
        if not hedef.is_file():
            eksik.append(hedef)
        elif hedef.read_text(encoding="utf-8").splitlines() != metin.splitlines():
            eski.append(hedef)
    fazla: list[Path] = []
    kayit = kayit_oku(kok)
    if kayit and kayit.get("saglayici") == saglayici:
        for rel in kayit.get("dosyalar", []):
            h = kok / rel
            if rel not in bek and h.is_file():
                fazla.append(h)
    return eksik, eski, fazla


def kurulu_saglayicilar(ev: Path | None = None) -> list[str]:
    """Makinede `yh-kurulum.json` kaydı bulunan sağlayıcılar."""
    bulunan: list[str] = []
    for ad in SAGLAYICILAR:
        kayit = kayit_oku(saglayici_hedef(ad, ev))
        if kayit and kayit.get("saglayici") == ad:
            bulunan.append(ad)
    return bulunan


def saglayici_kur(
    saglayici: str,
    depo: Path = DEPO,
    kok: Path | None = None,
    sor: Callable[[str], bool] | None = None,
    py: str | None = None,
) -> list[Path]:
    """`codex`, `gemini` veya `opencode` için yh komut ve skill sistemini kurar / günceller."""
    kok = kok or saglayici_hedef(saglayici)
    py = py or baslatici()
    bek = saglayici_beklenen(saglayici, depo, py)
    surum, bicim = surum_bicim(depo)
    kayit = kayit_oku(kok)
    if kayit is None or kayit.get("saglayici") != saglayici:
        kayit = {"saglayici": saglayici, "dosyalar": [], "dizinler": []}
    dosyalar: set[str] = set(kayit.get("dosyalar", []))
    dizinler: list[str] = list(kayit.get("dizinler", []))
    for rel in bek:
        for ust in reversed((kok / rel).parents):
            if (ust == kok or kok in ust.parents) and not ust.exists():
                r = "." if ust == kok else ust.relative_to(kok).as_posix()
                if r not in dizinler:
                    dizinler.append(r)
    yazilan: list[Path] = []
    for rel, metin in bek.items():
        if yaz(kok / rel, metin):
            yazilan.append(kok / rel)
            dosyalar.add(rel)
    _, eski, fazla = saglayici_durum(saglayici, depo, kok, py)
    if eski:
        print(f"ESKİ ({saglayici}):")
        for h in eski:
            print("  -", h)
            if sor is not None and sor(f"Eski: {h} depodakiyle güncellensin mi?"):
                rel = h.relative_to(kok).as_posix()
                h.write_text(bek[rel], encoding="utf-8", newline="\n")
                dosyalar.add(rel)
                print("güncellendi:", h)
                yazilan.append(h)
        if sor is None:
            print(f"(üstüne yazılmadı; güncellemek için kur_kullanici.py --saglayici {saglayici} --guncelle)")
    if fazla:
        print(f"FAZLA ({saglayici}, depoda yok):")
        for h in fazla:
            print("  -", h)
            if sor is not None and sor(f"Depoda yok: {h} kaldırılsın mı?"):
                h.unlink()
                dosyalar.discard(h.relative_to(kok).as_posix())
                print("kaldırıldı:", h)
    kayit.update(
        saglayici=saglayici,
        surum=surum,
        bicim=bicim,
        depo=depo.as_posix(),
        dosyalar=sorted(dosyalar),
        dizinler=dizinler,
    )
    kok.mkdir(parents=True, exist_ok=True)
    (kok / KAYIT).write_text(json.dumps(kayit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return yazilan


def saglayici_kaldir(
    saglayici: str, depo: Path = DEPO, kok: Path | None = None
) -> list[Path]:
    """Seçilen sağlayıcıdan yalnız yh'nin kurduğu dosyaları kaldırır; diğer kullanıcı dosyalarına dokunmaz."""
    kok = kok or saglayici_hedef(saglayici)
    kayit = kayit_oku(kok)
    if kayit is None or kayit.get("saglayici") != saglayici:
        return []
    silinen: list[Path] = []
    for rel in sorted(set(kayit.get("dosyalar", []))):
        h = kok / rel
        if h.is_file():
            h.unlink()
            silinen.append(h)
            print("silindi:", h)
    (kok / KAYIT).unlink(missing_ok=True)
    budanacak = [kok / r for r in kayit.get("dizinler", [])]
    for dz in sorted(set(budanacak), key=lambda p: len(p.parts), reverse=True):
        if dz.is_dir() and not any(dz.iterdir()):
            dz.rmdir()
    return silinen


def _sor(soru: str) -> bool:
    try:
        return input(f"{soru} [e/H] ").strip().lower() in ("e", "evet", "y", "yes")
    except EOFError:
        return False


def _guncelle_sor(soru: str) -> bool:
    """--guncelle: eski / fazla dosya için evet; durum satırı gibi yeni bir şey eklemeyi yine kişiye sorar."""
    return True if soru.startswith(("Eski:", "Depoda yok:")) else _sor(soru)


def vsix_yenile(
    depo: Path = DEPO,
    sor: Callable[[str], bool] = _sor,
    ev: Path | None = None,
    calis: Callable[[list[str]], int] | None = None,
    code: str = "",
) -> str | None:
    """--guncelle (MOT-HRT-18): kurulu VS Code paneli depodan eskiyse sorup .vsix'i yeniden kurar; kurulu değilse sessiz."""
    ev = ev or Path.home()
    kurulu = sorted((ev / ".vscode" / "extensions").glob("yh.yh-harita-*"))
    if not kurulu:
        return None
    import sys

    sys.path.insert(0, str(depo / "motor"))
    from yolharitasi import vsix

    try:
        bilgi = json.loads((kurulu[-1] / "kaynak.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        bilgi = {}
    kaynak = depo / "eklenti" / "yh-harita"
    if bilgi.get("ozet") == vsix.ozet(kaynak):
        return None
    if not sor("Eski: VS Code yh harita paneli depodan eski; .vsix yeniden kurulsun mu?"):
        return "VS Code yh harita paneli eski (yh kur --vsix --onay ile yenilenir)"
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        yol = vsix.uret(Path(t), kaynak)
        return vsix.kur(yol, True, calis or vsix._calistir, code) + " (VS Code penceresini yeniden yükle)"


def _panel_kur(depo: Path = DEPO) -> str:
    import sys
    import tempfile

    sys.path.insert(0, str(depo / "motor"))
    from yolharitasi import vsix

    with tempfile.TemporaryDirectory() as t:
        yol = vsix.uret(Path(t), depo / "eklenti" / "yh-harita")
        return vsix.kur(yol, True, vsix._calistir) + " (VS Code penceresini yeniden yükle)"


def ortam_denetle(hesap: Path, kur: bool = False, depo: Path = DEPO, sor: Callable[[str], bool] = _sor) -> str:
    """MOT-EKP-8: makinede yh için gerekenler; `kur` ise eksikler tek tek sorulup kurulur."""
    import sys

    sys.path.insert(0, str(depo / "motor"))
    from yolharitasi import ortam

    bulgular = ortam.denetle(hesap)
    metin = ortam.metin(bulgular)
    print(f"ortam ({hesap}):")
    print(metin)
    if kur:
        for s in ortam.kur(bulgular, sor, hesap, panel=lambda: _panel_kur(depo)):
            print(s)
    return metin


def katilim_denetle(
    kur: bool = False, istendi: bool = False, depo: Path = DEPO, sor: Callable[[str], bool] = _sor
) -> str:
    """EKO-GIT-7a: laptop katılım adımları. Önce salt okunur denetim; `kur` ise eksikler tek tek sorulur.

    `istendi` (--katilim) yoksa yalnız üye klonda çalışır; ayarsız klonda `kur` önce sorar, ana makinede sormaz.
    """
    import sys

    sys.path.insert(0, str(depo / "motor"))
    from yolharitasi import ortam

    if not istendi:
        rol = ortam.ekip_rolu(depo)
        if rol != "uye" and not (kur and not rol and sor("Bu makine ikinci (laptop, üye) makine olarak katılacak mı?")):
            return ""
    bulgular = ortam.katilim_denetle(depo)
    metin = ortam.metin(bulgular)
    print(f"laptop katılımı ({depo}):")
    print(metin)
    if kur:
        for s in ortam.kur(bulgular, sor):
            print(s)
    return metin


def main(argv: list[str] | None = None) -> int:
    # Türkçe çıktı cp1252 gibi kod sayfalı konsolda UnicodeEncodeError vermesin (yh cli.main ile aynı).
    for akis in (sys.stdout, sys.stderr):
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="kur_kullanici.py", description="yh'yi kullanıcı düzeyine (~/.claude) kur.")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--kaldir", action="store_true", help="yh'yi kaldır: kullanıcı klasörü kurulum öncesine döner")
    g.add_argument("--guncelle", action="store_true", help="eski dosyaları sormadan yenile, depoda olmayanları sil")
    p.add_argument(
        "--hesap", action="append", default=[], metavar="DIZIN", help="bu Claude hesap dizinine kur (birden çok verilebilir)"
    )
    p.add_argument(
        "--saglayici",
        action="append",
        default=[],
        choices=[*SAGLAYICILAR, "hepsi"],
        help="Codex, Gemini (Antigravity + Gemini CLI) veya OpenCode için kur/güncelle/kaldır",
    )
    p.add_argument("--evet", action="store_true", help="--kaldir için onay sorma")
    p.add_argument("--ortam", action="store_true", help="yalnız makine denetimi: git, Python, uv, gh, Claude Code, eklenti")
    p.add_argument("--eksikleri-kur", action="store_true", help="ortam eksiklerini tek tek sorarak kur (MOT-EKP-8)")
    p.add_argument(
        "--katilim", action="store_true", help="laptop katılım denetimi: Gitea SSH, yh.makine, ekip kipi (EKO-GIT-7a)"
    )
    a = p.parse_args(argv)
    if a.ortam or a.eksikleri_kur or a.katilim:
        hesaplar = [Path(d).expanduser() for d in a.hesap] or [Path.home() / ".claude"]
        for hd in hesaplar:
            ortam_denetle(hd, kur=a.eksikleri_kur)
        katilim_denetle(kur=a.eksikleri_kur, istendi=a.katilim)
        return 0
    if a.saglayici:
        secilen = list(SAGLAYICILAR) if "hepsi" in a.saglayici else list(dict.fromkeys(a.saglayici))
        if a.kaldir:
            if not (a.evet or _sor(f"yh sağlayıcılardan ({', '.join(secilen)}) kaldırılsın mı?")):
                print("kaldırılmadı")
                return 1
            toplam = sum(len(saglayici_kaldir(s)) for s in secilen)
            print(f"kaldırıldı: {toplam} dosya")
            return 0
        for s in secilen:
            print(f"sağlayıcı: {s} ({saglayici_hedef(s)})")
            saglayici_kur(s, sor=_guncelle_sor if a.guncelle else _sor)
        return 0
    if a.kaldir:
        if not (a.evet or _sor("yh kullanıcı düzeyinden (~/.claude) kaldırılsın mı?")):
            print("kaldırılmadı")
            return 1
        print(f"kaldırıldı: {len(kaldir())} dosya")
        return 0
    if a.hesap:
        for d in a.hesap:
            hd = Path(d).expanduser()
            print(f"hesap: {hd}")
            kur(cl=hd, sor=_guncelle_sor if a.guncelle else _sor)
            ortam_denetle(hd, kur=False)
        return 0
    kur(sor=_guncelle_sor if a.guncelle else _sor)
    ortam_denetle(Path.home() / ".claude", kur=False)
    if a.guncelle:
        for s in kurulu_saglayicilar():
            print(f"sağlayıcı güncelleniyor: {s} ({saglayici_hedef(s)})")
            saglayici_kur(s, sor=_guncelle_sor)
        try:
            ileti = vsix_yenile(sor=_sor)
        except Exception as e:  # vsix yenilemesi kurulumu bozmasın
            ileti = f"vsix yenilenemedi: {e}"
        if ileti:
            print(ileti)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

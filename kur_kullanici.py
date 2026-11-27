"""yh'yi kullanıcı düzeyine kur (VS Code'da /plugin yok): komutlar (yh, yh-fikir, yh-kos), skill'ler, kancalar.

Var olan dosyanın üstüne yazmaz, atlar (güncel kopya için önce kişi eski dosyayı kaldırır). Kancalar yalnız eksikse eklenir.
"""

import json
from collections.abc import Callable
from pathlib import Path

DEPO = Path(__file__).resolve().parent
YH = f"py -3.12 {DEPO.as_posix()}/yh.py"


def yaz(hedef: Path, metin: str) -> bool:
    if hedef.exists():
        print("var, atlandı:", hedef)
        return False
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, encoding="utf-8", newline="\n")
    print("yazıldı:", hedef)
    return True


def uyarla(metin: str, yh: str = YH) -> str:
    return metin.replace("`py -3.12 <bu skill'in iki üst klasörü>/yh.py <komut>`", f"`{yh} <komut>`").replace(
        "`py -3.12 <bu skill'in iki üst klasörü>/yh.py …`", f"`{yh} …`"
    )


def kur(
    depo: Path = DEPO,
    cl: Path | None = None,
    kancalar: bool = True,
    sor: Callable[[str], bool] | None = None,
) -> list[Path]:
    cl = cl or Path.home() / ".claude"
    yh = f"py -3.12 {depo.as_posix()}/yh.py"
    yazilan: list[Path] = []
    eski: list[Path] = []
    for ad in ("yh", "yh-kur"):
        kaynak = depo / "skills" / ad
        for p in sorted(kaynak.rglob("*.md")):
            hedef = cl / "skills" / ad / p.relative_to(kaynak)
            if yaz(hedef, uyarla(p.read_text(encoding="utf-8"), yh)):
                yazilan.append(hedef)
    for p in sorted((depo / "commands").glob("yh*.md")):
        m = p.read_text(encoding="utf-8").replace("`yh` skill'ini izle", f"`yh` skill'ini izle (komut: `{yh}`)")
        hedef = cl / "commands" / p.name
        if hedef.is_file() and hedef.read_text(encoding="utf-8").splitlines() != m.splitlines():
            eski.append(hedef)
        if yaz(hedef, m):
            yazilan.append(hedef)
    if eski:
        print("ESKİ komut (depodakinden farklı, üstüne yazılmadı; güncellemek için dosyayı silip yeniden kur):")
        for h in eski:
            print("  -", h)
    if kancalar:
        ayar = cl / "settings.json"
        d = json.loads(ayar.read_text(encoding="utf-8")) if ayar.is_file() else {}
        hooks = d.setdefault("hooks", {})
        for olay, arg in (("SessionStart", "baslangic"), ("Stop", "bitis"), ("SessionEnd", "kapanis")):
            komut = f'py -3.12 "{depo.as_posix()}/hooks/yh_kanca.py" {arg}'
            liste = hooks.setdefault(olay, [])
            if any(komut == h.get("command") for g in liste for h in g.get("hooks", [])):
                continue
            liste.append({"hooks": [{"type": "command", "command": komut, "timeout": 20}]})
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
    return yazilan


def _sor(soru: str) -> bool:
    try:
        return input(f"{soru} [e/H] ").strip().lower() in ("e", "evet", "y", "yes")
    except EOFError:
        return False


if __name__ == "__main__":
    kur(sor=_sor)

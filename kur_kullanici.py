"""yh'yi kullanıcı düzeyine kur (VS Code'da /plugin yok): komutlar (yh, yh-fikir, yh-kos, yh-gece), skill'ler, kancalar.

Var olan dosyanın üstüne yazmaz, atlar; eski (depodakinden farklı) dosyayı güncellemeyi ve depoda olmayan
yh dosyasını kaldırmayı sorar (sor yoksa yalnız bildirir). Kancalar yalnız eksikse eklenir.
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


def beklenen(depo: Path = DEPO) -> dict[str, str]:
    """Kurulu olması gereken dosyalar: `~/.claude`a göre göreli yol (posix) -> uyarlanmış metin."""
    yh = f"py -3.12 {depo.as_posix()}/yh.py"
    sonuc: dict[str, str] = {}
    for ad in ("yh", "yh-kur"):
        kaynak = depo / "skills" / ad
        for p in sorted(kaynak.rglob("*.md")):
            sonuc[f"skills/{ad}/{p.relative_to(kaynak).as_posix()}"] = uyarla(p.read_text(encoding="utf-8"), yh)
    for p in sorted((depo / "commands").glob("yh*.md")):
        sonuc[f"commands/{p.name}"] = p.read_text(encoding="utf-8").replace(
            "`yh` skill'ini izle", f"`yh` skill'ini izle (komut: `{yh}`)"
        )
    return sonuc


def durum(depo: Path = DEPO, cl: Path | None = None) -> tuple[list[Path], list[Path], list[Path]]:
    """Kurulu kopyayı depoyla karşılaştırır: (eksik, eski, fazla). Hiçbir şey yazmaz."""
    cl = cl or Path.home() / ".claude"
    bek = beklenen(depo)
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
        f"(py -3.12 {depo.as_posix()}/kur_kullanici.py)"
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
    bek = beklenen(depo)
    for rel, metin in bek.items():
        if yaz(cl / rel, metin):
            yazilan.append(cl / rel)
    _, eski, fazla = durum(depo, cl)
    if eski:
        print("ESKİ komut / skill (depodakinden farklı):")
        for h in eski:
            print("  -", h)
            if sor is not None and sor(f"Eski: {h} depodakiyle güncellensin mi?"):
                h.write_text(bek[h.relative_to(cl).as_posix()], encoding="utf-8", newline="\n")
                print("güncellendi:", h)
                yazilan.append(h)
        if sor is None:
            print("(üstüne yazılmadı; güncellemek için kur_kullanici.py'yi etkileşimli çalıştır)")
    if fazla:
        print("FAZLA (depoda yok):")
        for h in fazla:
            print("  -", h)
            if sor is not None and sor(f"Depoda yok: {h} kaldırılsın mı?"):
                h.unlink()
                print("kaldırıldı:", h)
    if kancalar:
        ayar = cl / "settings.json"
        d = json.loads(ayar.read_text(encoding="utf-8")) if ayar.is_file() else {}
        hooks = d.setdefault("hooks", {})
        olaylar = (
            ("SessionStart", "baslangic"),
            ("Stop", "bitis"),
            ("SessionEnd", "kapanis"),
            ("UserPromptSubmit", "istek"),
        )
        for olay, arg in olaylar:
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

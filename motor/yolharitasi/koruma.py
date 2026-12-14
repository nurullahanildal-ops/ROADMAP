"""Çalışma ağacı koruması, önceki iz ve oto commit (MOT-KOS-50b/d/e; K-0139, K-0140, K-0141).

2026-11-28'de iki işçi "test önceden de kırık mı" diye `git stash` yaptı; geri açma bozulunca biri `git checkout stash@{0}
-- .` ile eski hâli bütün dosyaların üstüne yazdı ve başka oturumların commit'lenmemiş işi silindi. Bu modül:

- `yikici_git(komut)`: kabuk komutunda paylaşılan ağacı geri alan / silen git çağrısı (kanca reddeder; tırnak ve heredoc
  içindeki metin taranmaz).
- `dal_degistiren(komut)` + `yarim_hatta(ayar)`: yarım hatta düz dal değiştirme / `clean` tek onaya düşer (MOT-DVR-3a).
- `veri_riskleri(komut)`: veri silen DB komutu ve üretim işaretli komut; dış eylem gibi tek onaylı (MOT-DVR-3b).
- `nokta(ayar, neden)`: `git stash create` ile ağaca dokunmadan anlık commit, `refs/yh-koruma/<zaman>` adıyla (son 20).
- `git_durumu` / `ihlal_izi`: işçiden önce / sonra stash sayısı ve HEAD reflog'u; yıkıcı git izi varsa nedeni.
- `onceki_test(ayar)`: önceden var olan test hatası için HEAD'i geçici worktree'de dener (stash yerine).
- `onceki_iz(ayar, m)`: madde daha önce yapılmış mı (eski bitti olayı, commit mesajında kod, kodda kod adı); okuma yok.
- `oto_commit(ayar, m, yollar, onek)`: maddenin dosyaları + harita kasası tek commit; gizli dosya girmez; push yok.
- `acik_mi` / `kapali_nedeni`: `her_zaman_sor`'da commit varsa ya da proje CLAUDE.md commit'i soruyorsa oto kapalı
  (MOT-BAS-128); `kurulum_sorusu(kok)` bunu kurulum planında sorar.
"""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .bicim import Madde
from .dosya import gecici_sil
from .saglayici import git_calistir as _git_calistir

KORUMA_REF = "refs/yh-koruma/"
NOKTA_SINIRI = 20
GIZLI_RE = re.compile(
    r"(?i)(^|/)(\.env($|\.)|.*credentials.*|.*secret.*|.*\.pem$|.*\.key$|id_rsa.*|settings\.local\.json$|\.npmrc$|\.pypirc$)"
)
_SIMGE_RE = re.compile(r"\"(?:\\.|[^\"\\])*\"|'[^']*'|&&|\|\||[;|&\n]|[^\s;|&\"']+")
_AYRAC = {"&&", "||", ";", "|", "&", "\n"}
_HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2\b", re.S)
GUVENLI_YOL = (
    "önceden var olan test hatası için `yh kos onceki-test` (HEAD'i geçici kopyada dener, ağaca dokunmaz); kendi "
    "değişikliğini geri almak için dosyayı düzenle; gerçekten gerekiyorsa kişi terminalde kendisi çalıştırır"
)


_NEDEN_RE = re.compile(r"^(?:fatal|error):|^nothing (?:added )?to commit|^no changes added")


def _git(kok: Path, *a: str, zaman: int = 60) -> tuple[int, str]:
    kod, cikti, uyari = _git_calistir(kok, *a, zaman=zaman)
    if kod != 0:
        return kod, hata_metni(uyari, cikti)
    return 0, cikti or uyari


def hata_metni(stderr: str, stdout: str = "") -> str:
    """MOT-PRJ-11: başarısız git çağrısının nedeni. `warning:` (satır sonu uyarıları) ve `hint:` satırları atılır,
    `fatal:` / `error:` / "nothing to commit" satırları başa alınır: kayıt kısaltılsa da asıl neden görünür.
    Geriye satır kalmazsa ham metin döner."""
    ham = [x for x in f"{stderr}\n{stdout}".splitlines() if x.strip()]
    kalan = [x for x in ham if not x.lstrip().startswith(("warning:", "hint:"))]
    return "\n".join(sorted(kalan or ham, key=lambda x: _NEDEN_RE.search(x) is None))


def _komutlar(komut: str) -> list[list[str]]:
    """Kabuk metnini komutlara böler; tırnaklı simge tek parça kalır, heredoc gövdesi atılır."""
    metin = _HEREDOC_RE.sub("\n", komut)
    sonuc: list[list[str]] = [[]]
    for s in _SIMGE_RE.findall(metin):
        if s in _AYRAC:
            sonuc.append([])
        else:
            sonuc[-1].append(s)
    return [k for k in sonuc if k]


def _ad(simge: str) -> str:
    return simge.lstrip("$(`").rstrip(")`")


def _git_cagrilari(komut: str) -> Iterator[tuple[list[str], str, list[str]]]:
    """Komuttaki git çağrıları: (alt komuttan önceki genel seçenekler, alt komut, argümanlar)."""
    for k in _komutlar(komut):
        for i, s in enumerate(k):
            if s.startswith(('"', "'")) or _ad(s).replace("\\", "/").rsplit("/", 1)[-1] not in ("git", "git.exe"):
                continue
            j = i + 1
            while j < len(k) and _ad(k[j]).startswith("-"):  # -C yol, -c ad=değer, --no-pager, --git-dir=…
                j += 2 if _ad(k[j]) in ("-C", "-c") else 1
            if j >= len(k):
                continue
            yield [_ad(x) for x in k[:j]], _ad(k[j]), [_ad(x).strip("\"'") for x in k[j + 1 :]]


def yikici_git(komut: str) -> str | None:
    """Paylaşılan çalışma ağacındaki başka işi geri alabilecek / silebilecek git çağrısının kısa adı; yoksa None."""
    for genel, alt, arg in _git_cagrilari(komut):
        if alt == "stash" and (not arg or arg[0] not in ("list", "show", "create")):
            return "git stash" + (f" {arg[0]}" if arg else "")
        if "--autostash" in arg or any(x.lower().startswith(("rebase.autostash", "merge.autostash")) for x in genel):
            return f"git {alt} --autostash (gizli stash)"
        if alt == "checkout-index" and {"-f", "--force"} & set(arg):
            return "git checkout-index -f"
        if alt == "read-tree" and "--reset" in arg:
            return "git read-tree --reset"
        if alt == "checkout":
            yolsuz = [x for x in arg if not x.startswith("-")]
            if {"-b", "-B", "--orphan"} & set(arg):
                continue  # yeni dal açmak dosyaya yazmaz
            if "--" in arg or "." in yolsuz or len(yolsuz) >= 2 or {"-f", "--force", "-p", "--patch"} & set(arg):
                return "git checkout (dosya üstüne yazma)"
        if alt == "restore" and not (set(arg) & {"--staged", "-S"} and not set(arg) & {"--worktree", "-W"}):
            return "git restore"
        if alt == "reset" and set(arg) & {"--hard", "--merge", "--keep"}:
            return "git reset " + next(x for x in arg if x in ("--hard", "--merge", "--keep"))
        if alt == "clean" and any(x == "--force" or (re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", x)) for x in arg):
            return "git clean -f"
        if alt == "switch" and set(arg) & {"--discard-changes", "-f", "--force"}:
            return "git switch --discard-changes"
    return None


def _hedefler(arg: list[str]) -> list[str]:
    """Seçenek ve yönlendirme olmayan argümanlar (`2>&1`, `> dosya` hedef sayılmaz; tek `-` önceki daldır)."""
    st: list[str] = []
    atla = False
    for x in arg:
        if atla or "<" in x or ">" in x:
            atla = not atla and x.endswith((">", "<"))
        elif x == "-" or not x.startswith("-"):
            st.append(x)
    return st


def dal_degistiren(komut: str) -> str | None:
    """MOT-DVR-3a: `yikici_git`in geçirdiği ama çalışma ağacını başka hâle getirebilen düz git çağrısının kısa adı:
    `checkout <dal|dosya>`, `switch <dal>`, kuru olmayan `clean`. Ağaca dokunmadan yeni dal açmak sayılmaz."""
    for _, alt, arg in _git_cagrilari(komut):
        if {"-h", "--help"} & set(arg):
            continue
        hedef = _hedefler(arg)
        if alt in ("checkout", "switch"):
            yeni = {"-b", "-B", "--orphan"} if alt == "checkout" else {"-c", "-C", "--create", "--force-create"}
            if yeni & set(arg):
                degisir = len(hedef) >= 2 or (alt == "switch" and "--orphan" in arg)  # başlangıç noktası verilmiş
            else:
                degisir = bool(hedef) or "--detach" in arg or (alt == "switch" and "--orphan" in arg)
            if degisir:
                return f"git {alt}"
        if alt == "clean" and not any(x == "--dry-run" or re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", x) for x in arg):
            return "git clean"
    return None


def yarim_hatta(ayar: Ayar) -> bool:
    """Proje yarım hatta mı: kapanmamış `hat:: yarim` adım maddesi var."""
    from .harita import Harita

    return any(m.deger("hat") == "yarim" and m.kutu not in "x-" for m in Harita.yukle(ayar).maddeler.values())


def yarim_nedeni(ad: str) -> str:
    return (
        f"yh koruma: proje yarım hatta; `{ad}` devralınan ağacı başka hâle getirir, kaydedilmemiş iş karışabilir ya da "
        "silinebilir (F-0068). Onaysız çalışmaz; ağaca dokunmadan bakmak için `git show <dal>:<yol>`, `git log <dal>`, "
        "`git diff <dal>`."
    )


# MOT-DVR-3b (F-0068): veri silen DB komutu ve üretim işaretli komut.
_ARAC_KALIPLARI = (
    ("migrate reset / fresh", r"\bmigrate(?::|\s+)(?:reset|fresh|refresh)(?![\w-])"),
    ("db:drop / db:reset", r"(?<![\w-])db:(?:drop|reset|wipe)(?![\w-])"),
    ("db reset", r"\b(?:supabase|sequelize(?:-cli)?)\s.*?\bdb[\s:](?:reset|drop)(?![\w-])"),
    ("dropdb", r"^(?:\S*/)?dropdb(?:\.exe)?\s"),
    ("manage.py flush", r"\bmanage\.py\s+(?:flush|reset_db)(?![\w-])"),
    ("alembic downgrade base", r"\balembic(?:\.exe)?\s+downgrade\s+base(?![\w-])"),
    ("prisma db push (veri kaybı)", r"\bprisma\s+db\s+push\s.*?--(?:force-reset|accept-data-loss)"),
)
_URETIM_RE = re.compile(
    r"(?i)(?<!\S)(?:--prod(?:uction)?(?![\w-])"
    r"|--(?:env|environment|stage|context|profile)(?:=|\s+)[\w.-]*(?<![a-z])prod(?:uction)?(?![a-z])"
    r"|-var-file(?:=|\s+)\S*(?<![a-z])prod"
    r"|(?:\$env:)?(?:NODE|RAILS|RACK|APP|FLASK|DJANGO|DEPLOY)_ENV\s*=\s*prod(?:uction)?(?![\w-]))"
)
# yerelde kalan işler: üretim kipinde derleme, test, paket kurma üretime dokunmaz
_YEREL_RE = re.compile(
    r"(?<![\w.-])(?:(?:npm|pnpm|yarn|bun)(?:\.cmd)?\s+(?:run\s+)?(?:build|test|lint|install|ci|i|add|prune|ls|audit)"
    r"|(?:vite|next|ng|webpack|cargo|dotnet)\s+(?:build|test)|webpack|pip3?\s+install|composer\s+install)(?![\w-])"
)
_SQL_RE = re.compile(
    r"(?i)\b(?:drop\s+(?:table|database|schema|(?:materialized\s+)?view|index|collection|keyspace|column|user|role)\b"
    r"|truncate\s+(?:table\s+)?(?!table\b)[\w\"`\[]|dropDatabase\s*\(|flush(?:all|db)\b)|\.drop\s*\(\s*\)"
)
_DB_ISTEMCILERI = frozenset(
    [
        "psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "invoke-sqlcmd", "mongo", "mongosh", "redis-cli", "cqlsh",
        "clickhouse-client", "bq", "snowsql", "duckdb", "cockroach",
    ]
)
_OKUYAN = frozenset(
    [
        "grep", "rg", "findstr", "select-string", "git", "gh", "echo", "printf", "cat", "sed", "awk", "ls", "which",
        "where", "man", "yh",
    ]
)
_KABUK_ADLARI = frozenset(["bash", "sh", "zsh", "pwsh", "powershell", "cmd"])
_BELGE_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)\n[ \t]*\2\b", re.S)


def _program(simge: str) -> str:
    return _ad(simge).strip("\"'").replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")


def _deyimler(komut: str) -> tuple[list[list[list[str]]], list[str]]:
    """Komutu deyimlere (`;`, `&&`, `||`, satır), deyimi boru parçalarına böler; heredoc gövdeleri ayrı listede,
    parçada `__belgeN__` simgesi yerini tutar."""
    govdeler: list[str] = []

    def al(a: re.Match[str]) -> str:
        govdeler.append(a[4])
        return f" __belge{len(govdeler) - 1}__ {a[3]}"

    metin = _BELGE_RE.sub(al, komut.replace("\\\r\n", " ").replace("\\\n", " "))
    deyimler: list[list[list[str]]] = [[[]]]
    for s in _SIMGE_RE.findall(metin):
        if s == "|":
            deyimler[-1].append([])
        elif s in _AYRAC:
            deyimler.append([[]])
        else:
            deyimler[-1][-1].append(s)
    return [d for d in ([p for p in d if p] for d in deyimler) if d], govdeler


def _parca_riski(parca: list[str]) -> str | None:
    """Tek komutta araç ya da üretim işareti. Boşluklu tırnaklı metin (mesaj, açıklama) taranmaz."""
    simge = [s[1:-1] if s.startswith(('"', "'")) else s for s in parca if not (s.startswith(('"', "'")) and re.search(r"\s", s))]
    if not simge or _program(simge[0]) in _OKUYAN or "yolharitasi" in simge[:4]:
        return None
    metin = " ".join(simge)
    for ad, kalip in _ARAC_KALIPLARI:
        if re.search(kalip, metin):
            return ad
    if (u := _URETIM_RE.search(metin)) and not _YEREL_RE.search(metin):
        return f"üretim işaretli komut ({u[0].strip()})"
    return None


def veri_riskleri(komut: str, derinlik: int = 0) -> list[str | None]:
    """MOT-DVR-3b: deyim başına veri silen DB komutu ya da üretim işaretli komutun kısa adı (temiz deyimde None).
    SQL yalnız boruda bir DB istemcisi varken aranır (tırnak, boru ve heredoc içi dahil); `-f dosya.sql` içeriği okunmaz."""
    sonuc: list[str | None] = []
    deyimler, govdeler = _deyimler(komut)
    for deyim in deyimler:
        ad: str | None = None
        ic: list[str | None] = []
        istemci = False
        ham: list[str] = []
        for parca in deyim:
            belge = [govdeler[int(a[1])] for s in parca if (a := re.fullmatch(r"__belge(\d+)__", s))]
            ham += [*parca, *belge]
            programlar = [_program(s) for s in parca]
            if programlar[0] not in _OKUYAN:
                istemci = istemci or bool(_DB_ISTEMCILERI & set(programlar))
            ad = ad or _parca_riski(parca)
            if _KABUK_ADLARI & set(programlar) and derinlik < 3:
                for metin in [s[1:-1] for s in parca if s.startswith(('"', "'")) and re.search(r"\s", s)] + belge:
                    ic += veri_riskleri(metin, derinlik + 1)
        if not ad and istemci and (sql := _SQL_RE.search(" ".join(ham))):
            ad = f"veri silen DB komutu ({' '.join(sql[0].split())})"
        icteki = [x for x in ic if x]
        sonuc += icteki or [ad]
    return sonuc


def veri_nedeni(ad: str) -> str:
    return (
        f"yh koruma: `{ad}` veriyi siler ya da üretime dokunur, geri alınamayabilir (F-0068). Dış eylem gibi kişinin tek "
        "onayı olmadan çalışmaz."
    )


# EKO-KSF-59: yalnız kökteki ayar (çıplak ad ya da `./`); geçici klasöre kurulan deneme ayarı serbest.
_AYAR_YOLU = r"(?:\.[\\/])?\.yolharitasi\.toml"
_AYAR_METNI = rf"""["']{_AYAR_YOLU}["']"""
_AYAR_YAZAN = re.compile(
    rf"""(?:>|\btee\s+(?:-a\s+)?|\b(?:Set-Content|Add-Content|Out-File)\s+(?:-(?:Path|FilePath)\s+)?)\s*["']?{_AYAR_YOLU}(?![\w.])"""
    rf"""|{_AYAR_METNI}\s*\)\s*\.write_(?:text|bytes)\("""
    rf"""|\bopen\(\s*{_AYAR_METNI}\s*,\s*["'][wax]"""
    rf"""|\b(?P<ad>\w+)\s*=\s*(?:pathlib\.)?Path\(\s*{_AYAR_METNI}\s*\)[\s\S]*?\b(?P=ad)\.write_(?:text|bytes)\(""",
    re.IGNORECASE,
)


def ayar_yazma_nedeni(komut: str) -> str | None:
    """EKO-KSF-59: betik ayarı sınamadan yazar; bozulan ayar sürücü işçisinde her komutu durdurur."""
    if not _AYAR_YAZAN.search(komut):
        return None
    return (
        "yh koruma: `.yolharitasi.toml` kancaların okuduğu ayar; betikle ya da yönlendirmeyle yazılmaz (bozulursa komutlar "
        "durur). Edit / Write aracıyla değiştir; yolları tek tırnak içinde düz bölüyle yaz."
    )


# P09: onay kuralları dosyası yalnız `yh onay degistir` ile değişir; komutla yazma, kopyalama, taşıma, silme reddedilir.
_ONAY_YOLU = r"""["']?(?:[^\s"'<>|;&]*[\\/])?kurallar[\\/]+onay\.md(?![\w.])"""
_ONAY_YAZAN = re.compile(
    rf"""(?:>{{1,2}}|\btee\s+(?:-a\s+)?|\b(?:Set-Content|Add-Content|Out-File|Clear-Content)\s+(?:-(?:Path|FilePath|LiteralPath)\s+)?)\s*{_ONAY_YOLU}"""
    rf"""|\b(?:mv|rm|del|Move-Item|Remove-Item|Rename-Item|sed\s+-i|truncate)\b[^;&|\n]*{_ONAY_YOLU}"""
    rf"""|\b(?:cp|copy|Copy-Item)\b[^;&|\n]*\s{_ONAY_YOLU}\s*(?:$|[;&|\n])"""  # kopyada yalnız hedef olarak
    rf"""|{_ONAY_YOLU}[^;&|\n]*\.write_(?:text|bytes)\(|\bopen\(\s*{_ONAY_YOLU}["']?\s*,\s*["'][wax+]""",
    re.IGNORECASE,
)


def onay_yazma_nedeni(komut: str) -> str | None:
    """P09: `kurallar/onay.md` komutla değiştirilemez (yönlendirme, kopyalama, silme, betikle yazma)."""
    if not _ONAY_YAZAN.search(komut):
        return None
    return (
        "yh koruma: `kurallar/onay.md` onay kurallarıdır; yalnız kişi kendi terminalinde `yh onay degistir <eylem> "
        "<sor|sorma>` ile değiştirir. Komutla ya da betikle yazılmaz."
    )


def red_nedeni(komut: str) -> str | None:
    ad = yikici_git(komut)
    if ad is None:
        return None
    return (
        f"yh koruma: `{ad}` paylaşılan çalışma ağacında başka oturumların kaydedilmemiş işini geri alabilir ya da "
        f"silebilir (2026-11-28 kaybı, K-0141). Yerine: {GUVENLI_YOL}."
    )


def nokta(ayar: Ayar, neden: str, saat: float | None = None) -> str | None:
    """Ağaca dokunmadan anlık kayıt (`git stash create`), `refs/yh-koruma/<zaman>`; temiz ağaçta None. Son 20 tutulur."""
    from . import olay

    rc, sha = _git(ayar.kod_kok, "stash", "create", f"yh koruma: {neden}"[:200])
    if rc != 0 or not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None
    ad = KORUMA_REF + time.strftime("%Y%m%d-%H%M%S", time.localtime(saat or time.time()))
    if _git(ayar.kod_kok, "update-ref", "-m", neden[:200], ad, sha)[0] != 0:
        return None
    rc, liste = _git(ayar.kod_kok, "for-each-ref", "--format=%(refname)", "--sort=refname", KORUMA_REF)
    eski = liste.splitlines()[:-NOKTA_SINIRI] if rc == 0 else []
    for r in eski:
        _git(ayar.kod_kok, "update-ref", "-d", r)
    olay.yaz(ayar.durum_dizini, "koruma_nokta", ref=ad, sha=sha[:10], neden=neden[:120])
    return ad


def git_durumu(ayar: Ayar) -> dict[str, Any]:
    rc, s = _git(ayar.kod_kok, "stash", "list", "--format=%H")
    rc2, r = _git(ayar.kod_kok, "reflog", "-n", "1", "--format=%H %gd")
    return {"stash": len(s.splitlines()) if rc == 0 else -1, "reflog": r if rc2 == 0 else ""}


EKIP_KAPANIS_ON = "commit: yh ekip: "
# Yalnız ileri giden HEAD hareketleri: çalışma ağacından iş almaz (reset / checkout / rebase / amend burada yok).
ILERI_ON = ("commit: ", "commit (merge): ", "commit (initial): ", "merge ")


def _isci_dosyasi(yol: str, isci: set[str]) -> bool:
    return yol in isci or any(yol.startswith(d.rstrip("/") + "/") for d in isci)


def yan_commit(ayar: Ayar, once_reflog: str, isci: set[str]) -> list[str] | None:
    """İşçi sürerken başka oturumun (kişinin sohbeti, ders, skill notu) düz ileri commit'i mi (2026-12-08: koşu bu yüzden
    üç kez "git ihlali" ile durdu). Koşul: işçinin dosya bilgisi var, bütün yeni reflog girdileri commit / birleşim, eski
    HEAD yenisinin atası, değişen yolların hiçbiri işçinin yazdığı ya da bildirdiği dosya değil. Öyleyse reflog konuları,
    değilse None (işçinin kendi commit'i yine ihlal)."""
    from .is_birlestir import yeni_reflog

    isci = {y.strip().replace("\\", "/") for y in isci if y.strip()}
    if not isci or not once_reflog:
        return None
    yeni = yeni_reflog(ayar, once_reflog)
    if not yeni or not all(a.startswith(ILERI_ON) for a in yeni):
        return None
    eski = once_reflog.split()[0]
    if _git(ayar.kod_kok, "merge-base", "--is-ancestor", eski, "HEAD")[0] != 0:
        return None
    rc, s = _git(ayar.kod_kok, "diff", "--name-only", "--no-renames", eski, "HEAD")
    if rc != 0 or any(_isci_dosyasi(y, isci) for y in s.splitlines() if y.strip()):
        return None
    return yeni


def ileri_commit(ayar: Ayar, once_reflog: str) -> list[str] | None:
    """İşçi sürerken HEAD yalnız ileri gitti mi (bütün yeni reflog girdileri commit / birleşim, eski HEAD yenisinin
    atası): ağaçtan iş alınmadı, kayıp yok. Öyleyse reflog konuları, değilse None (reset / checkout / rebase / amend)."""
    from .is_birlestir import yeni_reflog

    if not once_reflog:
        return None
    yeni = yeni_reflog(ayar, once_reflog)
    if not yeni or not all(a.startswith(ILERI_ON) for a in yeni):
        return None
    if _git(ayar.kod_kok, "merge-base", "--is-ancestor", once_reflog.split()[0], "HEAD")[0] != 0:
        return None
    return yeni


def ihlal_izi(ayar: Ayar, once: dict[str, Any], isci: set[str] | None = None) -> str | None:
    """İşçi sırasında stash sayısı değişti ya da HEAD hareket etti (checkout / reset / commit): kısa neden. `isci`:
    işçinin yazdığı / bildirdiği dosyalar; verilirse başka oturumun bu dosyalara dokunmayan ileri commit'i ihlal değil."""
    sonra = git_durumu(ayar)
    if once.get("stash", -1) >= 0 and sonra["stash"] >= 0 and sonra["stash"] != once["stash"]:
        return f"stash sayısı {once['stash']} → {sonra['stash']}"
    if once.get("reflog") and sonra["reflog"] and sonra["reflog"] != once["reflog"]:
        from .is_birlestir import surucu_birlesimi

        if surucu_birlesimi(ayar, once["reflog"]):  # MOT-KOS-71a: sürücünün kendi iş dalı birleşimi ihlal değil
            return None
        # ekip kapanışı (MOT-EKP-3b, `yh kos kaydet` → ekip_kos.kapat): üye madde dalına `yh ekip: KOD` commit'i atar
        if surucu_birlesimi(ayar, once["reflog"], (EKIP_KAPANIS_ON,)):
            return None
        if isci and (yan := yan_commit(ayar, once["reflog"], isci)):
            from . import olay

            olay.yaz(ayar.durum_dizini, "kos_yan_commit", commitler=[a[:80] for a in yan[:5]])
            return None
        if ileri := ileri_commit(ayar, once["reflog"]):
            # 2026-12-10 kişi isteği "koşu engelde durmasın": düz ileri commit (işçinin kendisi ya da başka oturum aynı
            # maddeyi kapatıp commit'ledi; laptop MOT-KOS-144) hiçbir işi silmez. Sürücü kaydı yapar, koşu sürer.
            from . import olay

            olay.yaz(ayar.durum_dizini, "kos_ileri_commit", commitler=[a[:80] for a in ileri[:5]])
            return None
        rc, s = _git(ayar.kod_kok, "reflog", "-n", "5", "--format=%gs")
        return f"HEAD hareket etti: {s.splitlines()[0][:80] if rc == 0 and s else '?'}"
    return None


def _test_komutu(ayar: Ayar) -> str:
    b = ayar.ham.get("bitti", {})
    t = ayar.ham.get("tarif", {})
    for v in (b.get("test"), t.get("test"), t.get("testler")):
        if isinstance(v, str) and v.strip():
            return v
    return "py -3.12 -m unittest discover -s tests -t ." if os.name == "nt" else "python3 -m unittest discover -s tests -t ."


def onceki_test(ayar: Ayar, komut: str = "", zaman: int = 900) -> tuple[int, str]:
    """HEAD'i geçici worktree'de test eder: önceden var olan hata görünür, çalışma ağacına ve stash'e dokunulmaz."""
    komut = komut or _test_komutu(ayar)
    gecici = Path(tempfile.mkdtemp(prefix="yh-onceki-"))
    hedef = gecici / "agac"
    rc, cikti = _git(ayar.kod_kok, "worktree", "add", "--detach", str(hedef), "HEAD", zaman=120)
    if rc != 0:
        gecici_sil(gecici)
        return 1, f"worktree açılamadı: {cikti[:300]}"
    try:
        ortam = dict(os.environ)
        kok = str(ayar.kok)
        if ortam.get("PYTHONPATH"):  # canlı ağacı değil HEAD kopyasını içe aktarsın
            ortam["PYTHONPATH"] = ortam["PYTHONPATH"].replace(kok, str(hedef)).replace(kok.replace("\\", "/"), str(hedef))
        elif (hedef / "motor").is_dir():
            ortam["PYTHONPATH"] = str(hedef / "motor")
        try:
            r = subprocess.run(komut, cwd=hedef, shell=True, capture_output=True, timeout=zaman, env=ortam)
            sonuc = (r.stdout + r.stderr).decode("utf-8", errors="replace")
            durum = r.returncode
        except subprocess.TimeoutExpired:
            durum, sonuc = 1, f"zaman aşımı ({zaman} sn)"
    finally:
        _git(ayar.kod_kok, "worktree", "remove", "--force", str(hedef), zaman=120)
        gecici_sil(gecici)
    hatalar = [s for s in sonuc.splitlines() if re.match(r"^(FAIL|ERROR):|^FAILED|^Ran \d+|^OK", s)]
    return durum, "\n".join(hatalar[-30:]) or sonuc[-1500:]


def _kod_re(kod: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w-]){re.escape(kod)}(?![\w-])", re.I)


def onceki_iz(ayar: Ayar, m: Madde, olaylar: list[dict[str, Any]] | None = None) -> list[str]:
    """Madde daha önce yapılmış mı: eski `bitti` olayı, commit mesajında kod, kasa dışı kodda kod adı. En çok 3 satır."""
    from . import olay

    if m.kutu == "x":
        return []
    st: list[str] = []
    olaylar = olay.oku(ayar.durum_dizini) if olaylar is None else olaylar
    eski = [k for k in olaylar if k.get("olay") == "bitti" and k.get("id") == m.id]
    if eski:
        k = eski[-1]
        zaman = str(k.get("zaman", ""))[:16].replace("T", " ")
        st.append(f"önceki iz: {zaman} bitti kaydı var (kanıt: {str(k.get('kanit', ''))[:90]})")
    desen = _kod_re(m.kod)
    rc, log = _git(ayar.kod_kok, "log", "--all", "-i", f"--grep={m.kod}", "--format=%h %s", "-n", "6")
    satir = [s for s in log.splitlines() if desen.search(s)] if rc == 0 else []
    if commitler := [s for s in satir if not s.split(" ", 1)[-1].startswith("yh koruma")][:2]:
        st.append("önceki iz: commit " + " · ".join(c[:80] for c in commitler))
    kasa = _kasa(ayar)
    arg = ["grep", "-n", "-I", "-i", "-F", "-e", m.kod, "--", "."]
    if kasa and kasa != "./":
        arg.append(f":(exclude){kasa}**")
    rc, bul = _git(ayar.kod_kok, *arg)
    yerler = [s.split(":", 2) for s in bul.splitlines() if desen.search(s)] if rc == 0 else []
    if yerler:
        ek = f" (+{len(yerler) - 3})" if len(yerler) > 3 else ""
        st.append("önceki iz: kodda " + ", ".join(f"{y[0]}:{y[1]}" for y in yerler[:3] if len(y) >= 2) + ek)
    if st:
        st.append(
            "önce doğrula: iz varsa işi yeniden yazma; en çok 3 dosya oku, kabul / doğrulama testini çalıştır; geçiyorsa "
            "kanıtla `yh bitti`, eksikse yalnız eksiği yap"
        )
    return st


def gizli_mi(yol: str) -> bool:
    return bool(GIZLI_RE.search(yol.replace("\\", "/")))


def _disarida(yol: str) -> bool:
    """Commit'e girmeyen motor artıkları: kilit, canlı durum, editör / önbellek klasörleri."""
    from .kos import DENETIM_DISI

    y = "/" + yol.replace("\\", "/")
    return y.endswith("/.kilit") or any(d in y for d in DENETIM_DISI)


_COMMIT_RE = re.compile(r"(?i)\bcommit")
# soran sözcük: sor- (sorun hariç), izin, onay, ask, permission, approve, confirm
_SORAN_RE = re.compile(r"(?i)\b(sor(?!un)\w*|izi?n\w*|onay\w*|ask\w*|permission\w*|approv\w*|confirm\w*)")
CLAUDE_MD_YERLERI = ("CLAUDE.md", ".claude/CLAUDE.md")


def claude_md_commit_soruyor(kok: Path) -> str | None:
    """MOT-BAS-128: proje CLAUDE.md'sinde commit'i kişiye soran satır (`commit` + sor / izin / onay / ask …); yoksa None.
    Şüphede kapalı yön seçilir: yanlış alarm oto commit'i kapatır, kişi `[commit] oto = true` ile açar."""
    for ad in CLAUDE_MD_YERLERI:
        try:
            metin = (kok / ad).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for satir in metin.splitlines():
            if _COMMIT_RE.search(satir) and _SORAN_RE.search(satir):
                return f"{ad}: {satir.strip()[:120]}"
    return None


def commit_sor_kurali(her_zaman_sor: list[str]) -> str | None:
    """`[kurallar] her_zaman_sor` içinde commit'i anan öge; yoksa None."""
    return next((k for k in her_zaman_sor if "commit" in str(k).lower()), None)


def kapali_nedeni(ayar: Ayar) -> str | None:
    """Oto commit neden kapalı (None: açık). Sıra: `[commit] oto = false` > `her_zaman_sor`'da commit (açık `oto = true`
    bunu ezmez: kişinin kendi kuralı) > `oto = true` (kurulum cevabı CLAUDE.md'yi ezer) > CLAUDE.md commit'i soruyor."""
    oto = ayar.ham.get("commit", {}).get("oto")
    if oto is False:
        return "[commit] oto = false"
    if k := commit_sor_kurali(ayar.her_zaman_sor):
        return f"[kurallar] her_zaman_sor: {k}"
    if oto is True:
        return None
    kokler = dict.fromkeys([ayar.kod_kok, ayar.kok])
    return next((f"proje {n}" for k in kokler if (n := claude_md_commit_soruyor(k))), None)


def kurulum_sorusu(kok: Path) -> str | None:
    """Kurulum planı için (MOT-BAS-128): proje kuralı commit'i soruyor ve kişi `[commit] oto`yu buna göre seçmemişse
    nedeni; soru gerekmiyorsa None. Salt okuma; ayar dosyası yoksa ya da bozuksa yalnız CLAUDE.md'ye bakılır."""
    import tomllib

    ham: dict[str, Any] = {}
    with contextlib.suppress(OSError, tomllib.TOMLDecodeError):
        ham = tomllib.loads((kok / ".yolharitasi.toml").read_text(encoding="utf-8"))
    oto = ham.get("commit", {}).get("oto") if isinstance(ham.get("commit"), dict) else None
    if oto is False:
        return None
    sor = ham.get("kurallar", {}).get("her_zaman_sor", []) if isinstance(ham.get("kurallar"), dict) else []
    if (k := commit_sor_kurali(sor if isinstance(sor, list) else [])) and oto is True:
        return f"[kurallar] her_zaman_sor: {k} ama [commit] oto = true"
    if k:
        return f"[kurallar] her_zaman_sor: {k}"
    return None if oto is True else claude_md_commit_soruyor(kok)


def acik_mi(ayar: Ayar) -> bool:
    """`[commit] oto` (varsayılan açık, K-0139); proje kuralı commit'i kişiye soruyorsa kapalı (MOT-BAS-128)."""
    return kapali_nedeni(ayar) is None


def degisenler(ayar: Ayar) -> list[str]:
    from .git import commitlenmemis

    return commitlenmemis(ayar.kod_kok)


def _kasa(ayar: Ayar) -> str:
    """Harita klasörü, kökten göreli ve `/` ile biten; kök dışındaysa boş."""
    try:
        return ayar.harita.relative_to(ayar.kok).as_posix().rstrip("/") + "/"
    except ValueError:
        return ""


def kasa_yollari(ayar: Ayar, degisen: list[str]) -> list[str]:
    kasa = _kasa(ayar)
    return [y for y in degisen if y.startswith(kasa)] if kasa and kasa != "./" else []


def madde_mesaji(m: Madde, onek: str = "yh") -> str:
    """Madde commit iletisi: başlık, sade cümle, kanıt (oto commit ve commit önerisi ortak)."""
    sade = f"{m.deger('sade')}\n\n" if m.deger("sade") else ""
    return (
        f"{onek}: {m.kod} {m.baslik}"[:120]
        + f"\n\n{sade}kanıt: {str(m.deger('kanit') or '-')[:400]}\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
    )


def bagli_yeni_dosyalar(ayar: Ayar, yollar: list[str]) -> list[str]:
    """Commit'e girecek `.py` dosyalarının içe aktardığı, ama git'in henüz izlemediği `.py` dosyaları (MOT-BAS-92).
    Yoksa HEAD temiz klonda ImportError verir. Gizli / dış dosya alınmaz; yalnız içe aktarma satırı sayılır."""
    rc, cikti = _git(ayar.kod_kok, "ls-files", "--others", "--exclude-standard", "-z", "--", "*.py")
    if rc != 0 or not cikti:
        return []
    yeni = [y.replace("\\", "/") for y in cikti.split("\0") if y]
    yeni = [y for y in yeni if not gizli_mi(y) and not _disarida(y) and y not in yollar]
    return _ice_aktarilan(ayar, [y for y in yollar if y.endswith(".py")], yeni)


def _test_mi(y: str) -> bool:
    ad = y.rsplit("/", 1)[-1]
    return y.endswith(".py") and (y.startswith("tests/") or "/tests/" in y or ad.startswith("test_"))


def bagli_degisen_kod(ayar: Ayar, yollar: list[str]) -> list[str]:
    """Commit'e girecek test dosyalarının içe aktardığı, izlenen ama commit dışı değişmiş `.py` dosyaları (MOT-BAS-123;
    ders "Tam takım kırık: test commit'li, kodu commit dışı"). Test commit'e girip onu geçiren kod (başka işle paylaşılan
    motor dosyası) dışarıda kalırsa HEAD'de tam takım kırılır, ağaçta geçer. Yalnız test dosyalarına bakılır: işçi testi
    ağaçtaki kodla koştu, birlikte girmeleri HEAD'i sınanan hâle getirir. Gizli / dış dosya alınmaz."""
    testler = [y for y in yollar if _test_mi(y)]
    if not testler:
        return []
    rc, cikti = _git(ayar.kod_kok, "diff", "--name-only", "--relative", "-z", "HEAD", "--", "*.py")
    if rc != 0 or not cikti:
        return []
    degisen = [y.replace("\\", "/") for y in cikti.split("\0") if y.strip()]
    degisen = [y for y in degisen if not gizli_mi(y) and not _disarida(y) and y not in yollar and not _test_mi(y)]
    return _ice_aktarilan(ayar, testler, degisen)


def _ice_aktarilan(ayar: Ayar, kaynak: list[str], adaylar: list[str]) -> list[str]:
    """`adaylar`dan `kaynak` dosyalarının içe aktarma satırında adı geçenler."""
    import re

    metin = ""
    for y in kaynak:
        with contextlib.suppress(OSError):
            metin += (ayar.kod_kok / y).read_text(encoding="utf-8", errors="replace") + "\n"
    if not metin or not adaylar:
        return []
    # parantezli çok satırlı içe aktarma: `from x import (\n a,\n b,\n)` tek satıra
    metin = re.sub(r"\(([^()]*)\)", lambda e: "(" + e.group(1).replace("\n", " ") + ")", metin)
    bulunan = []
    for y in adaylar:
        ad = re.escape(y.rsplit("/", 1)[-1][:-3])
        kalip = (
            r"^\s*(?:from\s+[\w.]*\b{ad}\b\s+import"
            r"|from\s+[\w.]+\s+import\s+[^\n]*\b{ad}\b|import\s+[^\n]*\b{ad}\b)"
        )
        if re.search(kalip.replace("{ad}", ad), metin, re.M):
            bulunan.append(y)
    return sorted(bulunan)


def indeksi_esitle(kok: Path, yollar: list[str]) -> bool:
    """`add` + `commit --only` sonrası (başarılı da olsa düşse de) bu yolların indeks girdisini HEAD'e eşitler; çalışma
    ağacına dokunmaz. Sahnede değişiklik varken `git merge` başlamaz ("local changes would be overwritten") ve sürücünün
    sonraki her iş birleşimi düşer (test_denetci_93a, yükte). İki yoldan kalır:
    - `commit --only` yolu diskten iki kez okur (önce gerçek indeks, sonra commit'in geçici indeksi); arada öbür yuva
      dosyaya eklerse indekste commit'e girmeyen sürüm kalır.
    - `add` yolların bir kısmını sahneye aldıktan sonra düşer (Windows'ta öbür yazar dosyayı o an açık tutunca
      "Permission denied"); commit atılmaz, yarım sahne kalır.
    Başarısızsa False."""
    return _git(kok, "reset", "-q", "--", *yollar)[0] == 0


def oto_commit(ayar: Ayar, m: Madde, yollar: list[str], onek: str = "yh") -> str | None:
    """Maddenin yolları tek commit (açık dala, K-0140): `git add` + `commit --only`; gizli dosya ayıklanır. Push yok.
    Dönüş kısa sha ya da None (yol yok / hata: olay yazılır)."""
    from . import olay

    temiz = sorted({y for y in yollar if y and not gizli_mi(y) and not _disarida(y)})
    ayiklanan = sorted({y for y in yollar if y and gizli_mi(y)})
    if ayiklanan:
        olay.yaz(ayar.durum_dizini, "oto_commit_gizli", id=m.id, dosya=ayiklanan[:10])
    if not temiz:
        return None
    ek = bagli_yeni_dosyalar(ayar, temiz)  # MOT-BAS-92: commit'lenen kodun içe aktardığı izlenmeyen kardeş dosya
    if ek:
        olay.yaz(ayar.durum_dizini, "oto_commit_bagli", id=m.id, dosya=ek[:10])
        temiz = sorted(set(temiz) | set(ek))
    kod = bagli_degisen_kod(ayar, temiz)  # MOT-BAS-123: test girer de onu geçiren değişmiş kod dışarıda kalmasın
    if kod:
        olay.yaz(ayar.durum_dizini, "oto_commit_kod_eksik", id=m.id, dosya=kod[:10])
        temiz = sorted(set(temiz) | set(kod))
    mesaj = madde_mesaji(m, onek)
    rc, hata = _git(ayar.kod_kok, "add", "-A", "--", *temiz)
    if rc == 0:
        rc, hata = _git(ayar.kod_kok, "commit", "--no-edit", "--no-verify", "-m", mesaj, "--only", "--", *temiz)
    if not indeksi_esitle(ayar.kod_kok, temiz):
        olay.yaz(ayar.durum_dizini, "kos_indeks_esitlenemedi", id=m.id, dosya=temiz[:10])
    if rc != 0:
        olay.yaz(ayar.durum_dizini, "kos_commit_hata", id=m.id, hata=hata[:300])
        return None
    sha = _git(ayar.kod_kok, "rev-parse", "--short", "HEAD")[1]
    with contextlib.suppress(Exception):  # MOT-KOS-68b: biten işin gerçek dosyaları kardeş tahminini besler
        from . import dosya_tahmin

        dosya_tahmin.kaydet_gercek(ayar, m.kod, temiz)
    olay.yaz(ayar.durum_dizini, "kos_commit", id=m.id, sha=sha, dosya=len(temiz), onek=onek)
    return sha


def elle_commit(ayar: Ayar, m: Madde) -> dict[str, Any] | None:
    """Elle `yh bitti` sonrası (K-0139): oturumun yazı kaydı ∪ `dosyalar::` eşleşen değişenler ∪ kasa değişiklikleri.
    Git deposu değilse None (sessiz)."""
    from . import kos
    from .sira import dosyalar

    if _git(ayar.kod_kok, "rev-parse", "--is-inside-work-tree")[0] != 0:
        return None
    degisen = degisenler(ayar)
    kume = {y for y in degisen if not _disarida(y)}
    kayit = set(kos.yazi_kaydi(ayar, m.id, sil=True) or [])
    izinli = [d.rstrip("/") for d in dosyalar(m)]
    kod = {y for y in kume if not gizli_mi(y) and (y in kayit or any(y == d or y.startswith(d + "/") for d in izinli))}
    yollar = sorted(kod | {y for y in kasa_yollari(ayar, degisen) if y in kume})
    sha = oto_commit(ayar, m, yollar, "yh elle") if yollar else None
    if sha:  # MOT-KOS-140: elle kapanış commit'i de sınama kuyruğuna girer
        with contextlib.suppress(Exception):
            kos.sinama_kuyruguna_ekle(ayar, sha)
    kalan = len(kume - set(yollar))  # sahipsiz + gizli: commit'e girmedi, hatırlatılır
    return {"sha": sha, "dosya": len(yollar), "kod": len(kod), "kalan": kalan}


def kanit_commit_disi(ayar: Ayar, m: Madde, kanit: str, surucu: bool = False) -> list[str]:
    """MOT-CEK-19: kanıtın `dosya:` satırındaki commit'lenmemiş yollardan oto commit'e girmeyecek olanlar (boşsa engel yok).
    Elle kapanışta küme `elle_commit` ile aynı: oturumun yazı kaydı ∪ `dosyalar::` ∪ harita kasası. Sürücüde (işçi)
    yazı kaydı yoksa sürücü bütün farkı alır: engel yok; varsa kayıt ∪ kasa. Oto commit kapalıysa, git deposu değilse,
    yol kök dışındaysa, gizli ya da motor artığıysa sayılmaz (zaten commit'e girmez, kapı onu istemez)."""
    from . import kos
    from .kanit import dosya_yollari
    from .sira import dosyalar

    if not acik_mi(ayar):
        return []
    kok = ayar.kod_kok.resolve()
    istenen: list[str] = []
    for p in dosya_yollari(kanit, ayar.kok):
        try:
            istenen.append(p.resolve().relative_to(kok).as_posix())
        except ValueError:
            continue
    if not istenen or _git(ayar.kod_kok, "rev-parse", "--is-inside-work-tree")[0] != 0:
        return []
    degisen = degisenler(ayar)
    kirli = sorted(
        {
            y
            for y in degisen
            if not gizli_mi(y) and not _disarida(y) and any(y == d or y.startswith(d.rstrip("/") + "/") for d in istenen)
        }
    )
    if not kirli:
        return []
    kayit = kos.yazi_kaydi(ayar, m.id)
    if surucu and kayit is None:
        return []
    kume = set(kayit or []) | set(kasa_yollari(ayar, degisen))
    izinli = [] if surucu else [d.rstrip("/") for d in dosyalar(m)]
    return [y for y in kirli if y not in kume and not any(y == d or y.startswith(d + "/") for d in izinli)]


def oturum_maddesi(ayar: Ayar, oturum: str) -> str | None:
    """Bu oturumun açık maddesi: son `basla` / `devral` olayı bu oturumunsa ve sonra `bitti` / `iptal` gelmediyse."""
    from . import olay

    if not oturum:
        return None

    def bul(kayit: list[dict[str, Any]]) -> str | None:
        kapanan: set[str] = set()
        for k in reversed(kayit):
            ad, kim = k.get("olay"), str(k.get("id") or "")
            if ad in ("bitti", "iptal"):
                kapanan.add(kim)
            elif ad in ("basla", "devral") and kim and kim not in kapanan:
                if str(k.get("oturum") or "") == oturum:
                    return kim
                kapanan.add(kim)  # başka oturumun maddesi
        return None

    return olay.oku_son(ayar.durum_dizini, bul)

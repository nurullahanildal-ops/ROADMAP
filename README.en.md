# yol-haritasi (`yh`)

[Türkçe](README.md)

Guides you when you start a new project or get lost in a half-finished one. It builds the right plan, does the right
analysis and asks the right question. It organizes files, shows the project's main map, and keeps the plan moving while you
sleep. It drafts detailed plans, helps with architecture by finding similar projects, saves tokens on large unfinished
projects, and grows ideas through research. An outside agent can drive yh too; its questions go to your phone.

A skill and engine for Claude Code. Type `/yh` in a new chat: Claude tells you where you left off, takes the next task, closes
it with evidence and ends with a NEXT STEP card. The map lives in Obsidian notes; the engine keeps the state, Claude does not
parse notes.

The commands and notes are in Turkish.

## What it does

- **New project:** the start pipeline takes an idea to a plan: goal and scope, similar software, decisions, branches, tasks,
  file layout. No code before the plan is done (code gate).
- **Unfinished project:** say "projeme kur" (install into my project); first a read-only scan, existing plans become tasks.
  Nothing is written without approval.
- **While you sleep:** the night run executes tasks in order through a subagent chain, picks model and effort per task, waits
  at usage limits and leaves a morning report with batched questions.
- **Token savings:** every session starts where you left off with minimal reading; task packets are small and only the needed
  part of the design is read.
- **Where we left off:** last task, next task and unfinished work appear when a session opens.
- **Roadmap note:** the project's table of contents. Done is struck through, unfinished `--`, new ★, now ▶. Also a family tree
  (`Harita.canvas`) and a finish estimate (`Bitiş`).
- **No done without evidence:** a task closes with a commit, test or measurement; if verification fails an issue is opened.
- **Batched questions:** questions come with options and a recommendation, are answered once and never asked again.
- **Outside agent:** another agent drives an idea step by step with `yh fikir baslat "<note>" --json` and
  `yh fikir surdur <id> --json`; questions collect in `yh kutu` and are answered with `yh cevap`. Contract (commands, JSON
  fields, error codes, Turkish): [surucu.md](skills/yh/reference/surucu.md); sending to a phone:
  [kanal.md](skills/yh/reference/kanal.md).
- **Idea pipeline:** say "let's add this"; the idea is researched (already in the project? existing open source?) and placed
  on the map with its evidence.

## Shortcuts

| Command | What it does |
|---|---|
| `/yh` | Continue where you left off (empty = continue) |
| `/yh <ID>` | Start that task |
| `/yh sorular` | Ask pending questions in one round |
| `/yh pano` | Progress + Roadmap in Obsidian |
| `/yh <note>` | Add a note to the previous output |
| `/yh-fikir <note>` | New idea: questions, research, placement on the map |
| `/yh-kos` | Day run: subagent chain, stops when you type |
| `/yh-gece` | Night run: waits at limits, leaves a morning report |
| `/yh-ikinci` | Second agent: runs the item you pick while a run is live, with a conflict check |
| `/yh-sorgula` | Catch wrong decisions and misleading docs before code is written |
| `/yh-soru` | Diagnose what keeps going wrong: evidence, root cause, question round, hand-off to an idea |
| `/yh-yapilanlar` | What the last run did, in plain words |
| `/yh-tumyapilanlar` | Everything done since the start |
| "projeme kur" | `yh-kur` skill: scan + install plan |

Common engine commands: `yh sor kaldigimiz_yer` · `yh sira` · `yh basla` · `yh bitti <ID> --kanit "…"` · `yh ekle` ·
`yh sorun` · `yh devir` · `yh hat durum` · `yh kos durum` · `yh dogrula` · `yh saglik` · `yh gizlilik`

## Install

Requires: Python 3.11+ (standard library only, no extra packages), git, Claude Code. Obsidian is optional, for viewing.

As a plugin (Claude Code):

    /plugin marketplace add https://github.com/nurullahanildal-ops/ROADMAP
    /plugin install yh@yol-haritasi

User-level install (works for the VS Code extension too; one command, project independent; the repo goes to
`~/.yol-haritasi`):

    # Linux / macOS
    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME/.yol-haritasi" && python3 "$HOME/.yol-haritasi/kur.py"

    # Windows (PowerShell)
    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME/.yol-haritasi"; py -3 "$HOME/.yol-haritasi/kur.py"

Update: add `--guncelle` to the same `kur.py` command. The installer never overwrites an existing file without asking.
If the format version went up, the installer says so: in each project run `yh goc` (check), then `yh goc --uygula`.

Uninstall: `python3 "$HOME/.yol-haritasi/kur_kullanici.py" --kaldir` (Windows `py -3`). Only what the installer added
is removed (record `~/.claude/yh-kurulum.json`); `~/.claude` returns to its pre-install state. Then delete `~/.yol-haritasi`.

First step: open Claude Code in your project and type "projeme kur" (unfinished project) or start with `/yh-fikir <idea>`
(new project).

## Remote machine (F-0060)

To run heavy commands on a second Windows machine, add a `[[makine]]` entry to `~/.yolharitasi/makineler.toml` and enable it with `[kos] makineler` in the project; when off, nothing changes. `yh uzak <machine> -- <command>`: HEAD is pushed to a separate branch, runs in its own worktree remotely, and the exit code and log come back. SSH key only (no passwords); anything that looks secret is never sent without asking you. The map and records stay on the main machine only. Details: `docs/TASARIM.md` section 30.

## Second machine: team mode (F-0067)

A laptop or another developer works on the same map without waiting for the main machine and without collisions. Each
machine has its own clone, its own Claude account and its own CPU; coordination goes through git (K-0321).

1. Install yh (Install above), then check the machine: `py -3 "$HOME/.yol-haritasi/kur_kullanici.py" --eksikleri-kur`
   (Linux / macOS `python3`). git, Python, uv, gh and its login, Claude Code, the skill-creator plugin and the VS Code panel
   are checked; each missing piece is asked about and installed. For a second Claude account add `--hesap <dir>`.
2. Clone the project from GitHub.
3. Machine name and role: `git config yh.makine laptop`, `yh ekip kip uye`. On the main machine once: `yh ekip kip ana`.
4. Run `/yh-kos`. Every pick runs `git fetch`; the item is claimed with `refs/yh/sahip/<id>` (two machines never take the
   same item). A member works on `yh/<machine>/<id>`; when the item closes it commits, pushes the branch, `gh pr create`.
5. On the main machine `yh ekip al` lists waiting branches and conflicts; `yh ekip al sina <branch>` tests the merged state
   in a temporary worktree; `yh ekip al birlestir <branch>` merges and regenerates the views. Push is asked. A claim is
   released once the item shows `[x]` on the main branch.

Map notes merge without conflicts: `.gitattributes` binds generated and area notes to yh merge drivers (`yh ekip kip`
registers the drivers in the clone's git config). `_durum/`, `.yolharitasi/`, `.yh-is/` are machine-local and untracked.

## Releases

Changes and versioning: [CHANGELOG.md](CHANGELOG.md) (Turkish). Releases are tagged `vX.Y.Z`.

## License

MIT. See [LICENSE](LICENSE).

The artificial-looking UI sign list (`motor/yolharitasi/arayuz_iz.py`) is adapted from
[heydamir/unslop, CC BY 4.0](https://github.com/heydamir/unslop). No code was copied.

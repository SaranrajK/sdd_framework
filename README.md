# SDD framework (spec-as-source for Claude Code)

Your own framework, kept in one folder. Each app gets a **copy** of it, committed with the app,
so other developers **install nothing**: they clone the app and run `claude`.
Everything, including setting up a new app, is done by talking to Claude.

```
sdd-framework/              ← YOU keep this (one place, your source of truth)
├── sdd.py                  owner / init / update
├── selftest.py             prove every protection works in an app (39 checks)
├── VERSION
├── FRAMEWORK.md            rules Claude follows in every app
├── standards/              spec-rules.md, test-rules.md, code-rules.md
├── agents/                 sdd-builder.md, sdd-test-writer.md
├── commands/               sdd-spec, sdd-change, sdd-build, sdd-check   (copied into each app)
├── owner/                  sdd-init.md, sdd-update.md                (only for you, the owner)
├── scripts/                guard.py, guard_bash.py, session_start.py, check.py, lock.py, rules.py
└── templates/              starting specs, git hooks, CI, VS Code + CLAUDE.md snippets
```

## Who does what

| Person | Commands | Needs |
|---|---|---|
| You (framework owner) | `/sdd-init` to set up an app, `/sdd-update` to refresh it, plus the app commands | this folder + one-time `sdd.py owner` |
| Any developer | `/sdd-spec`, `/sdd-change`, `/sdd-build`, `/sdd-check` (they come with the app) | Claude Code, Python 3, git, pytest |

| Command | Where it lives | Does |
|---|---|---|
| `/sdd-init` | your `~/.claude/commands` | Turns the current folder into an SDD app and commits it |
| `/sdd-update` | your `~/.claude/commands` | Refreshes the app's framework copy (never touches specs/code) |
| `/sdd-spec <prompt>` | each app | Prompt → specs + tests, following your rules. No code |
| `/sdd-change <ID> <change>` | each app | Change, replace or remove specific rules by ID, and only their tests. No code |
| `/sdd-build` | each app | Specs → code (sdd-builder), tests, lock, record |
| `/sdd-check` | each app | All checks, explained |

## One-time setup (you only)
```bash
python3 ~/work/sdd-framework/sdd.py owner
```
This adds `/sdd-init` and `/sdd-update` to **your** Claude, with this folder's path filled in.
Run it again if you move the framework folder.

## Create an app with Claude
```bash
mkdir -p ~/work/my-app && cd ~/work/my-app
claude
```
```
/sdd-init
```
Claude checks the folder, runs `git init` if needed, copies the framework in, commits, and tells you
what was added. Then **restart Claude** (`/exit`, `claude`) so the new commands and protection hooks load:
```
/sdd-spec <what the app is, its language, and how it's used>
```
You can also skip the command and just say: *"Set up this folder as an SDD app with ~/work/sdd-framework."*
(Without Claude: `python3 ~/work/sdd-framework/sdd.py init` in the app folder.)

What the app carries after `/sdd-init`:
```
my-app/
├── CLAUDE.md                     imports .claude/sdd/FRAMEWORK.md
├── .claude/
│   ├── settings.json             hooks: guards + session start
│   ├── agents/sdd-*.md           builder + test writer
│   ├── commands/sdd-*.md         /sdd-spec /sdd-change /sdd-build /sdd-check
│   └── sdd/                      FRAMEWORK.md, standards/, templates/, guards, VERSION
├── .sdd/                         check.py, lock.py, rules.py, build-manifest.json
├── specs/                        ← humans change only this
│   ├── project.md                app-wide rules T1, T2…
│   ├── features/<name>/<name>.md one folder per feature; folder and file share the name
│   └── tests/<name>/test_<name>.py   tests named test_<ID>_…
├── generated/                    code, written only by /sdd-build  ← read-only
├── .githooks/  .github/workflows/sdd.yml  .vscode/settings.json
```

When a developer starts `claude` in a fresh clone, the SessionStart hook turns on the git hooks
and locks `generated/` read-only. There's no setup step for them to forget.

## Specs: one folder per feature, every rule has an ID
```
specs/features/place-number/place-number.md     - **PLC1**: Given …, returns …
specs/tests/place-number/test_place_number.py   def test_PLC1_…():
```
| Want to… | Do |
|---|---|
| See all rules | `python3 .sdd/rules.py list` |
| See one rule + its tests | `python3 .sdd/rules.py show PLC2` |
| Change one rule | `/sdd-change PLC2 use error code WRONG_NUMBER` (keeps the ID, updates only its tests) |
| Replace a rule | `/sdd-change PLC4 <new behaviour>` → PLC4 retired, new rule gets the next ID |
| Remove a rule | `/sdd-change PLC4 remove: <reason>` → struck through, its tests deleted |
| Change an app-wide rule | `/sdd-change T3 <change>` |

IDs are never renumbered or reused. `check.py` fails if a spec isn't at `features/<name>/<name>.md`,
an ID is defined twice, or a rule code is used by two features; it warns about rules without tests
and retired rules that still have tests.

## Protection (all inside the app)
| Layer | Stops |
|---|---|
| guard.py / guard_bash.py (Claude hooks) | Claude editing `generated/`, `.sdd/` or the framework copy; editing specs mid-build |
| read-only files + VS Code read-only | people editing in an editor |
| pre-commit hook | committing hand-edited code |
| CI (`.sdd/check.py`) | merging hand edits, stale code, failing tests |

## Try it: Sudoku, all with Claude
```bash
python3 ~/work/sdd-framework/sdd.py owner      # once per machine
mkdir -p ~/work/sudoku && cd ~/work/sudoku
claude
```
```
/sdd-init A Sudoku game engine
```
`/exit`, then `claude` again:
```
/sdd-spec Sudoku in Python, stdlib only. Code in generated/sudoku/. play(request: dict) -> dict,
          board 9x9, 0 = empty, start puzzle passed as "start". Feature: place a number; return ok
          + new board, or BAD_NUMBER, BAD_POSITION, FIXED_CELL, RULE_BROKEN.
```
Answer its questions and review `specs/`. Then:
```
Commit the specs.
/sdd-build
Commit the build.
```
Check it:
```bash
python3 .sdd/check.py                               # RESULT: PASS
echo "# hack" >> generated/sudoku/__init__.py       # Permission denied (read-only)
python3 ~/work/sdd-framework/selftest.py            # 39/39 passed
```
Act as another developer:
```bash
git clone ~/work/sudoku /tmp/sudoku-dev && cd /tmp/sudoku-dev
claude          # /sdd-spec, /sdd-build, /sdd-check already there; no /sdd-init needed
```

## Prove it works
In a built, committed app: `python3 ~/work/sdd-framework/selftest.py`. It uses a throwaway clone, so your app is never changed.

## Improving the framework later
Edit files in `sdd-framework/` and bump `VERSION`. Then in each app, in Claude:
```
/sdd-update
```
It refreshes `.claude/sdd`, the agents, the commands and the `.sdd` scripts, shows the diff, and asks before committing.
`update` never touches `specs/` or `generated/`.
Apps made before v1.1.0 have flat spec files (`specs/features/<name>.md`): `/sdd-update` offers to move
them into folders, after which you run `/sdd-build` once. Never edit the framework copy inside an app:
the guards block it, so every app stays in step with your source.
If you change files in `owner/`, run `sdd.py owner` again.

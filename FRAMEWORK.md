# SDD framework: spec-as-source rules

This app carries its own copy of the SDD framework in `.claude/sdd/` (copied by `sdd.py init`).
Nothing needs to be installed: clone the app, run `claude`, and the commands below are ready.

## The one rule
Humans change this app ONLY through `specs/`. The code in `generated/` is written ONLY by the
**sdd-builder** agent during `/sdd-build`. Never edit `generated/` any other way: no Edit/Write, no shell
commands, no chmod. If the app behaves wrongly, the spec or a test is wrong: fix it with `/sdd-spec`, then `/sdd-build`.

## Commands
| Command | Does |
|---|---|
| `/sdd-spec <prompt>` | Turn the prompt into rules + tests. No code |
| `/sdd-change <ID> <change>` | Change, replace or remove specific rules by ID (+ their tests). No code |
| `/sdd-build` | sdd-builder turns specs into code; then lock + checks |
| `/sdd-check` | Run all checks and explain failures |
If the user describes a feature or change in plain words, treat it as `/sdd-spec`; if they name rule IDs, `/sdd-change`.
Find any rule: `python3 .sdd/rules.py show <ID>` · list all: `python3 .sdd/rules.py list`.

## App layout
| Path | Written by | What |
|---|---|---|
| `specs/project.md` | `/sdd-spec` | Rules for the WHOLE app (IDs T1, T2…) |
| `specs/features/<name>/<name>.md` | `/sdd-spec`, `/sdd-change` | Rules for ONE feature (IDs with the feature code: PLC1…). Folder and file share the name |
| `specs/tests/<name>/test_<name>.py` | sdd-test-writer agent | Tests that prove each rule, named `test_<ID>_…` |
| `generated/` | sdd-builder agent, only in `/sdd-build` | The code. Read-only at all other times |
| `.sdd/` | framework scripts | Checker, lock tool, rule finder, build record. Never edit |
| `.claude/sdd/`, `.claude/*/sdd-*` | `sdd.py update` | This app's copy of the framework. Never edit here |

## Standards (always follow)
- Writing specs: `.claude/sdd/standards/spec-rules.md`
- Writing tests: `.claude/sdd/standards/test-rules.md`
- Writing code:  `.claude/sdd/standards/code-rules.md`
Precedence: standards → `specs/project.md` → `specs/features/<name>/<name>.md`. Lower levels never contradict higher ones.
App-specific rules belong in `specs/project.md`, never in the standards copy.

## Behaviour
- Unclear? Ask (max 5 questions, each with a suggested answer). Never guess.
- Don't write specs, tests or code in the main conversation. `/sdd-spec` uses the sdd-test-writer; `/sdd-build` uses the sdd-builder.
- Check anytime: `python3 .sdd/check.py`

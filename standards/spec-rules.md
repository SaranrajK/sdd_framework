# Spec rules: how specs are written from a prompt

Read by `/sdd-spec` every time. Edit this file to change how all your apps' specs are written.

## 1. From prompt to rules
1. Find the behaviours in the prompt. One behaviour = one rule.
2. Decide the level of each:
   - whole app (language, layout, interface, data formats, errors, logging, security) → `specs/project.md`, IDs **T1, T2…**
   - one feature → `specs/features/<name>/<name>.md`, IDs with that feature's code (**PLC1, PLC2…**)
3. Add the edge cases from section 5.
4. List what the prompt doesn't decide and ASK (max 5 questions, each with a suggested answer).
5. Never invent behaviour the user didn't ask for.

## 2. Rule format
- One behaviour per rule, as a testable statement:
  `**PLC1**: Given <input>, <interface call> returns <exact result>.`
- Exact values only: error codes, field names, limits. Never "fast", "nice", "short", "gracefully".
- Feature rules use the public interface defined in `specs/project.md`.
- Never repeat a project rule inside a feature. Features follow project rules automatically.
- Every rule is a list line that STARTS with its bold ID: `- **PLC1**: …` (tools find rules this way).
- Feature folder names: short, lowercase, hyphenated (`place-number`). Feature codes: 2–6 capitals, unique (`PLC`).
  Project rules use the code **T**.

| Bad | Good |
|---|---|
| **PLC2**: Handle bad numbers gracefully. | **PLC2**: Given a number not in 1–9, returns status "error" with error_code "BAD_NUMBER". |
| **PLC4**: Don't allow invalid moves. | **PLC4**: Given a number already in the same row, column or 3×3 box, returns error_code "RULE_BROKEN". |

## 3. Rule IDs: how rules are found and changed
- An ID is unique in the whole app and never reused. Each rule code belongs to one spec file only.
- New rule: take the next free ID: `python3 .sdd/rules.py next PLC` (counts retired IDs too).
- Find a rule: `python3 .sdd/rules.py show PLC2` (file, line, text, tests). List all: `rules.py list`.
- Change a rule (same behaviour, made different or clearer): edit that line, KEEP its ID.
- Replace a rule (a different behaviour): retire the old line `- ~~**PLC4**~~ (removed: replaced by PLC7)`,
  add the new rule with the next ID.
- Remove a rule: retire it the same way, with the reason. Never delete the line, never renumber the others.
- A change to one rule that affects others (conflict, order of checks): name those IDs and ask first.

## 4. `specs/project.md` must define before the first build
Language + version · libraries (pinned, or "none") · code layout in `generated/` ·
the public interface tests call (with import path) · data formats · error format.
Defaults (suggest these, then ask):
- Language: Python 3.12, standard library only
- Layout: `generated/<app_name>/` as a Python package
- Interface: one function `<verb>(request: dict) -> dict`, importable as `from generated.<app_name> import <verb>`
- Errors: every reply has `status` "ok" or "error"; errors add `error_code` in UPPER_SNAKE_CASE; never raise to the caller

## 5. Edge cases every feature must consider
Empty input · out of range · wrong type · missing field · duplicate · not found · not allowed.
Each one that matters gets its own rule.

## 6. Feature file layout and shape
```
specs/features/<name>/<name>.md      folder and file have the same name; one spec per folder
specs/tests/<name>/test_<name>.py    its tests (same name)
```
Start from `.claude/sdd/templates/feature.md`. Shape:
```
# Feature: <name>   (rule code: <CODE>)
## Goal
## Rules
## Out of scope
```

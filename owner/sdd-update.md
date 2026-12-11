---
description: Refresh this SDD app's copy of the framework from your framework source
---
Update this app's copy of the SDD framework from `{{FW}}`.

1. If `.sdd/` doesn't exist, stop: this isn't an SDD app (suggest `/sdd-init`).
2. If `git status --porcelain` shows changes, stop and ask the user to commit or stash them first.
3. Run: `python3 "{{FW}}/sdd.py" update`
4. Show `git status --short` and `git diff --stat`. Confirm that nothing under `specs/` or `generated/` changed; if something did, stop and report it.
5. Ask the user whether to commit. If yes: `git add -A && git commit -m "sdd framework update"`.
6. Run `python3 .sdd/check.py`. If "spec layout" fails (feature specs from an older framework version are
   flat files like `specs/features/<name>.md`), offer to move them. If the user agrees, for each one:
   - `mkdir -p specs/features/<name>` then `git mv specs/features/<name>.md specs/features/<name>/<name>.md`
   - if `specs/tests/<name>/` has test files not named `test_<name>.py`, merge them into `test_<name>.py`
     with `git mv` when there is only one
   - `git rm specs/features/_template.md` if it exists (the template now lives in `.claude/sdd/templates/`)
   Commit as "specs: one folder per feature". Moving specs makes the code look stale: tell the user to
   run `/sdd-build` next (the code itself shouldn't change).
7. Tell the user to restart Claude (`/exit`, then `claude`) so updated commands and hooks load.

---
description: SDD framework. Run all checks and explain any failure.
---

1. If `.sdd/` doesn't exist here, say this folder isn't an SDD app (the app owner sets it up with `python3 <sdd-framework>/sdd.py init`).
2. Run `python3 .sdd/check.py` and explain each result in one line with its fix:
   - no hand edits FAIL → someone edited `generated/` outside /sdd-build. Restore it with `git checkout HEAD -- generated/`, then make the change via `/sdd-spec` + `/sdd-build`.
   - code up to date FAIL → specs changed since the last build. Run `/sdd-build`.
   - headers FAIL → run `/sdd-build`.
   - tests FAIL → code doesn't meet a rule, or a test is wrong. Decide which; fix with `/sdd-spec`, then `/sdd-build`.
   - spec layout FAIL → a feature spec isn't at `specs/features/<name>/<name>.md`. Offer to move it with
     `git mv` (and its tests to `specs/tests/<name>/`), then `/sdd-build`.
   - rule IDs FAIL → an ID is defined twice or a rule code is used by two files. Fix with `/sdd-change`.
   - warning: rules with no test → add tests via `/sdd-change <ID> add a test` or `/sdd-spec`.
   To look at any rule: `python3 .sdd/rules.py show <ID>`.
3. Never edit `generated/` to fix anything.

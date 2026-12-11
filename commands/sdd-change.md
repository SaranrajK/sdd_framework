---
description: SDD framework. Change, replace or remove specific spec rules by their IDs. No code.
argument-hint: <RULE-ID ...> <what to change>   e.g. PLC2 use error code WRONG_NUMBER
---

Request: $ARGUMENTS

1. If `.sdd/` doesn't exist here, stop: this folder is not an SDD app.
2. Read `.claude/sdd/standards/spec-rules.md` (section 3 is how rules are changed by ID).
3. Take the rule IDs from the start of the request (e.g. `PLC2`, `T3`, `MOV4 MOV5`).
   If none are given, ask which rule(s) and show `python3 .sdd/rules.py list`.
4. For each ID run `python3 .sdd/rules.py show <ID>`. If an ID isn't found, stop and show the IDs that exist.
   If it's retired, say so and ask whether to add a new rule instead.
5. Decide, per ID, and tell me which:
   - CHANGE: same behaviour, different detail → edit that line in place, keep the ID.
   - REPLACE: a different behaviour → retire the line `~~**ID**~~ (removed: replaced by NEWID)` and add
     the new rule with `python3 .sdd/rules.py next <CODE>`.
   - REMOVE: retire the line with the reason. Never delete it, never renumber others.
6. Check the other rules in the same file and in `specs/project.md`. If the change conflicts with or
   affects another rule (e.g. order of checks), list those IDs and ASK before changing them.
7. Change only the named rules (plus any I approved in step 6). Nothing else in the spec.
8. Use the **sdd-test-writer** agent with the exact list of changed, new and retired IDs. It updates only
   tests named `test_<ID>_…` for those IDs.
9. Do NOT touch `generated/`.
10. Run `python3 .sdd/rules.py show <IDs>` again, and `python3 .sdd/check.py` ("code up to date" failing is expected).
11. Finish with, per ID: before → after (or retired → new ID), and the tests changed.
    Next step: review, commit, `/sdd-build`.

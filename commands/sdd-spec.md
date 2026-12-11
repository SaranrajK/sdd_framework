---
description: SDD framework. Turn your prompt into spec rules and tests. No code.
argument-hint: <what you want the app to do>
---

Prompt: $ARGUMENTS

1. If `.sdd/` doesn't exist here, stop: this folder is not an SDD app. The app owner sets it up once with `python3 <sdd-framework>/sdd.py init`.
2. Read `.claude/sdd/standards/spec-rules.md` and follow it exactly.
3. Read `specs/project.md` and run `python3 .sdd/rules.py list` to see every existing rule ID.
   If project.md still has TODOs, fill it in first (spec-rules.md section 4).
4. If the prompt names rule IDs (e.g. "PLC2 …", "change T3 …"), treat it as `/sdd-change`: change only
   those rules, keep their IDs (spec-rules.md section 3).
5. Otherwise turn the prompt into rules at the right level (project or feature):
   - Changes to an existing feature go into its file `specs/features/<name>/<name>.md`.
   - New feature: create the folder and file with the same name, `specs/features/<name>/<name>.md`,
     starting from `.claude/sdd/templates/feature.md`. Pick a new unique rule code.
   - New IDs: `python3 .sdd/rules.py next <CODE>`. Never renumber or reuse IDs.
6. If anything is undecided, ASK me (max 5 questions, each with a suggested answer) and wait.
7. Use the **sdd-test-writer** agent. Give it the feature name and the exact list of new, changed and
   retired rule IDs. Tests go in `specs/tests/<name>/test_<name>.py`.
8. Do NOT touch `generated/`.
9. Run `python3 .sdd/check.py` and confirm "spec layout" and "rule IDs" pass ("code up to date" failing is expected).
10. Finish with: rules (ID + one line, marked new/changed/retired), test names, open questions. Next step: review, commit, `/sdd-build`.

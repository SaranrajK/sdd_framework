---
description: Set up the current folder as an SDD app (copies your SDD framework into it)
argument-hint: "[optional: what the app is]"
---
Set up the current folder as an SDD app using the framework at `{{FW}}`.

1. Check the folder. Stop and explain if it is the home folder, the framework folder itself, or already an SDD app (`.sdd/` exists; suggest `/sdd-update` instead).
2. If the folder is not a git repo, run `git init`.
3. Run: `python3 "{{FW}}/sdd.py" init`
4. If step 3 fails, show the error and stop.
5. Commit everything: `git add -A && git commit -m "sdd init"`.
6. Report in a short list: what was added (from the script output), and the commit.
7. End with exactly these next steps:
   - Restart Claude in this folder (`/exit`, then `claude`) so the new /sdd-spec, /sdd-build, /sdd-check commands and the protection hooks load.
   - Then describe the app: `/sdd-spec <what the app is, its language, how it is used>`
   If the user gave a description in $ARGUMENTS, show it as the ready-to-paste /sdd-spec line.

Don't write any specs or code here.

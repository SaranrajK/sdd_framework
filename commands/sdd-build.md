---
description: SDD framework. Builder turns the specs into code, then lock and checks.
---

Follow these steps exactly, in order.

1. If `.sdd/` doesn't exist here, stop: this folder is not an SDD app. The app owner sets it up once with `python3 <sdd-framework>/sdd.py init`.
2. `python3 .sdd/check.py`. "Specs changed" is expected. "edited outside /sdd-build" is NOT: stop and tell me.
3. Start the build (unlocks generated/, locks specs/): `python3 .sdd/lock.py begin`
4. Use the **sdd-builder** agent. Tell it which spec files and rule IDs changed since the last build
   (`git diff HEAD -- specs/` plus uncommitted changes), or "first build".
5. End the build, EVEN IF the builder failed (locks generated/ again): `python3 .sdd/lock.py end`
6. If the builder reported an unclear rule or a wrong test, show it to me and stop. Do not record.
7. Record and check: `python3 .sdd/check.py --record`
8. Report: files changed in `generated/`, rule ID → file, and the check result.
   If anything failed, never edit `generated/` or tests yourself. Tell me what to fix with `/sdd-spec`.

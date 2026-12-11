#!/usr/bin/env python3
"""SDD framework guard for Claude's file tools (PreToolUse: Edit|Write|MultiEdit|NotebookEdit).

Active only in SDD apps (folders with .sdd/). Everywhere else it does nothing.
  generated/   writable only during /sdd-build (while .sdd/build.lock exists)
  specs/       locked during /sdd-build (the builder can't change its rules or tests)
  .sdd/        never edited with file tools (framework scripts manage it)
  .claude/sdd/, .claude/agents/sdd-*, .claude/commands/sdd-*   the app's copy of the framework:
               updated only with `sdd.py update` from the framework source
Exit code 2 = block the edit; the message is shown to Claude.
"""
import json
import os
import sys
from pathlib import Path


def block(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(2)


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
    if not (root / ".sdd").is_dir():
        sys.exit(0)

    ti = data.get("tool_input") or {}
    file_path = ti.get("file_path") or ti.get("notebook_path")
    if not file_path:
        sys.exit(0)
    target = Path(file_path)
    if not target.is_absolute():
        target = root / target
    try:
        parts = target.resolve().relative_to(root).parts
    except ValueError:
        sys.exit(0)
    if not parts:
        sys.exit(0)

    building = (root / ".sdd" / "build.lock").exists()
    if parts[:2] == (".claude", "sdd") or (
        len(parts) == 3 and parts[0] == ".claude" and parts[1] in ("agents", "commands")
        and parts[2].startswith("sdd-")
    ):
        block("This is the app's copy of the SDD framework. Change the framework source and run "
              "`python3 <sdd-framework>/sdd.py update` instead.")
    if parts[0] == ".sdd":
        block(".sdd/ is managed by the SDD framework scripts. Don't edit it.")
    if parts[0] == "generated" and not building:
        block("generated/ is written only by the sdd-builder during /sdd-build. "
              "Change the spec with /sdd-spec, then run /sdd-build.")
    if parts[0] == "specs" and building:
        block("specs/ and tests are locked during /sdd-build. "
              "If a rule or test looks wrong, stop and report its ID.")
    sys.exit(0)


if __name__ == "__main__":
    main()

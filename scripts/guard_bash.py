#!/usr/bin/env python3
"""SDD framework guard for Claude's shell commands (PreToolUse: Bash).

Active only in SDD apps (folders with .sdd/). Blocks shell commands that would change protected
paths outside the allowed window:
  not building: commands that write to generated/ or .sdd/ (sed -i, >, mv, cp, rm, chmod, ...)
  building:     commands that write to specs/ or .sdd/build-manifest.json
Framework scripts (.sdd/check.py, .sdd/lock.py) are always allowed.
This is a safety net for Claude; the manifest check catches anything else.
"""
import json
import os
import re
import sys
from pathlib import Path

ALLOWED = re.compile(
    r"python3?\s+(?:\./)?(?:\.sdd/(?:check|lock|rules)\.py)[^;&|]*"
)
HARMLESS_REDIRECTS = re.compile(r"\d?>&\d|\d?>>?\s*/dev/null")
WRITE_OPS = re.compile(
    r">|\btee\b|\bsed\s+(?:-[a-zA-Z]*\s+)*-i|\bperl\s+-[a-zA-Z]*i|\bmv\b|\bcp\b|\brm\b|\brmdir\b|"
    r"\btouch\b|\bchmod\b|\bchflags\b|\bchown\b|\bln\b|\btruncate\b|\bdd\b|\binstall\b|\brsync\b|"
    r"\bpython3?\s+-c\b|\bnode\s+-e\b|\bwrite_text\b|open\("
)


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
    command = (data.get("tool_input") or {}).get("command") or ""
    if not command:
        sys.exit(0)

    rest = ALLOWED.sub(" ", command)          # framework scripts are fine
    rest = HARMLESS_REDIRECTS.sub(" ", rest)  # 2>&1, >/dev/null are fine
    if not WRITE_OPS.search(rest):
        sys.exit(0)                           # read-only command (ls, cat, grep, pytest, git status…)

    building = (root / ".sdd" / "build.lock").exists()
    touches = lambda name: re.search(rf"(?<![\w.-]){re.escape(name)}(?:/|\b)", rest)

    if not building and touches("generated"):
        block("This shell command would change generated/, which only the sdd-builder may change "
              "during /sdd-build. Use /sdd-spec, then /sdd-build.")
    if re.search(r"\.claude/(?:sdd\b|agents/sdd-|commands/sdd-)", rest):
        block("This would change the app's copy of the SDD framework. Use `sdd.py update` from the framework source.")
    if touches(".sdd"):
        block("This shell command would change .sdd/, which only the framework scripts manage.")
    if building and touches("specs"):
        block("specs/ and tests are locked during /sdd-build. Report the rule ID instead.")
    sys.exit(0)


if __name__ == "__main__":
    main()

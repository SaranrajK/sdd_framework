#!/usr/bin/env python3
"""SDD framework SessionStart hook: runs when anyone starts Claude Code in this app.

Makes a fresh clone protected without any install:
  - turns on the app's git hooks (git config is local, so a clone doesn't have them yet)
  - locks generated/ read-only (a fresh clone checks files out as writable)
Silent and safe to run every time.
"""
import os
import subprocess
import sys
from pathlib import Path

root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
if not (root / ".sdd").is_dir():
    sys.exit(0)

if (root / ".git").exists() and (root / ".githooks").is_dir():
    current = subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=root,
                             capture_output=True, text=True).stdout.strip()
    if current != ".githooks":
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=root, check=False)

lock = root / ".sdd" / "lock.py"
if lock.exists():
    subprocess.run([sys.executable, str(lock), "lock"], cwd=root, capture_output=True, check=False)
sys.exit(0)

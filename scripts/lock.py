#!/usr/bin/env python3
"""Locks and unlocks generated/ on disk. Copied into each app as .sdd/lock.py by sdd.py init.

  python3 .sdd/lock.py begin    start a build: create .sdd/build.lock, make generated/ writable
  python3 .sdd/lock.py end      end a build:   remove .sdd/build.lock, make generated/ read-only
  python3 .sdd/lock.py lock     make generated/ read-only (used by git hooks after pull/checkout)
  python3 .sdd/lock.py status   show whether a build is running and whether generated/ is locked

Only files are made read-only (not folders), so git pull/checkout keep working.
"""
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATED = ROOT / "generated"
LOCKFILE = ROOT / ".sdd" / "build.lock"
WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def code_files():
    if not GENERATED.exists():
        return []
    return [p for p in GENERATED.rglob("*") if p.is_file() and "__pycache__" not in p.parts]


def set_readonly(readonly: bool) -> int:
    count = 0
    for p in code_files():
        mode = p.stat().st_mode
        new = (mode & ~WRITE_BITS) if readonly else (mode | stat.S_IWUSR)
        if new != mode:
            os.chmod(p, new)
            count += 1
    return count


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "begin":
        LOCKFILE.parent.mkdir(exist_ok=True)
        LOCKFILE.write_text("build in progress\n")
        set_readonly(False)
        print("build started: generated/ writable, specs/ locked")
    elif cmd == "end":
        LOCKFILE.unlink(missing_ok=True)
        set_readonly(True)
        print("build ended: generated/ read-only, specs/ unlocked")
    elif cmd == "lock":
        if LOCKFILE.exists():
            print("build in progress: not locking")
            return 0
        set_readonly(True)
        print("generated/ read-only")
    elif cmd == "status":
        files = code_files()
        writable = [p for p in files if p.stat().st_mode & stat.S_IWUSR]
        print(f"build running: {'yes' if LOCKFILE.exists() else 'no'}")
        print(f"generated/ files: {len(files)}, writable: {len(writable)}")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

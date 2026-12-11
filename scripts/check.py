#!/usr/bin/env python3
"""SDD framework checks. Copied into each app as .sdd/check.py by sdd.py init (so CI can run it).

  python3 .sdd/check.py               all checks
  python3 .sdd/check.py --record      record this build (end of /sdd-build), then all checks
  python3 .sdd/check.py --guard-only  only hand-edit + header checks (used by the git pre-commit hook)

Checks:
  1. Hand edits    generated/ differs from the last recorded build      → FAIL
  2. Stale code    specs changed since the last build                   → FAIL (run /sdd-build)
  3. Headers       a generated code file lacks the GENERATED header     → FAIL
  4. Spec layout   a feature spec not at specs/features/<name>/<name>.md → FAIL
  5. Rule IDs      an ID defined twice, or a rule code used by two files → FAIL
  6. Coverage      an active feature rule has no test_<ID>_… test       → WARNING
                   a retired rule still has a test                      → WARNING
  7. Tests         pytest on specs/tests/                               → FAIL if any test fails
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS, GENERATED, TESTS = ROOT / "specs", ROOT / "generated", ROOT / "specs" / "tests"
MANIFEST = ROOT / ".sdd" / "build-manifest.json"
LOCKFILE = ROOT / ".sdd" / "build.lock"
HEADER = "GENERATED FROM SPEC"
CODE_SUFFIXES = {".py", ".js", ".ts", ".sql", ".sh", ".yaml", ".yml", ".toml", ".txt", ".md"}
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules  # noqa: E402  (.sdd/rules.py, copied next to this file)
IGNORED = {"__pycache__", ".pytest_cache", ".DS_Store"}


def files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not IGNORED.intersection(p.parts) and p.suffix != ".pyc")


def fingerprint(folder: Path) -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files(folder)}


def changes(old: dict, new: dict) -> list[str]:
    return ([f"added    {k}" for k in sorted(new.keys() - old.keys())]
            + [f"removed  {k}" for k in sorted(old.keys() - new.keys())]
            + [f"modified {k}" for k in sorted(old.keys() & new.keys()) if old[k] != new[k]])


def missing_headers() -> list[str]:
    bad = []
    for p in files(GENERATED):
        if p.suffix in CODE_SUFFIXES:
            head = p.read_text(encoding="utf-8", errors="ignore").splitlines()[:3]
            if not any(HEADER in line for line in head):
                bad.append(p.relative_to(ROOT).as_posix())
    return bad


def untested_rules() -> list[str]:
    return sorted(r["id"] for r in rules.rules()
                  if not r["retired"] and r["file"] != "specs/project.md" and not rules.tests_for(r["id"]))


def layout_problems() -> list[str]:
    """Every feature spec must be specs/features/<name>/<name>.md (names starting with _ are ignored)."""
    feats, bad = SPECS / "features", []
    if not feats.is_dir():
        return bad
    for p in sorted(feats.iterdir()):
        if p.name.startswith(("_", ".")) or p.name in IGNORED:
            continue
        if p.is_file():
            bad.append(f"{p.relative_to(ROOT).as_posix()} → move to specs/features/{p.stem}/{p.stem}.md")
        elif not (p / f"{p.name}.md").exists():
            bad.append(f"{p.relative_to(ROOT).as_posix()}/ has no {p.name}.md")
        else:
            for extra in sorted(q for q in p.iterdir() if q.suffix == ".md" and q.name != f"{p.name}.md"):
                bad.append(f"{extra.relative_to(ROOT).as_posix()} → one spec per folder: merge into {p.name}.md")
    return bad


def id_problems() -> list[str]:
    """IDs are unique across the app; each rule code belongs to exactly one spec file."""
    seen: dict[str, str] = {}
    code_files: dict[str, set] = {}
    bad = []
    for r in rules.rules():
        where = f"{r['file']}:{r['line']}"
        if r["id"] in seen:
            bad.append(f"{r['id']} defined twice: {seen[r['id']]} and {where}")
        seen.setdefault(r["id"], where)
        code_files.setdefault(r["code"], set()).add(r["file"])
    for code, fs in sorted(code_files.items()):
        if len(fs) > 1:
            bad.append(f"rule code {code} used in {len(fs)} files: {', '.join(sorted(fs))}")
    return bad


def record() -> int:
    if not files(GENERATED):
        print("error: generated/ is empty, nothing to record.", file=sys.stderr)
        return 1
    bad = missing_headers()
    if bad:
        print("error: generated files without the GENERATED FROM SPEC header:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    MANIFEST.write_text(json.dumps({
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "specs": fingerprint(SPECS),
        "generated": fingerprint(GENERATED),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("recorded build")
    return 0


def guard_only() -> int:
    """Fast check for the pre-commit hook: block commits of hand-edited generated code."""
    if LOCKFILE.exists():
        print("Commit blocked: a build is in progress (.sdd/build.lock exists). Finish /sdd-build first.")
        return 1
    if not files(GENERATED):
        return 0
    if not MANIFEST.exists():
        print("Commit blocked: generated/ has files but no build record. Build via /sdd-build.")
        return 1
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    hand = changes(m.get("generated", {}), fingerprint(GENERATED))
    bad = missing_headers()
    if hand or bad:
        print("Commit blocked: generated/ was edited outside /sdd-build:")
        for line in hand + [f"no header {b}" for b in bad]:
            print(f"    {line}")
        print("Restore it with: git checkout HEAD -- generated/   then change the spec with /sdd-spec and run /sdd-build.")
        return 1
    return 0


def check() -> int:
    results: list[tuple[str, bool, str]] = []

    gaps = untested_rules()
    if gaps:
        print("warning: rules with no test: " + ", ".join(gaps))
    leftover = sorted(r["id"] for r in rules.rules() if r["retired"] and rules.tests_for(r["id"]))
    if leftover:
        print("warning: retired rules that still have tests (delete them): " + ", ".join(leftover))
    layout = layout_problems()
    results.append(("spec layout", not layout, "\n    " + "\n    ".join(layout) if layout else ""))
    ids = id_problems()
    results.append(("rule IDs", not ids, "\n    " + "\n    ".join(ids) if ids else ""))

    has_code = bool(files(GENERATED))
    if not MANIFEST.exists():
        if has_code:
            results.append(("build record", False, "generated/ has files but no build record. Build via /sdd-build"))
        else:
            print("notice: no build yet. Write specs with /sdd-spec, then run /sdd-build.")
            results.append(("build record", True, "no build yet"))
    else:
        m = json.loads(MANIFEST.read_text(encoding="utf-8"))
        hand = changes(m.get("generated", {}), fingerprint(GENERATED))
        stale = changes(m.get("specs", {}), fingerprint(SPECS))
        results.append(("no hand edits", not hand,
                        "generated/ was edited outside /sdd-build:\n    " + "\n    ".join(hand) if hand else ""))
        results.append(("code up to date", not stale,
                        "specs changed since last build. Run /sdd-build:\n    " + "\n    ".join(stale) if stale else ""))
        bad = missing_headers()
        results.append(("headers", not bad, ", ".join(bad)))

    if has_code:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "--import-mode=importlib", str(TESTS)], cwd=ROOT).returncode
        note = "no tests found. Every rule needs a test" if code == 5 else ""
        results.append(("tests", code == 0, note))

    print("\n" + "=" * 50)
    for name, ok, note in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {note}" if note and not ok else ""))
    passed = all(ok for _, ok, _ in results)
    print(f"\nRESULT: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--record", action="store_true", help="record this build, then check")
    ap.add_argument("--guard-only", action="store_true", help="only hand-edit + header checks (pre-commit)")
    args = ap.parse_args()
    if args.guard_only:
        return guard_only()
    if args.record:
        code = record()
        if code:
            return code
    return check()


if __name__ == "__main__":
    sys.exit(main())

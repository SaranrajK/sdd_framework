#!/usr/bin/env python3
"""SDD framework: find spec rules by ID. Copied into each app as .sdd/rules.py by sdd.py init.

  python3 .sdd/rules.py list            every rule ID: file, line, status, text
  python3 .sdd/rules.py show PLC2 [T3]  one rule: where it is, full text, the tests that cover it
  python3 .sdd/rules.py next PLC        next free ID for a rule code (counts retired IDs too)

Specs live in specs/project.md (T-rules) and specs/features/<name>/<name>.md (feature rules).
A rule is a list line that starts with its bold ID:  - **PLC1**: Given …, returns ….
A retired rule is struck through:                  - ~~**PLC4**~~ (removed: reason)
Read-only: never changes a file.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS, TESTS = ROOT / "specs", ROOT / "specs" / "tests"
RULE_LINE = re.compile(r"^\s*[-*]\s*(~~)?\*\*([A-Z]{1,6})(\d+)\*\*(~~)?\s*:?\s*(.*)$")


def spec_files() -> list[Path]:
    """project.md first, then every specs/features/<name>/<name>.md (folders starting with _ skipped)."""
    out = [SPECS / "project.md"] if (SPECS / "project.md").exists() else []
    feats = SPECS / "features"
    if feats.is_dir():
        for folder in sorted(p for p in feats.iterdir() if p.is_dir() and not p.name.startswith("_")):
            spec = folder / f"{folder.name}.md"
            if spec.exists():
                out.append(spec)
    return out


def rules() -> list[dict]:
    found = []
    for spec in spec_files():
        text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"),
                      spec.read_text(encoding="utf-8"), flags=re.S)
        for n, line in enumerate(text.splitlines(), 1):
            m = RULE_LINE.match(line)
            if m:
                found.append({
                    "id": m.group(2) + m.group(3), "code": m.group(2), "num": int(m.group(3)),
                    "retired": bool(m.group(1)), "file": spec.relative_to(ROOT).as_posix(),
                    "line": n, "text": m.group(5).strip(),
                })
    return found


def tests_for(rule_id: str) -> list[str]:
    """Test functions named test_<ID>_… (the name is how a test says which rule it covers)."""
    pat = re.compile(rf"^\s*def\s+(test_{rule_id}(?:_\w*)?)\s*\(", re.M)
    hits = []
    if TESTS.is_dir():
        for p in sorted(TESTS.rglob("test_*.py")):
            src = p.read_text(encoding="utf-8", errors="ignore")
            for m in pat.finditer(src):
                hits.append(f"{p.relative_to(ROOT).as_posix()}:{src[:m.start()].count(chr(10)) + 1}  {m.group(1)}")
    return hits


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] not in ("list", "show", "next"):
        print(__doc__)
        return 1
    all_rules = rules()
    if args[0] == "list":
        if not all_rules:
            print("no rules yet. Write specs with /sdd-spec.")
        for r in all_rules:
            status = "retired" if r["retired"] else "active "
            print(f"{r['id']:<8} {status} {r['file']}:{r['line']}  {r['text'][:90]}")
        return 0
    if args[0] == "next":
        if len(args) != 2 or not re.fullmatch(r"[A-Z]{1,6}", args[1]):
            print("usage: rules.py next <CODE>   e.g. rules.py next PLC")
            return 1
        nums = [r["num"] for r in all_rules if r["code"] == args[1]]
        print(f"{args[1]}{max(nums, default=0) + 1}")
        return 0
    # show
    ids = [a.upper() for a in args[1:]]
    if not ids:
        print("usage: rules.py show <ID> [<ID> ...]")
        return 1
    missing = 0
    for rid in ids:
        matches = [r for r in all_rules if r["id"] == rid]
        if not matches:
            missing += 1
            near = sorted({r["id"] for r in all_rules if r["code"] == re.sub(r"\d+$", "", rid)})
            print(f"{rid}: not found." + (f" Rules with that code: {', '.join(near)}" if near else
                                        " Run `python3 .sdd/rules.py list` to see all IDs."))
            continue
        for r in matches:
            print(f"{r['id']}  ({'retired' if r['retired'] else 'active'})  {r['file']}:{r['line']}")
            print(f"  rule:  {r['text']}")
            tests = tests_for(rid)
            print("  tests: " + ("\n         ".join(tests) if tests else "none"))
        if len(matches) > 1:
            print(f"  warning: {rid} is defined {len(matches)} times; IDs must be unique.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

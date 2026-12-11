#!/usr/bin/env python3
"""SDD framework self-test: proves every protection feature works for an app.

Run inside a built, committed SDD app:
    python3 /path/to/sdd-framework/selftest.py

It works on a throwaway clone in a temp folder, so your app is never changed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FW = Path(__file__).resolve().parent
APP = Path.cwd()
results: list[tuple[str, bool, str]] = []


def run(cmd, cwd, env=None, stdin=None):
    p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True,
                       env={**os.environ, **(env or {})}, shell=isinstance(cmd, str))
    return p.returncode, (p.stdout + p.stderr)


def test(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


def guard(app, script, payload):
    code, _ = run([sys.executable, f".claude/sdd/{script}"], app,
                  {"CLAUDE_PROJECT_DIR": str(app)}, json.dumps({"tool_input": payload}))
    return code


def edit(app, path):
    return guard(app, "guard.py", {"file_path": path})


def shell(app, command):
    return guard(app, "guard_bash.py", {"command": command})


def writable(path: Path) -> bool:
    try:
        with open(path, "a"):
            return True
    except PermissionError:
        return False


def first_code_file(app: Path) -> str:
    files = sorted(p for p in (app / "generated").rglob("*.py") if "__pycache__" not in p.parts)
    return str(files[-1].relative_to(app)) if files else ""


def first_spec(app: Path) -> str:
    files = sorted(f for f in (app / "specs" / "features").glob("*/*.md")
                   if f.stem == f.parent.name and not f.parent.name.startswith("_"))
    return str(files[0].relative_to(app)) if files else "specs/project.md"


def active_code(app: Path, spec: str) -> str:
    """The rule code used in a feature spec (e.g. PLC), so a test rule stays in the same code."""
    import re
    m = re.search(r"^\s*[-*]\s*\*\*([A-Z]{1,6})\d+\*\*", (app / spec).read_text(), re.M)
    return m.group(1) if m else ""


def main() -> int:
    if not (APP / ".sdd" / "build-manifest.json").exists():
        print("Run this inside an SDD app that has been built (/sdd-build) and committed.")
        return 1
    if run("git status --porcelain", APP)[1].strip():
        print("Commit your changes first (git status must be clean), then run again.")
        return 1
    root_user = hasattr(os, "geteuid") and os.geteuid() == 0
    tmp = Path(tempfile.mkdtemp(prefix="sdd-selftest-"))
    try:
        # A pretend teammate: fresh clone, empty home folder, nothing installed.
        clone, home = tmp / "app", tmp / "home"
        home.mkdir()
        run(["git", "clone", "-q", str(APP), str(clone)], tmp)
        run("git config user.email t@t && git config user.name selftest", clone)
        code_file, spec = first_code_file(clone), first_spec(clone)
        env = {"HOME": str(home), "CLAUDE_PROJECT_DIR": str(clone)}

        print("\n1. Fresh clone, nothing installed")
        test("commands are in the app", all((clone / f".claude/commands/sdd-{c}.md").exists()
                                             for c in ("spec", "build", "check")))
        test("agents are in the app", all((clone / f".claude/agents/sdd-{a}.md").exists()
                                           for a in ("builder", "test-writer")))
        hooks = json.loads((clone / ".claude/settings.json").read_text()).get("hooks", {})
        test("Claude hooks are configured", "PreToolUse" in hooks and "SessionStart" in hooks)
        test("CLAUDE.md loads the framework", "@.claude/sdd/FRAMEWORK.md" in (clone / "CLAUDE.md").read_text())

        print("\n2. Claude starts (SessionStart hook)")
        run([sys.executable, ".claude/sdd/session_start.py"], clone, env)
        test("git hooks turned on", run("git config --get core.hooksPath", clone)[1].strip() == ".githooks")
        if root_user:
            test("generated/ locked read-only (skipped: running as root)", True)
        else:
            test("generated/ locked read-only", not writable(clone / code_file), code_file)

        print("\n3. Guard: Claude's file edits")
        test("blocks editing generated code", edit(clone, code_file) == 2)
        test("blocks editing .sdd/", edit(clone, ".sdd/check.py") == 2)
        test("blocks editing the framework copy", edit(clone, ".claude/sdd/standards/spec-rules.md") == 2)
        test("blocks editing an sdd command", edit(clone, ".claude/commands/sdd-build.md") == 2)
        test("allows editing specs", edit(clone, spec) == 0)
        test("allows editing other files", edit(clone, "notes/todo.md") == 0)

        print("\n4. Guard: Claude's shell commands")
        test("blocks sed -i on generated code", shell(clone, f"sed -i 's/a/b/' {code_file}") == 2)
        test("blocks > redirect into generated", shell(clone, f"echo x > {code_file}") == 2)
        test("blocks rm in generated", shell(clone, "rm -rf generated") == 2)
        test("blocks chmod on generated", shell(clone, f"chmod u+w {code_file}") == 2)
        test("blocks python -c writing generated",
             shell(clone, f"python3 -c \"open('{code_file}','w')\"") == 2)
        test("blocks changing .sdd/", shell(clone, "rm .sdd/build-manifest.json") == 2)
        test("allows reading generated code", shell(clone, f"cat {code_file}") == 0)
        test("allows running tests", shell(clone, "python3 -m pytest -q specs/tests") == 0)
        test("allows framework checks", shell(clone, "python3 .sdd/check.py") == 0)
        test("allows the rule finder", shell(clone, "python3 .sdd/rules.py show T1") == 0)

        print("\n5. During a build (/sdd-build unlocks generated/, locks specs/)")
        run([sys.executable, ".sdd/lock.py", "begin"], clone)
        test("allows builder to edit generated code", edit(clone, code_file) == 0)
        test("blocks editing specs mid-build", edit(clone, spec) == 2)
        code, out = run([sys.executable, ".sdd/check.py", "--guard-only"], clone)
        test("blocks committing mid-build", code != 0)
        run([sys.executable, ".sdd/lock.py", "end"], clone)
        test("after build: generated/ locked again",
             root_user or not writable(clone / code_file))
        test("after build: specs editable again", edit(clone, spec) == 0)

        print("\n6. Checks on a clean app")
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("full check passes", code == 0 and "RESULT: PASS" in out, out.strip().splitlines()[-1] if out.strip() else "")

        print("\n7. A person hand-edits the code")
        target = clone / code_file
        target.chmod(0o644)
        with open(target, "a") as f:
            f.write("\n# hand edit\n")
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("check detects the hand edit", code != 0 and "[FAIL] no hand edits" in out)
        run(["git", "add", "-A"], clone)
        code, out = run(["git", "commit", "-qm", "hack"], clone)
        test("pre-commit blocks the commit", code != 0 and "Commit blocked" in out)
        run("git reset -q && git checkout -q HEAD -- generated/", clone)
        run([sys.executable, ".sdd/lock.py", "lock"], clone)
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("restore with git checkout HEAD -- generated/", code == 0)

        print("\n8. Specs change but nobody rebuilds")
        with open(clone / spec, "a") as f:
            f.write("\n<!-- edited -->\n")
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("check reports stale code", code != 0 and "[FAIL] code up to date" in out)
        run(["git", "checkout", "-q", "--", spec], clone)

        print("\n9. A rule without a test")
        with open(clone / spec, "a") as f:
            f.write("\n- **" + (active_code(clone, spec) or "ZZZ") + "999**: Given nothing, returns nothing.\n")
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("check warns about the untested rule", "999" in out and "rules with no test" in out)
        run(["git", "checkout", "-q", "--", spec], clone)

        print("\n9b. Specs: one folder per feature, rules found by ID")
        code, out = run([sys.executable, ".sdd/rules.py", "list"], clone)
        active = [line.split()[0] for line in out.splitlines() if " active " in line
                  and "specs/project.md" not in line]
        test("rules.py lists the feature rules", code == 0 and active, out.strip()[:200])
        if active:
            code, out = run([sys.executable, ".sdd/rules.py", "show", active[0]], clone)
            test(f"rules.py show {active[0]} finds the rule and its test",
                 code == 0 and spec in out and f"test_{active[0]}" in out, out.strip()[:300])
        code, out = run([sys.executable, ".sdd/rules.py", "show", "NOPE1"], clone)
        test("rules.py reports an unknown ID", code != 0 and "not found" in out)
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("check passes spec layout + rule IDs", "[PASS] spec layout" in out and "[PASS] rule IDs" in out)
        flat = clone / "specs" / "features" / "loose.md"
        flat.write_text("# Feature: loose\n")
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("check fails a flat spec file (not <name>/<name>.md)", code != 0 and "[FAIL] spec layout" in out)
        flat.unlink()
        if active:
            with open(clone / spec, "a") as f:
                f.write(f"\n- **{active[0]}**: duplicate of an existing ID.\n")
            code, out = run([sys.executable, ".sdd/check.py"], clone)
            test("check fails a duplicate rule ID", code != 0 and "[FAIL] rule IDs" in out)
            run(["git", "checkout", "-q", "--", spec], clone)

        print("\n10. Code missing the GENERATED header")
        run([sys.executable, ".sdd/lock.py", "begin"], clone)
        extra = clone / "generated" / "_selftest_extra.py"
        extra.write_text("x = 1\n")
        run([sys.executable, ".sdd/lock.py", "end"], clone)
        code, out = run([sys.executable, ".sdd/check.py", "--record"], clone)
        test("build record refuses code without header", code != 0)
        extra.chmod(0o644)
        extra.unlink()

        print("\n11. Git rewrites files (checkout / pull)")
        run("git checkout -q -b selftest-branch && git checkout -q -", clone)
        test("post-checkout re-locks generated/", root_user or not writable(clone / code_file))

        print("\n12. Framework update")
        code, out = run([sys.executable, str(FW / "sdd.py"), "update"], clone)
        changed = run("git status --porcelain specs generated", clone)[1].strip()
        test("sdd.py update runs", code == 0, out.strip()[-200:])
        test("update leaves specs/ and generated/ alone", not changed, changed)
        h = json.loads((clone / ".claude/settings.json").read_text())["hooks"]
        test("update doesn't duplicate hooks", len(h["PreToolUse"]) == 2 and len(h["SessionStart"]) == 1)
        code, out = run([sys.executable, ".sdd/check.py"], clone)
        test("app still passes after update", code == 0)

        print("\n13. CI workflow")
        ci = clone / ".github/workflows/sdd.yml"
        test("CI runs the same check", ci.exists() and ".sdd/check.py" in ci.read_text())
    finally:
        for p in tmp.rglob("*"):
            try:
                p.chmod(0o755 if p.is_dir() else 0o644)
            except OSError:
                pass
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [r for r in results if not r[1]]
    print("\n" + "=" * 50)
    print(f"{len(results) - len(failed)}/{len(results)} passed" + ("" if not failed else ":  FAILED: " + ", ".join(n for n, _, _ in failed)))
    print(f"RESULT: {'PASS' if not failed else 'FAIL'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())

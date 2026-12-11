#!/usr/bin/env python3
"""SDD framework: copy the framework into an app. Run from inside the app folder.

  python3 /path/to/sdd-framework/sdd.py owner     once per machine, for YOU only: adds /sdd-init and
                                                  /sdd-update to your Claude, so Claude can do the rest
  python3 /path/to/sdd-framework/sdd.py init      set up this folder as an SDD app (once)
  python3 /path/to/sdd-framework/sdd.py update    refresh this app's copy of the framework
                                                  (never touches specs/ or generated/)

The app gets its own copy of the framework (in .claude/ and .sdd/), committed with the app,
so other developers only need to clone the app and run `claude`. Nothing to install.
"""
import datetime as dt
import json
import shutil
import stat
import subprocess
import sys
from pathlib import Path

FW = Path(__file__).resolve().parent
T = FW / "templates"
APP = Path.cwd()
VERSION = (FW / "VERSION").read_text().strip() if (FW / "VERSION").exists() else "dev"
log: list[str] = []


def copy(src: Path, rel: str, executable: bool = False) -> None:
    dst = APP / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.chmod(dst.stat().st_mode | stat.S_IWUSR)
    shutil.copyfile(src, dst)
    if executable:
        dst.chmod(dst.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    log.append(f"  + {rel}")


def copy_if_missing(src: Path, rel: str) -> None:
    if (APP / rel).exists():
        log.append(f"  = {rel} (kept)")
    else:
        copy(src, rel)


def framework_files() -> None:
    """Files the framework owns. Overwritten on every init/update."""
    copy(FW / "FRAMEWORK.md", ".claude/sdd/FRAMEWORK.md")
    for f in sorted((FW / "standards").glob("*.md")):
        copy(f, f".claude/sdd/standards/{f.name}")
    for name in ("guard.py", "guard_bash.py", "session_start.py"):
        copy(FW / "scripts" / name, f".claude/sdd/{name}", executable=True)
    for kind in ("agents", "commands"):
        for f in sorted((FW / kind).glob("sdd-*.md")):
            copy(f, f".claude/{kind}/{f.name}")
    copy(T / "specs" / "feature.md", ".claude/sdd/templates/feature.md")
    copy(FW / "scripts" / "check.py", ".sdd/check.py", executable=True)
    copy(FW / "scripts" / "rules.py", ".sdd/rules.py", executable=True)
    copy(FW / "scripts" / "lock.py", ".sdd/lock.py", executable=True)
    for hook in ("pre-commit", "post-checkout", "post-merge"):
        copy(T / "githooks" / hook, f".githooks/{hook}", executable=True)
    copy(T / "ci.yml", ".github/workflows/sdd.yml")
    (APP / ".claude/sdd/VERSION").write_text(
        f"sdd-framework {VERSION}\ncopied {dt.date.today().isoformat()} from {FW}\n")
    log.append("  + .claude/sdd/VERSION")


def claude_settings() -> None:
    """Add the guard + session hooks to the app's .claude/settings.json, keeping anything else there."""
    path = APP / ".claude" / "settings.json"
    data = json.loads(path.read_text() or "{}") if path.exists() else {}
    hooks = data.setdefault("hooks", {})
    ours = lambda e: any(".claude/sdd/" in h.get("command", "") for h in e.get("hooks", []))
    cmd = lambda script: {"type": "command", "command": f'python3 "$CLAUDE_PROJECT_DIR/.claude/sdd/{script}"'}
    pre = [e for e in hooks.get("PreToolUse", []) if not ours(e)]
    pre += [{"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [cmd("guard.py")]},
            {"matcher": "Bash", "hooks": [cmd("guard_bash.py")]}]
    start = [e for e in hooks.get("SessionStart", []) if not ours(e)]
    start += [{"hooks": [cmd("session_start.py")]}]
    hooks["PreToolUse"], hooks["SessionStart"] = pre, start
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")
    log.append("  + .claude/settings.json (SDD hooks)")


def vscode() -> None:
    path = APP / ".vscode" / "settings.json"
    wanted = json.loads((T / "vscode-settings.json").read_text())
    try:
        current = json.loads(path.read_text() or "{}") if path.exists() else {}
    except json.JSONDecodeError:
        log.append("  ! .vscode/settings.json has comments: add templates/vscode-settings.json by hand")
        return
    current.setdefault("files.readonlyInclude", {}).update(wanted["files.readonlyInclude"])
    current["files.readonlyFromPermissions"] = True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(current, indent=2) + "\n")
    log.append("  + .vscode/settings.json (read-only rules)")


def append_once(rel: str, text: str, marker: str) -> None:
    path = APP / rel
    current = path.read_text() if path.exists() else ""
    if marker in current:
        log.append(f"  = {rel} (kept)")
        return
    path.write_text(current + ("\n" if current and not current.endswith("\n") else "") + text)
    log.append(f"  + {rel} (SDD section)")


def git_hooks_on() -> None:
    if (APP / ".git").exists():
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=APP, check=False)
        log.append("  + git hooks on")
    else:
        log.append("  ! not a git repo: run `git init` (hooks turn on automatically when Claude starts)")


def owner_commands() -> int:
    """Put /sdd-init and /sdd-update in YOUR ~/.claude/commands (only the framework owner needs this)."""
    dest = Path.home() / ".claude" / "commands"
    dest.mkdir(parents=True, exist_ok=True)
    for f in sorted((FW / "owner").glob("sdd-*.md")):
        (dest / f.name).write_text(f.read_text().replace("{{FW}}", str(FW)))
        print(f"  + {dest / f.name}")
    print(f"\nDone. In Claude Code, from any new app folder, type /sdd-init (framework: {FW}).")
    print("If you move the framework folder, run this again.")
    return 0


def main() -> int:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "owner":
        return owner_commands()
    if action not in ("init", "update"):
        print(__doc__)
        return 1
    if APP == Path.home() or APP == FW or FW in APP.parents:
        print("error: run this inside your app folder (not your home folder or the framework).")
        return 1
    initialized = (APP / ".sdd").is_dir()
    if action == "init" and initialized:
        print("This app is already set up. To refresh its framework copy: sdd.py update")
        return 1
    if action == "update" and not initialized:
        print("This folder isn't an SDD app yet. Run: sdd.py init")
        return 1

    framework_files()
    claude_settings()
    vscode()
    if action == "init":
        copy_if_missing(T / "specs" / "project.md", "specs/project.md")
        (APP / "specs" / "features").mkdir(parents=True, exist_ok=True)
        copy_if_missing(T / "specs" / "conftest.py", "specs/tests/conftest.py")
        (APP / "generated").mkdir(exist_ok=True)
        append_once("CLAUDE.md", (T / "app-CLAUDE.md").read_text(), "@.claude/sdd/FRAMEWORK.md")
        append_once(".gitignore", "\n# SDD framework\n.sdd/build.lock\n__pycache__/\n.pytest_cache/\n",
                    ".sdd/build.lock")
    git_hooks_on()
    if (APP / ".sdd" / "build-manifest.json").exists():
        subprocess.run([sys.executable, ".sdd/lock.py", "lock"], cwd=APP, capture_output=True)

    print(f"SDD framework {VERSION}: {action} done in {APP}")
    print("\n".join(log))
    if action == "init":
        print("\nNext: commit everything, then in this folder run `claude` and type:")
        print("  /sdd-spec <what the app is, its language, and how it's used>")
    else:
        print("\nReview the changes (git diff) and commit them so every developer gets the update.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

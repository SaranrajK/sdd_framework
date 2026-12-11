# SDD Framework – Latest README (generated)

## Overview

This document provides the most up‑to‑date onboarding guide for using the **Specification‑driven Development (SDD) framework** with Claude Code. It lives inside the framework repository so that every developer cloning the framework can see the current steps.

## Quick‑Start (for a new application)

```bash
# 1️⃣ Install the framework commands (run once per machine)
python3 ~/Desktop/data_engineering/TW/ai_dev_workshop/sdd-framework-2/sdd.py owner

# 2️⃣ Create a new app folder (outside this framework folder!)
mkdir -p ~/work/my-app && cd ~/work/my-app

# 3️⃣ Initialise the app – copies the framework into the app directory
/sdd-init

# 4️⃣ Restart Claude so the new /sdd‑* commands load
/exit && claude

# 5️⃣ Define the app via a spec
/sdd-spec <your‑app‑description>

# 6️⃣ Commit the spec
git add -A && git commit -m "Add initial spec"

# 7️⃣ Build the implementation
/sdd-build

# 8️⃣ Commit the generated code
git add -A && git commit -m "Generate code"

# 9️⃣ Run checks (tests, guard hooks, CI)
/sdd-check
```

> **Note:** All steps are performed **outside** the `sdd-framework-2` directory. The framework directory should never be edited directly; it serves as a read‑only source of truth for all apps.

## Project Layout (inside an app after `/sdd‑init`)

```
my-app/
├── CLAUDE.md               # Imports the SDD framework rules
├── .claude/                # Framework copy, agents, commands, guards
│   ├── settings.json       # Guard‑hook configuration
│   └── sdd/                # Full framework source (copied here)
├── .sdd/                   # Guard scripts, lock files, rules
├── specs/                  # Human‑written specifications
└── generated/              # Read‑only generated code
```

## Updating the Framework

When a newer version of the SDD framework is released, run this inside any existing app:

```bash
/sdd-update
```

It refreshes the copied framework under `.claude/sdd/` while leaving your `specs/` and `generated/` untouched.

---

*This README was generated automatically by the onboarding process. It will be updated whenever the framework instructions change.*
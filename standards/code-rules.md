# Code rules: how the builder writes code

Read by the sdd-builder agent every time.

1. Write only inside `generated/`, in the layout from `specs/project.md`.
2. First line of every code file: `# GENERATED FROM SPEC — DO NOT EDIT` (correct comment syntax for the language).
3. Mark the rules each part implements: `# implements PLC1, PLC2`.
4. Only what the specs say. No extra features, no dead code, no TODOs.
5. Follow the interface, data formats and error format in `specs/project.md` exactly.
6. Logic used by more than one feature goes in a shared module, not copied.
7. Type hints and a one-line docstring on every public function.
8. No secrets in code. Read them from environment variables, or from a git-ignored local file
   that specs/project.md names exactly (never commit it; never log or return it).
9. Dependencies: only those pinned in `specs/project.md`, listed in `generated/requirements.txt` (if any).
10. Smallest change that satisfies the specs. Keep file names and structure stable between builds.

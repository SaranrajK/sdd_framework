# Test rules: how tests are written from spec rules

Read by the sdd-test-writer agent every time.

1. pytest, in `specs/tests/<name>/test_<name>.py`, where `<name>` is the feature folder name. Tests for testable project rules go in `specs/tests/project/`.
2. Every test function is named after its rule: `test_PLC1_places_number_in_empty_cell`. The name is how
   tools find a rule's tests (`python3 .sdd/rules.py show PLC1`), so no other naming.
3. At least one test per rule; use 2–3 varied examples so code can't hard-code one answer.
4. Black-box only: call the public interface from `specs/project.md`. Never import internal functions.
5. Never read `generated/`. Tests come from the rules, not the code.
6. Shared test data (e.g. an empty board) goes in helper functions at the top of the test file.
7. Retired rules: delete their tests. Changed rules: update only that rule's tests.
8. A rule too vague to test: don't invent behaviour; report it with a clearer wording.
9. When told which rule IDs changed, touch ONLY tests named `test_<ID>_…` for those IDs (plus new ones
   for new IDs). Leave every other test exactly as it is.

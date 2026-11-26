Upgrade my existing AI Error Helper project by implementing a carefully scoped Logical Error Detection module.

IMPORTANT: First inspect the existing architecture and reuse the current analysis pipeline. Do not rewrite existing modules unnecessarily.

OBJECTIVE:
Detect common, recognizable logical mistakes in Python code using deterministic static rules.

FIRST RULE TO IMPLEMENT:
Detect a likely percentage-discount calculation mistake.

Example:
price = 1000
discount = 20
final_price = price + (price * discount / 100)

Expected detection:
- Category: Logical Error
- Severity: Medium
- Explanation: A discount amount is being added instead of subtracted.
- Suggested correction:
  final_price = price - (price * discount / 100)
- Expected result: 800
- Actual formula result: 1200

RULE SAFETY:
1. Only trigger when variable names and expression structure strongly match the discount calculation pattern.
2. Do not flag normal addition or unrelated arithmetic.
3. Mark the finding as a heuristic / probable logical issue, NOT a confirmed runtime fact.
4. Do not claim that every use of addition in a price formula is incorrect.
5. If uncertain, do not flag the code.

INTEGRATION:
- Integrate with the existing analysis service and response models.
- Preserve existing SyntaxError, NameError and valid-code detection.
- Display logical findings in the existing Diagnostic & Educational Result UI.
- Show explanation, probable cause, suggested correction and a clear heuristic evidence label.
- Do not falsely report that corrected code was executed.
- Preserve API compatibility, history, copy and export functionality.

TESTS:
Add tests for:
1. The exact incorrect discount formula.
2. The corrected subtraction formula.
3. Normal price addition.
4. Unrelated arithmetic.
5. Existing syntax and undefined-variable detection regression.

STRICT RESTRICTIONS:
- Do not modify .env or expose API keys.
- Do not make paid API calls.
- Do not implement runtime execution in this phase.
- Do not install unnecessary dependencies.
- Do not delete existing functionality.
- Do not run git commit, push, reset, clean, stash, rebase or branch switching.
- Do not modify unrelated files.

After implementation, run all backend and frontend tests and report changed files, test results, and any limitations.
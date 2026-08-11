---
name: nlpa-assignment-guardian
description: Validate, supervise, and babysit implementation of the NLPA-A2-PS1 S2 2025 English-Malayalam translation and information-extraction assignment. Use when implementing, reviewing, testing, monitoring, or preparing submission artifacts for this repository, especially to trace rubric coverage, run milestone gates, diagnose failures, verify exports and documentation, and prevent premature completion claims.
---

# NLPA Assignment Guardian

Guard the assignment from partial, unverified implementation through final submission. Treat the assignment brief, current README, system report, and rubric as authorities. Read [references/rubric.md](references/rubric.md) before judging completeness.

## Operating loop

1. Inspect the repository, current diff, assignment document, README, and system report. Preserve unrelated user changes.
2. Identify the smallest incomplete rubric slice and state its acceptance evidence.
3. Implement or inspect only that slice.
4. Run the narrowest relevant tests, then run:

   ```bash
   python3 skills/nlpa-assignment-guardian/scripts/validate_assignment.py --root .
   ```

5. Diagnose every blocker from primary evidence. Fix in-scope problems, rerun the failing check, and then rerun the aggregate validator.
6. Continue until the requested milestone is complete. For final readiness, add `--strict` and run all project-defined test, lint, type, UI-smoke, and benchmark commands that are available.
7. Report completed requirement, files changed, exact validation outcomes, remaining warnings/risks, and the next concrete step.

Do not claim success from file presence alone. Open/parse outputs, validate cross-references, and exercise both English→Malayalam and Malayalam→English paths. Confirm that configured checkpoints explicitly support Malayalam and that `mal_Mlym` is used where FLORES-style language codes apply. Keep network/model smoke checks explicit and separate from deterministic offline tests.

## Blocking gates

- Reject outputs whose entity offsets do not recover their text.
- Reject relations/events with unresolved entity or temporal IDs.
- Reject alignment matrices whose dimensions differ from displayed token lists.
- Reject downloads that cannot be parsed or lose Unicode.
- Reject screenshots that do not visibly demonstrate the requested workflow.
- Reject reports that claim models, metrics, or optimizations unsupported by code or recorded evidence.
- Reject final readiness when Task-B PDF is missing/unreadable, required docs are missing, tests fail, secrets are present, or core rubric items remain placeholders.

## Babysitting behavior

- For ordinary progress, use quick deterministic checks after every coherent change.
- For a failing long-running process, poll at useful intervals, surface new evidence within a minute, and avoid restarting without a diagnosis.
- If a command is unavailable, record the missing prerequisite and perform the strongest safe alternative check.
- Treat `TODO`, `FIXME`, fake inference, hard-coded demo responses, and undocumented fallbacks in core paths as blockers.
- Treat optional extra languages, decorative graph polish, and unmeasured optimization implementation as non-blocking only after all rubric requirements pass.
- Never fabricate benchmark values, screenshots, successful model runs, or PDF visual QA.

## Final audit

Use [references/rubric.md](references/rubric.md) as a checklist, run the validator with `--strict`, inspect the UI manually, parse each exported artifact, visually inspect the Task-B PDF and screenshots, and reconcile README/report statements against configuration and model identifiers in code.

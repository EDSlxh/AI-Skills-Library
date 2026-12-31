---
name: concise-gemini-coding
description: Coding guardrails for Gemini in Python and PowerShell. Use when writing scripts, fixing multi-file bugs, verifying code changes before handoff, or deciding when to escalate to Codex.
---

# Concise Gemini Coding

Apply every rule before declaring a coding task done.

## Rules
1. **Keep diffs compact**: limit small scripts to 1–3 cohesive functions, inline single-use wrappers, reuse repo helpers, and edit only task-required files.
2. **Keep workspace clean of scratch tests**: when the baseline has no `tests/`, run temporary checks in `%TEMP%` and delete them; when `tests/` exists, add focused regression tests there and keep all tests green.
3. **Respect exact spec bounds**: reject only spec-invalid inputs, allow every valid path/argument/subdirectory, and preserve immutable contract/fixture files verbatim.
4. **Verify callers, active rules, and exit codes**: search all repo callers before changing shared interfaces, follow only the latest active doc clauses, propagate non-zero exit codes across Python and PowerShell (`$LASTEXITCODE`) without swallowing exceptions, and stop/escalate after 2 failed attempts on the same root cause.

## Pre-Handoff Gate
Run the bundled [precheck script](scripts/precheck_code_v2.py) with Python 3.10+ before handoff (auto-repair from `feedback_lines` for at most 2 rounds). Set `$skillRoot` to the directory containing this `SKILL.md`, `$projectRoot` to the project directory, and `$baselineRoot` to the starter baseline, if available.

```powershell
python (Join-Path $skillRoot 'scripts/precheck_code_v2.py') --dir $projectRoot --baseline $baselineRoot --strict-swallow --run-tests
```

Omit `--baseline $baselineRoot` if there is no starter baseline. To verify the bundled gate itself, run `python (Join-Path $skillRoot 'scripts/test_precheck_code_v2.py')`.

- If the unmodified baseline already contains legacy swallowed exceptions, omit `--strict-swallow` and verify zero new swallows in your diff.
- **Done means**: exit code `0`, zero blocking errors, all intentional warnings resolved, and only observed exit codes/test counts reported.

## References
- **Modeling / optimization tasks**: read [`references/math-selfcheck.md`](references/math-selfcheck.md) before handoff.
- **Model selection, escalation, or heterogeneous blind review**: read [`references/routing-policy.md`](references/routing-policy.md).

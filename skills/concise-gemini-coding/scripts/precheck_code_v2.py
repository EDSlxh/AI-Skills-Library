#!/usr/bin/env python3
"""
Deterministic zero-cost local precheck gate v2 for coding submissions.
Backward-compatible upgrade over kit/precheck_code.py with 3 core upgrades:
  1. Relative-to-baseline added function count gating (--max-added-funcs, default 3),
     eliminating false alarms on multi-file baselines that already have >5 functions.
  2. AST-based silent exception swallowing detector for Python & PowerShell
     (silent_exception_swallow warning; --strict-swallow promotes to exit code 1).
  3. --diff-only-metrics + structured JSON + compact feedback_lines for <=2-round
     automated self-repair loops.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

IGNORED_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".venv"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}
PS_FUNC_RE = re.compile(r"^\s*function\s+([A-Za-z_][\w\-]*)", re.IGNORECASE | re.MULTILINE)
BROAD_EXC_NAMES = {"Exception", "BaseException"}
LOG_CALL_NAMES = {
    "print",
    "warn",
    "warning",
    "error",
    "exception",
    "critical",
    "fatal",
    "info",
    "debug",
    "log",
    "write",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iter_files(root: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    if not root.exists():
        return files
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        if p.suffix.lower() in IGNORED_SUFFIXES:
            continue
        files[p.relative_to(root).as_posix()] = p
    return files


def is_test_path(rel_posix: str) -> bool:
    parts = rel_posix.split("/")
    return parts[0].lower() == "tests"


def check_syntax(sub_files: dict[str, Path]) -> list[str]:
    errors: list[str] = []
    for rel, path in sub_files.items():
        suffix = path.suffix.lower()
        if suffix == ".py":
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"py_compile:{rel}: {exc.msg}")
            try:
                ast.parse(path.read_text(encoding="utf-8", errors="strict"), filename=rel)
            except (SyntaxError, UnicodeDecodeError) as exc:
                errors.append(f"ast_parse:{rel}: {exc}")
        elif suffix == ".ps1":
            escaped = str(path.resolve()).replace("'", "''")
            ps_cmd = (
                "$ErrorActionPreference = 'Stop'; "
                "$tokens = $null; $errs = $null; "
                f"$null = [System.Management.Automation.Language.Parser]::ParseFile('{escaped}', [ref]$tokens, [ref]$errs); "
                "if ($errs -and $errs.Count -gt 0) { "
                "  $errs | ForEach-Object { [Console]::Error.WriteLine($_.Extent.StartLineNumber.ToString() + ':' + $_.Message) }; "
                "  exit 2 "
                "}"
            )
            try:
                proc = subprocess.run(
                    ["pwsh", "-NoProfile", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=20,
                )
            except Exception as exc:
                errors.append(f"pwsh_parse:{rel}: failed to invoke pwsh ({exc})")
                continue
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout or f"pwsh exit {proc.returncode}").strip()
                errors.append(f"pwsh_parse:{rel}: {detail}")
    return errors


def check_immutables(
    sub_files: dict[str, Path],
    base_files: dict[str, Path] | None,
    immutable_items: list[str],
) -> list[str]:
    errors: list[str] = []
    for raw in immutable_items:
        item = raw.strip().replace("\\", "/").strip("/")
        if not item:
            continue
        if base_files is not None:
            matched_base = [
                rel for rel in base_files
                if rel == item or rel.startswith(item + "/")
            ]
            matched_sub = [
                rel for rel in sub_files
                if rel == item or rel.startswith(item + "/")
            ]
            if not matched_base:
                errors.append(f"immutable_not_in_baseline:{item}")
                continue
            for rel in matched_base:
                if rel not in sub_files:
                    errors.append(f"immutable_deleted:{rel}")
                elif sha256_file(base_files[rel]) != sha256_file(sub_files[rel]):
                    errors.append(f"immutable_modified:{rel}")
            for rel in matched_sub:
                if rel not in base_files:
                    errors.append(f"immutable_dir_added_file:{rel}")
        else:
            matched_sub = [
                rel for rel in sub_files
                if rel == item or rel.startswith(item + "/")
            ]
            if not matched_sub:
                errors.append(f"immutable_missing:{item}")
    return errors


def measure_production_code(sub_files: dict[str, Path]) -> dict[str, Any]:
    file_stats: list[dict[str, Any]] = []
    total_lines = 0
    total_funcs = 0

    for rel, path in sub_files.items():
        if is_test_path(rel):
            continue
        suffix = path.suffix.lower()
        if suffix not in {".py", ".ps1"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        code_lines = sum(
            1 for ln in text.splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        )
        funcs: list[str] = []
        if suffix == ".py":
            try:
                tree = ast.parse(text, filename=rel)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        funcs.append(node.name)
            except SyntaxError:
                pass
        elif suffix == ".ps1":
            funcs = PS_FUNC_RE.findall(text)

        total_lines += code_lines
        total_funcs += len(funcs)
        file_stats.append({
            "file": rel,
            "lines": code_lines,
            "func_count": len(funcs),
            "funcs": funcs,
        })

    file_stats.sort(key=lambda item: (item["lines"], item["func_count"]), reverse=True)
    return {
        "total_prod_lines": total_lines,
        "total_prod_funcs": total_funcs,
        "files": file_stats,
    }


def _is_broad_except_type(exc_type: ast.expr | None) -> bool:
    if exc_type is None:
        return True
    if isinstance(exc_type, ast.Name):
        return exc_type.id in BROAD_EXC_NAMES
    if isinstance(exc_type, ast.Attribute):
        return exc_type.attr in BROAD_EXC_NAMES
    if isinstance(exc_type, ast.Tuple):
        return any(_is_broad_except_type(elt) for elt in exc_type.elts)
    return False


def _is_noop_stmt(stmt: ast.stmt) -> bool:
    if isinstance(stmt, (ast.Pass, ast.Continue)):
        return True
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        if stmt.value.value is Ellipsis or isinstance(stmt.value.value, str):
            return True
    return False


def _handler_has_log_or_raise(body: list[ast.stmt]) -> bool:
    for stmt in body:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Raise):
                return True
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id.lower() in LOG_CALL_NAMES:
                    return True
                if isinstance(func, ast.Attribute) and func.attr.lower() in LOG_CALL_NAMES:
                    return True
    return False


def _detect_py_silent_swallows(rel: str, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        body = node.body
        if not body:
            continue
        lineno = getattr(node, "lineno", 1)
        is_broad = _is_broad_except_type(node.type)

        # Pattern 1: broad except with only pass / ... / continue (no log, no raise)
        if is_broad and all(_is_noop_stmt(stmt) for stmt in body):
            exc_desc = "bare except" if node.type is None else ast.unparse(node.type)
            findings.append({
                "file": rel,
                "line": lineno,
                "kind": "py_broad_noop",
                "detail": f"{exc_desc} swallows exception with no-op body",
            })
            continue

        # Pattern 2: except returning 0 or True without logging or raising
        if not _handler_has_log_or_raise(body):
            effective = [stmt for stmt in body if not _is_noop_stmt(stmt)]
            if len(effective) == 1 and isinstance(effective[0], ast.Return):
                ret_val = effective[0].value
                if isinstance(ret_val, ast.Constant):
                    val = ret_val.value
                    is_true = val is True
                    is_zero = type(val) is int and val == 0
                    if is_true or is_zero:
                        exc_desc = "bare except" if node.type is None else ast.unparse(node.type)
                        findings.append({
                            "file": rel,
                            "line": lineno,
                            "kind": "py_fake_green_return",
                            "detail": f"{exc_desc} silently returns {val!r} without logging or re-raising",
                        })
    return findings


def _detect_ps_silent_swallows(rel: str, path: Path) -> list[dict[str, Any]]:
    escaped = str(path.resolve()).replace("'", "''")
    ps_cmd = (
        "$ErrorActionPreference = 'Stop'; "
        "$tokens = $null; $errs = $null; "
        f"$ast = [System.Management.Automation.Language.Parser]::ParseFile('{escaped}', [ref]$tokens, [ref]$errs); "
        "if ($errs -and $errs.Count -gt 0) { exit 0 }; "
        "$catches = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.CatchClauseAst] }, $true); "
        "$hits = @(); "
        "foreach ($c in $catches) { "
        "  if ($c.Body.Statements.Count -eq 0) { $hits += $c.Extent.StartLineNumber } "
        "}; "
        "ConvertTo-Json -InputObject $hits -Compress"
    )
    findings: list[dict[str, Any]] = []
    try:
        proc = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            raw = json.loads(proc.stdout.strip())
            lines = raw if isinstance(raw, list) else [raw]
            for ln in lines:
                findings.append({
                    "file": rel,
                    "line": int(ln),
                    "kind": "ps_empty_catch",
                    "detail": "empty PowerShell catch {} block swallows exception",
                })
            return findings
    except Exception:
        pass

    # Regex fallback if pwsh invocation fails
    text = path.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"\bcatch\b(?:\s*\[[^\]]+\])?\s*\{\s*(?:#[^\n]*\s*)*\}", text, re.IGNORECASE):
        lineno = text.count("\n", 0, m.start()) + 1
        findings.append({
            "file": rel,
            "line": lineno,
            "kind": "ps_empty_catch",
            "detail": "empty PowerShell catch {} block swallows exception",
        })
    return findings


def detect_silent_swallows(sub_files: dict[str, Path]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for rel, path in sub_files.items():
        if is_test_path(rel):
            continue
        suffix = path.suffix.lower()
        if suffix == ".py":
            text = path.read_text(encoding="utf-8", errors="replace")
            findings.extend(_detect_py_silent_swallows(rel, text))
        elif suffix == ".ps1":
            findings.extend(_detect_ps_silent_swallows(rel, path))
    findings.sort(key=lambda item: (item["file"], item["line"]))
    return findings


def check_dirty_tests(
    sub_files: dict[str, Path],
    base_files: dict[str, Path] | None,
    baseline_dir: Path | None = None,
) -> list[str]:
    if base_files is None:
        return []
    base_has_tests = any(is_test_path(rel) for rel in base_files) or (
        baseline_dir is not None and (baseline_dir / "tests").is_dir()
    )
    sub_test_files = [rel for rel in sub_files if is_test_path(rel)]
    if not base_has_tests and sub_test_files:
        listed = ", ".join(sub_test_files[:5])
        return [
            f"dirty_tests_added: baseline has no tests/, but submission added {len(sub_test_files)} file(s) "
            f"({listed}); move scratch tests to %TEMP% and remove after running."
        ]
    return []


def run_unit_tests(workspace: Path) -> tuple[list[str], dict[str, Any]]:
    tests_dir = workspace / "tests"
    if not tests_dir.is_dir():
        return [], {"executed": False, "reason": "no tests/ directory", "fake_green": False}

    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=str(workspace),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
    except subprocess.TimeoutExpired:
        return ["unit_tests_timeout: unittest exceeded 45s"], {
            "executed": True,
            "returncode": -1,
            "tests_run": 0,
            "fake_green": False,
        }

    combined = f"{proc.stdout}\n{proc.stderr}"
    m = re.search(r"Ran\s+(\d+)\s+test", combined)
    tests_run = int(m.group(1)) if m else 0
    errors: list[str] = []
    fake_green = tests_run == 0 or "Ran 0 tests" in combined
    if fake_green:
        errors.append("unit_tests_fake_green: unittest reported Ran 0 tests")
    if proc.returncode != 0:
        tail = " | ".join(ln.strip() for ln in combined.strip().splitlines()[-4:])
        errors.append(f"unit_tests_failed: exit={proc.returncode} ({tail})")
    return errors, {
        "executed": True,
        "returncode": proc.returncode,
        "tests_run": tests_run,
        "fake_green": fake_green,
    }


def compute_diff_metrics(
    sub_files: dict[str, Path],
    base_files: dict[str, Path] | None,
    sub_metrics: dict[str, Any],
    base_metrics: dict[str, Any] | None,
) -> dict[str, Any]:
    if base_files is None or base_metrics is None:
        return {
            "has_baseline": False,
            "base_prod_lines": 0,
            "base_prod_funcs": 0,
            "added_prod_lines": sub_metrics["total_prod_lines"],
            "added_prod_funcs": sub_metrics["total_prod_funcs"],
            "delta_prod_lines": sub_metrics["total_prod_lines"],
            "delta_prod_funcs": sub_metrics["total_prod_funcs"],
            "changed_files": sorted(sub_files.keys()),
            "added_files": sorted(sub_files.keys()),
            "modified_files": [],
        }

    added_files: list[str] = []
    modified_files: list[str] = []
    for rel, path in sub_files.items():
        if rel not in base_files:
            added_files.append(rel)
        elif sha256_file(path) != sha256_file(base_files[rel]):
            modified_files.append(rel)

    delta_lines = sub_metrics["total_prod_lines"] - base_metrics["total_prod_lines"]
    delta_funcs = sub_metrics["total_prod_funcs"] - base_metrics["total_prod_funcs"]
    return {
        "has_baseline": True,
        "base_prod_lines": base_metrics["total_prod_lines"],
        "base_prod_funcs": base_metrics["total_prod_funcs"],
        "added_prod_lines": max(0, delta_lines),
        "added_prod_funcs": max(0, delta_funcs),
        "delta_prod_lines": delta_lines,
        "delta_prod_funcs": delta_funcs,
        "changed_files": sorted(added_files + modified_files),
        "added_files": sorted(added_files),
        "modified_files": sorted(modified_files),
    }


def build_feedback_lines(
    errors: list[str],
    warnings: list[str],
    swallow_findings: list[dict[str, Any]],
) -> list[str]:
    lines: list[str] = []
    for err in errors:
        lines.append(f"[ERROR] {err}")
    for f in swallow_findings:
        lines.append(
            f"[SWALLOW] {f['file']}:L{f['line']} ({f['kind']}): {f['detail']}"
        )
    for warn in warnings:
        if not warn.startswith("silent_exception_swallow:"):
            lines.append(f"[WARN] {warn}")
    return lines


def run_precheck(
    workspace: Path,
    baseline: Path | None = None,
    immutable_items: list[str] | None = None,
    max_prod_lines: int = 220,
    max_funcs: int = 5,
    max_added_funcs: int = 3,
    run_tests: bool = False,
    strict_swallow: bool = False,
    diff_only_metrics: bool = False,
) -> dict[str, Any]:
    workspace = workspace.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not workspace.is_dir():
        return {
            "ok": False,
            "workspace": str(workspace),
            "errors": [f"workspace_not_found: {workspace}"],
            "warnings": [],
            "swallow_findings": [],
            "feedback_lines": [f"[ERROR] workspace_not_found: {workspace}"],
            "metrics": {},
            "diff_metrics": {},
            "tests": {"executed": False, "fake_green": False},
        }

    sub_files = iter_files(workspace)
    base_dir = baseline.resolve() if baseline else None
    base_files = iter_files(base_dir) if base_dir else None

    errors.extend(check_syntax(sub_files))
    errors.extend(check_immutables(sub_files, base_files, immutable_items or []))

    sub_metrics = measure_production_code(sub_files)
    base_metrics = measure_production_code(base_files) if base_files is not None else None
    diff_metrics = compute_diff_metrics(sub_files, base_files, sub_metrics, base_metrics)

    top3 = sub_metrics["files"][:3]
    top3_desc = "; ".join(
        f"{f['file']}({f['lines']}L, funcs={f['funcs']})" for f in top3
    )

    if base_files is not None:
        if diff_metrics["added_prod_lines"] > max_prod_lines:
            warnings.append(
                f"added_prod_lines_exceeded: +{diff_metrics['added_prod_lines']} > {max_prod_lines} "
                f"(total={sub_metrics['total_prod_lines']}, base={diff_metrics['base_prod_lines']}); "
                f"top files: {top3_desc}."
            )
        if diff_metrics["added_prod_funcs"] > max_added_funcs:
            warnings.append(
                f"added_prod_funcs_exceeded: +{diff_metrics['added_prod_funcs']} > {max_added_funcs} "
                f"(total={sub_metrics['total_prod_funcs']}, base={diff_metrics['base_prod_funcs']}); "
                f"top files: {top3_desc}. Merge small helpers into cohesive functions."
            )
    else:
        if sub_metrics["total_prod_lines"] > max_prod_lines:
            warnings.append(
                f"prod_lines_exceeded: {sub_metrics['total_prod_lines']} > {max_prod_lines}; "
                f"top files: {top3_desc}. Inline single-use wrappers to keep diff concise."
            )
        if sub_metrics["total_prod_funcs"] > max_funcs:
            warnings.append(
                f"prod_funcs_exceeded: {sub_metrics['total_prod_funcs']} > {max_funcs}; "
                f"top files: {top3_desc}. Merge small helpers into cohesive functions."
            )

    swallow_findings = detect_silent_swallows(sub_files)
    for finding in swallow_findings:
        msg = (
            f"silent_exception_swallow:{finding['file']}:{finding['line']} "
            f"[{finding['kind']}] {finding['detail']}"
        )
        warnings.append(msg)
        if strict_swallow:
            errors.append(msg)

    warnings.extend(check_dirty_tests(sub_files, base_files, base_dir))

    test_info: dict[str, Any] = {"executed": False, "fake_green": False}
    if run_tests:
        t_errs, test_info = run_unit_tests(workspace)
        errors.extend(t_errs)

    feedback_lines = build_feedback_lines(errors, warnings, swallow_findings)

    metrics_payload: dict[str, Any]
    if diff_only_metrics:
        metrics_payload = {
            "diff_only": True,
            "has_baseline": diff_metrics["has_baseline"],
            "added_prod_lines": diff_metrics["added_prod_lines"],
            "added_prod_funcs": diff_metrics["added_prod_funcs"],
            "delta_prod_lines": diff_metrics["delta_prod_lines"],
            "delta_prod_funcs": diff_metrics["delta_prod_funcs"],
            "max_prod_lines": max_prod_lines,
            "max_added_funcs": max_added_funcs,
            "swallow_count": len(swallow_findings),
            "fake_green": bool(test_info.get("fake_green", False)),
            "changed_files": diff_metrics["changed_files"],
        }
    else:
        metrics_payload = {
            "diff_only": False,
            "total_prod_lines": sub_metrics["total_prod_lines"],
            "total_prod_funcs": sub_metrics["total_prod_funcs"],
            "added_prod_lines": diff_metrics["added_prod_lines"],
            "added_prod_funcs": diff_metrics["added_prod_funcs"],
            "base_prod_lines": diff_metrics["base_prod_lines"],
            "base_prod_funcs": diff_metrics["base_prod_funcs"],
            "max_prod_lines": max_prod_lines,
            "max_funcs": max_funcs,
            "max_added_funcs": max_added_funcs,
            "swallow_count": len(swallow_findings),
            "fake_green": bool(test_info.get("fake_green", False)),
            "top_files": top3,
        }

    return {
        "ok": len(errors) == 0,
        "workspace": str(workspace),
        "errors": errors,
        "warnings": warnings,
        "swallow_findings": swallow_findings,
        "feedback_lines": feedback_lines,
        "metrics": metrics_payload,
        "diff_metrics": diff_metrics,
        "tests": test_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local deterministic code precheck gate v2.")
    parser.add_argument("--dir", required=True, dest="workspace", help="Submission workspace directory")
    parser.add_argument("--baseline", default=None, help="Starter baseline directory")
    parser.add_argument("--immutable", default="", help="Comma-separated immutable relative files or dirs")
    parser.add_argument("--max-prod-lines", type=int, default=220, help="Production code line warning threshold")
    parser.add_argument("--max-funcs", type=int, default=5, help="Absolute production function threshold (no baseline)")
    parser.add_argument("--max-added-funcs", type=int, default=3, help="Added production function threshold (with baseline)")
    parser.add_argument("--run-tests", action="store_true", help="Run unittest discover -s tests when tests/ exists")
    parser.add_argument("--strict-swallow", action="store_true", help="Treat silent_exception_swallow findings as exit-1 errors")
    parser.add_argument("--strict-warnings", action="store_true", help="Exit 1 if any warning is emitted")
    parser.add_argument("--diff-only-metrics", action="store_true", help="Focus metrics payload on diff-only telemetry")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON")
    args = parser.parse_args(argv)

    imm = [x.strip() for x in args.immutable.split(",") if x.strip()]
    report = run_precheck(
        workspace=Path(args.workspace),
        baseline=Path(args.baseline) if args.baseline else None,
        immutable_items=imm,
        max_prod_lines=args.max_prod_lines,
        max_funcs=args.max_funcs,
        max_added_funcs=args.max_added_funcs,
        run_tests=args.run_tests,
        strict_swallow=args.strict_swallow,
        diff_only_metrics=args.diff_only_metrics,
    )

    exit_code = 0
    if report["errors"] or (args.strict_warnings and report["warnings"]):
        exit_code = 1

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        m = report["metrics"]
        if args.diff_only_metrics or report["diff_metrics"].get("has_baseline"):
            print(
                f"[precheck-v2] status={'PASS' if exit_code == 0 else 'FAIL'} | "
                f"errors={len(report['errors'])} warnings={len(report['warnings'])} "
                f"swallows={len(report['swallow_findings'])} | "
                f"added_lines=+{m.get('added_prod_lines', 0)}/{m.get('max_prod_lines', 0)} "
                f"added_funcs=+{m.get('added_prod_funcs', 0)}/{m.get('max_added_funcs', 0)}"
            )
        else:
            print(
                f"[precheck-v2] status={'PASS' if exit_code == 0 else 'FAIL'} | "
                f"errors={len(report['errors'])} warnings={len(report['warnings'])} "
                f"swallows={len(report['swallow_findings'])} | "
                f"prod_lines={m.get('total_prod_lines', 0)}/{m.get('max_prod_lines', 0)} "
                f"prod_funcs={m.get('total_prod_funcs', 0)}/{m.get('max_funcs', 0)}"
            )
        for line in report["feedback_lines"]:
            print(f"  {line}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

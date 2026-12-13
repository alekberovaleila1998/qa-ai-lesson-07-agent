#!/usr/bin/env python3
"""Validate local task/test artifact structure before declaring LOCAL_READY."""

from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"
INPUT = ROOT / "input"
REQ = re.compile(r"REQ-\d{2}")
TASK = re.compile(r"TASK-\d{2}")
CASE = re.compile(r"TC-\d{2}(?:-\d{2})?")
CALC_INPUT = re.compile(r"\bN=(\d+),\s*P=(\d+),\s*L=(\d+)\b")
CALC_RESULT = re.compile(r"min\(\s*(\d+)\s*[×x*]\s*(\d+)\s*,\s*(\d+)\s*\)\s*=\s*(\d+)", re.I)
AWARD = re.compile(r"начислено\s+(\d+)\s+бал", re.I)
PRIORITIES = {"HIGH", "MEDIUM", "LOW", "UNDECIDED"}
TYPES = {"POS", "NEG", "BND", "RISK"}
errors: list[str] = []


def fail(message: str) -> None:
    print(f"INVALID: {message}", file=sys.stderr)
    raise SystemExit(2)


def check(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def cells(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def table(text: str, start: str, end: str) -> list[list[str]]:
    if start not in text or end not in text:
        errors.append(f"missing section {start} / {end}")
        return []
    part = text.split(start, 1)[1].split(end, 1)[0]
    return [cells(line) for line in part.splitlines() if line.startswith("|")]


if len(sys.argv) != 3:
    fail("usage: check_design_gate.py input/requirements_vN.md artifacts/runs/<run-id>")
source = (ROOT / sys.argv[1]).resolve()
run_dir = (ROOT / sys.argv[2]).resolve()
if INPUT not in source.parents or RUNS not in run_dir.parents:
    fail("paths must stay in input/ and artifacts/runs/")
if source.name not in {"requirements_v1.md", "requirements_v2.md"}:
    fail("unknown source version")
if not source.is_file() or not run_dir.is_dir():
    fail("source or run directory missing")

source_ids = set(REQ.findall(source.read_text(encoding="utf-8")))
review_path = run_dir / "requirements_review.md"
review_gate = subprocess.run(
    [sys.executable, str(ROOT / "scripts" / "check_review_gate.py"),
     str(source.relative_to(ROOT)), str(review_path.relative_to(ROOT))],
    cwd=ROOT, capture_output=True, text=True, check=False,
)
if review_gate.returncode != 0 or review_gate.stdout.strip() != "PASS":
    detail = review_gate.stderr.strip() or review_gate.stdout.strip() or "no result"
    fail(f"review gate must PASS before design gate: {detail}")
task_path = run_dir / "jira_tasks.md"
model_path = run_dir / "test_model.md"
if not task_path.is_file() or not model_path.is_file():
    fail("jira_tasks.md or test_model.md missing")
tasks_text = task_path.read_text(encoding="utf-8")
model_text = model_path.read_text(encoding="utf-8")
source_ref = str(source.relative_to(ROOT))
review_ref = str((run_dir / "requirements_review.md").relative_to(ROOT))
for label, content in (("tasks", tasks_text), ("model", model_text)):
    check(source_ref in content, f"{label}: wrong or missing source")
    check(review_ref in content, f"{label}: wrong or missing review handoff")

task_rows = [cells(line) for line in tasks_text.splitlines()
             if re.match(r"^\|\s*TASK-\d{2}\s*\|", line)]
task_ids: set[str] = set()
task_coverage: dict[str, set[str]] = defaultdict(set)
for row in task_rows:
    task_id = row[0]
    check(len(row) == 8, f"{task_id}: expected 8 columns")
    if len(row) != 8:
        continue
    _, summary, description, refs, criteria, deps, priority, rationale = row
    check(task_id not in task_ids, f"{task_id}: duplicate task ID")
    task_ids.add(task_id)
    linked = set(REQ.findall(refs))
    check(bool(linked) and linked <= source_ids, f"{task_id}: invalid REQ")
    check(linked <= set(REQ.findall(criteria)), f"{task_id}: AC missing linked REQ")
    check(all((summary, description, criteria, rationale)), f"{task_id}: empty field")
    check(priority in PRIORITIES, f"{task_id}: priority must be HIGH, MEDIUM, LOW or UNDECIDED; got {priority}")
    for req in linked:
        task_coverage[req].add(task_id)
    for dependency in TASK.findall(deps):
        check(dependency != task_id, f"{task_id}: self dependency")
check(bool(task_rows), "tasks: no task rows")
check(set(task_coverage) == source_ids, f"tasks: uncovered REQ {sorted(source_ids - set(task_coverage))}")
for row in task_rows:
    if len(row) == 8:
        check(set(TASK.findall(row[5])) <= task_ids, f"{row[0]}: unknown dependency")

task_matrix: dict[str, set[str]] = {}
for row in table(tasks_text, "## 3. Матрица", "## 4."):
    if not row or not REQ.fullmatch(row[0]):
        continue
    req = row[0]
    check(req not in task_matrix, f"task matrix {req}: duplicate REQ row")
    if len(row) != 3:
        errors.append(f"task matrix {req}: expected 3 columns")
        continue
    check(bool(row[2]), f"task matrix {req}: empty coverage status")
    task_matrix[req] = set(TASK.findall(row[1]))
check(set(task_matrix) == source_ids, "tasks: incomplete matrix")
for req in source_ids:
    check(task_matrix.get(req, set()) == task_coverage[req],
          f"task matrix {req}: task IDs differ")

case_rows = [cells(line) for line in model_text.splitlines()
             if re.match(r"^\|\s*TC-\d{2}(?:-\d{2})?\s*\|", line)]
case_ids: set[str] = set()
counts: Counter[str] = Counter()
model_coverage: dict[str, set[str]] = defaultdict(set)
for row in case_rows:
    case_id = row[0]
    check(len(row) == 10, f"{case_id}: expected 10 columns")
    if len(row) != 10:
        continue
    _, title, kind, priority, refs, pre, data, actions, expected, risk = row
    check(case_id not in case_ids, f"{case_id}: duplicate scenario ID")
    case_ids.add(case_id)
    check(kind in TYPES, f"{case_id}: invalid type {kind}")
    counts[kind] += 1
    check(priority in PRIORITIES, f"{case_id}: invalid priority {priority}")
    check(all((title, pre, data, actions, expected)), f"{case_id}: empty field")
    check(actions not in {"—", "-"}, f"{case_id}: no test action")
    linked = set(REQ.findall(refs))
    check(bool(linked) and linked <= source_ids, f"{case_id}: invalid REQ")
    for req in linked:
        model_coverage[req].add(case_id)
    check(kind != "RISK" or risk not in {"", "—", "-"}, f"{case_id}: RISK without risk reference")
    if "REQ-01" in linked and re.search(r"опубликовать|публикац[ияи].*(?:не проходит|успешн)|маршрут опубликован", actions + " " + expected, re.I):
        errors.append(f"{case_id}: REQ-01 defines a property of published routes, not a publication operation or its result")
    if "REQ-01" in linked and kind == "NEG":
        errors.append(f"{case_id}: REQ-01 gives no rejection behaviour for routes with 2 or 13 points; inspect published routes instead")
    if "REQ-02" in linked and "прохождение не создаётся" in expected.lower():
        errors.append(f"{case_id}: REQ-02 does not define passage creation after a guest start attempt")
    if "REQ-02" in linked and re.search(r"нажать.*начать", actions, re.I):
        errors.append(f"{case_id}: REQ-02 does not define a specific start button; describe the attempt without UI invention")
    if "REQ-09" in linked and "начисл" in expected.lower() and not (
            "все" in (pre + " " + actions).lower() and
            re.search(r"подтверд|подтверж", pre + " " + actions, re.I)):
        errors.append(f"{case_id}: accrual after completion needs all points confirmed before the finish action")
    if "REQ-09" in linked:
        inputs = CALC_INPUT.findall(data)
        formulas = CALC_RESULT.findall(expected)
        awards = AWARD.findall(expected)
        check(len(inputs) == 1, f"{case_id}: expected one N, P, L data set for REQ-09")
        check(len(formulas) == 1, f"{case_id}: expected one min(N×P, L)=result expression")
        check(len(awards) == 1, f"{case_id}: expected one numeric awarded amount")
        if len(inputs) == len(formulas) == len(awards) == 1:
            n, points, limit = map(int, inputs[0])
            formula_n, formula_points, formula_limit, stated = map(int, formulas[0])
            calculated = min(n * points, limit)
            check((formula_n, formula_points, formula_limit) == (n, points, limit),
                  f"{case_id}: formula inputs differ from test data")
            check(int(stated) == calculated, f"{case_id}: wrong min(N×P, L) result; expected {calculated}")
            check(int(awards[0]) == calculated,
                  f"{case_id}: awarded amount differs from calculated result {calculated}")
    if "REQ-11" in linked and "завершено" in pre.lower() and "завершено" in expected.lower():
        errors.append(f"{case_id}: REQ-11 scenario starts after the state it claims to verify")
check(bool(case_rows), "model: no scenario rows")
check(set(model_coverage) == source_ids, f"model: uncovered REQ {sorted(source_ids - set(model_coverage))}")
if "REQ-12" in source_ids:
    check("способ запуска повторной обработки" in model_text.lower(),
          "model: REQ-12 trigger is unspecified; record execution limitation")

matrix_rows = [row for row in table(model_text, "## 3. Матрица", "## 4. Тестовые сценарии")
               if row and REQ.fullmatch(row[0])]
check({row[0] for row in matrix_rows} == source_ids, "model: incomplete matrix")
check(len(matrix_rows) == len(source_ids), "model: duplicate REQ row in matrix")
for row in matrix_rows:
    if len(row) != 3:
        errors.append(f"model matrix {row[0]}: expected 3 columns")
        continue
    ids = set(CASE.findall(row[1]))
    check(ids == model_coverage[row[0]], f"model matrix {row[0]}: scenario IDs differ")
    check(row[2].isdigit() and int(row[2]) == len(ids), f"model matrix {row[0]}: wrong count")

for label, value in (("Всего сценариев", len(case_ids)), ("Позитивные (POS)", counts["POS"]),
                     ("Негативные (NEG)", counts["NEG"]), ("Граничные (BND)", counts["BND"])):
    match = re.search(rf"(?m)^\|\s*{re.escape(label)}\s*\|\s*(\d+)", model_text)
    check(bool(match) and int(match.group(1)) == value, f"model: wrong summary {label}")
for priority in ("HIGH", "MEDIUM", "LOW"):
    match = re.search(rf"(?m)^\|\s*Приоритет {priority}\s*\|\s*(\d+)", model_text)
    actual = sum(len(row) == 10 and row[3] == priority for row in case_rows)
    check(bool(match) and int(match.group(1)) == actual,
          f"model: wrong priority summary {priority}")

if errors:
    for error in errors:
        print("INVALID:", error)
    raise SystemExit(2)
print(f"PASS: {len(task_ids)} tasks, {len(case_ids)} scenarios, {len(source_ids)} REQ, task/model matrices and priorities valid")

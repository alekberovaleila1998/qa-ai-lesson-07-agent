#!/usr/bin/env python3
"""Check the HW8 offline gate examples and their artifact handoffs."""

from collections import Counter, defaultdict
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "artifacts" / "examples" / "hw8"
REQ = re.compile(r"REQ-\d{2}")
CASE = re.compile(r"TC-\d{2}-\d{2}")
TASK = re.compile(r"TASK-\d{2}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def rows(text: str, start: str, end: str) -> list[list[str]]:
    require(start in text and end in text, f"Нет раздела {start} / {end}")
    part = text.split(start, 1)[1].split(end, 1)[0]
    return [[cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in part.splitlines() if line.startswith("|")]


def source_ids(version: str) -> set[str]:
    return set(REQ.findall((ROOT / "input" / f"requirements_{version}.md").read_text()))


def check_review(version: str, expected_gate: str) -> set[str]:
    text = (EXAMPLES / version / "requirements_review.md").read_text()
    ids = source_ids(version)
    reviewed = {row[0] for row in rows(text, "## 2. Перечень", "## 3. Таблица")
                if row and REQ.fullmatch(row[0])}
    require(reviewed == ids, f"{version}: неполный список REQ в ревью")
    require(f"**Статус: {expected_gate}**" in text, f"{version}: неверный Review Gate")
    require(f"input/requirements_{version}.md" in text, f"{version}: нет источника")
    return ids


def check_tasks(ids: set[str]) -> int:
    text = (EXAMPLES / "v2" / "jira_tasks.md").read_text()
    task_rows = [row for row in rows(text, "## 2. Проекты задач", "## 3. Матрица")
                 if row and TASK.fullmatch(row[0])]
    require(bool(task_rows), "Нет локальных задач")
    task_ids = {row[0] for row in task_rows}
    require(len(task_rows) == len(task_ids), "Повтор Local ID задачи")
    covered: set[str] = set()
    for row in task_rows:
        require(len(row) == 8, f"{row[0]}: нужно 8 полей")
        local_id, summary, description, refs, criteria, dependencies, priority, reason = row
        linked = set(REQ.findall(refs))
        require(bool(linked) and linked <= ids, f"{local_id}: неверные REQ")
        require(linked <= set(REQ.findall(criteria)), f"{local_id}: критерии без всех REQ")
        require(all((summary, description, criteria, reason)), f"{local_id}: пустое поле")
        require(priority in {"HIGH", "MEDIUM", "LOW", "UNDECIDED"}, f"{local_id}: Priority")
        require(set(TASK.findall(dependencies)) <= task_ids, f"{local_id}: неизвестная зависимость")
        covered |= linked
    require(covered == ids, f"Задачи не покрывают {sorted(ids - covered)}")
    matrix = {row[0]: row[1] for row in rows(text, "## 3. Матрица", "## 4. Вопросы")
              if len(row) == 2 and REQ.fullmatch(row[0])}
    require(set(matrix) == ids, "Неполная матрица задач")
    for req in ids:
        linked_tasks = {row[0] for row in task_rows if req in REQ.findall(row[3])}
        require(set(TASK.findall(matrix[req])) == linked_tasks, f"Матрица задач: {req}")
    require("Jira Gate: `NOT_RUN`" in text, "Jira Gate не отмечен как NOT_RUN")
    return len(task_rows)


def check_model(ids: set[str]) -> Counter[str]:
    text = (EXAMPLES / "v2" / "test_model.md").read_text()
    require("Quality Gate **PASS**" in text, "Модель без PASS ревью")
    require("artifacts/examples/hw8/v2/requirements_review.md" in text, "Модель с чужим ревью")
    cases: dict[str, tuple[str, set[str]]] = {}
    counts: Counter[str] = Counter()
    by_req: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: {kind: set() for kind in ("POS", "NEG", "BND")}
    )
    for line in text.splitlines():
        if not re.match(r"^\| TC-\d{2}-\d{2} \|", line):
            continue
        row = [cell.strip() for cell in line.strip("|").split("|")]
        require(len(row) == 10, f"{row[0]}: нужно 10 полей")
        case_id, title, kind, priority, refs, pre, data, actions, expected, risk = row
        require(case_id not in cases, f"Повтор сценария {case_id}")
        require(kind in {"POS", "NEG", "BND", "RISK"}, f"{case_id}: неизвестный тип")
        require(priority in {"HIGH", "MEDIUM", "LOW", "UNDECIDED"}, f"{case_id}: Priority")
        linked = set(REQ.findall(refs))
        require(bool(linked) and linked <= ids, f"{case_id}: неверные REQ")
        require(all((title, pre, data, actions, expected)), f"{case_id}: пустое поле")
        require(kind != "RISK" or risk != "—", f"{case_id}: RISK без риска")
        cases[case_id] = kind, linked
        counts[kind] += 1
        if kind in {"POS", "NEG", "BND"}:
            for req in linked:
                by_req[req][kind].add(case_id)
    require(set(by_req) == ids, f"Модель не покрывает {sorted(ids - set(by_req))}")
    matrix_rows = [row for row in rows(text, "## 2. Матрица", "## 3. Сценарии")
                   if row and REQ.fullmatch(row[0])]
    require({row[0] for row in matrix_rows} == ids, "Неполная матрица тестов")
    for row in matrix_rows:
        require(len(row) == 5, f"{row[0]}: матрица не из 5 полей")
        for index, kind in enumerate(("POS", "NEG", "BND"), 1):
            require(set(CASE.findall(row[index])) == by_req[row[0]][kind],
                    f"Матрица тестов: {row[0]}/{kind}")
        require(int(row[4]) == sum(len(CASE.findall(cell)) for cell in row[1:4]),
                f"Матрица тестов: неверный итог {row[0]}")
    total_row = next((row for row in rows(text, "## 2. Матрица", "## 3. Сценарии")
                      if row and row[0] == "**Уникальных сценариев**"), None)
    require(total_row is not None, "Нет итоговой строки сценариев")
    require([int(cell.strip("*")) for cell in total_row[1:]] ==
            [counts["POS"], counts["NEG"], counts["BND"], len(cases)],
            "Итоги сценариев не совпадают")
    return counts


def main() -> None:
    check_review("v1", "BLOCKED")
    require(not (EXAMPLES / "v1" / "jira_tasks.md").exists(), "v1: задачи созданы после BLOCKED")
    require(not (EXAMPLES / "v1" / "test_model.md").exists(), "v1: модель создана после BLOCKED")
    v1_report = (EXAMPLES / "v1" / "final_report.md").read_text()
    require("REQUIRES_HUMAN_DECISION" in v1_report and "F-01" in v1_report,
            "v1: итог не отражает блокер")
    ids = check_review("v2", "PASS")
    task_count = check_tasks(ids)
    counts = check_model(ids)
    v2_report = (EXAMPLES / "v2" / "final_report.md").read_text()
    require("LOCAL_READY" in v2_report and "NOT_RUN" in v2_report,
            "v2: итог не отделяет локальный Gate от внешних")
    require(str(task_count) in v2_report and str(sum(counts.values())) in v2_report,
            "v2: итоговые числа не совпадают")
    print(f"PASS: v1 BLOCKED без задач/модели; v2 PASS, {task_count} задач, "
          f"{sum(counts.values())} сценария ({counts['POS']} POS, {counts['NEG']} NEG, "
          f"{counts['BND']} BND), {len(ids)} REQ; Jira/Qase NOT_RUN")


if __name__ == "__main__":
    main()

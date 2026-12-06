#!/usr/bin/env python3
"""Проверка структуры и арифметики учебных QA-артефактов без LLM/API."""

from collections import Counter, defaultdict
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
CASE_ID = re.compile(r"TC-\d{2}-\d{2}")
REQ_ID = re.compile(r"REQ-\d{2}")
TYPES = ("POS", "NEG", "BND")
errors: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def cells(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def table_rows(document: str, start: str, end: str) -> list[list[str]]:
    check(start in document and end in document, f"Не найдены разделы: {start} / {end}")
    if start not in document or end not in document:
        return []
    part = document.split(start, 1)[1].split(end, 1)[0]
    return [cells(line) for line in part.splitlines() if line.startswith("|")]


def parse_matrix(document: str, start: str, end: str, with_total: bool) -> dict[str, dict[str, set[str]]]:
    result: dict[str, dict[str, set[str]]] = {}
    for row in table_rows(document, start, end):
        if not row or not REQ_ID.fullmatch(row[0]):
            continue
        check(len(row) == (5 if with_total else 4), f"Неверное число колонок матрицы: {row[0]}")
        if len(row) < 4:
            continue
        buckets = {kind: set(CASE_ID.findall(row[index])) for index, kind in enumerate(TYPES, 1)}
        if with_total and len(row) > 4:
            check(row[4].isdigit() and int(row[4]) == sum(len(ids) for ids in buckets.values()),
                  f"Неверное 'Итого' в строке {row[0]}")
        check(row[0] not in result, f"Повтор строки матрицы: {row[0]}")
        result[row[0]] = buckets
    return result


model = (ARTIFACTS / "test_model.md").read_text(encoding="utf-8")
report = (ARTIFACTS / "final_report.md").read_text(encoding="utf-8")
review = (ARTIFACTS / "requirements_review.md").read_text(encoding="utf-8")
review_v1 = (ARTIFACTS / "requirements_review_v1.md").read_text(encoding="utf-8")
report_v1 = (ARTIFACTS / "final_report_v1.md").read_text(encoding="utf-8")
requirements = (ROOT / "input" / "requirements_v2.md").read_text(encoding="utf-8")

source_reqs = set(REQ_ID.findall(requirements))
check(source_reqs == {f"REQ-{number:02d}" for number in range(1, 16)},
      "Источник v2 не содержит ровно REQ-01–REQ-15")
check("**Статус: PASS**" in review, "Ревью v2 не содержит PASS")
check("**Статус: BLOCKED**" in review_v1, "Ревью v1 не содержит BLOCKED")
check("**BLOCKED**" in report_v1 and "Пропущен" in report_v1,
      "Отчёт v1 не подтверждает остановку test-design")
check("стр." not in review and "стр." not in review_v1,
      "В ревью локального Markdown-файла найдена ссылка вида 'стр.'")
v1_findings = table_rows(review_v1, "## 3. Таблица находок", "## 4. Отдельный список")
v1_finding_ids = {row[0] for row in v1_findings if row and re.fullmatch(r"F-\d{2}", row[0])}
v1_open_questions = report_v1.split("## 4. Открытые вопросы", 1)[-1].split("## 5. Ограничения", 1)[0]
v1_report_ids = set(re.findall(r"F-\d{2}", v1_open_questions))
check(v1_finding_ids <= v1_report_ids,
      f"В итоговом отчёте v1 отсутствуют находки: {sorted(v1_finding_ids - v1_report_ids)}")
v1_blockers = sum(len(row) >= 3 and "Блокирующая" in row[2]
                  for row in v1_findings if row and re.fullmatch(r"F-\d{2}", row[0]))
check(v1_blockers == 1 and "1 блокирующая находка" in report_v1,
      "Число блокеров v1 не совпадает между ревью и итоговым отчётом")

case_rows = table_rows(model, "## 3. Сценарии", "## 4. Непокрытые требования")
cases: dict[str, tuple[str, set[str]]] = {}
counts: Counter[str] = Counter()
by_req: dict[str, dict[str, set[str]]] = defaultdict(lambda: {kind: set() for kind in TYPES})
for row in case_rows:
    if not row or not CASE_ID.fullmatch(row[0]):
        continue
    case_id = row[0]
    check(len(row) == 7, f"У {case_id} не 7 колонок")
    if len(row) != 7:
        continue
    check(case_id not in cases, f"Повтор ID: {case_id}")
    kind = row[1]
    check(kind in TYPES, f"Неизвестный тип у {case_id}: {kind}")
    linked = set(REQ_ID.findall(row[2]))
    check(bool(linked) and linked <= source_reqs, f"Некорректные REQ у {case_id}")
    check(all(row[index] for index in (3, 4, 5, 6)), f"Пустое поле сценария {case_id}")
    cases[case_id] = kind, linked
    counts[kind] += 1
    if kind in TYPES:
        for req in linked:
            by_req[req][kind].add(case_id)
    for a, b, limit, result in re.findall(r"min\((\d+)×(\d+),\s*(\d+)\)=(\d+)", row[6]):
        check(min(int(a) * int(b), int(limit)) == int(result),
              f"Неверная арифметика в {case_id}")
    initial_balance = re.search(r"исходный баланс участника\s+(\d+)", row[3])
    expected_balance = re.search(r"баланс участника\s+(\d+)", row[6])
    if initial_balance or expected_balance:
        values = re.search(r"\bN=(\d+),\s*P=(\d+),\s*L=(\d+)\b", row[4])
        check(bool(initial_balance and expected_balance and values),
              f"Недостаточно данных для проверки баланса в {case_id}")
        if initial_balance and expected_balance and values:
            n, points, limit = map(int, values.groups())
            expected = int(initial_balance.group(1)) + min(n * points, limit)
            check(int(expected_balance.group(1)) == expected,
                  f"Неверный итоговый баланс в {case_id}: ожидалось {expected}")

check(set(by_req) == source_reqs, f"Не покрыты REQ: {sorted(source_reqs - set(by_req))}")
model_matrix = parse_matrix(model, "## 2. Матрица покрытия", "## 3. Сценарии", True)
report_matrix = parse_matrix(report, "**Матрица REQ → ID сценариев:**", "**Ключевые покрытые аспекты:**", False)
for name, matrix in (("модель", model_matrix), ("отчёт", report_matrix)):
    check(set(matrix) == source_reqs, f"В матрице ({name}) не все REQ")
    for req in source_reqs:
        for kind in TYPES:
            check(matrix.get(req, {}).get(kind, set()) == by_req[req][kind],
                  f"Не совпадают {req}/{kind} в матрице ({name})")

total_line = next((cells(line) for line in model.splitlines()
                   if line.startswith("| **Уникальных сценариев** |")), [])
check(len(total_line) == 5, "В модели нет итоговой строки уникальных сценариев")
if len(total_line) == 5:
    for index, kind in enumerate(TYPES, 1):
        check(str(counts[kind]) in total_line[index], f"Неверный итог {kind} в модели")
    check(str(len(cases)) in total_line[4], "Неверный общий итог в модели")

metrics = {
    "Позитивных сценариев": counts["POS"],
    "Негативных сценариев": counts["NEG"],
    "Граничных сценариев": counts["BND"],
    "Всего сценариев": len(cases),
}
for label, expected in metrics.items():
    match = re.search(rf"^\|\s*\**{label}\**\s*\|\s*\**(\d+)", report, re.MULTILINE)
    check(match is not None and int(match.group(1)) == expected,
          f"Неверная метрика '{label}' в итоговом отчёте")

if errors:
    for error in errors:
        print("FAIL:", error)
    raise SystemExit(1)
print(f"PASS: {len(cases)} уникальных сценария; "
      f"POS={counts['POS']}, NEG={counts['NEG']}, BND={counts['BND']}; "
      f"покрыто {len(source_reqs)} REQ; матрицы и расчёты согласованы")

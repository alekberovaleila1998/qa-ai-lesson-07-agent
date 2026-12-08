#!/usr/bin/env python3
"""Собрать самодостаточные Markdown и TXT для сдачи после локальной проверки."""

from collections import Counter
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
validation = subprocess.run(
    [sys.executable, str(ROOT / "scripts" / "validate_artifacts.py")],
    cwd=ROOT, capture_output=True, text=True,
)
if validation.returncode:
    print(validation.stdout or validation.stderr, end="")
    raise SystemExit(validation.returncode)

model = (ROOT / "artifacts" / "test_model.md").read_text(encoding="utf-8")
scenario_types = Counter(
    re.match(r"^\|\s*TC-\d{2}-\d{2}\s*\|\s*(POS|NEG|BND)\s*\|", line).group(1)
    for line in model.splitlines()
    if re.match(r"^\|\s*TC-\d{2}-\d{2}\s*\|\s*(POS|NEG|BND)\s*\|", line)
)
total = sum(scenario_types.values())

sections = [
    ("Описание проекта и воспроизведение", "docs/HW7_README.md", "markdown"),
    ("Агентная инструкция", ".opencode/agents/qa-route-agent.md", "markdown"),
    ("Скилл 1: requirement-review", ".opencode/skills/requirement-review/SKILL.md", "markdown"),
    ("Скилл 2: test-design", ".opencode/skills/test-design/SKILL.md", "markdown"),
    ("Учебные требования v1", "input/requirements_v1.md", "markdown"),
    ("Ревью v1: BLOCKED", "artifacts/requirements_review_v1.md", "markdown"),
    ("Итоговый отчёт v1", "artifacts/final_report_v1.md", "markdown"),
    ("Учебные требования v2", "input/requirements_v2.md", "markdown"),
    ("Ревью v2: PASS", "artifacts/requirements_review.md", "markdown"),
    ("Тестовая модель v2", "artifacts/test_model.md", "markdown"),
    ("Итоговый отчёт v2", "artifacts/final_report.md", "markdown"),
    ("Детерминированная проверка артефактов", "scripts/validate_artifacts.py", "python"),
]

intro = f"""# ДЗ 7 — QA-агент: анализ требований и тестовая модель

Этот пакет фиксирует состав ДЗ 7: агентная инструкция и два скилла requirement-review и test-design. В последующем ДЗ 8 в том же репозитории добавлены task-design и мультиагентная схема; они описаны в новом README и не входят в этот исторический пакет. Работа основана на полностью вымышленном учебном примере и не описывает реальную функцию RUSSPASS.

OpenCode CLI v2.4.5 с OpenRouter и бесплатной моделью Nemotron 3 Ultra использовался для двух живых запусков: v1 дал Quality Gate BLOCKED и остановился до test-design, v2 дал PASS и создал тестовую модель. После исчерпания бесплатного лимита новых запросов к модели не было. Результаты были проверены и исправлены человеком; текущая модель содержит {total} уникальных сценария: {scenario_types['POS']} POS, {scenario_types['NEG']} NEG, {scenario_types['BND']} BND, с покрытием REQ-01–REQ-15. Последние правки инструкции агента и скиллов не проверены новым живым запуском.

Тесты на работающем продукте не выполнялись. Confluence, Jira и TMS не подключались и не изменялись. API-ключ OpenRouter в проект не записан. Ниже приведено полное содержимое основных файлов: инструкции, двух скиллов, требований, результатов и локального валидатора. Дополнительные ручные контрольные файлы в этот текстовый пакет не включены.
"""

chunks = [intro]
for title, relative_path, language in sections:
    content = (ROOT / relative_path).read_text(encoding="utf-8").rstrip()
    chunks.append(
        f"\n---\n\n## {title}\n\nПуть: {relative_path}\n\n"
        f"~~~~{language}\n{content}\n~~~~\n"
    )
submission = "".join(chunks)
for name in ("HOMEWORK_07_SUBMISSION.md", "HOMEWORK_07_SUBMISSION.txt"):
    (ROOT / name).write_text(submission, encoding="utf-8")
print(f"Собрано {len(sections)} разделов; {total} сценария; MD и TXT совпадают")

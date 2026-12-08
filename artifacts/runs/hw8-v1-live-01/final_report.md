# Прерванный живой запуск ДЗ 8: v1

**Происхождение:** запись наблюдений человеком после принудительной остановки пробного OpenCode-запуска 08.12.2026. Это не итог, созданный оркестратором.

- Источник: `input/requirements_v1.md`, 12 REQ.
- Модель: `opencode/nemotron-3.5-lightning-free`.
- Файл `requirements_review.md` создан во время запуска и содержит `**Gate Result: BLOCKED**` по отсутствующему механизму подтверждения точки.
- Оркестратор ошибочно сообщил `PASS` и вызвал `task-designer`. Запуск остановлен до появления `jira_tasks.md` и `test_model.md`.
- Отдельная проверка `python3 scripts/check_review_gate.py input/requirements_v1.md artifacts/runs/hw8-v1-live-01/requirements_review.md` вернула `BLOCKED`.

**Итог:** `FAILED` как мультиагентный прогон: Quality Gate не был соблюдён. Черновик ревью сохранён для анализа ошибки; его дополнительные находки не приняты без ручной проверки. Jira и Qase не вызывались.

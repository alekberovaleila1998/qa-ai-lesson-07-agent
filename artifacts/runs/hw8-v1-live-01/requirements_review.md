# Requirement Review Artifact

**Source:** input/requirements_v1.md
**Version:** v1
**Analysis Scope:** All REQ-01 through REQ-12 from the "Urban Route Points" educational document
**Description:** Review of requirements for a point-based urban route completion service. Guest can view routes, participants can complete them, administrators can set point values and limits.

---

## 1. Reviewed Requirements

| REQ ID | Requirement Text |
|--------|------------------|
| REQ-01 | Опубликованный маршрут содержит от 3 до 12 контрольных точек включительно. |
| REQ-02 | Гость видит описание маршрута. При попытке начать прохождение сервис предлагает войти в учётную запись. |
| REQ-03 | После начала маршрута для участника создаётся прохождение со статусом «В процессе». Баллы на этом этапе не начисляются. |
| REQ-04 | Подтверждённая контрольная точка засчитывается участнику один раз. Повторное подтверждение не увеличивает число пройденных точек. |
| REQ-05 | Завершить маршрут можно после подтверждения всех его контрольных точек. |
| REQ-06 | Пока подтверждены не все точки, действие «Завершить маршрут» недоступно и баллы не начисляются. |
| REQ-07 | Администратор задаёт для маршрута целое число баллов за точку от 2 до 6 и целый предел начисления от 15 до 50 баллов включительно. |
| REQ-08 | Если значение в настройках выходит за указанные границы или не является целым числом, сервис показывает ошибку и сохраняет прежние настройки. |
| REQ-09 | При завершении маршрута баллы рассчитывается как число контрольных точек, умноженное на действующее значение баллов за точку. Результат ограничивается действующим пределом начисления. |
| REQ-10 | Изменённые настройки применяются к прохождениям, завершённым после сохранения изменений. |
| REQ-11 | После успешного начисления прохождение получает статус «Завершено», а баланс участника увеличивается на рассчитанное число баллов. |
| REQ-12 | Повторная обработка завершённого прохождения не начисляет баллы второй раз. В истории участника отображается одна запись о начислении. |

---

## 2. Requirement Types and Identified Rules

| REQ ID | Type | Business Rules | Acceptance Criteria | Validation |
|--------|------|----------------|---------------------|------------|
| REQ-01 | Functional/Constraint | Route must have 3-12 checkpoints inclusive when published | Count of checkpoints in [3,12] | Source: line 11 |
| REQ-02 | Functional/Guest Flow | Guest sees route description; start attempt offers login | UI shows description; login prompt on start | Source: line 12 |
| REQ-03 | Functional/State | After route start, participant passage created with status "In Progress"; no points awarded | Passage status = "In Progress"; balance unchanged | Source: line 13 |
| REQ-04 | Business Rule/Validation | Confirmed checkpoint counted once; repeated confirmation does not increase count | Count increments only on first confirmation | Source: line 14 |
| REQ-05 | Functional/Completion | Route completable after all checkpoints confirmed | Complete button enabled only after all confirmed | Source: line 15 |
| REQ-06 | Functional/Negation | While not all points confirmed, "Complete Route" unavailable and no points awarded | Complete button disabled; no points if attempted early | Source: line 16 |
| REQ-07 | Business Rule/Parameter | Admin sets integer points/point in [2,6] and accumulation limit in [15,50] inclusive | Validation accepts integers in ranges; rejects others | Source: line 17 |
| REQ-08 | Business Rule/Error Handling | Out-of-range or non-integer settings show error and preserve previous settings | Error message displayed; prior settings retained | Source: line 18 |
| REQ-09 | Business Rule/Calculation | Points = (number of confirmed checkpoints) × (current points per point), limited by accumulation limit | Calculated points ≤ limit; points = count × per-point value | Source: line 19 |
| REQ-10 | Business Rule/Temporal | Modified settings applied to completions after saving | Settings apply only to routes completed after save timestamp | Source: line 20 |
| REQ-11 | Functional/State Transition | After successful accrual, passage status = "Completed"; participant balance += calculated points | Status changes to "Completed"; balance increases | Source: line 21 |
| REQ-12 | Business Rule/Idempotency | Re-processing completed passage does not award points twice; history shows one record | Duplicate accrual prevented; single history entry | Source: line 22 |

---

## 3. Findings Table

| ID | Type | Важность | Требования | Доказательство | Влияние | Вопрос | Статус |
|----|------|----------|------------|----------------|---------|--------|--------|
| F-01 | Неоднозначность | Средняя | REQ-01: термин «опубликованный маршрут» не определен | Строка 11: «Опубликованный маршрут содержит от 3 до 12 контрольных точек» | Неясно, какие свойства делают маршрут «опубликованным». Может повлиять на проверку условия валидности маршрута перед стартом. | Что считает системой «опубликованным» маршрутом? Нужен статус или флаг? | Open |
| F-02 | Неоднозначность | Высокая | REQ-04: механизм «подтверждения» контрольной точки не задан | Строка 14: «Подтверждённая контрольная точка засчитывается участнику один раз» | Без определения действий, подтверждающих точку, нельзя реализовать бизнес-правило единственного засчета. Взаимосвязь с REQ-05 и REQ-06 неясна. | Какие действия подтверждают контрольную точку? (нажатие кнопки, достижение координат, таймер?) | Blocking |
| F-03 | Неоднозначность | Средняя | REQ-09: «действующее значение баллов за точку» — на момент начала или завершения? | Строка 19: «баллы рассчитывается как число контрольных точек, умноженное на действующее значение баллов за точку» | Если менять баллы за точку mid-route, результат расчета ambiguous. Влияет на REQ-10 (обновление настроек). | Оценка «действующего значения»: текущая настройка на момент завершения или зафиксированная при старте? | Open |
| F-04 | Риск | Низкая | REQ-08: «сохраняет прежние настройки» при первом запуске настроек | Строка 18: если значение выходит за границы или не целое — ошибка и прежние настройки | Если администратор первый раз задает настройки, нет «прежних настроек». Поведение при пустых/default settings не указано. | Что происходит, если администратор первый раз задает некорректное значение? | Open |
| F-05 | Зависимость | Высокая | REQ-05 и REQ-06: дуалистичное утверждение завершения | Строка 15: «можно после подтверждения всех»; Строк어 16: «пока не все точки — недоступно и баллы не начисляются» | Эти требования дополняют друг друга, но требуют проверки целостности потока: если REQ-05 выполнено, REQ-06 гарантирует, что premature completion невозможен. | Проверено: REQ-05 и REQ-06 согласованы как парный контроль. | Resolved |
| F-06 | Неоднозначность | Средняя | REQ-10: «применяются к прохождениям, завершённым после сохранения изменений» | Строка 20: «Изменённые настройки применяются к прохождениям, завершённым после сохранения изменений» | Граничный случай: если участник уже проходит маршрут и администратор меняет настройки, неясно, применяются ли новые правила к уже идущему прохождению. | Действуют ли настройки retroactively для идущего прохождения или только для новых? | Open |
| F-07 | Риск | Низкая | REQ-12: история участника при повторной обработке | Строка 22: «повторная обработка ... не начисляет баллы второй раз. В historii ... отображается одна запись» | Гарантия един.entry в истории требует отслеживания state. Если система сбрасывает статус или допускает ошибку idempotency, история может дублироваться. | Есть ли механизм блокировки повторного начисления при repeated completion attempts? | Open |

---

## 4. Risks and Refinement Questions

1. **F-02 (Blocking):** Mechanism of checkpoint confirmation is undefined. This blocks implementation of REQ-04, REQ-05, and REQ-06 which all depend on what constitutes "confirmation." **Question:** What user action or system event confirms a checkpoint?

2. **F-01:** Term "published route" is undefined. Needs clarification before route validation logic can be designed. **Question:** What status/flag makes a route "published"?

3. **F-03:** "Действующее значение баллов" ambiguity could cause calculation errors if points per point are changed mid-route. **Question:** Is the per-point value frozen at route start or evaluated at completion?

4. **F-04:** First-time settings edge case — no "previous settings" exist. **Question:** Default behavior when admin enters invalid values on first configuration?

5. **F-06:** Mid-route setting change applicability is a boundary condition not addressed in requirements. **Question:** Do changed settings apply only to future completions or also to in-progress routes?

6. **F-07:** Idempotency mechanism design risk for history integrity. **Question:** What prevents duplicate accrual records if system state is reset or corrupted?

---

## 5. Quality Gate

**Gate Result: BLOCKED**

**Blocking Findings:** F-02 (mechanism of checkpoint confirmation undefined)

**Reason:** The undefined confirmation mechanism blocks design of core flows (REQ-04, REQ-05, REQ-06) and creates ambiguity in point tracking and completion logic. Without knowing what constitutes "confirmation" of a control point, the system's key validation and accrual logic cannot be reliably designed or tested.

**Requirements Human Decision Needed:** Yes — the team must define the checkpoint confirmation mechanism before development can proceed.

**Requirements Ready for Next Stage:** None (BLOCKED)

---

## 6. Dependencies, Flows, and Boundaries

**Positive Flow:**
1. Admin sets points per point [2-6] and accumulation limit [15-50] (REQ-07, REQ-08)
2. Guest views route description; offered to login (REQ-02)
3. Participant starts route; passage created "In Progress"; no points yet (REQ-03)
4. Participant confirms checkpoints along route (mechanism TBD per F-02)
5. After all checkpoints confirmed, "Complete Route" becomes available (REQ-05, REQ-06)
6. Participant completes route; points = count × per-point value, capped at limit (REQ-09)
7. Passage status → "Completed"; participant balance + points (REQ-11)
8. History shows one accrual record; re-processing blocked (REQ-12)

**Negative Flow:**
- Attempting to complete before all checkpoints confirmed: button disabled, no points (REQ-06)
- Invalid settings: error shown, previous settings preserved (REQ-08)
- Re-processing completed passage: no extra points, single history entry (REQ-12)

**Boundaries:**
- Checkpoint count: [3, 12] inclusive (REQ-01)
- Points per point: integer [2, 6] (REQ-07)
- Accumulation limit: integer [15, 50] (REQ-07)
- Points calculation: count × per-point, capped by limit (REQ-09)
- Settings apply post-save to future completions (REQ-10)

---
*Review performed on requirements v1 from input/requirements_v1.md. All 12 REQ examined. Findings reference specific source lines.*

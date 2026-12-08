# Requirement Review: input/requirements_v1.md - v1

## Source
input/requirements_v1.md

## Version
v1

## REQ Table

| REQ | Summary | Description | Source reference |
|-----|---------|-------------|-----------------|
| REQ-01 | Route checkpoints count | Опубликованный маршрут содержит от 3 до 12 контрольных точек включительно. | Line 11 |
| REQ-02 | Guest route view and login | Гость видит описание маршрута. При попытке начать прохождение сервис предлагает войти в учётную запись. | Line 12 |
| REQ-03 | Participant route start | После начала маршрута для участника создаётся прохождение со статусом «В процессе». Баллы на этом этапе не начисляются. | Line 13 |
| REQ-04 | Point confirmation uniqueness | Подтверждённая контрольная точка засчитывается участнику один раз. Повторное подтверждение не увеличивает число пройденных точек. | Line 14 |
| REQ-05 | Route completion condition | Завершить маршрут можно после подтверждения всех его контрольных точек. | Line 15 |
| REQ-06 | Incomplete route completion restriction | Пока подтверждены не все точки, действие «Завершить маршрут» недоступно и баллы не начисляются. | Line 16 |
| REQ-07 | Points and limits setting | Администратор задаёт для маршрута целое число баллов за точку от 2 до 6 и целый предел начисления от 15 до 50 баллов включительно. | Line 17 |
| REQ-08 | Invalid settings error handling | Если значение в настройках выходит за указанные границы или не является целым числом, сервис показывает ошибку и сохраняет прежние настройки. | Line 18 |
| REQ-09 | Points calculation logic | При завершении маршрута баллы рассчитываются как число контрольных точек, умноженное на действующее значение баллов за точку. Результат ограничивается действующим пределом начисления. | Line 19 |
| REQ-10 | Settings application scope | Изменённые настройки применяются к прохождениям, завершённым после сохранения изменений. | Line 20 |
| REQ-11 | Completion status and balance | После успешного начисления прохождение получает статус «Завершено», а баланс участника увеличивается на рассчитанное число баллов. | Line 21 |
| REQ-12 | Duplicate processing prevention | Повторная обработка завершённого прохождения не начисляет баллы второй раз. В истории участника отображается одна запись о начислении. | Line 22 |

## Findings Table

| F-01 | Required checkpoint count range clarity | REQ-01 specifies range 3–12; educational note states these are fabricated values. | Low | Is the range functionally adequate for review? | Pass |
| F-02 | Points and limits ranges | REQ-07 specifies point values 2–6 and limit 15–50; educational note states these are fabricated. | Low | Are these ranges sufficient for requirement validation? | Pass |
| F-03 | Confirmation mechanism unspecified | REQ-04 states points are confirmed once but no mechanism defined; line 28 notes confirmation method unspecified. | Medium | Should confirmation method be clarified before implementation? | Pass |
| F-04 | Re-run route rules unspecified | REQ-12 states no duplicate points but rules for repeated route participation not defined; line 28 notes rules left unspecified. | Medium | Are unspecified rules acceptable for this review? | Pass |

## Gate Result

**PASS**
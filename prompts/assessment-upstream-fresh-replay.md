# Fresh-session prompt for the assessment-first Upstream test

Use a fresh conversation. The [replay protocol](../docs/ASSESSMENT_UPSTREAM_REPLAY.md) is in this revision. Until the protocol reaches the default branch, use the same revision for the prompt and protocol. Read current public rules from their owners. Avoid the PR description and dated case history before selection.

---

Проведи тест `test S1 function: upstream contributions` в режиме `FRESH_INDEX_FIRST`. Работай только на чтение.

1. Прочитай текущий [START_HERE](https://github.com/opensiro/vsm-oss-organization/blob/main/START_HERE.md), `docs/ECOSYSTEM.md`, `docs/AGENT_CONTROL_PLANE.md` и [протокол проверки](../docs/ASSESSMENT_UPSTREAM_REPLAY.md). До выбора кандидата не используй старые переписки, готовые списки, отчёты о пилотах, историю форков и поиск по задачам или PR внешнего проекта. Если уже знаком с прошлым выбором, пометь проверку `POTENTIALLY_CONTAMINATED` и укажи это ограничение.
2. В текущем Index выбери принятую оценку со статусом `included`. Сверь репозиторий и `review_ref` с `data/catalog.psv` той же версии. Объясни, кто принимает решение и какая обратная связь может улучшить поведение продукта.
3. До изучения истории кандидата покажи в чате `selection_lock`. Укажи SHA Index, путь и SHA файла оценки, репозиторий, `review_ref`, функцию, источник вывода, гипотезу, возможный нулевой результат, время и порядок чтения источников. Если выбор обосновать не удалось, зафиксируй `NO_ELIGIBLE_ASSESSMENT_CANDIDATE` или `BLOCKED_EVIDENCE`.
4. После фиксации выбора проверь исходный проект, текущую версию, правила участия и пересекающиеся задачи и PR. Отдельно оцени `need`, `mechanism`, `counterfactual_value` и `scope`. Опиши сопоставимый тест до и после изменения. Отдели наблюдавшийся результат от плана проверки.
5. Сравни с прежней практикой только после выбора. Кратко сообщи об эффекте, пробелах в доказательствах, статусе внешнего PR и решениях владельцев. Успешная сборка сама по себе не доказывает пользу для пользователей.

Ничего не публикуй, не создавай форки, не меняй оценки и ветки. Для действий вне проверки нужны отдельная задача и актуальные полномочия.

---

[Organization CI](https://github.com/opensiro/vsm-oss-organization/actions/workflows/contract-consistency.yml) checks the written route. Independent discovery and product outcomes require their own evidence.

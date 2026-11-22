---
slug: team-planning
island: ai
tier: headline
order: 2
kind: work
period: 2026
stack: [Python, FastAPI, PostgreSQL, SQLAlchemy, Ruby on Rails, JavaScript, Docker, pytest]
links: []
title.uk: Планування команди замість Jira
title.en: Team planning that replaced Jira
summary.uk: Дошка планування, яка замінила Jira для команди Kness Group і двобічно синхронізується з корпоративною ERP.
summary.en: A team planning board that replaced Jira at Kness Group and syncs both ways with the corporate ERP.
role.uk: Основний розробник: технічне завдання, сервіс синхронізації, плагін дошки, розгортання
role.en: Main developer: specification, sync service, board plugin, deployment
metrics.uk: [≈50 людей, 4 відділи]
metrics.en: [≈50 people, 4 departments]
---
# uk
## Задача
Заявки, задачі й проєктні роботи команди живуть у корпоративній ERP, але планувати їх там незручно: не видно, хто чим зайнятий, які строки горять і скільки часу вже пішло. Потрібна була дошка «людина × дні» з перетягуванням карток і обліком часу — замість Jira і без ручного перенесення даних між системами. Безкоштовна версія open-source трекера, на якому побудовано рішення, такого планувальника не має, тож дошка зроблена власним плагіном.

## Як це працює
- Трекер задач зберігає картки, статуси, строки й облік часу.
- Власний плагін додає дошку завантаженості: рядки — люди, колонки — дні, клітинки підсвічуються за навантаженням, видно відпустки, лікарняні й відрядження. Картки редагуються від імені самого користувача, тож діють його реальні права.
- Сервіс синхронізації за розкладом забирає з ERP заявки, задачі, проєкти з етапами й відсутності та створює або оновлює картки. Зміни, які люди роблять на дошці, повертаються в ERP через чергу з повторами, а щоночі йде повна звірка.
- Заявку в ERP можна створити прямо з картки на дошці.
- Правила синхронізації — які поля, в який бік, для яких відділів — налаштовуються на сторінці в самому трекері, без зміни коду.

## Цікаві рішення
- Захист робочої ERP від дублікатів. Писати в неї може лише дія живої людини, а не фоновий цикл; власні зміни сервісу відсіюються. Якщо результат запису невідомий, автоповтору немає — лише ручний, бо дублікат в ERP видалити не можна.
- Живий тест на робочій ERP показав, що перехід заявки в одну зі стадій без потрібного прапорця не дає помилки, а тихо відправляє заявку в архів. Логіку стадій розділено: читати ширше, писати лише в перевірені стадії.
- Канал до ERP має обмеження частоти, запобіжник на випадок збоїв і підпис кожного запиту. Журнал звернень показує, що відбувається просто зараз, і переживає перезапуски.
- Плагін навмисно «тонкий» — без власної збірки й міграцій, — щоб переживати оновлення трекера.

## Результат
Дошкою користуються близько 50 людей з 4 відділів, далі планують підключати інші команди. Заявки й задачі з ERP більше не переносяться вручну: уся картина завантаженості — на одному екрані.

# en
## Task
The team's requests, tasks and project work live in the corporate ERP, which is a poor place to plan them: you can't see who is busy with what, which deadlines are slipping or how much time has gone in. The team needed a people-by-days board with drag-and-drop cards and time tracking, to replace Jira without copying data between systems by hand. The free edition of the open-source tracker underneath has no such planner, so the board is a custom plugin.

## How it works
- The task tracker stores cards, statuses, deadlines and logged time.
- A custom plugin adds the workload board: rows are people, columns are days, cells are shaded by load, and leave, sick days and business trips are visible. Cards are edited as the signed-in user, so their real permissions apply.
- A sync service pulls requests, tasks, projects with their stages and absences from the ERP on a schedule, then creates or updates cards. Changes people make on the board go back to the ERP through a retrying queue, and a full reconciliation runs every night.
- An ERP request can be created straight from a card on the board.
- Sync rules — which fields, in which direction, for which departments — are configured on a settings page inside the tracker, with no code changes.

## Interesting decisions
- Guarding the live ERP against duplicates. Only an action by a real person can write to it, never a background loop, and the service ignores echoes of its own changes. If the outcome of a write is unknown, there is no automatic retry, only a manual one, because a duplicate in the ERP can't be deleted.
- A live test against the production ERP showed that moving a request into one particular stage without a required flag doesn't raise an error; it silently archives the request. Stage handling was split accordingly: read broadly, write only to verified stages.
- The ERP channel has rate limiting, a circuit breaker and a signature on every request. A call log shows what is happening right now and survives restarts.
- The plugin is deliberately thin, with no build step and no migrations of its own, so it survives tracker upgrades.

## Result
About 50 people across 4 departments use the board, and more teams are due to join. Requests and tasks from the ERP are no longer copied over by hand, and the whole workload picture fits on one screen.

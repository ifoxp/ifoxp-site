---
slug: meeting-notes
island: ai
tier: secondary
order: 6
kind: work
period: 2026
stack: [Python, FastAPI, SQLModel, Alembic, APScheduler, pytest, LLM API]
links: []
title.uk: ШІ-нотатки зустрічей
title.en: AI meeting notetaker
summary.uk: Сервіс, який сам приєднує бота-нотатника до кожної зустрічі в Kness Group, а після неї надсилає учасникам підсумок із задачами й транскрипт.
summary.en: A service that sends a notetaker bot to every Kness Group meeting and afterwards gives participants a follow-up with the agreed tasks and the transcript.
role.uk: Єдиний розробник: архітектура, інтеграції, обробка транскриптів, тести
role.en: Sole developer: architecture, integrations, transcript processing, tests
metrics.uk: [кожна зустріч у компанії]
metrics.en: [every company meeting]
---
# uk
## Задача
Після дзвінків ніхто не повинен писати протоколи вручну, а домовленості не повинні губитися. Учасники мають отримувати готовий підсумок: що вирішили, хто що робить і до коли.

## Як це працює
- Планувальник регулярно переглядає календарі, знаходить відеозустрічі й заздалегідь планує для кожної бота-нотатника.
- Коли транскрипт готовий, сервіс отримує підписане сповіщення, перевіряє підпис і у фоні ділить транскрипт на частини, а мовна модель збирає з них підсумок.
- Учасники з календаря отримують документ із підсумком, рішеннями, задачами й транскриптом.
- Зустрічі із зовнішніми учасниками навмисно не записуються: запис без узгодженої згоди — юридичний ризик.
- Промпт підсумку лежить в окремому файлі й змінюється без перезапуску, а будь-яку зустріч можна обробити повторно.

## Цікаві рішення
- Власна дедуплікація. Сервіс запису не об'єднує ботів, тож на зустріч кількох людей приходив би окремий бот із календаря кожного — і кратний рахунок. Ключ «час початку + посилання» з унікальним індексом у базі це виключає.
- Ідемпотентність у два бар'єри: сповіщення фіксується атомарною вставкою без гонок, а другий документ для тієї самої зустрічі заборонений навіть після ручного перезапуску.
- Уся авторизація схована за фабриками сервісів, і архітектурний тест падає, якщо облікові дані з'являються поза цим модулем. Перехід з одного користувача на всю компанію — зміна конфігурації, а не переписування.

## Результат
Нотатник працює по всій Kness Group на кожній зустрічі: наприкінці учасники отримують follow-up з обговореними задачами й транскрипт.

# en
## Task
Nobody should have to write up minutes after a call, and nothing agreed should get lost. Participants should receive a ready summary: what was decided, who does what and by when.

## How it works
- A scheduler regularly scans calendars, finds video meetings and books a notetaker bot for each one in advance.
- When the transcript is ready, the service receives a signed notification, verifies the signature, then splits the transcript into chunks in the background, and a language model builds the summary from them.
- Participants from the calendar invite receive a document with the summary, decisions, tasks and transcript.
- Meetings with external participants are deliberately not recorded: recording without agreed consent is a legal risk.
- The summary prompt lives in its own file and can change without a restart, and any meeting can be reprocessed.

## Interesting decisions
- Custom deduplication. The recording service doesn't merge bots, so a meeting with several people would get a separate bot from each person's calendar, and a bill to match. A start-time-plus-link key with a unique index in the database rules that out.
- Idempotency at two levels: each notification is recorded with an atomic, race-free insert, and a second document for the same meeting is blocked even after a manual rerun.
- All authorisation sits behind service factories, and an architecture test fails if credentials appear outside that module. Moving from one user to the whole company is a config change, not a rewrite.

## Result
The notetaker runs across Kness Group at every meeting: when it ends, participants get a follow-up with the tasks discussed and the transcript.

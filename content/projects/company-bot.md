---
slug: company-bot
island: ai
tier: secondary
order: 7
kind: work
period: 2025–2026
stack: [Node.js, MongoDB, Redis, ffmpeg, Docker, LLM API]
links: []
title.uk: Корпоративний бот
title.en: Company bot
summary.uk: Великий бот у месенджері — головний канал комунікації Kness Group з працівниками, з ШІ-функціями для голосу, відео й перекладу.
summary.en: A large messenger bot that serves as Kness Group's main channel to its employees, with AI features for voice, video and translation.
role.uk: Спершу ШІ-функції в команді, тепер єдиний розробник: нові функції, виправлення, підтримка
role.en: Started on AI features in a team; now the sole developer: features, fixes, support
metrics.uk: [уся компанія, єдиний розробник]
metrics.en: [company-wide, sole developer]
---
# uk
## Задача
Бот — основний цифровий канал для працівників: вхід із перевіркою в ERP, особистий кабінет з відпустками, лікарняними, відрядженнями й заявками, новини, опитування та ШІ-асистент. Проєкт дуже масштабний, і після того як попередні розробники пішли, його розвиток і підтримка лягли на одну людину.

## Як це працює
- Три процеси: основний бот, воркер для розкладів, розсилок і синхронізації з ERP та окремий клієнт для групових чатів і опитувань.
- Дані працівників приходять з ERP, решта зберігається в базі даних, сесії — у кеші.
- ШІ-асистент розпізнає й аналізує голосові та відеоповідомлення й відповідає на них, перекладає документи, допомагає створювати заявки.
- Запити розподіляються між кількома постачальниками мовних моделей, а медіа перед відправкою конвертується й ріжеться на частини.
- Аналітика використання збирається проміжним шаром і автоматично вивантажується в таблиці для менеджерів.

## Цікаві рішення
- Довгі записи: аудіо витягується з відео, ріжеться за тривалістю й розпізнається частинами з повторними спробами; на випадок збою є запасний рушій розпізнавання.
- Переклад документів із кешем і точним обліком вартості: використання береться з відповіді самого сервісу перекладу, а не з різниці лічильників, і розбіжності в обліку зникли.
- Аналітика у звичному для бізнесу інструменті: менеджери бачать статистику без доступу до бази.

## Результат
Ботом користується вся компанія, а розвиток і підтримка повністю на одному розробнику. Kness Group переходить на окремий застосунок, тож бот пропрацює ще кілька місяців, до запланованого закриття.

# en
## Task
The bot is employees' main digital channel: sign-in checked against the ERP, a personal account for leave, sick days, business trips and requests, news, polls and an AI assistant. It is a very large project, and once the previous developers left, building and maintaining it fell to one person.

## How it works
- Three processes: the main bot, a worker for schedules, broadcasts and ERP sync, and a separate client for group chats and polls.
- Employee data comes from the ERP; everything else lives in a database, with sessions in a cache.
- The AI assistant transcribes and analyses voice and video messages and replies to them, translates documents and helps file requests.
- Requests are spread across several language model providers, and media is converted and split into chunks before it goes to a model.
- Usage analytics are collected by middleware and exported automatically to spreadsheets for managers.

## Interesting decisions
- Long recordings: audio is pulled out of video, cut by duration and transcribed chunk by chunk with retries, with a fallback recognition engine if one fails.
- Document translation with caching and exact cost tracking: usage is read from the translation service's own response rather than from the difference between counters, which removed the accounting mismatches.
- Analytics in a tool the business already uses, so managers see the numbers without database access.

## Result
The whole company uses the bot, and all development and support rest with one developer. Kness Group is moving to a dedicated app, so the bot has a few months left before its planned shutdown.

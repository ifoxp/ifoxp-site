---
slug: ai-chat-platform
island: ai
tier: headline
order: 1
kind: work
period: 2025–2026
stack: [Node.js, Express, SQLite, Python, OpenAPI, Docker, LLM API]
links: []
title.uk: Платформа ШІ-агентів для корпоративного чату
title.en: AI agent platform for the corporate chat
summary.uk: Широкий API, який додає корпоративному ШІ-чату Kness Group агентів та інструменти, яких у ньому не було; ним користуються близько 600 працівників.
summary.en: A broad API that gives Kness Group's corporate AI chat the agents and tools it lacked, used by about 600 employees.
role.uk: Єдиний розробник: архітектура, ядро, усі модулі, розгортання
role.en: Sole developer: architecture, core, every module, deployment
metrics.uk: [≈600 користувачів]
metrics.en: [≈600 users]
---
# uk
## Задача
Корпоративний ШІ-чат сам по собі вміє небагато: вести діалог і читати файли. Компанії ж потрібні великі агенти, вбудовані у внутрішні процеси: зібрати бізнес-вимоги, зробити презентацію, перекласти документ, перевірити, чи не застаріли в ньому норми. Потрібен був один сервер, куди такі інструменти додаються швидко й за однаковими правилами.

## Як це працює
- Сервер складається з ізольованих модулів. Кожен описує свої ендпоінти в конфігурації й отримує від ядра все спільне: журнали, сховище, роботу з файлами, фонові задачі, аналітику використання.
- Чат звертається до модулів через власні розширення, тож працівник користується агентом прямо в розмові.
- Найбільший модуль — агент бізнес-вимог. Він розпитує працівника за анкетою, розбирає відповіді, файли й знімки екрана та складає документ вимог за шаблоном компанії. За різні ролі в ньому відповідають різні моделі.
- Інші модулі генерують презентації (оркестратор планує структуру, агенти слайдів працюють паралельно), перекладають файли й перевіряють документи на застарілі будівельні норми.
- Документація API будується автоматично з конфігурацій модулів.

## Цікаві рішення
- Контракт модуля перевіряється під час запуску: якщо ендпоінт не описаний, сервер не стартує й підказує, що саме дописати. Документація не може відстати від коду, а новий модуль створюється з шаблону однією командою.
- Довгі ходи агента виконуються у фоні: проксі обриває довгі запити, тому чат опитує стан і показує, на якому етапі робота. Кожен хід журналюється разом із токенами й вартістю, тож якість агента можна розбирати на реальних діалогах.
- Після інциденту, коли браузерні процеси модуля перевірки норм вичерпали пам'ять сервера, витік виправлено, а контейнер отримав жорсткі ліміти. Тепер у гіршому разі перезапускається лише він, а не весь сервер.

## Результат
Платформа працює в продакшні, нею користуються близько 600 працівників Kness Group. Нові агенти додаються окремими модулями й не зачіпають наявних.

# en
## Task
On its own, the corporate AI chat does little beyond conversation and reading files. The company needed large agents built into its internal processes: gather business requirements, produce a presentation, translate a document, check whether the standards it cites are still current. That called for a single server where such tools could be added quickly and under the same rules.

## How it works
- The server is made of isolated modules. Each one declares its endpoints in a config file and gets the shared pieces from the core: logging, storage, file handling, background jobs and usage analytics.
- The chat reaches the modules through custom extensions, so employees use an agent right inside the conversation.
- The largest module is a business-requirements agent. It interviews the employee from a questionnaire, works through their answers, files and screenshots, and writes a requirements document from the company template. Different models handle different roles within it.
- Other modules generate presentations (an orchestrator plans the structure while slide agents work in parallel), translate files and flag outdated building standards in documents.
- API documentation is generated from the module configs.

## Interesting decisions
- The module contract is checked at startup: if an endpoint isn't declared, the server refuses to start and says exactly what to add. Documentation can't drift from the code, and a new module is scaffolded from a template with one command.
- Long agent turns run in the background. The proxy cuts off long requests, so the chat polls for status and shows which stage the work is at. Every turn is logged with its token count and cost, which makes it possible to review the agent's quality on real conversations.
- After an incident in which headless browser processes from the standards checker exhausted the server's memory, the leak was fixed and the container got hard limits. In the worst case only that container restarts, not the whole server.

## Result
The platform runs in production and is used by about 600 Kness Group employees. New agents ship as separate modules without touching the existing ones.

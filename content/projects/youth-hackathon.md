---
slug: youth-hackathon
island: ai
tier: secondary
order: 10
kind: work
period: 2026
stack: [HTML, CSS, JavaScript, Web Components, WebGPU, WebLLM, LLM API]
links: [https://chekaliukdi-cpu.github.io/hackathon-2026/]
title.uk: Хакатон з ШІ для молоді
title.en: AI hackathon for young people
summary.uk: Публічний сайт хакатону, де школярі в ігровій формі вчаться працювати з ШІ й бачать, що робити з ним проєкти можна безкоштовно.
summary.en: The public website of a youth hackathon where school students learn to work with AI through play and see they can build projects with it for free.
role.uk: Автор більшості реалізацій на сайті; ідеї переважно від керівника, робота командна
role.en: Built most of the site; the ideas came mostly from the team lead, and the work was a team effort
metrics.uk: [публічний сайт, автор більшості реалізацій]
metrics.en: [public website, built most of it]
---
# uk
## Задача
Показати молоді, що програмувати й робити проєкти з ШІ можна безкоштовно, і за короткий час дати все потрібне для робочого проєкту на хакатоні: як «думає» мовна модель, які сервіси безкоштовні, як отримати ключ API, як запустити модель локально, як писати промпти.

## Як це працює
- Головна сторінка — гайд з інтерактивними демками: лічильник токенів, «передбачення наступного слова», порівняння безкоштовних чатів і їхніх лімітів.
- Перша задача — віртуальна істота з унікальною «ДНК» та емоціями. Учень дає їй «мозок»: свій ключ, системний промпт і код, який пише разом із ШІ-асистентом.
- Друга задача — квест із симуляцією бота, який слухає голосовий канал і пише follow-up зустрічі з рішеннями й задачами.
- Окремим експериментом для хакатону став ШІ-тамагочі: вихованець, що розмовляє українською з мовною моделлю, яка працює просто в браузері на відеокарті, без хмари й оплати.

## Цікаві рішення
- «Одна задача — один файл»: навігація вбудовується через Web Components, а дизайн-система описана так, щоб інші автори могли згенерувати свою сторінку з ШІ в єдиному стилі.
- Без бекенду й безпечно для школярів: ключ учня лишається лише в його браузері.
- Власне скидання кешу для статичного хостингу: номер версії в окремому файлі й автоматичне перезавантаження застарілої сторінки.
- Для тамагочі порівняно багато локальних моделей на дитячих запитаннях. На ситуацію «незнайомець кличе в машину» більшість із них відповіла, що це весело, тому небезпечні теми перехоплюються ще до моделі й отримують заздалегідь написані правильні відповіді.

## Результат
Сайт публічний: гайд, задачі й демки можна спробувати за посиланням.

# en
## Task
Show young people that coding and building projects with AI can cost nothing, and in a short time give them everything they need for a working hackathon project: how a language model "thinks", which services are free, how to get an API key, how to run a model locally and how to write prompts.

## How it works
- The home page is a guide with interactive demos: a token counter, next-word prediction, and a comparison of free chatbots and their limits.
- The first task is a virtual creature with its own "DNA" and emotions. Students give it a "brain": their own key, a system prompt and code they write together with an AI assistant.
- The second task is a quest that simulates a bot listening to a voice channel and writing a meeting follow-up with decisions and tasks.
- A separate experiment for the hackathon was an AI tamagotchi: a pet that talks in Ukrainian through a language model running right in the browser on the GPU, with no cloud and no fees.

## Interesting decisions
- One task, one file: navigation is embedded with Web Components, and the design system is written up so other authors can generate their own page with AI in the same style.
- No backend, and safe for students: each student's key stays in their own browser.
- Custom cache busting for static hosting: a version number in a separate file and an automatic reload of stale pages.
- For the tamagotchi, a range of local models were compared on children's questions. Asked about a stranger inviting a child into a car, most of them said it sounded fun, so dangerous topics are intercepted before they reach the model and get pre-written, correct answers.

## Result
The site is public: the guide, tasks and demos are a click away.

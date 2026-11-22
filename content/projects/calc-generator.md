---
slug: calc-generator
island: ai
tier: headline
order: 4
kind: work
period: 2026
stack: [Python, Flask, python-docx, lxml, openpyxl, JavaScript, Docker]
links: []
title.uk: Генератор розрахункових томів
title.en: Calculation volume generator
summary.uk: Веб-сервіс Kness Group, який збирає розрахунковий том проєктної документації для підстанцій приблизно за 2 хвилини замість 4 годин ручної роботи.
summary.en: A Kness Group web service that assembles the calculation volume of a substation design package in about 2 minutes instead of 4 hours by hand.
role.uk: Єдиний розробник: бекенд, робота з документами, інтерфейс, розгортання
role.en: Sole developer: backend, document generation, interface, deployment
metrics.uk: [4 год → 2 хв, томи щодня]
metrics.en: [4 h → 2 min, used daily]
---
# uk
## Задача
У кожному проєкті підстанції є том розрахунків електротехнічної частини: перевірка вимикачів, трансформаторів струму й напруги, ошинування, заземлення, блискавкозахисту та іншого обладнання для кожного класу напруги. Раніше його збирали вручну з типових текстів і табличних розрахунків — близько 4 годин на том.

## Як це працює
- Інженер додає класи напруги, вибирає потрібні розділи й тип обладнання з каталогу, а поля підтягуються автоматично.
- Формули живуть у спільній онлайн-таблиці, яку інженери й далі редагують самі. Сервіс записує введені значення в тимчасову копію таблиці й забирає пораховані результати.
- Якщо обладнання не проходить перевірку умов, документ не видається, а користувач бачить список помилок.
- Далі сервер підставляє значення в шаблони розділів, нумерує їх, будує зміст і зшиває все з титульним документом в один том за стандартами.
- Шаблони, фото й типи обладнання оновлюються через інтерфейс, а попередні версії шаблонів деякий час зберігаються.

## Цікаві рішення
- Таблиця як розрахунковий рушій: формули не переписані в код, тож інженери змінюють методику без розробника. Кожна генерація рахує в окремій копії таблиці, і паралельні запуски не заважають одне одному.
- Перевірка інженерних умов до видачі документа: сервіс сам обчислює ті самі правила, що підсвічують «червоні» рядки в таблиці, і не пропускає помилку в проєктну документацію.
- Власна розмітка полів у шаблонах (назва, підказка, «вводиться» чи «рахується»), заміна зі збереженням форматування та режим, що підсвічує підставлені значення для перевірки.

## Результат
Том за стандартами збирається приблизно за 2 хвилини замість 4 годин вручну, і томи генерують щодня. Система автономна: якщо потрібного тому ще немає, інженери додають його самі.

# en
## Task
Every substation project includes a volume of electrical calculations: checks for circuit breakers, current and voltage transformers, busbars, earthing, lightning protection and other equipment, for each voltage level. It used to be assembled by hand from boilerplate text and spreadsheet calculations, at about 4 hours per volume.

## How it works
- The engineer adds voltage levels and picks the sections and equipment types they need from a catalogue; the fields fill in automatically.
- The formulas live in a shared online spreadsheet that the engineers keep editing themselves. The service writes the inputs into a temporary copy of the spreadsheet and reads back the computed results.
- If a piece of equipment fails the design checks, no document is issued and the user sees a list of errors.
- The server then fills the section templates, numbers them, builds a table of contents and binds everything with the title document into a single standards-compliant volume.
- Templates, equipment photos and equipment types are updated through the interface, and earlier template versions are kept for a while.

## Interesting decisions
- The spreadsheet is the calculation engine. The formulas weren't rewritten in code, so engineers change the method without a developer. Each run computes in its own copy of the spreadsheet, so parallel runs don't interfere.
- Design checks run before a document is issued: the service evaluates the same rules that highlight failing rows in the spreadsheet, so an error can't reach the design documentation.
- A custom field markup in the templates (name, hint, entered or computed), replacement that keeps the formatting, and a review mode that highlights every inserted value.

## Result
A standards-compliant volume now takes about 2 minutes instead of 4 hours by hand, and volumes are generated daily. The system runs on its own: when a volume type is missing, the engineers add it themselves.

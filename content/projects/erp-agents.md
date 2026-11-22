---
slug: erp-agents
island: ai
tier: secondary
order: 9
kind: work
period: 2026
stack: [TypeScript, Node.js, Mastra, Hono, Zod, SQLite, Docker, LLM API]
links: []
title.uk: ШІ-агенти в корпоративній ERP
title.en: AI agents inside the corporate ERP
summary.uk: Агенти, які перевіряють документи й готують звіти просто в корпоративній ERP Kness Group — для аналітиків, бухгалтерії та HR.
summary.en: AI agents that check documents and prepare reports right inside Kness Group's corporate ERP, for analysts, accounting and HR.
role.uk: Розробник у команді: власні агенти для HR і бухгалтерії, супровід сервісу
role.en: Developer in a team: own agents for HR and accounting, service maintenance
metrics.uk: [аналітики · бухгалтерія · HR]
metrics.en: [analysts · accounting · HR]
---
# uk
## Задача
Працівники щодня вручну перевіряють однотипні документи в ERP: договори, податкові накладні, скани документів нових працівників, дані кандидатів. Агенти беруть це на себе: ERP надсилає картку документа й файли, агент повертає структурований результат і готовий звіт.

## Як це працює
Кожен агент — окремий конвеєр: перевірка вхідних даних, витяг тексту або розпізнавання сканів, аналіз мовною моделлю, детермінована дообробка, звіт. Каркас платформи й частину агентів створили колеги; тут — власні частини:
- агент опису особової справи для відділу кадрів — розпізнає пакет сканів і складає готовий до друку опис документів;
- перевірка кандидата за відкритими державними реєстрами без мовної моделі, з нічним оновленням даних;
- друга версія перевірки кодів у податкових накладних для бухгалтерії;
- супровід сервісу: очищення історії запусків, ліміти, скрипт розгортання.

## Цікаві рішення
- Модель розпізнає, а порядок і нумерацію робить код. Кожен скан іде окремим викликом моделі, бо за один виклик на весь пакет вона зливала або губила однотипні документи. Далі детермінований модуль відсіює дублі, зводить розвороти трудової книжки в один рядок і впорядковує все хронологічно, тож результат стабільний і перевіряється тестами.
- Відкриті реєстри стискаються в компактні локальні індекси. Один з архівів величезний і має некоректний заголовок, на якому звичайні бібліотеки падають, тому його читає власний потоковий розпаковувач.
- Shadow-режим: бухгалтер завжди отримує відповідь першої версії, а друга фоном проганяється на тих самих даних. Різниця збирається в таблицю для ручної розмітки, і нову логіку оцінюють на реальному потоці без ризику.

## Результат
Агенти працюють лише всередині корпоративної ERP — на неї вони й зроблені. Ними користуються аналітики, бухгалтери й HR, тобто серце компанії, тому навантаження велике. Опис особової справи доопрацьовувався за зауваженнями відділу кадрів.

# en
## Task
Every day, staff check the same kinds of documents in the ERP by hand: contracts, tax invoices, scanned papers of new hires, candidate details. The agents take that over: the ERP sends a document record and its files, and the agent returns a structured result and a ready report.

## How it works
Each agent is its own pipeline: input validation, text extraction or scan recognition, analysis by a language model, deterministic post-processing, report. Colleagues built the platform core and some of the agents; the parts covered here are:
- a personnel-file inventory agent for HR that reads a batch of scans and produces a print-ready list of documents;
- a candidate check against open state registries, with no language model involved and nightly data refreshes;
- the second version of the tax-invoice code check for accounting;
- service upkeep: pruning run history, limits, a deployment script.

## Interesting decisions
- The model recognises; the code does the ordering and numbering. Each scan gets its own model call, because with a single call per batch the model merged or dropped documents that looked alike. A deterministic module then removes duplicates, folds work-record spreads into one line and sorts everything by date, so the output is stable and covered by tests.
- Open registries are compressed into compact local indexes. One of the archives is huge and has a malformed header that ordinary libraries choke on, so a custom streaming reader unpacks it.
- Shadow mode: accountants always get the first version's answer while the second runs in the background on the same data. The differences go into a spreadsheet for manual labelling, so the new logic is judged on real traffic with no risk.

## Result
The agents work only inside the corporate ERP, which is what they were built for. Analysts, accountants and HR — the heart of the company — rely on them, so the load is heavy. The personnel-file inventory went through revisions based on HR's feedback.

---
slug: price-search
island: ai
tier: secondary
order: 8
kind: work
period: 2026
stack: [Python, FastAPI, SQLite, BeautifulSoup, openpyxl, Docker, LLM API]
links: []
title.uk: Пошук цін для закупівель
title.en: Price search for procurement
summary.uk: Сервіс для закупівельників Kness Group, який за списком товарів сам знаходить ціни в інтернет-магазинах і повертає одну відсортовану таблицю.
summary.en: A service for Kness Group's buyers that finds prices for a list of products across online shops and returns one sorted spreadsheet.
role.uk: Єдиний розробник: пошукова логіка, агенти, парсери, звіти, API
role.en: Sole developer: search logic, agents, parsers, reports, API
metrics.uk: [300 позицій в одному запиті, звіт на 10–30 сторінок]
metrics.en: [300 items in one request, 10–30 page report]
---
# uk
## Задача
Для кошторисів і закупівель треба знаходити актуальні ціни на десятки позицій — кабелі, автоматичні вимикачі, будматеріали — у різних магазинах. Вручну це години пошуку й копіювання.

## Як це працює
- Запит — одна назва або цілий список у файлі. Мовна модель складає кілька варіантів пошукового запиту.
- Сервіс паралельно обходить пошук відомих українських магазинів, а кілька ШІ-пошуковиків шукають сторінки товарів по всьому інтернету.
- Зі сторінок витягуються назва, ціна й наявність. Модель позначає кожен результат як точний збіг, частковий або «не те», а якщо точних збігів немає, пошук автоматично повторюється.
- Результат — один файл таблиці, де для кожної позиції ціни відсортовані від найнижчої. Є API для інтеграцій і виклик просто з корпоративного ШІ-чату.

## Цікаві рішення
- Ансамбль замість одного джерела: жоден пошуковик не знаходить усього, а поєднання прямого обходу магазинів і кількох ШІ-пошуковиків дає покриття. Класифікація відсіює хибні збіги.
- Спершу дешевий запит з імітацією браузера, і лише для сайтів, які малюють сторінку JavaScript-ом, — платний рендер.
- Для кожного запиту рахуються час, токени й звернення до кожного постачальника. Ці дані потрапляють і у звіт, і в корпоративну аналітику ШІ.

## Результат
Сервісом користуються переважно закупівельники. Найбільший запит мав 300 позицій; у відповідь приходить один файл на 10–30 сторінок із цінами для кожної позиції, від найдешевшої.

# en
## Task
Estimates and purchasing need current prices for dozens of items — cables, circuit breakers, building materials — from many shops. By hand, that means hours of searching and copying.

## How it works
- A request is a single product name or a whole list in a file. A language model drafts several variants of the search query.
- The service queries the search of well-known Ukrainian shops directly while several AI search engines look for product pages across the web.
- Name, price and availability are extracted from each page. The model marks every result as an exact match, a partial match or not a match, and the search reruns automatically when there are no exact matches.
- The output is one spreadsheet with prices sorted from lowest for each item. There is an API for integrations, and the search can be run straight from the corporate AI chat.

## Interesting decisions
- An ensemble instead of a single source: no search engine finds everything, so combining direct shop crawling with several AI search engines gives the coverage, and classification filters out false matches.
- A cheap request that mimics a browser goes first; paid rendering is used only for sites that build their pages in JavaScript.
- Every request records time, tokens and calls to each provider. That data goes into the report and into the company's AI analytics.

## Result
Buyers are the main users. The largest request so far had 300 items; the answer comes back as one 10–30 page spreadsheet with prices for every item, cheapest first.

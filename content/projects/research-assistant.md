---
slug: research-assistant
island: ai
tier: secondary
order: 5
kind: work
period: 2026
stack: [Node.js, Express, WebSocket, SQLite, RDKit, LLM API]
links: []
title.uk: Дослідницький ШІ-помічник
title.en: AI research assistant
summary.uk: Мультиагентний помічник для складних питань, який починався як генератор гіпотез для лабораторії, а став інструментом для всієї Kness Group.
summary.en: A multi-agent assistant for hard questions that began as a hypothesis generator for a lab and grew into a tool for all of Kness Group.
role.uk: Єдиний розробник: архітектура конвеєра агентів, промпти, інтеграції, інтерфейс
role.en: Sole developer: agent pipeline architecture, prompts, integrations, interface
metrics.uk: [≈100 користувачів]
metrics.en: [≈100 users]
---
# uk
## Задача
Лабораторії потрібен був інструмент, який висуває гіпотези про речовини й реакції та досліджує їх, а не дає одну впевнену відповідь без перевірки. Згодом виявилося, що такий підхід корисний усій компанії — для складних питань, де звичайного чат-бота замало.

## Як це працює
- Маршрутизатор оцінює складність питання. Прості отримують швидку відповідь, складні — повний дослідницький цикл; режими роздумів не дають простим питанням марно витрачати токени.
- Кілька пошукових рушіїв паралельно збирають джерела в спільний пул без дублів.
- Агенти генерують гіпотези, рецензують їх, групують схожі й зводять у попарні «дебати» з рейтингом Elo. Найкращі доопрацьовуються, а мета-огляд вирішує, чи потрібна ще одна ітерація.
- Фінальна відповідь стрімиться українською з посиланнями, а кожен крок — моделі, токени, вартість — видно в інтерфейсі в реальному часі.

## Цікаві рішення
- Турнір гіпотез з адаптивним рейтингом зупиняється, коли нові ідеї перестають з'являтися або вичерпано ліміт вартості чи часу. Замість падіння користувач отримує частковий результат.
- Тверді факти замість «модель перевіряє модель»: хімічні структури з гіпотез перевіряються відкритою хімічною бібліотекою й публічною базою сполук, і невалідна структура знижує оцінку.
- Моделі підібрані під вагу стадії: найсильніша генерує й підсумовує, найшвидша маршрутизує й судить дуелі. Кожна стадія сама обробляє свої помилки, і конвеєр іде далі.

## Результат
Інструментом користуються близько 100 людей у Kness Group: він виріс із лабораторного прототипу в пошуковий помічник для всієї компанії.

# en
## Task
A lab needed a tool that proposes hypotheses about substances and reactions and then investigates them, instead of giving one confident, unchecked answer. It soon turned out the approach was useful across the company for hard questions where an ordinary chatbot falls short.

## How it works
- A router rates how hard the question is. Simple ones get a quick answer, hard ones get the full research cycle; reasoning modes keep simple questions from burning tokens.
- Several search engines gather sources in parallel into one deduplicated pool.
- Agents generate hypotheses, review them, cluster similar ones and pit them against each other in pairwise debates ranked by Elo. The best are refined, and a meta-review decides whether another round is needed.
- The final answer streams in Ukrainian with citations, and every step — models, tokens, cost — is visible in the interface in real time.

## Interesting decisions
- The hypothesis tournament uses an adaptive rating and stops when new ideas stop appearing or a cost or time limit is reached. Instead of failing, the user gets a partial result.
- Hard facts instead of a model grading a model: chemical structures in the hypotheses are checked with an open-source chemistry library and a public compound database, and an invalid structure lowers the score.
- Models are matched to the weight of each stage: the strongest generates and summarises, the fastest routes and judges the duels. Each stage handles its own errors and the pipeline carries on.

## Result
About 100 people at Kness Group use the tool; it grew from a lab prototype into a research assistant for the whole company.

---
slug: power-line-tools
island: ai
tier: headline
order: 3
kind: work
period: 2025–2026
stack: [JavaScript, Node.js, Express, C#, .NET 8, AutoCAD .NET API, WinForms]
links: []
title.uk: Розрахунки ЛЕП і плагін для AutoCAD
title.en: Power-line calculations and an AutoCAD plugin
summary.uk: Інструменти для проєктувальників ліній електропередачі в Kness Group: калькулятор провисання проводів і фундаментів та плагін для AutoCAD, який будує профіль траси одним кліком.
summary.en: Tools for Kness Group's power-line designers: a calculator for conductor sag and foundations, and an AutoCAD plugin that draws a route profile in one click.
role.uk: Калькулятор — єдиний розробник; плагін — основний розробник на основі, яку заклав колега
role.en: Calculator: sole developer. Plugin: main developer, building on a base laid by a colleague
metrics.uk: [≈15 інженерів, ≈10 проєктувальників, профіль траси в один клік]
metrics.en: [≈15 engineers, ≈10 designers, route profile in one click]
---
# uk
## Задача
Провисання проводів рахували в електронній таблиці, вручну підставляючи кліматичні райони, характеристики проводу й довжини прольотів. Поздовжній профіль траси з опорами й лініями провисання креслили теж вручну, а кожну лінію провисання треба рахувати окремо — на це йшли дні, а то й тижні. Потрібно було перенести перевірену інженерну методику в код і прибрати рутину з креслення.

## Як це працює
Калькулятор — веб-застосунок, усі розрахунки йдуть у браузері:
- інженер вводить анкерні ділянки й прольоти, а програма бере коефіцієнти з нормативних таблиць, рахує навантаження від ваги проводу, ожеледі й вітру, визначає найнебезпечніший стан і розв'язує рівняння стану проводу для кожної температури монтажу;
- результат — монтажна таблиця «проліт × температура» і покроковий протокол з усіма проміжними величинами, з вивантаженням у таблицю;
- окремі режими рахують фундаменти анкерних опор, несучу здатність паль для сонячних електростанцій і фундаменти під обладнання.

Плагін для AutoCAD:
- з траси на кресленні будує поздовжній профіль з рельєфом, висотами, опорами й лініями провисання — одним кліком;
- генерує креслення типів кабельних траншей, кабельно-трубний журнал і зведені таблиці;
- рахує прольоти між опорами й передає їх у веб-інструмент.

## Цікаві рішення
- Найважчою була математика: довелося розібратися в багатьох розрахункових методах — приведеному й критичних прольотах, рівнянні стану проводу. Кубічне рівняння розв'язується точно, формулою Кардано, без наближень.
- Розрахунок повторює еталонну таблицю інженерів крок у крок і веде детальний журнал, тож результат можна звірити з перевіреною методикою й довіряти йому.
- Нормативні довідники — проводи, троси, кліматичні райони, опори, фундаменти — винесені з коду в окремі файли з інтерполяцією. Оновлення норм не потребує змін у логіці.
- Плагін збирає багатосторінкові креслення без участі людини: документ будується в пам'яті, листи зі штампами створюються автоматично, а готовий файл відкривається для правок.

## Результат
Калькулятором користуються близько 15 інженерів — невелика команда, але її робота одна з найважливіших у компанії. Плагін працює в близько 10 проєктувальників: профіль усієї траси в один клік економить дні, а то й тижні роботи.

# en
## Task
Conductor sag was calculated in a spreadsheet, with climate zones, conductor properties and span lengths typed in by hand. The longitudinal route profile with towers and sag curves was drawn by hand too, and every sag curve has to be calculated separately, which took days or even weeks. The goal was to move a proven engineering method into code and take the routine out of drafting.

## How it works
The calculator is a web app, and all calculations run in the browser:
- the engineer enters strain sections and spans; the program takes coefficients from the standards tables, works out the loads from conductor weight, ice and wind, finds the governing condition and solves the conductor state equation for every stringing temperature;
- the output is a stringing table of span by temperature plus a step-by-step report with every intermediate value, exportable to a spreadsheet;
- separate modes size strain-tower foundations, pile bearing capacity for solar plants and equipment foundations.

The AutoCAD plugin:
- builds the longitudinal profile from the route in the drawing, with terrain, elevations, towers and sag curves, in one click;
- generates cable-trench type drawings, the cable and duct schedule and summary tables;
- measures the spans between towers and passes them to the web tool.

## Interesting decisions
- The maths was the hardest part: it meant learning a range of calculation methods, from ruling and critical spans to the conductor state equation. The cubic equation is solved exactly with Cardano's formula, with no approximation.
- The calculation follows the engineers' reference spreadsheet step by step and keeps a detailed log, so results can be checked against the proven method and trusted.
- The reference data — conductors, earth wires, climate zones, towers, foundations — lives outside the code in separate files with interpolation. Updating a standard doesn't touch the logic.
- The plugin assembles multi-sheet drawings unattended: the document is built in memory, sheets with title blocks are created automatically, and the finished file opens for editing.

## Result
About 15 engineers use the calculator; the team is small, but its work is among the most important in the company. About 10 designers use the plugin, where a profile of the whole route in one click saves days or even weeks of work.

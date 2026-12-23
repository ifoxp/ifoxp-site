// The town of Leyfall: generated from data (js/town.js: townSpec); here only the districts' plain names (per language,
// by position in `layers`) and which «Складні задачі» item a building opens.
export default {
  wards: [
    { name: { uk: 'Квартал генерації', en: 'Generation quarter' } },
    { name: { uk: 'Квартал сервера', en: 'Server quarter' } },
    { name: { uk: 'Квартал клієнта', en: 'Client quarter' } },
    { name: { uk: 'Квартал інфраструктури', en: 'Infrastructure quarter' } },
  ],
  // the sign: a circle of standing stones by «Дослідження й головоломка»
  signature: { kind: 'stones', near: 'research', r: 10, n: 9, hover: { uk: 'Коло стоячих каменів: кожна дошка головоломки має доведений розв’язок', en: 'A ring of standing stones: every puzzle board has a proven solution' } },
  sections: { research: { deep: 0 }, gen: { deep: 1 }, dsl: { deep: 1 }, guards: { deep: 2 } },
};

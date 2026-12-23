// The town of the AI-agent platform: generated from data (js/town.js: townSpec); here only the districts' plain names
// (per language, by position in `layers`)
// and which «Складні задачі» item a building opens.
export default {
  wards: [
    { name: { uk: 'Квартал інтерфейсу', en: 'Interface quarter' } },
    { name: { uk: 'Квартал ядра', en: 'Core quarter' } },
    { name: { uk: 'Квартал модулів', en: 'Modules quarter' } },
    { name: { uk: 'Квартал ШІ', en: 'AI quarter' } },
    { name: { uk: 'Квартал інтеграцій', en: 'Integrations quarter' } },
  ],
  // the sign: a post station just inside the entrance, where the employees' messages come in
  signature: { kind: 'post', hover: { uk: 'Поштова станція: тут у місто приходять повідомлення працівників', en: 'Post station: employees’ messages enter the town here' } },
  sections: { core: { deep: 0 }, brd: { deep: 1 }, slides: { deep: 2 }, chat: { deep: 4 }, pipe: { deep: 4 } },
};

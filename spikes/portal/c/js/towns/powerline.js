// The town of the power-line calculations and the AutoCAD plugin: generated from data (js/town.js: townSpec); here only
// the districts' plain names (per language, by position in `layers`) and which «Складні задачі» item a building opens.
export default {
  wards: [
    { name: { uk: 'Квартал браузера', en: 'Browser quarter' } },
    { name: { uk: 'Квартал даних', en: 'Data quarter' } },
    { name: { uk: 'Квартал сервера', en: 'Server quarter' } },
    { name: { uk: 'Квартал AutoCAD', en: 'AutoCAD quarter' } },
  ],
  // the sign: a power line on lattice pylons along the story road, out through the gates into the fields
  signature: { kind: 'pylons', step: 15, h: 14, hover: { uk: 'Лінія електропередачі: її провисання й опори рахує калькулятор', en: 'A power line: the calculator works out its sag and its pylons' } },
  sections: { math: { deep: 0 }, foundation: { deep: 2 }, piles: { deep: 2 }, drawings: { deep: 3 }, plugin: { deep: 3 }, profile: { deep: 4 } },
};

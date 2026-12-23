// The town of Kermo. Everything else is generated from data (js/town.js: townSpec): districts = layers, faces from the
// layer names, the watchtower = the relay, the story road along the data flow. Here only what the data can't say:
// the districts' plain names per language, by position in `layers`, and which «Складні задачі» item a building opens.
export default {
  wards: [
    { name: { uk: 'Квартал телефона', en: 'Phone quarter' } },
    { name: { uk: 'Квартал ядра', en: 'Core quarter' } },
    { name: { uk: 'Квартал мережі', en: 'Network quarter' } },
    { name: { uk: 'Квартал ПК', en: 'PC quarter' } },
    { name: { uk: 'Квартал інфраструктури', en: 'Infrastructure quarter' } },
  ],
  // the sign: a real bridge over a ditch where the story road passes «Міст до Rust»
  signature: { kind: 'bridge', at: 'ffi', hover: { uk: 'Міст до Rust: виклики з Kotlin переходять у Rust через UniFFI', en: 'Bridge to Rust: Kotlin calls cross into Rust through UniFFI' } },
  sections: { relay: { deep: 0 }, core: { deep: 0 }, direct: { deep: 1 }, screen: { deep: 2 }, agent: { deep: 3 }, app: { deep: 4 } },
};

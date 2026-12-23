// The town of «NFS у браузері». The plan is generated (js/town.js) from data/towns.<lang>.json; this table only tunes it:
// each district's tint, plain name (per language) and the stack items on its square, the gates, and which panel section
// a landmark opens (an item of «Складні задачі»; otherwise the architecture in layer 2).
// Districts and faces are matched by POSITION in the data's `layers` (build, browser, server, infrastructure), so the
// table holds for every language.
export default {
  rotate: -2.55,
  wards: [
    { tint: 'bone',  name: { uk: 'Квартал збірки', en: 'Build quarter' },                 stack: ['C', 'Python', 'Capstone', 'pefile', 'wasi-sdk / clang'] },
    { tint: 'frost', name: { uk: 'Квартал браузера', en: 'Browser quarter' },             stack: ['TypeScript', 'WebGPU', 'Web Workers + SharedArrayBuffer', 'AudioWorklet', 'OPFS, PWA', 'AMD FSR 1'] },
    { tint: 'slate', name: { uk: 'Квартал сервера', en: 'Server quarter' },               stack: ['Rust', 'tokio, rustls', 'zstd / brotli', 'Google Sign-In'] },
    { tint: 'sea',   name: { uk: 'Квартал інфраструктури', en: 'Infrastructure quarter' }, stack: ['Playwright', 'cargo test, node --test', 'Docker Compose, Caddy', 'WSL 2'] },
  ],
  gates: [0.35, 2.45, 4.4],
  // the story road follows the data: the player's copy → analysis → lifter → module → game threads (hall) → server
  story: ['exe', 'analyze', 'lifter', 'wasm', 'workers', 'server'],
  tower: 'tests',
  gateText: { uk: 'Вхід', en: 'Entry' },
  seaSign: { uk: 'Сервер віддає модулі й сейви гравцям', en: 'The server delivers modules and saves to players' },
  // district faces: what the houses of each district look like
  faces: ['smithy', 'long', 'stilts', 'workshop'],
  // the approved reference (r10, «тепер шікарно»): the generator keeps its whole terrace, grove, scenery and words as
  // they were; the newer generic steps (compact town, island decor, signature, label budget) are for the other towns
  legacy: true,
  sections: { analyze: { deep: 0 }, lifter: { deep: 0 }, workers: { deep: 1 }, audio: { deep: 2 }, gpu: { deep: 3 } },
};

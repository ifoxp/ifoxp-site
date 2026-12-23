// Districts inside each group, and the kind of each project. This is an explicit, hand-written mapping so the owner
// can move a project by editing one line. Every project id of data/index.uk.json appears exactly once.
export const DISTRICTS = {
  work: [
    { id: 'ai',  name: 'ШІ-агенти й чати', ids: ['ai-platform', 'research-assistant', 'meeting-notes', 'ai-tamagotchi', 'english-tutor', 'media-transcribe', 'ai-portal', 'ai-analytics', 'youth-hackathon'] },
    { id: 'eng', name: 'Інженерні розрахунки', ids: ['powerline', 'calc-generator', 'price-search'] },
    { id: 'erp', name: 'ERP, боти й інтеграції', ids: ['team-planning', 'erp-agents', 'company-bot', 'corp-app-api', 'corp-docs'] },
  ],
  systems: [
    { id: 'net',  name: 'Мережі й безпека', ids: ['kermo', 'home-server-panel', 'allalive-bot'] },
    { id: 'web',  name: 'Браузер і графіка', ids: ['nfsu-browser', 'psp-video-converter'] },
    { id: 'win',  name: 'Утиліти для Windows', ids: ['silica', 'clearsystem', 'screenai', 'alexa', 'phone-diagnostic', 'cpp-utilities'] },
  ],
  games: [
    { id: 'mods', name: 'Моди Minecraft', ids: ['leyfall', 'quickstack', 'magicplagins', 'minecraft-translations'] },
    { id: 'jams', name: 'Ігри й джеми', ids: ['bulactic', 'hellrunner', 'spacerog', 'ads-slayer', 'multyversus'] },
    { id: 'hw',   name: 'ШІ та залізо', ids: ['ai-racing', 'nfc-console'] },
  ],
};
// game-jam entries (their lines say so); everything else is «робочий» or «власний» from the data's kind field
export const JAMS = new Set(['bulactic', 'hellrunner']);
// the kind is compared by the uk/en pair (the data's `kind` is translated)
export const kindOf = (p) => (JAMS.has(p.id) ? 'jam' : p.kind === 'робочий' || p.kind === 'work' ? 'work' : 'own');
// district names in English (ids stay the same in both languages)
import { LANG } from './lang.js';
const EN_NAMES = { ai: 'AI agents and chats', eng: 'Engineering calculations', erp: 'ERP, bots and integrations', net: 'Networks and security', web: 'Browser and graphics',
  win: 'Windows utilities', mods: 'Minecraft mods', jams: 'Games and jams', hw: 'AI and hardware' };
// shown names (the layout measures the Ukrainian ones, so the map's geometry is the same in both languages)
export const distName = (d) => (LANG === 'en' && d ? EN_NAMES[d.id] || d.name : d?.name);
export function districtOf(p) {
  for (const d of DISTRICTS[p.group] || []) if (d.ids.includes(p.id)) return d;
  return null;
}

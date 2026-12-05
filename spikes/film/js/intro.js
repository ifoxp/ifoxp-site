// The flight (the owner, 2026-12-05): on the first visit the page opens with the 30 s flight from the hut to the summit
// (video/flight.mp4, 1920x1080; phones video/flight-sd.mp4, 1280x720), then the summit still and the text arrive. Its last
// frame is the summit still, so the cut is seamless. «Пропустити» (or Esc / a key / a click on it) ends it at once; ?intro=1
// plays it again, ?intro=0 never. Remembered per browser once it plays (a failed load tries again next time); a slow network (no first frame in 4 s) skips it.
import { t } from './i18n.js';

const KEY = 'film-intro-seen';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function playIntro(filmEl) {
  const q = new URLSearchParams(location.search).get('intro');
  let seen = false; try { seen = localStorage.getItem(KEY) === '1'; } catch { /* private mode: play it */ }
  if (q === '0' || (seen && q !== '1') || location.hash || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const hd = Math.min(screen.width, screen.height) >= 600;
  const v = document.createElement('video');
  Object.assign(v, { muted: true, playsInline: true, preload: 'auto', src: `video/flight${hd ? '' : '-sd'}.mp4`, poster: 'video/flight0.jpg' });
  v.className = 'intro'; v.setAttribute('aria-hidden', 'true'); filmEl.append(v);
  const skip = document.createElement('button'); skip.type = 'button'; skip.className = 'intro-skip';
  skip.textContent = t('intro.skip'); document.body.append(skip);
  document.documentElement.classList.add('intro-on');
  let done; const end = new Promise((r) => (done = r));
  const ok = await Promise.race([new Promise((r) => v.addEventListener('canplay', () => r(true), { once: true })),
    new Promise((r) => v.addEventListener('error', () => r(false), { once: true })), sleep(4000).then(() => false)]);
  if (ok) {
    skip.addEventListener('click', () => done());
    addEventListener('keydown', (e) => { if (e.key === 'Escape' || e.key === ' ' || e.key === 'Enter') done(); }, { once: true });
    v.addEventListener('ended', () => done(), { once: true });
    v.addEventListener('error', () => done(), { once: true });
    let stall = 0;                                                 // a network that cannot keep up: 3 s frozen mid-flight ends it
    v.addEventListener('waiting', () => { clearTimeout(stall); stall = setTimeout(() => done(), 3000); });
    v.addEventListener('playing', () => clearTimeout(stall));
    try { await v.play(); try { localStorage.setItem(KEY, '1'); } catch { /* fine */ } } catch { done(); }   // seen once it plays (a reload mid-way: no second time)
    await end;
  }
  document.documentElement.classList.remove('intro-on');           // css: the video fades off the summit still under it, the skip goes
  skip.remove(); await sleep(450); v.pause(); v.remove();
}

// The frame layer: station stills that cross-fade, and hop clips (hops/<a>-<b>.mp4) when they exist.
// With only the stills present every leg falls back to a short CSS cross-fade, so the page always works.

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const once = (el, ev) => new Promise((r) => el.addEventListener(ev, r, { once: true }));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export function createFilm(filmEl, site) {
  const stills = [...filmEl.querySelectorAll('.still')];
  const vid = filmEl.querySelector('.clip');
  const src = (id) => `stations/${id}.jpg`;
  const missing = new Set();                // clips that failed once are never retried
  const noClips = site.clips === false;     // site.json says no clips yet: skip even trying
  let front = stills[0];
  const ready = {};
  const blobs = {};                         // clips fetched whole into memory: a leg never waits on the network
  const got = {};                           // name -> 'hd' | 'sd' once that blob is in memory
  // Full HD (1920x1080) on screens big enough to show it; phones get the 720p copies in hops/sd/ (a quarter of the bytes)
  const hd = Math.min(screen.width, screen.height) >= 600;
  function fetchClip(name, q = hd ? 'hd' : 'sd') {
    const key = `${q}:${name}`;
    if (!blobs[key]) blobs[key] = fetch(`hops/${q === 'hd' ? '' : 'sd/'}${name}.mp4`).then((r) => (r.ok ? r.blob() : null))
      .then((b) => { if (!b) return null; if (q === 'hd' || !got[name]) got[name] = q; return URL.createObjectURL(b); }).catch(() => null);
    return blobs[key];
  }
  const urlNow = (name) => got[name] && blobs[`${got[name]}:${name}`];   // the best copy already in memory (a promise that has resolved)
  // one download at a time from a queue; want() puts the clips the next click may need at its head (the station we stand at)
  let queue = [], pumping = false;
  async function pump() {
    if (pumping) return; pumping = true;
    while (queue.length) await fetchClip(queue.shift());
    pumping = false;
  }
  function preloadClips(names) { queue.push(...names.filter((n) => !queue.includes(n))); pump(); }
  function want(names) { queue = [...names, ...queue.filter((n) => !names.includes(n))]; pump(); }
  // hovering a way out: that clip waits in the video element already decoded, the click plays it at once
  let primed = null;
  async function prime(name) {
    if (noClips || missing.has(name) || vid.classList.contains('on') || primed === name || !got[name]) return;
    const url = await urlNow(name); if (!url || vid.classList.contains('on')) return;
    primed = name; vid.preload = 'auto'; vid.src = url; vid.load();
  }

  function preload(ids) {
    for (const id of ids) {
      if (ready[id]) continue;
      const im = new Image(); im.decoding = 'async'; im.src = src(id);
      ready[id] = im.decode().catch(() => {});
    }
  }

  // swap the still: ms = 0 cuts, otherwise a cross-fade with a slight push-in (we fly into the old frame)
  async function still(id, ms = 0) {
    const back = stills.find((s) => s !== front);
    if (!ready[id]) preload([id]);
    back.src = src(id);
    try { await back.decode(); } catch { /* the cross-fade still runs; a broken still shows the dark ground */ }
    filmEl.style.setProperty('--fade', `${ms}ms`);
    if (!ms) {
      back.classList.add('cut', 'on'); front.classList.add('cut'); front.classList.remove('on', 'out');
      back.getBoundingClientRect();
      back.classList.remove('cut'); front.classList.remove('cut');
    } else {
      back.classList.add('pre'); back.getBoundingClientRect();
      back.classList.remove('pre'); back.classList.add('on');
      front.classList.remove('on'); front.classList.add('out');
      await sleep(ms);
      front.classList.add('cut'); front.classList.remove('out'); front.getBoundingClientRect(); front.classList.remove('cut');
    }
    front = back;
  }

  // play one clip; resolves false when it is missing so the caller can cross-fade instead
  async function clip(name, rate) {
    if (noClips || missing.has(name)) return false;
    let url = got[name] ? await urlNow(name) : null;                   // in memory: Full HD, or the 720p copy while the HD one still loads
    if (!url) {
      want([name]);                                                    // not in memory yet: the 720p copy (a quarter of the bytes) races the HD one
      const first = hd ? Promise.any([fetchClip(name, 'sd'), fetchClip(name)].map((p) => p.then((u) => u || Promise.reject()))).catch(() => null) : fetchClip(name);
      url = await Promise.race([first, sleep(6000).then(() => undefined)]);   // the first leg may still be downloading
    }
    if (url === null) { missing.add(name); console.log('[clip]', name, 'missing'); return false; }             // really absent
    if (url === undefined) { console.log('[clip]', name, 'still downloading: cross-fade'); return false; }                                // slow network: cross-fade this once, try again next time
    if (primed !== name || vid.src !== url) { vid.src = url; }
    primed = null;
    const ok = vid.readyState >= 3 || await Promise.race([once(vid, 'canplay').then(() => true), once(vid, 'error').then(() => false), sleep(3000).then(() => false)]);
    if (!ok) { vid.removeAttribute('src'); vid.load(); return false; }   // (v12 gave up after 1.5 s for good: every leg became a cross-fade)
    vid.playbackRate = rate;
    try { await vid.play(); } catch { missing.add(name); return false; }
    vid.classList.add('on'); console.log('[clip]', name, 'playing', vid.duration?.toFixed(2), 's');
    const ms = (vid.duration || 1) / rate * 1000 + 600;
    await Promise.race([once(vid, 'ended'), sleep(ms)]);
    return true;
  }

  // one leg a → b. rate > 1 for the quick legs through the summit hub.
  async function leg(a, b, rate = 1) {
    console.log('[leg]', a, b, rate, noClips ? 'no clips' : '');
    const frames = site.hops?.[`${a}>${b}`] ?? 18;
    if (await clip(`${a}-${b}`, rate)) {
      await still(b, 0);                       // the clip's last frame is the station still: a seamless cut
      vid.classList.remove('on'); vid.pause();
      return;
    }
    await still(b, clamp((frames / (site.fps || 30)) * 1000 / rate, 320, 900));
  }

  return { preload, preloadClips, want, prime, still, leg, get playing() { return vid.classList.contains('on'); } };
}

// neighbours fly directly; the summit is the hub, so any-to-any is <from>-summit then summit-<to>, quickly
export function route(order, from, to) {
  const i = order.indexOf(from), j = order.indexOf(to);
  if (Math.abs(i - j) === 1 || from === order[0] || to === order[0]) return [[from, to, 1]];
  return [[from, order[0], 1.8], [order[0], to, 1.8]];
}

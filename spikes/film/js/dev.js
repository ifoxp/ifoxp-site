// Dev check for the hard rule of docs/TEXT-MOTION.md: motion never moves other text. Layout shift must stay 0.
// On localhost / 127.0.0.1 or with ?dev in the URL. window.__cls holds the running total.

export function watchLayoutShift() {
  const on = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || new URLSearchParams(location.search).has('dev');
  if (!on || !('PerformanceObserver' in window) || !PerformanceObserver.supportedEntryTypes?.includes('layout-shift')) return;
  window.__cls = 0;
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) {
      if (e.hadRecentInput) window.__clsInput = (window.__clsInput || 0) + e.value;   // e.g. a language switch: the new text itself
      else window.__cls += e.value;                                                     // CLS proper: must stay 0
      const who = (e.sources || []).map((s) => s.node?.className || s.node?.nodeName || '?').join(', ');
      console.warn(`[layout-shift] ${e.value.toFixed(5)} (CLS ${window.__cls.toFixed(5)})${e.hadRecentInput ? ' after input' : ''}: ${who}`);
    }
  }).observe({ type: 'layout-shift', buffered: true });
  console.info('[layout-shift] watching — must stay 0');
}

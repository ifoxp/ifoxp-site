/**
 * Decides whether a frame is drawn and how much animation time has passed.
 * Time stands still while the tab is hidden or the canvas is scrolled away,
 * so nothing jumps when the visitor comes back, and the battery is spared.
 */
// Browsers send no frames to a hidden tab, so the first frame back can arrive
// seconds later; one frame never advances animation time by more than this.
const MAX_STEP_S = 0.1;

export class LoopGate {
  visible = true;
  onScreen = true;
  private last: number | null = null;
  private t = 0;

  shouldRender(): boolean {
    return this.visible && this.onScreen;
  }

  elapsed(nowMs: number): number {
    if (this.last !== null && this.shouldRender()) {
      this.t += Math.min(Math.max(nowMs - this.last, 0) / 1000, MAX_STEP_S);
    }
    this.last = nowMs;
    return this.t;
  }
}

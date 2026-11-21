/**
 * Decides whether a frame is drawn and how much animation time has passed.
 * Time stands still while the tab is hidden or the canvas is scrolled away,
 * so nothing jumps when the visitor comes back, and the battery is spared.
 */
export class LoopGate {
  visible = true;
  onScreen = true;
  private last: number | null = null;
  private t = 0;

  shouldRender(): boolean {
    return this.visible && this.onScreen;
  }

  elapsed(nowMs: number): number {
    if (this.last !== null && this.shouldRender()) this.t += (nowMs - this.last) / 1000;
    this.last = nowMs;
    return this.t;
  }
}

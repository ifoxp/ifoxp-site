/**
 * When the browser takes the GPU away (memory pressure on iOS, a GPU process
 * crash), the canvas goes blank but scripts keep running. Show the poster,
 * stop the loop, and come back if the context is restored.
 */
export function watchContextLoss(
  canvas: HTMLCanvasElement,
  root: HTMLElement,
  hooks: { pause(): void; resume(): void },
): void {
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault(); // allows the browser to restore the context later
    root.classList.add('world--fallback');
    hooks.pause();
  });
  canvas.addEventListener('webglcontextrestored', () => {
    root.classList.remove('world--fallback');
    hooks.resume();
  });
}

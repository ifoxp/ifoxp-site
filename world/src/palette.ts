import data from '../../art/palette.json';

/** The same file the Blender scripts read, so a colour lives in one place. */
export type Palette = typeof data;
export const palette: Palette = data;

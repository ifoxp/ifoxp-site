import { fir, pine, spray, barkMat, inst } from '../plants.js'; import { ground } from '../common.js';
export function demo(scene) { inst(scene, fir(31, 9.5), pine(spray()), [[-3, ground(-3, -4), -4, 1, 0], [5, ground(5, -14), -14, 1, 2]], true); }

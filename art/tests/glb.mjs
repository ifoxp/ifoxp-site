// Reads a .glb just far enough to check what the art pipeline produced:
// the JSON chunk and the binary chunk. No dependencies.
import { readFileSync } from 'node:fs';

export function readGlb(path) {
  const buf = readFileSync(path);
  if (buf.toString('ascii', 0, 4) !== 'glTF') throw new Error(`${path} is not a glb`);
  const jsonLength = buf.readUInt32LE(12);
  const json = JSON.parse(buf.toString('utf8', 20, 20 + jsonLength));
  const binStart = 20 + jsonLength;
  const binLength = binStart < buf.length ? buf.readUInt32LE(binStart) : 0;
  const bin = binLength ? buf.subarray(binStart + 8, binStart + 8 + binLength) : Buffer.alloc(0);
  return { json, binLength, bin, fileBytes: buf.length };
}

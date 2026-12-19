import type { ExponentVector } from "./types.js";
import type { Coordinates } from "./temporal.js";

/** Exact constituent powers; input order and repeated locations are preserved. */
export function quantizeSequence(sequence: readonly ExponentVector[], role: 1 | 2): readonly Coordinates[] {
  if (role !== 1 && role !== 2) throw new Error("Invalid role");
  return Object.freeze(sequence.map(vector => {
    const entries: (readonly [bigint, bigint])[] = [];
    for (const [p,e] of vector) {
      if (typeof p !== "bigint" || typeof e !== "bigint" || p < 2n || p > 1000000n) throw new Error("Invalid coordinate");
      for (let d=2n; d*d<=p; d++) if (p%d===0n) throw new Error("Composite coordinate");
      if (e!==0n) entries.push(Object.freeze([p,e*BigInt(role)] as const));
    }
    entries.sort(([a],[b])=>a<b?-1:a>b?1:0);
    return Object.freeze(entries);
  }));
}

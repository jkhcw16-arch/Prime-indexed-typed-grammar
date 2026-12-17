import type {ExponentVector} from "./types.js";
import {sub,eq} from "./lattice.js";

export type Coordinates = readonly (readonly [bigint,bigint])[];
function snapshot(v:ExponentVector):Coordinates {
  const entries=[...v].filter(([,e])=>e!==0n).sort(([a],[b])=>a<b?-1:a>b?1:0);
  for(const [p,e] of entries){
    if(typeof p!=="bigint" || typeof e!=="bigint" || p<2n || p>1000000n) throw new Error("Invalid coordinate");
    for(let d=2n;d*d<=p;d++) if(p%d===0n) throw new Error("Composite coordinate");
  }
  return Object.freeze(entries.map(([p,e])=>Object.freeze([p,e] as const)));
}
export function roleProjection(from:ExponentVector,to:ExponentVector,role:1|2):Coordinates {
  if(role!==1 && role!==2) throw new Error("Invalid role");
  return snapshot(new Map([...sub(new Map(snapshot(to)),new Map(snapshot(from)))].map(([p,e])=>[p,e*BigInt(role)])));
}
export type TemporalCategory=Readonly<{
  sequence:bigint; origin:Coordinates; result:Coordinates;
  historical:Coordinates; prospective:Coordinates;
}>;
export function temporalCategory(sequence:bigint,origin:ExponentVector,result:ExponentVector):TemporalCategory {
  if(typeof sequence!=="bigint" || sequence<0n) throw new Error("Invalid sequence");
  const a=snapshot(origin),b=snapshot(result);
  return Object.freeze({sequence,origin:a,result:b,historical:roleProjection(new Map(a),new Map(b),1),prospective:roleProjection(new Map(b),new Map(a),2)});
}
export function appendTemporal(previous:TemporalCategory,result:ExponentVector):TemporalCategory {
  const rebuilt=temporalCategory(previous.sequence,new Map(previous.origin),new Map(previous.result));
  if(!eq(new Map(rebuilt.historical),new Map(previous.historical)) || !eq(new Map(rebuilt.prospective),new Map(previous.prospective))) throw new Error("Invalid predecessor");
  return temporalCategory(previous.sequence+1n,new Map(rebuilt.result),result);
}

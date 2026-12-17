import test from "node:test";
import assert from "node:assert/strict";
import {temporalCategory,appendTemporal,roleProjection} from "../src/index.js";
const v=(...entries:[bigint,bigint][])=>new Map(entries);
test("paired projections use reciprocal operands and role weights",()=>{
 const a=v([2n,3n],[7n,-1n]),b=v([2n,1n],[7n,2n]);
 const t=temporalCategory(0n,a,b);
 assert.deepEqual(t.historical,[[2n,-2n],[7n,3n]]);
 assert.deepEqual(t.prospective,[[2n,4n],[7n,-6n]]);
 assert.deepEqual(roleProjection(b,a,1),[[2n,2n],[7n,-3n]]);
});
test("append preserves historical origin and immutable snapshots",()=>{
 const a=v([2n,1n]),b=v([3n,2n]);
 const t=temporalCategory(0n,a,b);
 b.set(3n,9n);
 const next=appendTemporal(t,v([7n,1n]));
 assert.equal(next.sequence,1n);
 assert.deepEqual(next.origin,[[3n,2n]]);
 assert.ok(Object.isFrozen(t.result)&&Object.isFrozen(t.result[0]));
});
test("reject composite coordinates and forged projections",()=>{
 assert.throws(()=>temporalCategory(0n,v([4n,1n]),v()));
 const t=temporalCategory(0n,v(),v([2n,1n]));
 assert.throws(()=>appendTemporal({...t,historical:[]},v()));
});

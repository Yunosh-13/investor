import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {newAgent,prepare,execute,closeRow} from '../web/engine.mjs';
const data=JSON.parse(await readFile(new URL('../web/market.json',import.meta.url)));
const archive=JSON.parse(await readFile(new URL('../web/cohorts.json',import.meta.url)));
assert.equal(archive.agents.length,15);
assert.equal(new Set(archive.agents.map(a=>a.age+a.risk)).size,15);
for(const original of archive.agents){
 const a=newAgent(original.age,original.risk);
 for(let i=0;i<5;i++){
  const row=prepare(a,data.slice(i,121+i));
  assert.deepEqual(row.input,original.rows[i].input);
  closeRow(a,row,original.rows[i].raw,i===4);
  assert.equal(row.assets,Math.round((row.cash+row.shares*data[120+i].close)*100)/100);
 }
 assert.deepEqual(a,original);
}
const a=newAgent('驗收','中');
assert.equal(execute(a,{action:'buy',quantity:10000},68.1).shares,146);
assert.equal(execute(a,{action:'sell',quantity:147},69.45).status,'拒單');
assert.equal(execute(a,{action:'sell',quantity:'all'},69.45).tax,10);
assert.equal(a.cash,100159.10);
console.log('已驗證 15 位人物 × 五日原始回應、帳戶與指定訂單。');

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateWolves,wolfPage} from '../scripts/wolf-page.mjs';
const data=JSON.parse(readFileSync(new URL('../content/wolves.json',import.meta.url),'utf8'));
test('public Wolf snapshot contains exactly 13 dated paper strategies and explicitly historical results',()=>{
  assert.equal(validateWolves(data).wolves.length,13);
  const html=wolfPage(data);
  assert.match(html,/Historical checkpoint/);
  assert.match(html,/No current prices, positions or returns/);
  assert.match(html,/Gungho/);
  assert.throws(()=>validateWolves({...data,private_account:'bad'}));
  const clone=structuredClone(data);clone.wolves[0].hostname='bad';
  assert.throws(()=>validateWolves(clone));
});

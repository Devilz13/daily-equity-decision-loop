import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dashboard} from '../scripts/dashboard.mjs';
const template=readFileSync(new URL('../index.html',import.meta.url),'utf8');
test('HQ handles empty report collections, escapes edition text and keeps report gaps explicit',()=>{
  const issue={date:'2026-12-17',path:'issues/2026/12/17/',status:'DATA INCOMPLETE',telegram:{summary:'<script>alert(1)</script>',headlines:[]}};
  const html=dashboard(template,[issue],[],{offers:[],cards:[]},new Date('2026-12-18T00:00:00Z'));
  assert.ok(!html.includes('<!-- hq-'));
  assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
  assert.ok(html.includes('Earlier edition'));
  assert.ok(html.includes('Opening read unavailable'));
  assert.ok(html.includes('Awaiting reviewed coverage'));
  assert.ok(html.includes('No evening REDL filing watch published'));
});

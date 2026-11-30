// Exercise the shipped guest handlers, including edits made during a request.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../public/portal.html'), 'utf8');
function handler(name, end, context) {
  const start = source.indexOf('async function ' + name + '(');
  assert.ok(start >= 0);
  const stop = source.indexOf(end, start);
  assert.ok(stop > start);
  return new Function(...Object.keys(context), source.slice(start, stop) + '\nreturn ' + name + ';')(...Object.values(context));
}
function fixture(fetch) {
  const btn = {disabled:false, textContent:'Update'};
  const DIRTY = {one:{status:'can_intro',note:'Original'}};
  const D = {guest:{},claims:{},events:[]};
  const messages = [];
  const ctx = {DIRTY,D,WHO:'Mario Ruiz',TOKEN:'test-only',fetch,
    document:{getElementById:()=>btn},isFirmBoard:()=>false,
    toast:s=>messages.push(s),render(){},renderBoard(){},renderFeed(){},paintBar(){}};
  return {btn,DIRTY,D,messages,save:handler('saveAll','document.getElementById("saveall").onclick',ctx)};
}
async function test(name, fn) {await fn(); console.log('PASS  '+name);}
(async()=>{
  await test('network failure releases save button and preserves unsaved answers',async()=>{
    const f=fixture(async()=>{throw new Error('offline');}); await f.save();
    assert.equal(f.btn.disabled,false); assert.equal(f.btn.textContent,'Update');
    assert.equal(f.DIRTY.one.note,'Original'); assert.deepEqual(f.D.claims,{});
    assert.match(f.messages.at(-1),/Not saved/);
  });
  await test('HTTP rejection preserves answers',async()=>{
    const f=fixture(async()=>({ok:false,status:503,json:async()=>({error:'Unavailable'})}));
    await f.save(); assert.ok(f.DIRTY.one); assert.equal(f.btn.disabled,false);
  });
  await test('missing server acknowledgment never clears answers',async()=>{
    const f=fixture(async()=>({ok:true,json:async()=>({})})); await f.save();
    assert.ok(f.DIRTY.one); assert.deepEqual(f.D.claims,{});
  });
  await test('confirmed snapshot clears only the saved answer',async()=>{
    const f=fixture(async()=>({ok:true,json:async()=>({ts:123,saved:['one']})})); await f.save();
    assert.deepEqual(f.DIRTY,{}); assert.equal(f.D.claims.one.ts,123);
  });
  await test('edit during save stays dirty while old snapshot becomes confirmed',async()=>{
    let release;
    const f=fixture(()=>new Promise(resolve=>{release=resolve;}));
    const saving=f.save(); f.DIRTY.one.note='Newer edit';
    release({ok:true,json:async()=>({ts:123,saved:['one']})}); await saving;
    assert.equal(f.D.claims.one.note,'Original'); assert.equal(f.DIRTY.one.note,'Newer edit');
  });
  await test('partial acknowledgment preserves rejected rows and does not invent success',async()=>{
    const f=fixture(async()=>({ok:true,json:async()=>({ts:123,saved:['one']})}));
    f.DIRTY.two={status:'can_intro',note:'Not accepted'}; await f.save();
    assert.equal(f.D.claims.one.ts,123); assert.equal(f.D.claims.two,undefined);
    assert.equal(f.DIRTY.two.note,'Not accepted'); assert.match(f.messages.at(-1),/weren't saved/);
  });
  await test('failed unlock releases button and shows retry message',async()=>{
    const els={pin:{value:'123456'},gateerr:{textContent:''},unlock:{disabled:false}};
    const unlock=handler('unlock','document.getElementById("unlock").onclick',{
      TOKEN:'test-only',document:{getElementById:id=>els[id]},
      fetch:async()=>{throw new Error('offline');},boot:async()=>{}});
    await unlock(); assert.equal(els.unlock.disabled,false);
    assert.match(els.gateerr.textContent,/try again/);
  });
})().catch(e=>{console.error(e);process.exitCode=1;});

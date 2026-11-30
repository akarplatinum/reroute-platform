import test from 'node:test';import assert from 'node:assert/strict';import worker from './worker.mjs';
const key='a'.repeat(64),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key)))].map(x=>x.toString(16).padStart(2,'0')).join('');
const env={REVIEW_KEY_HASH:hash,NOTES:{prepare(sql){return {first:async()=>({revision:0,edits:'{}'}),bind(...args){return {run:async()=>({meta:{changes:args[1]===0?1:0}})}}}}}};
function req(path,method='GET',body,auth=true,origin='https://studio.test'){return new Request('https://studio.test'+path,{method,headers:{Origin:origin,...auth?{Cookie:'rr_story='+key}:{}},...body?{body:JSON.stringify(body)}:{}})}
test('private notes require invitation',async()=>assert.equal((await worker.fetch(req('/api/review','GET',null,false),env)).status,401));
test('invitation produces secure HttpOnly cookie',async()=>{let r=await worker.fetch(req('/api/session','POST',{key},false),env);assert.equal(r.status,200);assert.match(r.headers.get('set-cookie'),/HttpOnly; Secure; SameSite=Strict/)});
test('reject cross-origin writes',async()=>assert.equal((await worker.fetch(req('/api/review','PUT',{revision:0,edits:{}},true,'https://evil.test'),env)).status,403));
test('authenticated reads return saved state',async()=>{let r=await worker.fetch(req('/api/review'),env);assert.deepEqual(await r.json(),{revision:0,edits:{}})});
test('valid edits advance revision without authorizing production',async()=>{let r=await worker.fetch(req('/api/review','PUT',{revision:0,edits:{'O06.notes':'One payout only'}}),env);assert.deepEqual(await r.json(),{revision:1,productionAuthorized:false})});
test('stale edit gets conflict response',async()=>assert.equal((await worker.fetch(req('/api/review','PUT',{revision:2,edits:{}}),env)).status,409));
test('reject unsupported fields',async()=>assert.equal((await worker.fetch(req('/api/review','PUT',{revision:0,edits:{productionAuthorized:'true'}}),env)).status,400));
test('all ten boards are bundled',async()=>{for(let i=1;i<=10;i++)assert.equal((await worker.fetch(req('/boards/O'+String(i).padStart(2,'0')+'.svg'),env)).status,200)});

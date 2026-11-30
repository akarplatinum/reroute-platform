import assert from 'node:assert/strict';
import worker from './worker.mjs';
const key='v2-test-invite',hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');
const state={v1:{revision:7,edits:{'O01.notes':'Preserve my old review'}},v2:{revision:0,edits:{}}};
const env = {
 REVIEW_KEY_HASH: hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key))),
 NOTES: {
  prepare(sql) {
   const bucket=sql.includes('review_versions')?'v2':'v1';
   const read=()=>({revision:state[bucket].revision,edits:JSON.stringify(state[bucket].edits)});
   return {
    first: async()=>read(),
    bind(...args) {
     return {
      first: async()=>{assert.equal(args[0],'v2');return read()},
      run: async()=>{
       const expected=args.at(-1);
       if(expected!==state[bucket].revision)return {meta:{changes:0}};
       state[bucket]={revision:expected+1,edits:JSON.parse(args[0])};
       return {meta:{changes:1}};
      }
     };
    }
   };
  }
 }
};
const request=(path,method='GET',body)=>new Request('https://review.test'+path,{method,headers:{Origin:'https://review.test',Cookie:'rr_story='+key,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
let response=await worker.fetch(request('/api/review?version=v2'),env);assert.deepEqual(await response.json(),{revision:0,edits:{}});
response=await worker.fetch(request('/api/review?version=v2','PUT',{revision:0,edits:{'O13.notes':'Move roadmap below video','O01.header':'Store opening','O01.animation':'Push through clouds'}}),env);assert.equal(response.status,200);assert.equal(state.v2.revision,1);assert.equal(state.v1.revision,7);assert.equal(state.v1.edits['O01.notes'],'Preserve my old review');
response=await worker.fetch(request('/api/review?version=v2','PUT',{revision:0,edits:{}}),env);assert.equal(response.status,409);
response=await worker.fetch(request('/api/review'),env);assert.equal((await response.json()).edits['O01.notes'],'Preserve my old review');
assert.equal((await worker.fetch(request('/api/review?version=v3'),env)).status,400);
assert.equal((await worker.fetch(new Request('https://review.test/api/review?version=v2'),env)).status,401);
for(let i=1;i<=13;i++)assert.equal((await worker.fetch(request('/v2/boards/O'+String(i).padStart(2,'0')+'.svg'),env)).status,200);
const page=await (await worker.fetch(request('/v2/'),env)).text();assert.match(page,/data-version="v2"/);assert.equal((page.match(/class="video"/g)||[]).length,13);assert.match(page,/over \$1M raised/i);assert.ok(/raising \$5M/i.test(page),'Correct $5M raise is present');
console.log('PASS: v1 notes preserved, v2 save/read, conflict handling, authentication, field validation surface, 13 sketches, versioned page.');

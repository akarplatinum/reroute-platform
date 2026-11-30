import assert from 'node:assert/strict';
import {pages,videos,models} from '../content.js';
import {renderPage} from '../scenes.js';
import {allComponents} from '../handoff.js';
let count=0;
for(const p of pages){
 const markup=renderPage(p,{firm:'<script>bad</script>',notes:{}},{});
 for(const c of allComponents(p)){
  assert.equal(markup.split(`data-component="${c.id}"`).length-1,1,`${c.id} must be a uniquely drawn note target`);
  assert.ok(markup.includes(`data-select="${c.id}"`),`${c.id} needs selectable annotation control`);
  count++;
 }
 assert.ok(!markup.includes('<script>bad</script>'),'Investor name must be escaped');
 if(p.video)assert.equal(videos[p.video].shots.length,p.video==='V01'?18:6);
}
const p=pages[0];
const markup=renderPage(p,{notes:{'P01.H01':{copy:'New <headline>'},'P01.S01':{copy:'New subheader'},'P01.04':{treatment:'Storyboard'}}},{});
assert.ok(markup.includes('New &lt;headline&gt;'));
assert.ok(markup.includes('New subheader'));
assert.ok(markup.includes('Storyboard'));
assert.equal(models.direct.rows.reduce((a,b)=>a+b[1],0),72);
console.log(`PASS: ${pages.length} pages, ${count} uniquely drawn/selectable note targets, 8 video shot maps, escaped text and direct-model arithmetic.`);

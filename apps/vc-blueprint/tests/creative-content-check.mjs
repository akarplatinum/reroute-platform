import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {storyboard,directions,videoStoryboards,cover,storyboardRevision} from '../creative-storyboard.js';
import {sceneArt,cast} from '../original-art.js';
import {landscapeModels,claimLedger} from '../landscape-data.js';
assert.equal(storyboard.length,8);
assert.equal(videoStoryboards.length,8);
assert.equal(videoStoryboards[0].shots.length,18);
assert.equal(videoStoryboards[0].shots.reduce((n,s)=>n+s.seconds,0),165);
assert.match(cover.headline,/outsources its online sales to middlemen/);
assert.equal(storyboardRevision.invalidatePriorApprovals,true);
assert.match(JSON.stringify(directions.alternative),/reject/i);
const openingKeys=videoStoryboards[0].shots.flatMap(s=>[s.sceneKey,...s.sceneSequence||[]]);
for(const key of ['clouds','store-exterior','store-interior','boardroom','projector','market-chart','window','helpful-reseller','classroom','signup','listing','theft','counterfeit','faceoff','pricewar','retail-impact','amazon','agency','reroute','retail-network'])assert.ok(openingKeys.includes(key),'original scene missing: '+key);
const ids=new Set(),characterIds=new Set(cast.map(c=>c.id));let count=0;
for(const [i,v] of videoStoryboards.entries()){
 assert.equal(v.id,'V0'+(i+1));if(i){assert.equal(v.shots.length,6);assert.equal(v.shots.reduce((n,s)=>n+s.seconds,0),60);}
 for(const s of v.shots){assert.ok(!ids.has(s.id));ids.add(s.id);assert.ok(s.sceneKey);assert.ok(Array.isArray(s.characters));s.characters.forEach(id=>assert.ok(characterIds.has(id),id));
  for(const key of ['title','narration','visual','action','camera','sound','overlay','productionPrompt'])assert.equal(typeof s[key],'string');
  assert.ok(sceneArt(s.sceneKey,s.id).includes('<svg'));assert.ok(existsSync(new URL('../assets/storyboard/'+s.id+'.png',import.meta.url)));count++;
 }
}
assert.equal(count,60);assert.equal(cast.length,8);assert.equal(landscapeModels.length,5);
for(const m of landscapeModels){assert.ok(m.roles.length>=4);assert.ok(m.exampleNote);assert.ok(m.costNote);}
assert.ok(claimLedger.some(c=>c.claim.includes('25%')||c.draft.includes('25%')));
const app=readFileSync(new URL('../original.js',import.meta.url),'utf8');
assert.ok(app.includes('sequence-sketches'),'compound shots need visible subscene sketches');
assert.ok(app.includes('brand-metrics'));assert.ok(app.includes('data-flip'));assert.ok(app.includes('Unavailable'));
assert.ok(!readFileSync(new URL('../creative.html',import.meta.url),'utf8').includes('data-view="xray"'));
console.log('PASS restored story: 18-shot/165s opening, all60 illustrated shots, original scene sequence, 8 characters, 5 landscape models, evidence ledger and no X-ray navigation.');

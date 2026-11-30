import test from 'node:test';
import assert from 'node:assert/strict';
import {pages} from '../content.js';
import {allComponents, makeHandoff, parseBackup} from '../handoff.js';
test('portable handoff keeps header, subheader and component notes with page context',()=>{
 const state={firm:'Example Ventures',notes:{'P01.H01':{text:'Try a sharper header',category:'Copy',priority:'High',status:'Open',copy:'Brands in the seller’s seat'},'P01.S01':{text:'Shorten the subheader'},'P01.04':{text:'Keep this video as storyboard',treatment:'Storyboard'}}};
 const md=makeHandoff(state);
 for(const text of ['Example Ventures','Try a sharper header','Brands in the seller’s seat','Shorten the subheader','Storyboard','P09.06','V08'])assert.ok(md.includes(text),text);
 assert.equal(new Set(pages.flatMap(allComponents).map(c=>c.id)).size,pages.flatMap(allComponents).length);
});
test('backup rejects malformed values and preserves valid annotations',()=>{
 const valid={version:1,firm:'Fund',notes:{'P01.H01':{text:'Note',copy:'New headline'}}};
 assert.deepEqual(parseBackup(JSON.stringify(valid)).notes,valid.notes);
 assert.throws(()=>parseBackup('{"version":1,"notes":{"P01.H01":{"text":42}}}'));
 assert.throws(()=>parseBackup('{"version":1,"notes":{"unknown":{"text":"bad"}}}'));
 assert.throws(()=>parseBackup('{"version":9,"notes":{}}'));
});

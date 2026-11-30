import {writeFileSync,mkdirSync} from 'node:fs';
import {videoStoryboards} from './creative-storyboard.js';
import {sceneArt,actor,cast} from './original-art.js';
const keys=['clouds','store-exterior','store-interior','boardroom','projector','market-chart','window','helpful-reseller','operations','scale','classroom','signup','listing','theft','counterfeit','faceoff','pricewar','retail-impact','alternatives','amazon','agency','exclusive','reroute','dashboard','shipment','economics','forecast','labels','tasks','retail-network','evidence','raise'];
for(const dir of ['assets/scenes','assets/storyboard','assets/characters'])mkdirSync(dir,{recursive:true});
const manifest=[];
for(const key of keys)writeFileSync('assets/scenes/'+key+'.svg',sceneArt(key,'asset-'+key));
for(const c of cast)writeFileSync('assets/characters/'+c.id+'.svg',`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450"><rect width="600" height="450" fill="#fafafa"/><path d="M40 350h520" stroke="#dadada"/>${actor(c.id,300,245,c.id==='CH04'?2.4:2.2)}</svg>`);
for(const v of videoStoryboards)for(const [index,s] of v.shots.entries()){
 writeFileSync('assets/storyboard/'+s.id+'.svg',sceneArt(s.sceneKey,s.id,index));
 manifest.push({id:s.id,video:v.id,title:s.title,scene:s.sceneKey,characters:s.characters,svg:'assets/storyboard/'+s.id+'.svg',png:'assets/storyboard/'+s.id+'.png',subframes:(s.sceneSequence||[]).map((key,i)=>({scene:key,png:'assets/storyboard/'+s.id+'-'+(i+1)+'.png'}))});
 for(const [i,key] of (s.sceneSequence||[]).entries())writeFileSync('assets/storyboard/'+s.id+'-'+(i+1)+'.svg',sceneArt(key,s.id+'-'+i));
}
writeFileSync('assets/scene-manifest.json',JSON.stringify({version:2,kind:'Original SVG/PNG sketch assets, not generated photos.',frames:manifest},null,2));
console.log('Generated scene library, character silhouettes and '+manifest.length+' shot frames.');

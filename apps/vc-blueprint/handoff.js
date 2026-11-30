import {pages,videos,characters} from './content.js';
export const allComponents=page=>[
 {id:page.id+'.H01',name:'Page header',type:'header',purpose:'Main page headline.',interaction:'Editable headline and separate annotations.',art:'Keep typography editable.'},
 {id:page.id+'.S01',name:'Page subheader',type:'subheader',purpose:'One-sentence introduction.',interaction:'Editable subheader and separate annotations.',art:'Short, readable supporting copy.'},...page.components
];
export function parseBackup(raw){
 const value=JSON.parse(raw);
 if(!value||value.version!==1||!value.notes||Array.isArray(value.notes)||typeof value.notes!=='object')throw Error('Use a version 1 ReRoute notes export.');
 if(value.firm!==undefined&&typeof value.firm!=='string')throw Error('Investor name must be text.');
 const valid=new Set(pages.flatMap(allComponents).map(c=>c.id));
 for(const [id,n] of Object.entries(value.notes)){
  if(!valid.has(id)||!n||Array.isArray(n)||typeof n!=='object')throw Error('Unknown or invalid component: '+id);
  for(const [k,v] of Object.entries(n))if(!['text','copy','category','priority','status','treatment'].includes(k)||typeof v!=='string'||v.length>50000)throw Error('Invalid note field: '+id);
 }
 return {version:1,firm:value.firm||'',notes:value.notes};
}
export function makeHandoff(state={}){
 const lines=['# ReRoute VC demo — annotated production handoff','',`Prepared for: ${state.firm||'Investor / firm not yet set'}`,`Exported: ${new Date().toISOString()}`,'','## Scope','Nine-page framework. Drawn placeholders and deterministic interactions; no finished video or live marketplace execution. Component IDs remain stable through design and build.','',
 '## Build brief — Hermes','Implement this approved route map and component inventory. Preserve founder annotations and copy overrides below. Responsive page layouts; optional videos with captions/transcripts; persistent booking access; source drawer; deterministic product demonstration. Internal note tools belong only in the planning workspace. No invented metrics, customer logos or capability statuses.','',
 '## Creative brief — Astra','Original educational bird/human world, red/white/black, restrained cyberpunk mechanical details. Comedy through character behavior. Approve character model sheets before producing shots. Create desktop/mobile layouts, tokens, component states and transition keyframes. Keep essential text editable. Use component IDs in asset filenames.','',
 '## Production brief — Higgsfield and video agents','Approved script → model sheets → storyboard → still references → short shots → edit → voiceover → UI/text overlays → captions. The opening targets165seconds across18shots; subsequent videos target about60seconds each. Confirm narration pace with a read-through. Do not generate a single minute-long shot or bake dense UI text into imagery. No generation or publishing has been performed by this framework.','',
 '## Claim boundaries','The 20% example is modeled: ($72 direct net channel proceeds − $60 wholesale proceeds) / $60 = 20%, before identical product costs and corporate overhead. Direct $100 revenue less $28 modeled incremental channel costs. Not a measured result. Inventory risk, working capital and operating obligations remain. No universal reseller removal promise. 8% brand ownership and 20:1 store/3PL ratios remain unverified and excluded. $3M raise is founder-provided. Real traction and capability status require evidence.',''];
 for(const [i,p] of pages.entries()){
  lines.push(`## ${p.id} /${p.slug}`,`Header: ${state.notes?.[p.id+'.H01']?.copy||p.title}`,`Subheader: ${state.notes?.[p.id+'.S01']?.copy||p.goal}`,`Goal: ${p.goal}`,`Takeaway: ${p.takeaway}`,`Next: ${p.next} → ${pages[(i+1)%pages.length].id}`,'');
  for(const c of allComponents(p)){
   const n=state.notes?.[c.id]||{};
   lines.push(`### ${c.id} — ${c.name}`,`Type: ${c.type}`,`Purpose: ${c.purpose}`,`Interaction: ${c.interaction}`,`Art / animation: ${c.art}`);
   if(n.copy)lines.push('Proposed copy: '+n.copy);
   if(n.treatment)lines.push('Video treatment: '+n.treatment);
   if(n.text||n.status||n.priority)lines.push(`Review: ${n.status||'Open'} / ${n.priority||'Medium'} / ${n.category||'General'}`,`Founder note: ${n.text||'(No note text)'}`);
   lines.push('');
  }
  if(p.video){const v=videos[p.video];lines.push(`### ${p.video} — ${v.title}`,`Objective: ${v.objective}`,'Draft shot timing (refine during edit):');let time=0;v.shots.forEach((s,j)=>{const duration=v.durations?.[j]||10;lines.push(`- ${time}–${time+duration}s: ${s}`);time+=duration;});if(v.narration)lines.push('', 'Draft narration: '+v.narration);lines.push('',`SHOT PROMPT TEMPLATE — ${p.video}-S01`,`Use approved character references and page ${p.id} composition. Scene: ${v.shots[0]}. Duration: target 10 seconds, split if required by the selected model. Controlled camera, readable action, consistent silhouettes. Original vector-inspired educational animation with restrained cyberpunk mechanics. Red/white/black accents. Reserve clean space for composited approved UI and typography. Sound: subtle action effects beneath narration. End frame leads into the next beat. Produce remaining shot prompts from this video’s approved beat list.`, '');}
 }
 lines.push('## Character manifest',...characters.map(c=>`- ${c.id}: ${c.name} — ${c.art}`),'- CH07: ReRoute robotic pigeon — red/white body, dark mechanical joints, expressive eyes; listening / speaking / thinking / alerting / completing.','',
 '## Inputs required before production','- Official logo and approved character references.','- Booking URL and contact information.','- Verified traction with dates, definitions, scope and source.','- Confirmed live/pilot/planned capability list and approved product screenshots.','- Founder-approved milestone targets, allocations and dates.','- Primary sources for every published market claim.','',
 '## Release checks','Keyboard and mobile access; reduced-motion alternative; transcripts/captions; video failure fallback; visible simulation labels; correct economics and defined denominators; working booking integration; reviewer notes excluded from investor release.');
 return lines.join('\n');
}

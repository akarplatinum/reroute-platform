import {pages,videos} from './content.js';
import {allComponents,makeHandoff,parseBackup} from './handoff.js';
import {renderPage,esc} from './scenes.js';
const $=s=>document.querySelector(s);
const KEY='reroute-vc-blueprint-v1';
let state={version:1,firm:'',notes:{}};
let storageWarning='';
try{const raw=localStorage.getItem(KEY);if(raw)state=parseBackup(raw);}catch{storageWarning='Saved notes could not load. Import a JSON backup if available.';}
let current=0,selected='P01.H01',targets=true;
const demo={character:0,offer:0,model:'reseller',node:0,capability:0,tool:0};
let toastTimer,copyTimer;
function toast(message){$('#toast').textContent=message;$('#toast').classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('visible'),5000);}
function save(){
 try{localStorage.setItem(KEY,JSON.stringify(state));$('#save-status').textContent='Saved on this browser';}
 catch{$('#save-status').textContent='Storage unavailable — export a backup';toast('Browser storage unavailable. Export JSON to keep your notes.');}
 updateMarkers();
}
function annotated(n){return Boolean(n&&(n.text||n.copy||n.treatment||n.status&&n.status!=='Open'));}
function renderNav(){
 $('#chapter-nav').innerHTML=pages.map((p,i)=>`<a href="#${p.slug}" class="${i===current?'active':''}" ${i===current?'aria-current="page"':''}><span class="nav-num">${String(i).padStart(2,'0')}</span>${esc(p.short)}<span class="nav-note" data-nav-note="${p.id}"></span></a>`).join('');
}
function updateMarkers(){
 const count=Object.values(state.notes).filter(annotated).length;
 $('#note-count').textContent=count+' note'+(count===1?'':'s');
 for(const el of document.querySelectorAll('[data-component]')){
  el.classList.toggle('has-note',annotated(state.notes[el.dataset.component]));
  el.classList.toggle('selected',el.dataset.component===selected);
 }
 for(const p of pages){const count=allComponents(p).filter(c=>annotated(state.notes[c.id])).length;const el=document.querySelector(`[data-nav-note="${p.id}"]`);if(el)el.textContent=count||'';}
}
function renderCanvas(){ $('#canvas').innerHTML=renderPage(pages[current],state,demo);$('#canvas').classList.toggle('no-targets',!targets);updateMarkers(); }
function selectedComponent(){return allComponents(pages[current]).find(c=>c.id===selected);}
function selectComponent(id,scroll=false){
 selected=id;const c=selectedComponent();if(!c)return;
 const n=state.notes[id]||{};
 $('#selected-id').textContent=id;$('#selected-name').textContent=c.name;$('#selected-purpose').textContent=c.purpose;
 $('#selected-interaction').textContent=c.interaction;$('#selected-art').textContent=c.art;
 $('#note-text').value=n.text||'';$('#note-copy').value=n.copy||'';
 $('#note-category').value=n.category||'General';$('#note-priority').value=n.priority||'Medium';$('#note-status').value=n.status||'Open';
 $('#treatment-field').hidden=c.type!=='video';$('#note-treatment').value=n.treatment||'Poster placeholder';
 $('#copy-label').hidden=c.type==='video';
 $('#note-copy').placeholder=c.type==='header'?'Write your proposed header':c.type==='subheader'?'Write your proposed subheader':'Optional replacement copy / text instructions';
 updateMarkers();
 if(scroll&&matchMedia('(max-width:960px)').matches)$('#inspector').scrollIntoView({behavior:'instant',block:'start'});
}
function navigate(slug){location.hash=slug;}
function renderRoute(){
 const i=pages.findIndex(p=>p.slug===location.hash.slice(1));current=i<0?0:i;
 const p=pages[current];selected=p.id+'.H01';
 document.title=`${p.short} — ReRoute Blueprint`;
 $('#page-marker').textContent=p.id;$('#context-label').textContent=p.eyebrow;$('#context-title').textContent=p.short+' / page framework';
 $('#chapter-count').textContent=`${current+1} OF ${pages.length}`;
 $('#previous').disabled=current===0;$('#next').textContent=p.next+' →';
 renderNav();renderCanvas();selectComponent(selected);
}
function download(filename,text,type){const url=URL.createObjectURL(new Blob([text],{type}));const link=document.createElement('a');link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function printPack(){
 $('#print-pack').innerHTML=`<div class="print-cover"><h1>ReRoute<br>Investor demo blueprint</h1><p>Prepared for ${esc(state.firm||'your investor')} · ${new Date().toLocaleDateString()}</p><p>Annotation-ready page sketches. Stable IDs connect founder notes to creative production and implementation.</p><ul><li>Headers, subheaders, video placeholders, interactions and source requirements are individually addressable.</li><li>All examples are illustrative. No final videos or live actions.</li><li>Export the Markdown handoff for full production briefs.</li></ul></div>`+pages.map(p=>`<section class="print-chapter"><div class="page-context"><span>${p.id} / ${esc(p.slug)}</span><h1>${esc(p.short)}</h1></div>${renderPage(p,state,demo)}<section class="print-notes"><h3>Component notebook / ${p.id}</h3>${allComponents(p).map(c=>{const n=state.notes[c.id]||{};return `<div class="print-note"><strong>${c.id} / ${esc(c.name)}</strong><br><small>${esc(c.purpose)}</small>${n.copy?`<p>Proposed copy: ${esc(n.copy)}</p>`:''}${n.text?`<p>Note: ${esc(n.text)}</p>`:'<div class="blank-lines"></div>'}${n.status||n.treatment?`<small>${esc(n.status||'Open')} · ${esc(n.priority||'Medium')} ${n.treatment?'· '+esc(n.treatment):''}</small>`:''}</div>`;}).join('')}</section></section>`).join('');
 window.print();
}
$('#firm').value=state.firm;
$('#firm').addEventListener('input',e=>{state.firm=e.target.value;save();renderCanvas();});
$('#note-form').addEventListener('submit',e=>e.preventDefault());
$('#note-form').addEventListener('input',e=>{
 const n={text:$('#note-text').value,copy:$('#note-copy').value,category:$('#note-category').value,priority:$('#note-priority').value,status:$('#note-status').value};
 if(selectedComponent()?.type==='video')n.treatment=$('#note-treatment').value;
 state.notes[selected]=n;save();
 if(e.target.id==='note-copy'||e.target.id==='note-treatment'){clearTimeout(copyTimer);copyTimer=setTimeout(renderCanvas,250);}
});
$('#canvas').addEventListener('click',e=>{
 const button=e.target.closest('button');
 if(!button){const target=e.target.closest('[data-component]');if(target&&!e.target.closest('select,input,textarea,summary,a'))selectComponent(target.dataset.component,true);return;}
 const d=button.dataset;
 if(d.select){selectComponent(d.select,true);return;}
 if('next'in d){navigate(pages[(current+1)%pages.length].slug);return;}
 if(d.go){navigate(d.go);return;}
 if('booking'in d){selectComponent(current===8?'P09.06':pages[current].id+'.H01',true);toast('Production input needed: founder booking URL. No calendar is connected in this wireframe.');return;}
 if('evidence'in d){$('#evidence').showModal();return;}
 if('character'in d){demo.character=Number(d.character);if(demo.character<2)demo.offer=demo.character;}
 if('offer'in d){demo.offer=Number(d.offer);demo.purchased=false;}
 if('buy'in d)demo.purchased=true;
 if('tool'in d)demo.tool=Number(d.tool);
 if('reveal'in d)demo.revealed=!demo.revealed;
 if('capability'in d)demo.capability=Number(d.capability);
 if('node'in d)demo.node=Number(d.node);
 if(d.prompt){
  if(d.prompt==='inventory'){demo.taskStep=Math.max(demo.taskStep||0,1);demo.chat='NS-01 may need replenishment. Sample stock: 40 units, modeled demand: 4/day. Proposed inbound plan: 120 units. Review inventory, budget and lead time before approval.';}
  if(d.prompt==='shipment'){demo.taskStep=Math.max(demo.taskStep||0,1);demo.chat='I prepared a proposed replenishment task for NS-01. Review the 120-unit assumption, then approve the task beside this conversation. No real shipment has been created.';}
  if(d.prompt==='performance')demo.chat='Sample direct-channel sales are $2,400 from 24 units. Modeled channel proceeds: $1,728. Total marketplace sales share is unavailable without competitor sales data. Featured Offer share is a different metric.';
 }
 if('approve'in d){demo.taskStep=2;demo.chat='Proposal approved in this simulation. The task records your approval; you can now simulate submission.';}
 if('submit'in d){demo.taskStep=3;demo.chat='Submission simulated. This is not carrier booking, inventory receipt or a confirmed marketplace action.';}
 renderCanvas();
});
$('#canvas').addEventListener('change',e=>{if(e.target.id==='model-select'){demo.model=e.target.value;renderCanvas();}});
$('#previous').addEventListener('click',()=>navigate(pages[Math.max(0,current-1)].slug));
$('#next').addEventListener('click',()=>navigate(pages[(current+1)%pages.length].slug));
$('#outline-toggle').addEventListener('click',()=>{targets=!targets;$('#outline-toggle').textContent='Note targets '+(targets?'on':'off');$('#outline-toggle').setAttribute('aria-pressed',String(targets));renderCanvas();});
$('#sources').addEventListener('click',()=>$('#evidence').showModal());$('#close-evidence').addEventListener('click',()=>$('#evidence').close());
$('#export-md').addEventListener('click',()=>{download('ReRoute-VC-Demo-Handoff.md',makeHandoff(state),'text/markdown');toast('Handoff exported with your notes, proposed copy, and production briefs.');});
$('#export-json').addEventListener('click',()=>download('ReRoute-VC-Demo-Notes.json',JSON.stringify(state,null,2),'application/json'));
$('#import-json').addEventListener('change',async e=>{
 const file=e.target.files?.[0];if(!file)return;
 try{const incoming=parseBackup(await file.text());state={version:1,firm:incoming.firm||state.firm,notes:{...state.notes,...incoming.notes}};$('#firm').value=state.firm;save();renderCanvas();selectComponent(selected);toast('Notes imported. Matching component notes replaced; other notes preserved.');}
 catch(err){toast('Import failed: '+err.message);}e.target.value='';
});
$('#print-all').addEventListener('click',printPack);
window.addEventListener('hashchange',()=>{renderRoute();window.scrollTo({top:0,behavior:'instant'});});
window.addEventListener('beforeprint',()=>{if(!$('#print-pack').children.length)window.prepareBlueprintPrint();});
renderRoute();if(storageWarning)toast(storageWarning);
// Exposed only for print automation; contains no external actions.
window.prepareBlueprintPrint=()=>{const original=window.print;window.print=()=>{};try{printPack();}finally{window.print=original;}};

const status=document.querySelector('#status'),save=document.querySelector('#save-online');
let revision=0,ready=false,dirty=false,edits={};
const fields=[...document.querySelectorAll('[data-key]')];
const version=document.body.dataset.version||'v1';
const localKey=version==='v1'?'reroute-story-room-unsaved':'reroute-story-room-unsaved-'+version;
function message(s){status.textContent=s}
async function api(path,options={}){const r=await fetch(path+(path==='/api/review'?'?version='+version:''),{...options,headers:{'Content-Type':'application/json',...options.headers}});const data=await r.json();if(!r.ok)throw Error(data.error||`Request failed (${r.status})`);return data}
function values(){return Object.fromEntries(fields.map(e=>[e.dataset.key,e.value]))}
function draft(){dirty=true;message('Unsaved changes. Save online or export before leaving.');try{localStorage.setItem(localKey,JSON.stringify(values()))}catch{}}
fields.forEach(e=>e.addEventListener('input',draft));
async function connect(){try{let key=new URLSearchParams(location.hash.slice(1)).get('key');if(key){await api('/api/session',{method:'POST',body:JSON.stringify({key})});history.replaceState(null,'',location.pathname)}const data=await api('/api/review');revision=data.revision;edits=data.edits;if(!dirty)fields.forEach(e=>{if(Object.hasOwn(edits,e.dataset.key))e.value=edits[e.dataset.key]});ready=true;message(dirty?'Connected; your unsaved edits are preserved. Select Save online.':'Connected to '+version+'. Select Save online to persist edits.');let pending=localStorage.getItem(localKey);if(pending){const b=document.createElement('button');b.textContent='Restore unsaved browser draft';b.onclick=()=>{let d=JSON.parse(pending);fields.forEach(e=>{if(Object.hasOwn(d,e.dataset.key))e.value=d[e.dataset.key]});draft();b.remove()};status.append(' ',b)}}catch(e){message('Online saving unavailable: '+e.message+'. You can still edit and export. Open your private invitation link to connect.')}}
save.onclick=async()=>{if(!ready){message('Not connected. Use your private invitation link; export preserves your edits.');return}save.disabled=true;try{const d=await api('/api/review',{method:'PUT',body:JSON.stringify({revision,edits:values()})});revision=d.revision;dirty=false;localStorage.removeItem(localKey);message('Saved online · revision '+revision+' · '+new Date().toLocaleTimeString())}catch(e){message(e.message+' Your edits remain on screen; export before reloading.')}finally{save.disabled=false}};
function exportNotes(){const payload={storyboardVersion:version==='v1'?'preproduction-direction-v1':'founder-story-v2',mode:'script_and_storyboard',productionAuthorized:false,revision,exportedAt:new Date().toISOString(),edits:values()};const a=document.createElement('a'),u=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));a.href=u;a.download='reroute-story-room-handoff.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
document.querySelector('#export-top').onclick=exportNotes;document.querySelector('#export-bottom').onclick=exportNotes;
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='s'){e.preventDefault();save.click()}});
connect();

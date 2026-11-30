import {storyboard,directions,videoStoryboards} from './creative-storyboard.js';
import {illustration,safe} from './creative-scenes.js';
import {renderVideoReview,reviewExport} from './video-review.js';
import {approveVideo,updateVideoNote,updateShotNote,reconcileApprovals} from './review-state.js';
const $=s=>document.querySelector(s);
const storageKey='reroute-astra-creative-v1';
let saved={notes:{},preferred:'Undecided',videoReviews:{},shotNotes:{},selectedVideo:'V01'};
try{const raw=localStorage.getItem(storageKey);if(raw){const v=JSON.parse(raw);if(v&&v.notes&&typeof v.notes==='object'&&!Array.isArray(v.notes))saved={notes:v.notes,preferred:typeof v.preferred==='string'?v.preferred:'Undecided',videoReviews:v.videoReviews&&typeof v.videoReviews==='object'?v.videoReviews:{},shotNotes:v.shotNotes&&typeof v.shotNotes==='object'?v.shotNotes:{},selectedVideo:v.selectedVideo||'V01'};}}catch{}
saved=reconcileApprovals(saved,videoStoryboards);
let view='storyboard',active=0,scan=48,paused=matchMedia('(prefers-reduced-motion: reduce)').matches,taskState=0,scrollQueued=false;
let toastTimer;
function notify(text){$('#creative-toast').textContent=text;$('#creative-toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#creative-toast').classList.remove('show'),4000);}
function persist(){try{localStorage.setItem(storageKey,JSON.stringify(saved));}catch{notify('Browser storage unavailable. Export your creative handoff to preserve notes.');}}
const preferences=['Undecided','Layered marketplace diorama','Marketplace X-ray','Combine the two'];
const preferenceSelect=()=>`<select class="preference-select" aria-label="Preferred creative direction">${preferences.map(x=>`<option ${x===saved.preferred?'selected':''}>${x}</option>`).join('')}</select>`;
const elapsed=i=>storyboard.slice(0,i).reduce((n,s)=>n+s.seconds,0);
function shotMeta(s){return `<dl class="direction-details">${[['Visual',s.visual],['Action',s.action],['Camera',s.camera],['Sound',s.sound],['Overlay',s.overlay],['Component',s.component]].map(([a,b])=>`<dt>${a.toUpperCase()}</dt><dd>${safe(b)}</dd>`).join('')}</dl>`;}
function masterBoard(){return `<section class="board-intro"><div><h1>One product.<br>A whole flock<br>of <em>middlemen.</em></h1><div class="credit-line">CREATIVE STORYBOARD BY ASTRA</div></div><div class="intro-side"><p>Follow a brand’s product into the reseller economy. Reveal the software doing the work. Then put that operating power back in the brand’s hands.</p><p>Eight beats, two visual treatments. Review the shots here, then explore the two tabs to feel the difference.</p><span class="credit-line">Drawn animatic frames · generated art comes after direction approval</span></div></section><div class="board-tools"><span>${storyboard.length} SHOTS / ${storyboard.reduce((n,s)=>n+s.seconds,0)}s MASTER REEL · CHAPTER ASSETS CAN BE EXPANDED SEPARATELY</span>${preferenceSelect()}</div><div class="filmstrip">${storyboard.map((s,i)=>`<article class="storyboard-frame" id="shot-${safe(s.id)}"><div class="frame-art"><span class="frame-count">${safe(s.id)} / ${String(i+1).padStart(2,'0')}</span>${illustration(i,{uid:'board-'+i})}<span class="frame-time">${elapsed(i)}–${elapsed(i)+s.seconds}s</span></div><div class="frame-copy"><div class="frame-meta">${safe(s.component)} / ${s.seconds} SECONDS</div><h3>${safe(s.title)}</h3><p class="narration">“${safe(s.narration)}”</p><div class="frame-controls"><button data-preview="${i}" data-preview-view="webstory">See this in the story ↗</button><button data-preview="${i}" data-preview-view="xray">X-ray version ↗</button></div><details><summary>Shot direction + Higgsfield prompt</summary>${shotMeta(s)}<p>${safe(s.notes)}</p><div class="production-prompt">${safe(s.productionPrompt)}</div></details><div class="frame-note"><label for="note-${safe(s.id)}">YOUR NOTE / ${safe(s.id)} <span class="saved-tag">· saves on this browser</span></label><textarea id="note-${safe(s.id)}" data-shot-note="${safe(s.id)}" placeholder="Change the joke, framing, transition, or narration…">${safe(saved.notes[s.id]||'')}</textarea></div></div></article>`).join('')}</div>`;}
const stagePips=()=>`<div class="stage-pips">${storyboard.map((s,i)=>`<button class="${i===active?'active':''}" data-beat="${i}" aria-label="Go to shot ${i+1}: ${safe(s.title)}" ${i===active?'aria-current="step"':''}></button>`).join('')}</div>`;
function taskMarkup(){return `<div class="inline-task"><span class="task-state">${['PROPOSED','APPROVED','SUBMITTED / SIMULATED'][taskState]}</span><strong>NS-01 / Replenishment</strong><p>Prepare a 120-unit inbound plan.<br>Owner: brand operator · illustrative data.</p><button data-task ${taskState===2?'disabled':''}>${['Approve proposal →','Simulate submission →','Submission simulated'][taskState]}</button><small class="story-footnote">${taskState===2?'No real shipment was created. Submission does not mean inventory received.':'Review inventory, costs and lead-time assumptions before execution.'}</small></div>`;}
function stepExtra(i){
 if(i===3)return `<div class="inline-econ"><div><strong>$60</strong><small>WHOLESALE</small></div><span>→</span><div><strong>$72</strong><small>MODELED DIRECT</small></div></div><small class="story-footnote">Illustrative USD/unit. $100 sale − $28 channel costs = $72. ($72−$60)/$60 = 20%. Before identical product costs and corporate overhead; not measured traction.</small>`;
 if(i===6)return `<div id="task-demo">${taskMarkup()}</div>`;
 if(i===7)return `<small class="story-footnote">Retail routing is a future vision. Participating stores need confirmed inventory, capacity and delivery capability.</small>`;
 return '';
}
function webstory(){return `<div class="story-controls"><span class="direction-name">A / LAYERED MARKETPLACE DIORAMA</span><div><button data-prev-beat>← Previous</button><button data-next-beat>Next scene →</button><button data-motion aria-pressed="${paused}">${paused?'Motion off':'Motion on'}</button></div></div><div class="story-shell"><div class="story-steps">${storyboard.map((s,i)=>`<section class="story-step ${i===active?'active':''}" id="beat-${i}" data-step="${i}"><div class="red-thread"></div><span class="step-id">${String(i+1).padStart(2,'0')} / ${safe(s.component)}</span><h2>${safe(s.title)}</h2><p>${safe(s.narration)}</p>${stepExtra(i)}${i===0?'<button class="story-cta" data-beat="1">Open the listing ↗</button>':i===4?'<button class="story-cta" data-beat="5">Give the brand the tools ↗</button>':i===7?'<button class="story-cta" data-view="storyboard">Review the storyboard ↗</button>':''}</section>`).join('')}</div><aside class="scene-stage" aria-label="Animated story illustration"><div class="stage-canvas"><span class="stage-title">ReRoute / MARKETPLACE AUTOPILOTS</span><div id="stage-art">${illustration(active,{uid:'stage'})}</div></div><div class="stage-caption"><span id="stage-shot-label">${safe(storyboard[active].id)} / ${safe(storyboard[active].title)}</span>${stagePips()}</div></aside></div><section class="story-summary"><h2>Built by resellers.<br>Built for the future of retail.</h2><div><p>The same product. The same demand. A brand with the intelligence and workflows to operate directly.</p><button data-view="xray">Compare the X-ray treatment ↗</button></div></section>`;}
function xrayReadout(){const s=storyboard[active];return `<div><span class="frame-meta">${safe(s.id)} / ${safe(s.component)}</span><h3>${safe(s.title)}</h3><p>${safe(s.narration)}</p></div><div><p>${safe(s.action)}</p><small>${active===3?'MODELED ONLY: $100−$28=$72 VS. $60 WHOLESALE. 20% UPLIFT ON WHOLESALE PROCEEDS; NOT MEASURED TRACTION.':active===7?'RETAIL ROUTING IS FUTURE VISION, SUBJECT TO STORE PARTICIPATION AND OPERATIONAL READINESS.':'INTERACTION PREVIEW / DRAWN STAND-INS, NOT A GENERATED VIDEO OR LIVE MARKETPLACE ACTION.'}</small><div><button class="xray-action" data-next-beat>${active===7?'Start the inspection again':'Inspect the next layer'} →</button></div></div>`;}
function xray(){return `<section class="xray-page"><div class="xray-intro"><h1>Look past the bird.<br><em>See the machinery.</em></h1><div><p>Drag the red line to see the operating system underneath the reseller economy. Same story, a completely different visual effect.</p><span class="credit-line">B / INTERACTIVE X-RAY · DRAG THE SCENE OR USE THE SLIDER</span></div></div><div class="xray-workbench"><div class="scanner-wrap"><div class="scanner" style="--scan:${scan}%"><div class="scanner-normal">${illustration(active,{uid:'normal'})}</div><div class="scanner-underlay">${illustration(active,{xray:true,uid:'under'})}</div><div class="scanner-line"></div><div class="scanner-labels"><span>UNDER THE HOOD</span><span>THE VISIBLE BUSINESS</span></div></div><div class="scan-controls"><label for="scan-range">REVEAL THE OPERATING LAYER</label><input id="scan-range" type="range" min="0" max="100" value="${scan}" aria-label="Reveal the operating layer"><output id="scan-value" for="scan-range">${scan}%</output><button class="reveal-all" data-reveal-all>Reveal all</button></div></div><nav class="xray-beats" aria-label="Inspection chapters">${storyboard.map((s,i)=>`<button data-beat="${i}" class="${i===active?'active':''}" ${i===active?'aria-current="step"':''}><span>${String(i+1).padStart(2,'0')}</span>${safe(s.title)}</button>`).join('')}</nav></div><section class="xray-readout" id="xray-readout" aria-live="polite">${xrayReadout()}</section><div class="concept-note"><label>WHICH DIRECTION FITS REROUTE?</label>${preferenceSelect()}</div></section>`;}
function setMotion(){document.body.classList.toggle('motion-paused',paused);}
function setScan(n){scan=Math.round(Math.max(0,Math.min(100,n)));const el=$('.scanner');if(el)el.style.setProperty('--scan',scan+'%');if($('#scan-range'))$('#scan-range').value=scan;if($('#scan-value'))$('#scan-value').textContent=scan+'%';}
function setActive(n,scroll=false){
 active=Math.max(0,Math.min(storyboard.length-1,n));
 if(view==='webstory'){
  $('#stage-art').innerHTML=illustration(active,{uid:'stage'});$('#stage-shot-label').textContent=storyboard[active].id+' / '+storyboard[active].title;
  document.querySelectorAll('.story-step').forEach((e,i)=>e.classList.toggle('active',i===active));
  document.querySelectorAll('.stage-pips button').forEach((e,i)=>{e.classList.toggle('active',i===active);if(i===active)e.setAttribute('aria-current','step');else e.removeAttribute('aria-current');});
  if(scroll)$('#beat-'+active).scrollIntoView({behavior:paused?'instant':'smooth',block:'start'});
 }
 if(view==='xray'){
  $('.scanner-normal').innerHTML=illustration(active,{uid:'normal'});$('.scanner-underlay').innerHTML=illustration(active,{xray:true,uid:'under'});$('#xray-readout').innerHTML=xrayReadout();
  document.querySelectorAll('.xray-beats button').forEach((e,i)=>{e.classList.toggle('active',i===active);if(i===active)e.setAttribute('aria-current','step');else e.removeAttribute('aria-current');});
 }
}
function board(){return renderVideoReview(videoStoryboards,saved)+'<details class="master-overview"><summary>Open the master narrative overview and effect comparison frames ↓</summary>'+masterBoard()+'</details>';}
function render(){
 const next=location.hash.slice(1).split('/')[0];view=['storyboard','webstory','xray'].includes(next)?next:'storyboard';
 document.querySelectorAll('[role="tab"]').forEach(b=>{const selected=b.dataset.view===view;b.setAttribute('aria-selected',String(selected));b.tabIndex=selected?0:-1;});
 $('#creative-content').setAttribute('aria-labelledby','tab-'+view);
 $('#creative-content').innerHTML=view==='storyboard'?board():view==='webstory'?webstory():xray();
 document.title=(view==='storyboard'?'Astra storyboard':view==='webstory'?'Enhanced web story':'Marketplace X-ray')+' — ReRoute';
 setMotion();
}
function openView(v,beat){const same=view===v;if(beat!==undefined)active=beat;if(same){if(v==='webstory')setActive(active,true);else if(v==='xray')setActive(active);return;}location.hash=v;}
window.addEventListener('hashchange',()=>{render();window.scrollTo({top:0,behavior:'instant'});if(view==='webstory'&&active>0)requestAnimationFrame(()=>setActive(active,true));});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.video){saved.selectedVideo=d.video;persist();render();$('.video-review').scrollIntoView({behavior:'instant',block:'start'});return;}
 if(d.approveVideo){const v=videoStoryboards.find(v=>v.id===d.approveVideo);saved=approveVideo(saved,v);persist();render();$('.video-approval-box').scrollIntoView({behavior:'instant',block:'center'});notify(v.id+' storyboard approved locally. Ready for the next sketch pass; no assets generated.');return;}
 if(d.reviseVideo){saved.videoReviews[d.reviseVideo]={...saved.videoReviews[d.reviseVideo],status:'Needs revision'};persist();render();$('.video-approval-box').scrollIntoView({behavior:'instant',block:'center'});return;}
 if('revealAll'in d){setScan(scan===100?0:100);b.textContent=scan===100?'Show surface':'Reveal all';return;}
 if(d.view){openView(d.view);return;}
 if('preview'in d){openView(d.previewView,Number(d.preview));return;}
 if('beat'in d){setActive(Number(d.beat),true);return;}
 if('nextBeat'in d){setActive((active+1)%storyboard.length,true);return;}
 if('prevBeat'in d){setActive(Math.max(0,active-1),true);return;}
 if('motion'in d){paused=!paused;setMotion();b.textContent=paused?'Motion off':'Motion on';b.setAttribute('aria-pressed',String(paused));return;}
 if('task'in d){taskState=Math.min(2,taskState+1);$('#task-demo').innerHTML=taskMarkup();return;}
 if(b.id==='export-creative'||'exportCreative'in d)exportCreative();
});
document.addEventListener('input',e=>{
 if(e.target.matches('[data-video-shot-note]')){saved=updateShotNote(saved,e.target.dataset.videoOwner,e.target.dataset.videoShotNote,e.target.value);persist();updateApprovalDisplay(e.target.dataset.videoOwner);}
 if(e.target.matches('[data-video-review-note]')){saved=updateVideoNote(saved,e.target.dataset.videoReviewNote,e.target.value);persist();updateApprovalDisplay(e.target.dataset.videoReviewNote);}
 if(e.target.matches('[data-shot-note]')){saved.notes[e.target.dataset.shotNote]=e.target.value;persist();}
 if(e.target.id==='scan-range')setScan(Number(e.target.value));
});
document.addEventListener('change',e=>{if(e.target.matches('[data-video-status]')){const id=e.target.dataset.videoStatus;if(e.target.value==='Approved')saved=approveVideo(saved,videoStoryboards.find(v=>v.id===id));else saved.videoReviews[id]={...saved.videoReviews[id],status:e.target.value};persist();updateApprovalDisplay(id);}if(e.target.matches('.preference-select')){saved.preferred=e.target.value;persist();}});
document.addEventListener('keydown',e=>{
 const tab=e.target.closest('[role="tab"]');if(!tab||!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
 e.preventDefault();const tabs=[...document.querySelectorAll('[role="tab"]')],i=tabs.indexOf(tab),n=e.key==='Home'?0:e.key==='End'?2:(i+(e.key==='ArrowRight'?1:2))%3;
 tabs[n].focus();openView(tabs[n].dataset.view);
});
let dragging=false;
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.scanner'))return;dragging=true;const el=$('.scanner');el.setPointerCapture?.(e.pointerId);const r=el.getBoundingClientRect();setScan((e.clientX-r.left)/r.width*100);});
document.addEventListener('pointermove',e=>{
 if(dragging&&$('.scanner')){const r=$('.scanner').getBoundingClientRect();setScan((e.clientX-r.left)/r.width*100);}
 const stage=e.target.closest('.stage-canvas');if(stage&&!paused&&matchMedia('(min-width:761px)').matches){const r=stage.getBoundingClientRect();stage.style.setProperty('--tilt-x',((e.clientX-r.left)/r.width-.5)*-6+'deg');stage.style.setProperty('--tilt-y',((e.clientY-r.top)/r.height-.5)*4+'deg');}
});
document.addEventListener('pointerup',()=>dragging=false);document.addEventListener('pointercancel',()=>dragging=false);
document.addEventListener('pointerout',e=>{const stage=e.target.closest('.stage-canvas');if(stage&&!stage.contains(e.relatedTarget)){stage.style.setProperty('--tilt-x','0deg');stage.style.setProperty('--tilt-y','0deg');}});
window.addEventListener('scroll',()=>{if(view!=='webstory'||scrollQueued)return;scrollQueued=true;requestAnimationFrame(()=>{scrollQueued=false;const y=innerHeight*(innerWidth<761?.78:.5);let best=active,dist=Infinity;document.querySelectorAll('.story-step').forEach((el,i)=>{const r=el.getBoundingClientRect();const d=Math.abs(r.top+r.height/2-y);if(d<dist){dist=d;best=i;}});if(best!==active)setActive(best);});},{passive:true});
function updateApprovalDisplay(id){const r=saved.videoReviews[id]||{};if($('.review-status')){$('.review-status').textContent=r.status||'Draft';$('.review-status').classList.toggle('approved',r.status==='Approved');}if($('#video-review-status'))$('#video-review-status').value=r.status||'Draft';const count=Object.values(saved.videoReviews).filter(v=>v.status==='Approved').length;if($('.approval-tally>strong'))$('.approval-tally>strong').innerHTML=count+'<span>/ '+videoStoryboards.length+'</span>';document.querySelectorAll('[data-video]').forEach(b=>{const approved=saved.videoReviews[b.dataset.video]?.status==='Approved';const icon=b.querySelector('.video-status');if(icon){icon.textContent=approved?'✓':'○';icon.classList.toggle('approved',approved);}});if($('.approve-video'))$('.approve-video').textContent=r.status==='Approved'?'Approval recorded ✓':'Approve this storyboard ✓';if($('.video-approval-box h3'))$('.video-approval-box h3').textContent=r.status==='Approved'?'Approved for the next sketch pass.':'Ready for the sketch pass?';}
function exportCreative(){
 const lines=['# ReRoute — Astra storyboard and creative directions','',`Exported: ${new Date().toISOString()}`,`Preferred direction: ${saved.preferred}`,'','## Authorship and status','Narrative and creative-direction brief by Astra. Interactive scenes use code-drawn stand-ins. No paid Higgsfield generation has been submitted. This is a direction study, not final rendered video.','', '## Directions',JSON.stringify(directions,null,2),''];
 for(const [i,s] of storyboard.entries())lines.push(`## ${s.id}: ${s.title}`,`Component: ${s.component}`,`Timing: ${elapsed(i)}–${elapsed(i)+s.seconds}s`,`Narration: ${s.narration}`,`Visual: ${s.visual}`,`Action: ${s.action}`,`Camera: ${s.camera}`,`Sound: ${s.sound}`,`Overlay: ${s.overlay}`,`Production intent: ${s.notes}`,`Founder note: ${saved.notes[s.id]||'(No note yet)'}`,'','### Higgsfield shot prompt',s.productionPrompt,'');
 lines.push(reviewExport(videoStoryboards,saved));
 lines.push('## Production boundary','Approve characters and keyframes before spending credits on final motion. Keep real UI text code-native/composited. Label modeled economics, simulated task states and future retail routing. Preserve component IDs. Retain static and reduced-motion alternatives.');
 const url=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/markdown'}));const a=document.createElement('a');a.href=url;a.download='ReRoute-Astra-Creative-Handoff.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify('Creative handoff exported with your shot notes and direction preference.');
}
render();

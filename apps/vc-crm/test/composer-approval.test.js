// Real extracted composer and helper tests. Offline DOM fixture, not native rendering.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {pathToFileURL}=require('node:url');
const html=fs.readFileSync(path.join(__dirname,'../public/index.html'),'utf8');
const src=html.match(/<script>([\s\S]*?)<\/script>/)[1];
function grab(name){const m=src.match(new RegExp('function '+name+'\\([^\\n]*\\)\\{[\\s\\S]*?\\n\\}'));assert.ok(m,'actual '+name+' exists');return m[0];}
const keySrc=grab('introReviewKey')+'\n'+src.match(/function introReviewCurrent[^\n]*/)[0];
const H=new Function(keySrc+'\nreturn {introReviewKey,introReviewCurrent}')();
const BASE={deal_id:'fund-fixture',token:'connector-fixture',to:'person@example.invalid',to_name:'Fixture Connector',subject:'Intro to Taylor?',body:'Original forwardable text.',body_html:'Original forwardable text.',cc:'copy@example.invalid',bcc:'private@example.invalid',send_after:1900000000000,attachments:[101],nudge:false,force:false,schedule_timezone:'America/Los_Angeles'};
const CHOICE={when:'1h',local:''};
const response=(data,status=200)=>({ok:status>=200&&status<300,status,json:async()=>data});
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return{promise,resolve,reject};}
let count=0;async function test(name,fn){await fn();count++;console.log('PASS  '+name);}
(async()=>{
 await test('full admin and connector inline scripts parse',()=>{
  for(const file of ['index.html','portal.html']){
   const text=fs.readFileSync(path.join(__dirname,'../public',file),'utf8');
   const scripts=[...text.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)].filter(m=>!/application\/(?:ld\+)?json/i.test(m[1]));
   assert.ok(scripts.length);scripts.forEach((m,i)=>new vm.Script(m[2],{filename:file+'#'+i}));
  }
 });
 await test('review-current helper requires the matching snapshot',()=>{const key=H.introReviewKey(BASE,CHOICE);assert.equal(H.introReviewCurrent(null,key),false);assert.equal(H.introReviewCurrent({key:'other'},key),false);assert.equal(H.introReviewCurrent({key},key),true);});
 for(const [field,value]of Object.entries({deal_id:'other-fund',token:'other-route',to:'other@example.invalid',to_name:'Other Name',subject:'New subject',body:'New body',body_html:'<b>Original forwardable text.</b>',cc:'new-cc@example.invalid',bcc:'new-bcc@example.invalid',attachments:[102],nudge:true,force:true,schedule_timezone:'UTC',schedule_local:'2030-03-01T09:30'}))
  await test('actual key invalidates '+field,()=>assert.notEqual(H.introReviewKey({...BASE,[field]:value},CHOICE),H.introReviewKey(BASE,CHOICE)));
 await test('relative drift is ignored but time choice and exact local time invalidate',()=>{
  assert.equal(H.introReviewKey(BASE,CHOICE),H.introReviewKey({...BASE,send_after:BASE.send_after+600000},CHOICE));
  assert.notEqual(H.introReviewKey(BASE,CHOICE),H.introReviewKey(BASE,{when:'3h',local:''}));
  assert.notEqual(H.introReviewKey(BASE,{when:'custom',local:'2030-03-01T09:00'}),H.introReviewKey(BASE,{when:'custom',local:'2030-03-01T09:30'}));
 });
 let localDependency;try{localDependency=require.resolve('happy-dom');}catch{}
 const configured=process.env.RR_HAPPY_DOM_PATH;
 const override=configured&&fs.existsSync(configured)&&fs.statSync(configured).isDirectory()?path.join(configured,'lib/index.js'):configured;
 const candidates=[localDependency,override,path.resolve(__dirname,'../node_modules/happy-dom/lib/index.js'),'/home/sean/ReRoute-desk/node_modules/.pnpm/happy-dom@20.14.3/node_modules/happy-dom/lib/index.js','/home/sean/ReRoute-network/node_modules/.pnpm/happy-dom@20.14.3/node_modules/happy-dom/lib/index.js'];
 const dep=candidates.find(p=>p&&fs.existsSync(p));assert.ok(dep,'happy-dom required; missing dependency cannot pass');
 console.log('DOM fixture dependency: '+dep);
 const {Window}=await import(pathToFileURL(dep).href);
 const begin=src.indexOf('const rtTidy='),end=src.indexOf('function rtMark(',begin);assert.ok(end>begin);
 const parts=[src.match(/const esc=[^\n]*/)[0],src.match(/const SCHED=[^\n]*/)[0],grab('schedAt'),src.match(/const localInput=[^\n]*/)[0],grab('ccControls'),grab('whenControls'),grab('wireSend'),grab('sendValues'),src.slice(begin,end),grab('rtWire'),keySrc,grab('attachBox').replace('function attachBox(','function actualAttachBox('),grab('fillIntroMail')].join('\n');
 function fixture(opt={}){
  const win=new Window({url:'https://fixture.invalid/'}),doc=win.document;doc.body.innerHTML='<div id="mailmodal"></div>';
  let clock=Date.UTC(2029,0,1,12),zone='America/Los_Angeles',closed=0,seq=0;
  const NativeDate=win.Date;win.Date=class extends NativeDate{constructor(...a){super(...(a.length?a:[clock]));}static now(){return clock;}};
  win.Intl={DateTimeFormat:()=>({resolvedOptions:()=>({timeZone:zone})})};win.crypto.randomUUID=()=>`fixture-key-${++seq}`;
  const c={dealId:'fund-fixture',token:'connector-fixture',name:'Fixture Connector',email:'person@example.invalid',notes:'Factual prompt context',subject:'Intro to Taylor?',body:'Original forwardable text.',bodyHtml:'',files:[{id:101,name:'Fixture deck.pdf',size:20,mime:'application/pdf'}],seeded:true,...opt.composer};
  const calls=[];win.__library=opt.library||[];win.__uploads=[];win.__upload=async(file,progress)=>{win.__uploads.push(file);return opt.upload?opt.upload(file,progress):{id:202,name:file.name,size:file.size,mime:file.type};};win.__composer=c;win.__close=()=>closed++;win.__changed=()=>{};
  win.fetch=async(url,init={})=>{const body=init.body?JSON.parse(init.body):null;calls.push({url,body});if(opt.fetch)return opt.fetch(url,body,calls);
   if(url==='/api/intro/review')return response({review_id:'r1',digest:'d1',mode:'simulation',canonical:{...body,round_id:'round-fixture',sender:'founder@example.invalid',reply_to:'founder@example.invalid',demo_url:'https://demo.example.invalid/fixture',demo_content_revision:'demo-r1',demo_capability_revision:'cap-r1',attachments:[{id:101,name:'Fixture deck.pdf',sha256:'fixture-hash'}]}});
   if(url==='/api/intro/approve')return response({approval_id:'a1',digest:'d1'});
   if(url==='/api/intro/send')return response({mode:'simulation',queued:true,id:33});
   throw Error('Unexpected fixture route: '+url);
  };
  win.eval(`const MAILC=window.__composer,KEY=true,FILES={list:window.__library,limits:{message:14000000,file:10000000,count:10}};let PERSONOPEN=null;
const vc=()=>({id:'fund-fixture',firm:'Fixture Fund',best_partner:{name:'Taylor Partner'}}),introSubjectJS=()=> 'Intro to Taylor?',introDossier=()=>'<p>Fixture context</p>';
const fullTime=t=>new Date(t).toISOString(),rtMark=()=>{};
const fileGlyph=()=>'<i>PDF</i>',bytesL=n=>String(n),uploadFile=(f,p)=>window.__upload(f,p);
const attachBox=(el,files,changed,...rest)=>{window.__changed=changed;const control=actualAttachBox(el,files,changed,...rest);window.__fileControl=control;return control};
const keyReady=async()=>true,toast=()=>{},copyOut=()=>{},closeMail=()=>window.__close(),loadPortals=async()=>{},loadIntros=async()=>{},loadFiles=async()=>{},refetchCrm=async()=>{},refresh=()=>{},fillPerson=()=>{};
`+parts+'\nfillIntroMail();');
  const get=id=>doc.getElementById(id),fire=(id,type='input')=>get(id).dispatchEvent(new win.Event(type,{bubbles:true}));
  return{win,doc,c,calls,get,fire,edit(id,value,type='input'){const el=get(id);if(id==='im-body')el.innerHTML=value;else el.value=value;fire(id,type);},async invoke(id){assert.equal(get(id).disabled,false,id+' enabled');return get(id).onclick();},zone(v){zone=v;},clock(n){clock+=n;},attach(ids){c.files.splice(0,c.files.length,...ids.map(id=>({id,name:'Fixture '+id+'.pdf',size:20,mime:'application/pdf'})));win.__changed();},reopen(){win.eval('fillIntroMail();');},closed:()=>closed};
 }
 async function reviewed(f){await f.invoke('im-review');assert.equal(f.get('im-review-panel').hidden,false);assert.equal(f.get('im-approve').disabled,false);}
 async function approved(f){await reviewed(f);await f.invoke('im-approve');assert.equal(f.get('im-queue').disabled,false);}
 await test('actual composer initially blocks approval and queue without a review',async()=>{const f=fixture();assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);await f.get('im-queue').onclick();assert.equal(f.calls.length,0);assert.match(f.get('im-approval-state').textContent,/Review and approve/);});
 await test('review exposes exact artifacts and simulation; approval does not queue',async()=>{const f=fixture();await reviewed(f);const text=f.get('im-review-panel').textContent;assert.match(text,/Fixture deck.pdf/);assert.match(text,/fixture-hash/);assert.match(text,/Simulation/);assert.match(text,/person@example.invalid/);assert.equal(f.doc.activeElement.id,'im-review-panel');assert.equal(f.get('im-queue').disabled,true);await f.invoke('im-approve');assert.deepEqual(f.calls.map(r=>r.url),['/api/intro/review','/api/intro/approve']);});
 await test('exact HTML preview is sandboxed and denies resource loading',async()=>{const f=fixture();await reviewed(f);const frame=f.get('im-review-panel').querySelector('iframe');assert.ok(frame);assert.ok(frame.hasAttribute('sandbox'));assert.equal(frame.getAttribute('sandbox'),'');assert.match(frame.srcdoc,/default-src 'none'/);assert.match(frame.srcdoc,/Original forwardable text/);});
 const edits=[['subject',f=>f.edit('im-subject','Edited subject')],['body',f=>f.edit('im-body','Edited body')],['HTML formatting',f=>f.edit('im-body','<strong>Original forwardable text.</strong>')],['recipient',f=>f.edit('im-to','other@example.invalid')],['cc',f=>f.edit('im-cc','copy@example.invalid')],['bcc',f=>f.edit('im-bcc','private@example.invalid')],['attachment IDs',f=>f.attach([102])],['schedule choice',f=>f.edit('im-when','1h','change')],['timezone',f=>{f.zone('UTC');f.fire('im-notes');}]];
 for(const [name,edit]of edits)await test('actual composer invalidates approved '+name,async()=>{const f=fixture();await approved(f);edit(f);assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-review-panel').hidden,true);assert.match(f.get('im-approval-state').textContent,/changed/i);});
 await test('actual custom date-time change invalidates approval',async()=>{const f=fixture();f.edit('im-when','custom','change');f.edit('im-at','2030-03-01T09:00');await approved(f);f.edit('im-at','2030-03-01T09:30');assert.equal(f.get('im-queue').disabled,true);});
 await test('prompt-only note does not change the already reviewed email',async()=>{const f=fixture();await approved(f);f.edit('im-notes','Only future drafting context');assert.equal(f.get('im-queue').disabled,false);});
 await test('late review response cannot approve content edited while waiting',async()=>{const gate=deferred(),f=fixture({fetch:()=>gate.promise});const pending=f.invoke('im-review');f.edit('im-body','Newer body');gate.resolve(response({review_id:'old',digest:'old',canonical:{body:'Old body'}}));await pending;assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-review-panel').hidden,true);assert.equal(f.c.body,'Newer body');});
 await test('late approval response cannot queue content edited while waiting',async()=>{const gate=deferred(),f=fixture({fetch:(url,body)=>url==='/api/intro/review'?response({review_id:'r',digest:'d',canonical:body}):gate.promise});await reviewed(f);const pending=f.invoke('im-approve');f.edit('im-subject','Newer subject');gate.resolve(response({approval_id:'a',digest:'d'}));await pending;assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.c.subject,'Newer subject');});
 await test('relative schedule freezes at review instead of moving on queue',async()=>{const f=fixture();f.edit('im-when','1h','change');await approved(f);const at=f.calls[0].body.send_after;f.clock(600000);await f.invoke('im-queue');const sent=f.calls.find(r=>r.url==='/api/intro/send');assert.equal(sent.body.send_after,at);assert.equal(sent.body.approval_id,'a1');assert.equal(sent.body.digest,'d1');assert.ok(sent.body.idempotency_key);assert.equal(f.closed(),1);});
 await test('review failure preserves text and no approved state',async()=>{const f=fixture({fetch:async()=>{throw Error('offline');}});await f.invoke('im-review');assert.equal(f.c.body,'Original forwardable text.');assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);assert.match(f.get('im-approval-state').textContent,/draft is preserved/);});
 await test('approval failure preserves review and permits retry',async()=>{const f=fixture({fetch:(url,body)=>url==='/api/intro/review'?response({review_id:'r',digest:'d',canonical:body}):response({error:'unavailable'},503)});await reviewed(f);await f.invoke('im-approve');assert.equal(f.get('im-approve').disabled,false);assert.equal(f.get('im-queue').disabled,true);assert.match(f.get('im-approval-state').textContent,/draft is preserved/);});
 await test('queue failure restores controls and retry uses the same approved request',async()=>{let attempts=0;const f=fixture({fetch:(url,body)=>{if(url==='/api/intro/review')return response({review_id:'r',digest:'d',canonical:body});if(url==='/api/intro/approve')return response({approval_id:'a',digest:'d'});if(++attempts===1)throw Error('response lost');return response({mode:'simulation',queued:true,id:33});}});await approved(f);await f.invoke('im-queue');assert.equal(f.closed(),0);assert.equal(f.get('im-subject').disabled,false);assert.equal(f.get('im-body').getAttribute('contenteditable'),'true');assert.match(f.get('im-status').textContent,/confirmation unavailable/);await f.invoke('im-queue');const sends=f.calls.filter(r=>r.url==='/api/intro/send');assert.equal(sends.length,2);assert.deepEqual(sends[0].body,sends[1].body);});
 await test('queue freezes bound controls and suppresses a second invocation',async()=>{const gate=deferred(),f=fixture({fetch:(url,body)=>url==='/api/intro/review'?response({review_id:'r',digest:'d',canonical:body}):url==='/api/intro/approve'?response({approval_id:'a',digest:'d'}):gate.promise});await approved(f);const first=f.invoke('im-queue');for(const id of ['im-subject','im-to','im-cc','im-bcc','im-when','im-at'])assert.equal(f.get(id).disabled,true,id+' frozen');assert.equal(f.get('im-body').getAttribute('contenteditable'),'false');await f.get('im-queue').onclick();assert.equal(f.calls.filter(r=>r.url==='/api/intro/send').length,1);gate.resolve(response({mode:'simulation',queued:true,id:33}));await first;});
 await test('missing durable queue acknowledgement preserves draft and retry identity',async()=>{let attempts=0;const f=fixture({fetch:(url,body)=>{if(url==='/api/intro/review')return response({review_id:'r',digest:'d',canonical:body});if(url==='/api/intro/approve')return response({approval_id:'a',digest:'d'});return ++attempts===1?response({mode:'simulation'}):response({mode:'simulation',queued:true,id:33});}});await approved(f);await f.invoke('im-queue');assert.equal(f.closed(),0);assert.equal(f.c.done,undefined);assert.equal(f.get('im-subject').disabled,false);assert.match(f.get('im-status').textContent,/confirmation incomplete/);await f.invoke('im-queue');assert.equal(f.closed(),1);const sent=f.calls.filter(r=>r.url==='/api/intro/send');assert.deepEqual(sent[0].body,sent[1].body);});
 await test('actual attachment add and remove controls invalidate approval',async()=>{
  for(const mode of ['add','remove']){
   const f=fixture({library:[{id:202,name:'Another fixture deck.pdf',size:20,mime:'application/pdf'}]});await approved(f);
   const host=f.get('im-files');host.querySelector(mode==='add'?'[data-add="202"]':'[data-drop="101"]').click();
   assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-approve').disabled,true);
   assert.equal(mode==='add'?f.c.files.some(x=>x.id===202):f.c.files.length===0,true);
  }
 });
 await test('pending queue blocks attachment span keyboard drop and paste paths',async()=>{
  const gate=deferred(),f=fixture({library:[{id:202,name:'Available deck.pdf',size:20,mime:'application/pdf'}],fetch:(url,body)=>url==='/api/intro/review'?response({review_id:'r',digest:'d',canonical:body}):url==='/api/intro/approve'?response({approval_id:'a',digest:'d'}):gate.promise});
  await approved(f);const pending=f.invoke('im-queue'),host=f.get('im-files'),pick=host.querySelector('[data-add="202"]');
  pick.click();pick.dispatchEvent(new f.win.KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
  const file=new f.win.File(['fixture'],'incoming.pdf',{type:'application/pdf'}),event=new f.win.Event('drop',{bubbles:true,cancelable:true});Object.defineProperty(event,'dataTransfer',{value:{files:[file]}});host.querySelector('[data-dz]').dispatchEvent(event);
  f.get('mailmodal').onpaste({preventDefault(){},clipboardData:{files:[file]}});
  assert.deepEqual(f.c.files.map(x=>x.id),[101]);assert.equal(f.win.__uploads.length,0);
  gate.resolve(response({mode:'simulation',queued:true,id:33}));await pending;
 });
 await test('pending actual upload blocks review approval and queue until completion',async()=>{
  const gate=deferred(),f=fixture({upload:()=>gate.promise});await approved(f);
  const pending=f.win.__fileControl.take([new f.win.File(['fixture'],'incoming.pdf',{type:'application/pdf'})]);
  assert.equal(f.win.__fileControl.isBusy(),true);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);
  const count=f.calls.length;await f.get('im-review').onclick();await f.get('im-approve').onclick();await f.get('im-queue').onclick();assert.equal(f.calls.length,count);
  gate.resolve({id:202,name:'incoming.pdf',size:7,mime:'application/pdf'});await pending;
  assert.equal(f.win.__fileControl.isBusy(),false);assert.equal(f.c.files.some(x=>x.id===202),true);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);assert.match(f.get('im-approval-state').textContent,/changed/);
 });
 await test('upload failure releases busy state without replacing the approved attachment set',async()=>{
  const gate=deferred(),f=fixture({upload:()=>gate.promise});await approved(f);
  const pending=f.win.__fileControl.take([new f.win.File(['fixture'],'broken.pdf',{type:'application/pdf'})]);assert.equal(f.get('im-queue').disabled,true);
  gate.reject(Error('fixture upload failure'));await pending;assert.equal(f.win.__fileControl.isBusy(),false);assert.deepEqual(f.c.files.map(x=>x.id),[101]);assert.equal(f.get('im-queue').disabled,false);assert.match(f.get('im-files').textContent,/fixture upload failure/);
 });
 await test('late upload result cannot mutate attachment state after editing authority freezes',async()=>{
  const gate=deferred(),f=fixture({upload:()=>gate.promise});
  const pending=f.win.__fileControl.take([new f.win.File(['fixture'],'late.pdf',{type:'application/pdf'})]);f.c.sending=true;
  gate.resolve({id:202,name:'late.pdf',size:7,mime:'application/pdf'});await pending;
  assert.deepEqual(f.c.files.map(x=>x.id),[101]);assert.equal(f.win.__fileControl.isBusy(),false);
 });
 await test('server blockers remain visible and prevent approval without discarding draft',async()=>{
  const f=fixture({fetch:(url,body)=>response({review_id:'r',digest:'d',canonical:body,blockers:[{code:'missing-demo',message:'Select a versioned demo'}]})});
  await f.invoke('im-review');assert.equal(f.get('im-review-panel').hidden,false);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);assert.match(f.get('im-review-panel').textContent,/Select a versioned demo/);await f.get('im-approve').onclick();assert.equal(f.calls.length,1);
 });
 for(const [name,reply] of [['empty object',{}],['missing review ID',{digest:'d',canonical:{}}],['missing digest',{review_id:'r',canonical:{}}],['missing canonical content',{review_id:'r',digest:'d'}],['null canonical content',{review_id:'r',digest:'d',canonical:null}]])await test('malformed review acknowledgement stays unapproved: '+name,async()=>{
  const f=fixture({fetch:()=>response(reply)});await f.invoke('im-review');assert.equal(f.get('im-approve').disabled,true);assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-review-panel').hidden,true);assert.match(f.get('im-approval-state').textContent,/confirmation incomplete/);assert.equal(f.c.body,'Original forwardable text.');
 });
 for(const [name,reply] of [['missing approval identity',{}],['wrong digest',{approval_id:'a',digest:'not-the-reviewed-digest'}]])await test('malformed approval acknowledgement cannot enable queue: '+name,async()=>{
  const f=fixture({fetch:(url,body)=>url==='/api/intro/review'?response({review_id:'r',digest:'d',canonical:body}):response(reply)});await reviewed(f);await f.invoke('im-approve');assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-approve').disabled,false);assert.match(f.get('im-approval-state').textContent,/confirmation incomplete/);assert.equal(f.c.body,'Original forwardable text.');
 });
 await test('actual close handler cannot discard a pending queue snapshot',()=>{const c={sending:true,done:false},bg={classList:{remove(){bg.closed=true;}}},messages=[];const actual=new Function('ENV','let MAILC=ENV.c;const document=ENV.document,toast=ENV.toast,fetch=ENV.fetch;'+grab('closeMail')+';return {closeMail,read:()=>MAILC};')({c,document:{getElementById:()=>bg},toast:x=>messages.push(x),fetch:()=>{throw Error('no draft write while pending');}});actual.closeMail();assert.equal(actual.read(),c);assert.equal(bg.closed,undefined);assert.match(messages[0],/Waiting for queue confirmation/);c.done=true;actual.closeMail();assert.equal(actual.read(),null);assert.equal(bg.closed,true);});
 await test('reopening the composer requires fresh server review',async()=>{const f=fixture();await approved(f);f.reopen();assert.equal(f.get('im-queue').disabled,true);assert.equal(f.get('im-approve').disabled,true);assert.equal(f.c.subject,'Intro to Taylor?');});
 console.log('\n'+count+' composer approval checks passed; happy-dom fixture only; no network, provider, native rendering or send.');
})().catch(e=>{console.error(e);process.exitCode=1;});

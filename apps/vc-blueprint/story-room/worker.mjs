import assets from './assets.mjs';
const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'};
const json=(data,status=200,extra={})=>new Response(JSON.stringify(data),{status,headers:{...headers,'Content-Type':'application/json',...extra}});
async function hash(v){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v)))].map(v=>v.toString(16).padStart(2,'0')).join('')}
export default {async fetch(request,env){try{
 const u=new URL(request.url);
 if(u.pathname.startsWith('/api/')){
  if(request.method!=='GET'&&request.headers.get('Origin')!==u.origin)return json({error:'Origin rejected'},403);
  if(u.pathname==='/api/session'&&request.method==='POST'){
   const {key}=await request.json();
   if(typeof key!=='string'||key.length>200||await hash(key)!==env.REVIEW_KEY_HASH)return json({error:'Invalid invitation'},401);
   return json({ok:true},200,{'Set-Cookie':`rr_story=${key}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=604800`});
  }
  const cookie=(request.headers.get('Cookie')||'').split(';').map(s=>s.trim()).find(s=>s.startsWith('rr_story='))?.slice(9);
  if(!cookie||!env.REVIEW_KEY_HASH||await hash(cookie)!==env.REVIEW_KEY_HASH)return json({error:'Private invitation required'},401);
  const version=u.searchParams.get('version')||'v1';
  if(!['v1','v2'].includes(version))return json({error:'Unknown storyboard version'},400);
  if(u.pathname==='/api/review'&&request.method==='GET'){
   const row=version==='v1'?await env.NOTES.prepare('SELECT revision, edits FROM review WHERE id=1').first():await env.NOTES.prepare('SELECT revision, edits FROM review_versions WHERE version=?').bind(version).first();
   return json({revision:row.revision,edits:JSON.parse(row.edits)});
  }
  if(u.pathname==='/api/review'&&request.method==='PUT'){
   const raw=await request.text();if(raw.length>200000)return json({error:'Review too large'},413);
   const {revision,edits}=JSON.parse(raw);
   if(!Number.isInteger(revision)||!edits||Array.isArray(edits)||typeof edits!=='object'||Object.entries(edits).some(([k,v])=>! /^(welcome\.(vc|header|subheader|notes)|O\d{2}\.(direction|method|vo|notes|transition|header|subheader|animation|sound))$/.test(k)||typeof v!=='string'||v.length>12000))return json({error:'Invalid review fields'},400);
   const result=version==='v1'?await env.NOTES.prepare('UPDATE review SET edits=?, revision=revision+1, updated_at=CURRENT_TIMESTAMP WHERE id=1 AND revision=?').bind(JSON.stringify(edits),revision).run():await env.NOTES.prepare('UPDATE review_versions SET edits=?, revision=revision+1, updated_at=CURRENT_TIMESTAMP WHERE version=? AND revision=?').bind(JSON.stringify(edits),version,revision).run();
   if(!result.meta.changes)return json({error:'Another tab saved a newer revision. Export your edits, then reload to reconcile.'},409);
   return json({revision:revision+1,productionAuthorized:false});
  }
  return json({error:'Not found'},404);
 }
 const asset=assets[u.pathname];if(!asset)return new Response('Not found',{status:404,headers});
 return new Response(asset.body,{headers:{...headers,'Content-Type':asset.type}});
 }catch{return json({error:'Request failed; edits have not been confirmed saved.'},500)}}};

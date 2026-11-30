// Exercise the group/section model the way clicking the nav would, without a
// browser: pull the pure functions out of the page and check the routing.
const fs=require("fs");
const html=fs.readFileSync(require("path").join(__dirname,"..","public","index.html"),"utf8");
const grab=re=>html.match(re)[0];
// Take the block from GROUPS through sectionsOf verbatim, rather than three
// regexes that each guess where a line ends.
const src=grab(/const GROUPS=\[[\s\S]*?const sectionsOf=[^\n]*\n/);
const {GROUPS,groupOf,sectionsOf}=new Function(`${src}\nreturn {GROUPS,groupOf,sectionsOf};`)();

let fails=0;
const eq=(n,got,want)=>{const ok=JSON.stringify(got)===JSON.stringify(want);console.log((ok?"PASS  ":"FAIL  ")+n+(ok?"":`\n      got ${JSON.stringify(got)} want ${JSON.stringify(want)}`));if(!ok)fails++;};

eq("five groups",GROUPS.map(g=>g[0]),["today","investors","intros","sent","trash"]);
// Every section that existed before must still be reachable.
const OLD=["dir","pipe","map","contacts","needintro","portals","round","competitors","log","trash"];
const reachable=GROUPS.flatMap(g=>g[2].map(s=>s[0]));
for(const v of OLD) eq(`${v} still has a home`,reachable.includes(v),true);
eq("plus the two new ones",["today","outbox"].every(v=>reachable.includes(v)),true);
eq("no section appears twice",reachable.length,new Set(reachable).size);
// Grouping is what the restructure claims.
eq("directory is under Investors",groupOf("dir"),"investors");
eq("pipeline is under Investors",groupOf("pipe"),"investors");
eq("the intro board is under Intros",groupOf("contacts"),"intros");
eq("need-a-path is under Intros",groupOf("needintro"),"intros");
eq("share links are under Intros",groupOf("portals"),"intros");
eq("the map is under Intros",groupOf("map"),"intros");
eq("the queue is under Sent",groupOf("outbox"),"sent");
eq("activity is under Sent",groupOf("log"),"sent");
eq("backers sit with the investors, not in the trash",groupOf("backers"),"investors");
eq("four intro views became one group",sectionsOf("intros").length,4);
eq("an unknown section falls back rather than throwing",groupOf("nonsense"),"investors");
console.log(fails?`\n${fails} FAILED`:"\nall green");
process.exit(fails?1:0);

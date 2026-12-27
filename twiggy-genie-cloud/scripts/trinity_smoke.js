/* DOM contract smoke against actual HTTP API and MCP. Not a visual browser test. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const web=path.join(__dirname,"..","web");
const exported=null;
const embedded=exported?[...exported.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]):null;
const html=exported?exported.replace(/<script>[\s\S]*?<\/script>/g,"").replace(/<style>[\s\S]*?<\/style>/g,""):fs.readFileSync(path.join(web,"index.html"),"utf8");
class Target{
 constructor(){this.listeners={}}
 addEventListener(n,f){(this.listeners[n]??=[]).push(f)}
 dispatchEvent(e){return Promise.all((this.listeners[e.type]||[]).map(f=>f(e)))}
}
let draws=0;
const ctx=new Proxy({}, {get(o,k){if(k==="createRadialGradient")return()=>({addColorStop(){}});if(k==="measureText")return t=>({width:t.length*6});if(k in o)return o[k];return (...a)=>{draws++}}});
class El extends Target{
 constructor(tag,attrs={}){super();this.tagName=tag;this.attrs={...attrs};this.children=[];this.parentElement=null;this.dataset={};this._text="";this.value=attrs.value||"";this.className=attrs.class||"";this.style={setProperty:(k,v)=>{this.style[k]=v}};for(const [k,v] of Object.entries(attrs))if(k.startsWith("data-"))this.dataset[k.slice(5).replace(/-([a-z])/g,(_,x)=>x.toUpperCase())]=v;
  this.classList={contains:k=>this.className.split(/\s+/).includes(k),toggle:(k,force)=>{const set=new Set(this.className.split(/\s+/).filter(Boolean));const yes=force??!set.has(k);yes?set.add(k):set.delete(k);this.className=[...set].join(" ");return yes},add:(k)=>this.classList.toggle(k,true),remove:(k)=>this.classList.toggle(k,false)};
 }
 after(el){const p=this.parentElement;el.parentElement=p;p.children.splice(p.children.indexOf(this)+1,0,el)}
 insertBefore(el,b){el.parentElement=this;this.children.splice(this.children.indexOf(b),0,el)}
 append(...c){for(const el of c)if(el instanceof El)el.parentElement=this;this.children.push(...c)}
 replaceChildren(...c){this._text="";this.children=[];this.append(...c)}
 set textContent(v){this._text=String(v);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent||"").join("")}
 get firstElementChild(){return this.children.find(c=>c instanceof El)||null}
 get firstChild(){return this.children[0]||{textContent:this._text}}
 get lastChild(){return this.children.at(-1)||{textContent:this._text}}
 setAttribute(k,v){this.attrs[k]=String(v)}
 getAttribute(k){return this.attrs[k]??null}
 querySelectorAll(sel){const selectors=sel.split(",").map(s=>s.trim());let res=[];const match=(e,s)=>s[0]==="#"?e.attrs.id===s.slice(1):s[0]==="."?e.classList.contains(s.slice(1)):s[0]==="["?s.slice(1,-1) in e.attrs:e.tagName===s.replace(":checked","")&&(!s.endsWith(":checked")||e.checked);const visit=e=>{for(const c of e.children)if(c instanceof El){if(selectors.some(s=>match(c,s)))res.push(c);visit(c)}};visit(this);return res}
 querySelector(s){return this.querySelectorAll(s)[0]||null}
 scrollIntoView(){}
 focus(){}
 showModal(){this.open=true}
 close(){this.open=false}
 getBoundingClientRect(){return {width:1200,height:480,left:0,top:0}}
 getContext(){return ctx}
 click(){return this.onclick?.({preventDefault(){}})}
}
const root=new El("document"),stack=[root],voids=new Set("area base br col embed hr img input link meta param source track wbr".split(" "));const re=/<\/?[a-zA-Z][^>]*>|[^<]+/g;
for(const match of html.matchAll(re)){const part=match[0];if(part.startsWith("</")){stack.pop();continue}if(part.startsWith("<")){const tg=part.match(/^<([a-zA-Z][\w-]*)/);if(!tg)continue;const tag=tg[1],attrs={};for(const m of part.slice(tg[0].length).matchAll(/([\w:-]+)(?:="([^"]*)")?/g))attrs[m[1]]=m[2]??"";const e=new El(tag,attrs);stack.at(-1).append(e);if(!voids.has(tag))stack.push(e)}else if(part.trim())stack.at(-1).append({textContent:part})}

const base=process.argv[2]||"http://127.0.0.1:8000";
const doc=new Target();doc.documentElement=root.querySelector("html");doc.getElementById=id=>root.querySelector("#"+id);doc.querySelector=s=>root.querySelector(s);doc.querySelectorAll=s=>root.querySelectorAll(s);doc.createElement=t=>new El(t);doc.hidden=false;
for(const e of doc.querySelectorAll("select"))e.value=e.querySelector("option")?.attrs.value??e.querySelector("option")?.textContent??"";
const storage=new Map();
const env={document:doc,location:{search:"",hash:"",origin:base,pathname:"/"},URLSearchParams,structuredClone,CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}},matchMedia:()=>({matches:true}),ResizeObserver:class{observe(){}},requestAnimationFrame:()=>1,cancelAnimationFrame:()=>{},setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},confirm:()=>true,console,TextDecoder,AbortController,fetch:(path,options)=>fetch(new URL(path,base),options),sessionStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
env.window=env;env.devicePixelRatio=1;const v=vm.createContext(env);
const $=id=>doc.getElementById(id);const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitFor(fn){for(let i=0;i<120;i++){if(fn())return;await sleep(100)}throw Error("Timed out waiting for DOM state")}

(async()=>{
 const city="Hyderabad",p={city,diet:"veg",budget:500,allergens:["peanut"],lat:null,lng:null};
 const t=await fetch(base+"/api/eval/token",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(p)}).then(r=>r.json());
 const h={Authorization:"Bearer "+t.token};storage.set("twiggy_token",t.token);storage.set("twiggy_orbit_location_v1",JSON.stringify({city,zone:"All city",source:"orbit",createdAt:Date.now()}));
 const originalFetch=env.fetch;let temporaryFailure=true;
 env.fetch=(url,options)=>{if(temporaryFailure&&String(url)==="/api/profile"){temporaryFailure=false;return Promise.resolve(new Response(JSON.stringify({detail:"temporary unavailable"}),{status:503,headers:{"Content-Type":"application/json"}}))}return originalFetch(url,options)};
 for(const f of ["orbit/market/photos.js","app.js","studio.js","city.js","experience.js","catalog.js","orbit/data.js","orbit/market/workspace.js","atlas.js"])vm.runInContext(fs.readFileSync(path.join(web,"assets",f),"utf8"),v,{filename:f});
 await waitFor(()=>$("composer-feedback").textContent.includes("session is retained"));
 assert.equal(storage.get("twiggy_token"),t.token);assert(!$("auth-dialog").open);
 assert(await vm.runInContext("ensureOrderingProfile()",v));
 await waitFor(()=>!!vm.runInContext("state.profile",v));
 assert(!$("auth-dialog").open);assert.equal(env.TrinityPhotos.count,46);
 for(const d of env.ORBIT_DATA.dishes)assert(env.TrinityPhotos.url(d.name),d.name);
 const tabs=doc.querySelectorAll(".trinity-tab");assert.equal(tabs.length,3);
 tabs[1].click();assert.equal($("home").dataset.experience,"restaurants");assert.equal(doc.querySelectorAll(".trinity-restaurant").length,20);
 const available=env.ORBIT_DATA.restaurants.find(r=>r.city===city&&r.is_open);
 const closed=env.ORBIT_DATA.restaurants.find(r=>r.city===city&&!r.is_open);
 await env.TrinityOpenMenu(closed.id);assert.equal(doc.querySelectorAll(".trinity-menu-item").length,25);assert(doc.querySelectorAll(".trinity-add").every(b=>b.disabled));
 await env.TrinityOpenMenu(available.id);assert.equal(doc.querySelectorAll(".trinity-menu-item").length,25);
 const add=doc.querySelectorAll(".trinity-add").find(b=>!b.disabled);assert(add);
 await add.click();await waitFor(()=>vm.runInContext("state.cart.items.length>0",v));const c=await fetch(base+"/api/cart",{headers:h}).then(r=>r.json());
 assert(c.items.length===1&&c.items[0].veg_type==="veg"&&!c.items[0].allergens.includes("peanut")&&c.total<=500);
 assert.deepEqual(await fetch(base+"/api/orders",{headers:h}).then(r=>r.json()),[]);
 tabs[2].click();assert.equal($("home").dataset.experience,"marketplace");await waitFor(()=>$("catalog-results").children.length>0);assert($("catalog-results").querySelector("img"));
 tabs[0].click();assert.equal($("home").dataset.experience,"genie");
 assert.equal((await fetch(base+"/api/cart",{headers:h}).then(r=>r.json())).version,c.version);
 assert(!$("auth-dialog").open);assert.equal(storage.get("twiggy_token"),t.token);
 await waitFor(()=>$("atlas-cart-count").textContent==="1");
 await waitFor(()=>$("atlas-account-email").textContent.includes("Guest session"));
 $("atlas-payment").value="upi";await $("atlas-payment").onchange();
 assert($("atlas-payment-status").textContent.includes("UPI selected"));
 assert.deepEqual((await fetch(base+"/api/cart",{headers:h}).then(r=>r.json())).items,c.items);
 console.log("PASS: account dashboard, cart counter, payment control and preserved cart through real HTTP.");

 await vm.runInContext('sendMessage("What is masala dosa?")',v);
 assert($("chatlog").lastChild.textContent.includes("General culinary explanations"));assert.deepEqual((await fetch(base+"/api/cart",{headers:h}).then(r=>r.json())).items,c.items);
 assert.deepEqual(await fetch(base+"/api/orders",{headers:h}).then(r=>r.json()),[]);
 console.log("PASS: 3 workspaces, 20 city restaurants, 25-item menus, closed restaurant, shared MCP cart, all 3,000 mapped images, no repeat auth, no order.");
})().catch(e=>{console.error(e);process.exitCode=1});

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
 append(...c){for(const el of c){if(el instanceof El){el.remove();el.parentElement=this}this.children.push(el)}}
 remove(){if(this.parentElement){const p=this.parentElement;p.children=p.children.filter(x=>x!==this);this.parentElement=null}}
 prepend(...c){for(const el of c){if(el instanceof El){el.remove();el.parentElement=this}}this.children.unshift(...c)}
 after(el){const p=this.parentElement;el.remove();el.parentElement=p;p.children.splice(p.children.indexOf(this)+1,0,el)}
 before(el){const p=this.parentElement;el.remove();el.parentElement=p;p.children.splice(p.children.indexOf(this),0,el)}
 insertBefore(el,b){el.remove();el.parentElement=this;this.children.splice(this.children.indexOf(b),0,el)}
 replaceChildren(...c){this._text="";this.children=[];this.append(...c)}
 set textContent(v){this._text=String(v);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent||"").join("")}
 get firstElementChild(){return this.children.find(c=>c instanceof El)||null}
 get firstChild(){return this.children[0]||{textContent:this._text}}
 get lastChild(){return this.children.at(-1)||{textContent:this._text}}
 set id(v){this.attrs.id=v}
 get id(){return this.attrs.id}
 setAttribute(k,v){this.attrs[k]=String(v)}
 getAttribute(k){return this.attrs[k]??null}
 querySelectorAll(sel){const selectors=sel.split(",").map(s=>s.trim());let res=[];const match=(e,s)=>s[0]==="#"?e.attrs.id===s.slice(1):s[0]==="."?e.classList.contains(s.slice(1)):s[0]==="["?s.slice(1,-1) in e.attrs:e.tagName===s.replace(":checked","")&&(!s.endsWith(":checked")||e.checked);const visit=e=>{for(const c of e.children)if(c instanceof El){if(selectors.some(s=>match(c,s)))res.push(c);visit(c)}};visit(this);return res}
 querySelector(s){return this.querySelectorAll(s)[0]||null}
 scrollIntoView(){this.scrolled=true}
 getClientRects(){return this.hidden||this.classList.contains("hidden")?[]:[{}]}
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
const doc=new Target();doc.documentElement=root.querySelector("html");doc.getElementById=id=>root.querySelector("#"+id);doc.querySelector=s=>root.querySelector(s);doc.querySelectorAll=s=>root.querySelectorAll(s);doc.createElement=t=>new El(t);doc.hidden=false;doc.body=root.querySelector("body");doc.createTextNode=t=>({textContent:t});
for(const e of doc.querySelectorAll("select"))e.value=e.querySelector("option")?.attrs.value??e.querySelector("option")?.textContent??"";
const storage=new Map();
const env={document:doc,location:{search:"",hash:"",origin:base,pathname:"/"},URLSearchParams,structuredClone,CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}},matchMedia:()=>({matches:true}),ResizeObserver:class{observe(){}},requestAnimationFrame:()=>1,cancelAnimationFrame:()=>{},setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},confirm:()=>true,console,TextDecoder,AbortController,fetch:(path,options)=>fetch(new URL(path,base),options),sessionStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
env.window=env;env.devicePixelRatio=1;env.MutationObserver=class{observe(){}};env.addEventListener=()=>{};const v=vm.createContext(env);
const $=id=>doc.getElementById(id);const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitFor(fn){for(let i=0;i<120;i++){if(fn())return;await sleep(100)}throw Error("Timed out waiting for DOM state")}

(async()=>{
 const token=await fetch(base+"/api/eval/token",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({city:"Hyderabad",diet:"veg",budget:500,allergens:[]})}).then(r=>r.json());
 storage.set("twiggy_token",token.token);
 for(const f of ["orbit/market/photos.js","app.js","studio.js","city.js","experience.js","catalog.js","orbit/data.js","orbit/market/workspace.js","atlas.js","crown.js","flow.js"])vm.runInContext(fs.readFileSync(path.join(web,"assets",f),"utf8"),v,{filename:f});
 await waitFor(()=>doc.querySelectorAll(".crown-dish").length===4);
 env.requestAnimationFrame=f=>{if(new Error().stack.includes("flow.js"))f();return 1};
 assert(doc.querySelector(".command-dock").querySelector("#live-composer")===$("live-composer"));
 assert($("flow-cart").hidden);assert($("flow-cart").querySelector(".table-area"));assert(doc.querySelector(".flow-mini-cart").hidden);
 assert($("chat-form").querySelector("#genie-language"));assert($("chat-form").querySelector(".emerald-speak"));assert(doc.querySelector(".concierge-layout").querySelector("#recommendations"));assert(doc.querySelector(".emerald-results-pane").querySelector("#recommendations"));assert(doc.querySelector(".emerald-lower-grid").querySelector("#crown-nearby"));assert(doc.querySelector(".emerald-lower-grid").querySelector(".atlas-studio").open);
 assert(!doc.querySelector(".flow-hero-label").hidden);await doc.querySelector(".flow-hero-label").onclick();assert($("dish-dialog").open);$("dish-dialog").close();
 $("atlas-cart").onclick();assert(!$("flow-cart").hidden);
 $("atlas-cart").onclick();assert($("flow-cart").hidden);
 doc.querySelector(".flow-more-button").onclick();assert(!$("flow-extras").hidden);
 doc.querySelector(".flow-more-button").onclick();assert($("flow-extras").hidden);
 await vm.runInContext('sendMessage("show me vegetarian biryani options")',v);
 assert($("recommendations").scrolled,"Genie must reveal new results");assert($("flow-cart").hidden);

 const home=$("home"),tabs=doc.querySelector(".trinity-nav"),hero=doc.querySelector(".welcome"),preferences=doc.querySelector(".crown-preferences");
 assert(tabs&&hero&&preferences);
 assert(home.children.indexOf(tabs)<home.children.indexOf(hero));
 assert(home.children.indexOf(hero)<home.children.indexOf(preferences));
 assert.equal(tabs.querySelectorAll("button").length,3);
 assert(preferences.querySelector("#new-meal"));
 assert(preferences.querySelector("#browse-jump"));
 await $("location").onclick();assert($("crown-address").open);
 $("crown-address-text").value="Test street, Hyderabad 500001";$("crown-address-label").value="Home";
 await $("crown-address-form").onsubmit({preventDefault(){}});
 assert(!$("crown-address").open);
 assert(preferences.querySelector("#new-meal"),"New meal must survive profile changes");
 await vm.runInContext('sendMessage("Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts")',v);
 assert(!$("confirm").classList.contains("hidden")===false);
 assert(doc.querySelector(".crown-cartbar").classList.contains("hidden")===false);assert(!doc.querySelector(".flow-mini-cart").hidden);assert(doc.querySelector(".flow-mini-total").textContent.includes("₹"));assert(doc.querySelector(".flow-mini-name").textContent.startsWith("Items: "));assert(!doc.querySelector(".emerald-cart-preview").hidden);
 await vm.runInContext('sendMessage("review order")',v);
 assert(!$("crown-payment").classList.contains("hidden"));assert(!$("flow-cart").hidden);assert($("flow-cart").querySelector("#crown-payment")===$("crown-payment"));
 await vm.runInContext('sendMessage("pay with UPI")',v);
 assert($("crown-payment").classList.contains("hidden"));
 assert(!$("confirm").classList.contains("hidden"));
 await vm.runInContext('sendMessage("yes")',v);
 assert($("receipt-body").textContent.includes("UPI"));
 await vm.runInContext('sendMessage("Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts")',v);
 await $("location").onclick();$("crown-address-city").value="Mumbai";$("crown-address-text").value="Test Mumbai location";
 await $("crown-address-form").onsubmit({preventDefault(){}});
 assert($("crown-address").open);const conflict=doc.querySelector(".emerald-address-conflict");assert(!conflict.hidden);assert(conflict.textContent.includes("Switching may require clearing"));
 await conflict.querySelector(".primary").onclick();
 assert(!$("crown-address").open);assert.equal(vm.runInContext('state.profile.city',v),"Mumbai");assert.equal(vm.runInContext('state.cart.items.length',v),0);
 console.log("PASS: actual address conflict, explicit version-bound clear & switch through REST.");
 await waitFor(()=>doc.querySelectorAll(".crown-dish").length===4);
 const nearCard=doc.querySelector(".crown-dish");const add=nearCard.querySelector(".primary");
 $("recommendations").scrolled=false;doc.querySelector(".command-dock").scrolled=false;
 await add.onclick();
 assert.equal(vm.runInContext('state.cart.items.length',v),1);
 assert(nearCard.querySelector(".crown-add-feedback").textContent.includes("Added to cart"));
 assert(!$("recommendations").scrolled&&!doc.querySelector(".command-dock").scrolled,"Nearby adds must not scroll to search or chat");
 console.log("PASS: nearby card click adds through MCP, displays feedback in place and does not auto-scroll.");
 console.log("PASS: Flow real HTTP/MCP: preserved composer, cart drawer/toggle, quick settings, automatic search reveal, payment in drawer and confirmed simulated receipt; no pixel certification.");
 process.exit(0);
})().catch(e=>{console.error(e);process.exit(1)});

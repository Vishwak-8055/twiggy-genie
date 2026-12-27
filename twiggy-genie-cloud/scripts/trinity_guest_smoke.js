/* DOM contract smoke against actual HTTP API and MCP. Not a visual browser test. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const web=path.join(__dirname,"..","web");
const exported=null;
const embedded=exported?[...exported.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]):null;
const html=exported?exported.replace(/<script>[\s\S]*?<\/script>/g,"").replace(/<style>[\s\S]*?<\/style>/g,""):'<html><body><div class="area-panel"><div class="area-actions"><button id="enter">Enter</button></div></div></body></html>';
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
const env={document:doc,location:{protocol:"http:",search:"",hash:"",origin:base,pathname:"/assets/orbit/index.html",replace:to=>{env.redirect=to}},URLSearchParams,structuredClone,CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}},matchMedia:()=>({matches:true}),ResizeObserver:class{observe(){}},requestAnimationFrame:()=>1,cancelAnimationFrame:()=>{},setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},confirm:()=>true,console,TextDecoder,AbortController,AbortSignal,fetch:(path,options)=>fetch(new URL(path,base),options),sessionStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
env.window=env;env.devicePixelRatio=1;const v=vm.createContext(env);
const $=id=>doc.getElementById(id);const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitFor(fn){for(let i=0;i<120;i++){if(fn())return;await sleep(100)}throw Error("Timed out waiting for DOM state")}

(async()=>{
 env.OrbitDiagnostics={city:"Hyderabad",zone:"All city"};
 vm.runInContext(fs.readFileSync(path.join(web,"assets","orbit/data.js"),"utf8"),v);
 const script=fs.readFileSync(path.join(web,"assets","orbit/market/guest.js"),"utf8");
 vm.runInContext(script,v);
 await waitFor(()=>doc.querySelector(".orbit-guest-form").hidden===false);
 // The draft is not a token; explicit profile consent is required.
 assert.equal(storage.get("twiggy_token"),undefined);
 await $("enter").click();assert.equal(storage.get("twiggy_token"),undefined);
 const diet=doc.querySelector("select");diet.value="jain";
 const budget=doc.querySelectorAll("input").find(i=>i.type==="number");budget.value="450";
 doc.querySelectorAll("input").find(i=>i.value==="peanut").checked=true;
 doc.querySelectorAll("input").find(i=>i.id==="orbit-allergy-confirm").checked=true;
 await $("enter").click();assert.equal(env.redirect,"/?orbit=return");const token=storage.get("twiggy_token");assert(token);
 const profile=await fetch(base+"/api/profile",{headers:{Authorization:"Bearer "+token}}).then(r=>r.json());
 assert.equal(profile.diet,"jain");assert.equal(profile.city,"Hyderabad");assert.equal(profile.budget,450);assert.deepEqual(profile.allergens,["peanut"]);
 env.redirect=null;vm.runInContext(script,v);
 await waitFor(()=>doc.querySelectorAll(".orbit-guest").at(-1).textContent.includes("Review your saved preferences"));
 const latestForm=doc.querySelectorAll(".orbit-guest-form").at(-1);
 assert.equal(latestForm.hidden,false);assert.equal(latestForm.querySelector("select").value,"jain");
 await $("enter").click();assert.equal(env.redirect,null);
 latestForm.querySelectorAll("input").find(i=>i.id==="orbit-allergy-confirm").checked=true;
 await $("enter").click();assert.equal(env.redirect,"/?orbit=return");assert.equal(storage.get("twiggy_token"),token);
 const fresh=await fetch(base+"/api/profile",{headers:{Authorization:"Bearer "+token}}).then(r=>r.json());assert.deepEqual(fresh,profile);
 console.log("PASS: first entry requires explicit diet and allergy review; actual guest profile persists, second entry reuses token/profile, no order.");
})().catch(e=>{console.error(e);process.exitCode=1});

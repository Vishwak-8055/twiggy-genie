/* Minimal DOM/Canvas harness: exercises actual application handlers, not visual rendering. */
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict"), path=require("node:path");
const base=path.join(__dirname,"..");
const html=fs.readFileSync(path.join(base,"index.html"),"utf8");
const noop=()=>{};
class Node{
 constructor(tag="div"){this.tagName=tag;this.children=[];this.hidden=false;this.disabled=false;this.dataset={};this.style={setProperty(k,v){this[k]=v}};this.attributes={};this.cls=new Set;this.classList={toggle:(k,yes)=>yes?this.cls.add(k):this.cls.delete(k),contains:k=>this.cls.has(k)};this.events={};this.textContent="";this.value="";}
 set className(v){this.cls=new Set(v.split(" ").filter(Boolean))} get className(){return [...this.cls].join(" ")}
 append(...nodes){this.children.push(...nodes)} replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attributes[k]=v} removeAttribute(k){delete this.attributes[k]} addEventListener(k,v){this.events[k]=v}
 focus(){} getBoundingClientRect(){return {width:1440,height:900,top:0,bottom:900,left:0,right:1440}}
 getContext(k){if(k==="webgl")return null;return new Proxy({},{get:(o,k)=>o[k]||noop,set:(o,k,v)=>(o[k]=v,true)})}
 querySelectorAll(s){const found=[];for(const n of this.children){if(n.tagName===s||s[0]==="."&&n.cls.has(s.slice(1)))found.push(n);found.push(...n.querySelectorAll(s))}return found}
 querySelector(s){return this.querySelectorAll(s)[0]}
}
const ids={};for(const [,id] of html.matchAll(/id="([^"]+)"/g)){ids[id]=new Node();}for(const n of ["areas","portal"])ids[n].hidden=true;
const steps=[1,2,3].map(i=>{const n=new Node();n.dataset.step=String(i);return n});
const doc={getElementById:k=>ids[k],createElement:t=>new Node(t),querySelectorAll:s=>s==="[data-step]"?steps:[],addEventListener:noop,hidden:false};
let redirected=null,clock=0,nextFrame=null,profileScrolls=0;const stored={};
const sandbox={window:null,document:doc,console,matchMedia:()=>({matches:true,addEventListener:noop}),requestAnimationFrame:cb=>(nextFrame=cb,1),cancelAnimationFrame:()=>{nextFrame=null},ResizeObserver:class{observe(){}},Image:class{set src(v){this._src=v}},performance:{now:()=>clock},devicePixelRatio:1,innerHeight:900,navigator:{deviceMemory:8},setTimeout:()=>0,clearTimeout:noop,location:{protocol:"file:",pathname:"/preview.html",assign:x=>redirected=x,replace:x=>redirected=x},sessionStorage:{setItem:(k,v)=>stored[k]=v},scrollTo:noop,addEventListener:noop};
sandbox.window=sandbox;vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(base,"data.js"),"utf8"),sandbox);
vm.runInContext(fs.readFileSync(path.join(base,"app.js"),"utf8"),sandbox);
const data=sandbox.ORBIT_DATA, diag=sandbox.OrbitDiagnostics;
ids["ordering-profile"]=new Node("section");ids["ordering-profile"].scrollIntoView=()=>profileScrolls++;ids["ordering-profile-title"]=new Node("h3");
assert.equal(data.restaurants.length,120);assert.equal(data.dishes.length,3000);assert.equal(data.cities.length,6);
assert.equal(diag.stage,"india");assert.equal(ids.cities.children.length,6);assert.equal(ids.pins.children.length,6);assert.equal(diag.rendering,"flat-map");
let zones=0, cities=0;
for(let i=0;i<6;i++){
 ids.cities.children[i].onclick();assert.equal(diag.stage,"areas");assert.equal(diag.city,data.cities[i].name);assert.equal(ids.enter.disabled,true);
 const zoneNodes=[...ids.zones.children];
 for(const z of zoneNodes){
  const before=profileScrolls;z.onclick();assert.equal(profileScrolls,before+1);assert.equal(diag.zone,z.dataset.zone);assert.equal(ids.enter.disabled,false);
  ids.enter.onclick();assert.equal(diag.stage,"portal");assert(ids["selected-place"].textContent.includes(data.cities[i].name));
  const eligible=data.restaurants.filter(r=>r.city===diag.city&&r.is_open&&(diag.zone==="All city"||diag.zone===r.zone));
  const eligibleIds=new Set(eligible.map(r=>r.id));const expected=data.dishes.filter(d=>eligibleIds.has(d.restaurant_id)).length;
  assert(ids["local-stats"].textContent.includes(new Intl.NumberFormat("en-IN").format(expected)));
  ids["search-input"].value="zzzz-not-a-dish";ids["search-form"].events.submit({preventDefault:noop});assert.equal(ids["results"].children[0].className,"empty");
  ids["search-input"].value="";ids["search-form"].events.submit({preventDefault:noop});assert(ids["results"].children.length>0);
  ids["change-area"].onclick();assert.equal(diag.stage,"areas");zones++;
 }
 ids["back-cities"].onclick();assert.equal(diag.stage,"india");cities++;
}
ids.cities.children[3].onclick();ids.zones.children[0].onclick();ids.enter.onclick();
ids["open-genie"].onclick();assert.equal(redirected,null);assert.equal(Object.keys(stored).length,0);
sandbox.location.protocol="https:";sandbox.location.pathname="/assets/orbit/index.html";ids["open-genie"].onclick();assert.equal(redirected,"/?orbit=return");assert.equal(JSON.parse(stored.twiggy_orbit_selection).city,"Hyderabad");
ids.replay.onclick();assert.equal(diag.stage,"india");
// The installed path must bypass the standalone catalogue portal entirely.
ids.cities.children[3].onclick();ids.zones.children[0].onclick();redirected=null;ids.enter.onclick();assert.equal(redirected,"/?orbit=return");assert.notEqual(diag.stage,"portal");assert.equal(JSON.parse(stored.twiggy_orbit_selection).city,"Hyderabad");
sandbox.location.protocol="file:";sandbox.location.pathname="/preview.html";
console.log("PASS — direct integrated area-to-live-app transition");
console.log("PASS — six cities, "+zones+" populated zones, profile scroll on every zone, real catalogue counts, empty search, safe handoff, replay, reduced-motion path");

ids.replay.onclick();assert.equal(diag.stage,"india");
assert.equal(diag.stage,"india");assert.equal(nextFrame,null);
ids.cities.children[1].onclick();assert.equal(diag.stage,"areas");
ids.replay.onclick();assert.equal(diag.stage,"india");
console.log("PASS — instant India start and city selection, no globe requestAnimationFrame loop");

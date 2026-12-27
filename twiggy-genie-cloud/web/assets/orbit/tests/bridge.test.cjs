const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict'), path=require('node:path');
const BASE=path.join(__dirname,"..");
class Mock {
 constructor(tag="div"){this.tagName=tag;this.children=[];this.listeners={};this.value="";this.textContent="";this.hidden=false;this.disabled=false;this.open=false;this.attributes={};this.dataset={};this.className=""}
 append(...x){this.children.push(...x)}
 prepend(...x){this.children.unshift(...x)}
 after(x){this.sibling=x}
 addEventListener(n,cb){(this.listeners[n]??=[]).push(cb)}
 setAttribute(k,v){this.attributes[k]=v}
 removeAttribute(k){delete this.attributes[k];if(k==="data-orbit-city")delete this.dataset.orbitCity}
 closest(){return null}
 fire(n,e={}){for(const f of this.listeners[n]||[])f(e)}
}
function scenario({profile=null,token="",items=[],pending=null,pathname="/",search="",hash="",storageBlocked=false,seen=false,confirm=true}={}){
 const keys=["auth-dialog","auth-form","profile-fields","city","lat","lng","address","message","location","diet","budget"];
 const elements=Object.fromEntries(keys.map(x=>[x,new Mock()]));
 const topbar=new Mock(),headright=new Mock(),doc=new Mock(),store=new Map(),replaced=[];
 const state={profile,token,cart:{items},busy:false,preview:false,authMode:"demo"};
 if(pending)store.set("twiggy_orbit_selection",JSON.stringify(pending));if(seen)store.set("twiggy_orbit_seen_v1","1");
 const loc={pathname,search,hash,replace:x=>replaced.push(x)};
 const storage={getItem(k){if(storageBlocked)throw Error("blocked");return store.get(k)||null},setItem(k,v){if(storageBlocked)throw Error("blocked");store.set(k,v)},removeItem:k=>store.delete(k)};
 const context={state,location:loc,sessionStorage:storage,history:{replaceState:()=>{}},openAuth:mode=>{state.authMode=mode;elements["auth-dialog"].open=true;if(profile){elements.diet.value=profile.diet;elements.budget.value=String(profile.budget)}},document:{documentElement:new Mock("html"),getElementById:id=>elements[id],querySelector:s=>s===".topbar"?topbar:s===".headright"?headright:null,createElement:t=>new Mock(t),addEventListener:doc.addEventListener.bind(doc)},window:{confirm:()=>confirm},console};
 vm.createContext(context);
 return {context,state,store,replaced,elements,topbar,headright,doc,run:file=>vm.runInContext(fs.readFileSync(path.join(BASE,file),"utf8"),context)};
}
function request(city="Hyderabad",zone="East",draft="biryani"){return {city,zone,source:"orbit",createdAt:Date.now(),draft}}
for(const [options,expected] of [[{},true],[{seen:true},false],[{hash:"#join=abc"},false],[{search:"?orbit=return"},false],[{storageBlocked:true},false],[{pathname:"/mcp"},false],[{pending:request()},false]]){
 let s=scenario(options);s.run("entry.js");assert.equal(s.replaced.length>0,expected);if(expected)assert.equal(s.replaced[0],"/assets/orbit/index.html");
}
const original={city:"Mumbai",lat:19.1,lng:72.8,address:"Original address",diet:"jain",allergens:["peanut"],budget:420};
let s=scenario({profile:original,token:"test",items:[{dish_id:"x"}],pending:request(),confirm:false});s.run("bridge.js");
assert.equal(s.topbar.sibling.hidden,false);assert.equal(s.context.document.documentElement.dataset.orbitCity,"hyderabad");
const buttons=s.topbar.sibling.children[1].children;
assert.equal(s.elements.city.value,"");buttons[0].fire("click");
assert.equal(s.state.authMode,"profile");assert.equal(s.elements.city.value,"Hyderabad");assert.equal(s.elements.lat.value,"17.3666");assert.equal(s.elements.lng.value,"78.54426");
assert.equal(s.elements.address.value,"");assert.equal(s.elements.diet.value,"jain");assert.equal(s.elements.budget.value,"420");
assert.deepEqual(s.state.profile,original);assert.equal(s.state.cart.items.length,1);
let prevented=false,stopped=false;s.elements["auth-form"].fire("submit",{preventDefault:()=>prevented=true,stopImmediatePropagation:()=>stopped=true});assert(prevented&&stopped);assert(s.store.has("twiggy_orbit_selection"));
s.state.profile={...original,city:"Hyderabad",lat:17.3666,lng:78.54426,address:null};s.state.cart={items:[]};s.doc.fire("twiggy:cart");
assert.equal(s.topbar.sibling.hidden,true);assert(!s.store.has("twiggy_orbit_selection"));assert.equal(s.elements.location.textContent,"Hyderabad · East");assert.equal(s.elements.message.value,"biryani");
s=scenario({pending:request("Delhi","All city")});s.run("bridge.js");s.topbar.sibling.children[1].children[0].fire("click");assert.equal(s.state.authMode,"demo");assert.equal(s.elements.city.value,"Delhi");assert.equal(s.elements.lat.value,"");assert.equal(s.elements.lng.value,"");
s=scenario({profile:original,token:"test",items:[{dish_id:"x"}],pending:request()});s.run("bridge.js");s.topbar.sibling.children[1].children[1].fire("click");assert.equal(s.topbar.sibling.hidden,true);assert.equal(s.state.cart.items.length,1);assert.deepEqual(s.state.profile,original);
for(const p of [request("Unknown","East"),request("Hyderabad","Central"),{...request(),createdAt:Date.now()-86400001},request("__proto__","East")]){s=scenario({pending:p});s.run("bridge.js");assert.equal(s.topbar.sibling.hidden,true);assert(!s.store.has("twiggy_orbit_selection"))}
s=scenario({token:"loading",pending:request()});s.run("bridge.js");assert(s.topbar.sibling.children[1].children[0].disabled);s.state.profile=original;s.doc.fire("twiggy:cart");assert(!s.topbar.sibling.children[1].children[0].disabled);
console.log("PASS: entry routing, deep links, storage failure, authenticated/anonymous handoff, legitimate zone coordinates, no direct mutation, cart consent cancellation, draft, invalid/expired selection, profile loading.");

s=scenario({profile:original,token:"test",pending:request(),search:"?orbit=return"});s.run("entry.js");assert.equal(s.context.document.documentElement.dataset.orbitCity,"hyderabad");s.run("bridge.js");s.topbar.sibling.children[1].children[1].fire("click");assert.equal(s.context.document.documentElement.dataset.orbitCity,"mumbai");console.log("PASS: city image continuity and authenticated city restoration when selection is declined.");

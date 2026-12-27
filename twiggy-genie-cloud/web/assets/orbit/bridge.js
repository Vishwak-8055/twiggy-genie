/* ORBIT location handoff: calls no commerce API and never submits the form. */
(()=>{
"use strict";
const ZONES = {"Mumbai":{"All city":null,"Central":[19.08758,72.87173],"East":[19.0656,72.93936],"North":[19.11239,72.8613],"South":[19.02101,72.8771],"West":[19.07607,72.81547]},"Delhi":{"All city":null,"Central":[28.60249,77.21502],"East":[28.62017,77.26369],"North":[28.66577,77.22015],"South":[28.56571,77.21159],"West":[28.62884,77.14807]},"Bengaluru":{"All city":null,"Central":[12.98349,77.57642],"East":[12.95018,77.64223],"North":[13.02711,77.60882],"South":[12.91819,77.5923],"West":[12.97631,77.52818]},"Hyderabad":{"All city":null,"East":[17.3666,78.54426],"North":[17.44636,78.46965],"South":[17.32961,78.46502],"West":[17.37715,78.43456]},"Chennai":{"All city":null,"Central":[13.08627,80.26472],"East":[13.09699,80.33714],"North":[13.15672,80.31178],"South":[13.02832,80.2514],"West":[13.11162,80.21958]},"Pune":{"All city":null,"Central":[18.51938,73.85371],"East":[18.50801,73.92312],"North":[18.58621,73.84868],"South":[18.47464,73.8399],"West":[18.51665,73.80566]}};

const KEY="twiggy_orbit_selection", SEEN="twiggy_orbit_seen_v1", APPLIED="twiggy_orbit_location_v1";
const $=id=>document.getElementById(id);
const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e};
const read=k=>{try{return JSON.parse(sessionStorage.getItem(k)||"null")}catch{return null}};
const write=(k,v)=>{try{sessionStorage.setItem(k,JSON.stringify(v))}catch{}};
const remove=k=>{try{sessionStorage.removeItem(k)}catch{}};
const valid=(x,requireFresh=true)=>{
 if(!x||typeof x!=="object"||x.source!=="orbit"||typeof x.city!=="string"||typeof x.zone!=="string")return null;
 if(!Object.prototype.hasOwnProperty.call(ZONES,x.city)||!Object.prototype.hasOwnProperty.call(ZONES[x.city],x.zone))return null;
 if(requireFresh&&(!Number.isFinite(x.createdAt)||x.createdAt>Date.now()+60000||Date.now()-x.createdAt>86400000))return null;
 return {city:x.city,zone:x.zone,source:"orbit",createdAt:Number.isFinite(x.createdAt)?x.createdAt:Date.now(),draft:typeof x.draft==="string"?x.draft.trim().slice(0,100):""};
};
if(typeof state==="undefined"||state.preview||typeof openAuth!=="function")return;
const header=document.querySelector(".topbar"),headright=document.querySelector(".headright");
if(!header||!$("auth-dialog")||!$("auth-form")||!$("profile-fields")||!$("city")||!$("lat")||!$("lng")||!$("address"))return;
try{if(location.search==="?orbit=return"&&!location.hash){sessionStorage.setItem(SEEN,"1");history.replaceState(null,"",location.pathname)}}catch{}
const openOrbit=make("a","◎ Change location","orbit-launch");openOrbit.href="/assets/orbit/index.html";openOrbit.setAttribute("aria-label","Choose a new destination using Orbit");
(headright||header).append(openOrbit);
let pending=valid(read(KEY)),applied=valid(read(APPLIED),false),openedForSelection=false;
if(!pending)remove(KEY);
const coords=x=>ZONES[x.city][x.zone];
const label=x=>x.zone==="All city"?x.city+" · Whole city":x.city+" · "+x.zone;
const matches=(p,x)=>{
 if(!p||!x||p.city!==x.city)return false;
 const c=coords(x);
 return c===null?p.lat==null&&p.lng==null:typeof p.lat==="number"&&typeof p.lng==="number"&&Math.abs(p.lat-c[0])<0.000001&&Math.abs(p.lng-c[1])<0.000001;
};
const banner=make("section",null,"orbit-bridge");banner.id="orbit-location-banner";banner.setAttribute("aria-label","Selected Orbit destination");banner.hidden=true;
const copy=make("div"),tag=make("div","DESTINATION SELECTED","orbit-kicker"),title=make("strong"),description=make("p");
copy.append(tag,title,description);
const buttons=make("div",null,"orbit-bridge-actions"),use=make("button","Review destination","orbit-use"),keep=make("button","Keep current location","orbit-keep"),change=make("a","Change destination","orbit-link");
use.type=keep.type="button";change.href="/assets/orbit/index.html";buttons.append(use,keep,change);banner.append(copy,buttons);(document.querySelector(".welcome")||header).after(banner);
const note=make("p",null,"orbit-form-note");note.hidden=true;$("profile-fields").prepend(note);
function setDraft(x){const m=$("message");if(x?.draft&&m&&!m.value.trim())m.value=x.draft}
function refresh(){
 // Only the validated pending destination or the authenticated profile drives the city artwork.
 const city=pending?.city||state.profile?.city;
 if(document.documentElement){
  if(city&&Object.prototype.hasOwnProperty.call(ZONES,city))document.documentElement.dataset.orbitCity=city.toLowerCase();
  else document.documentElement.removeAttribute("data-orbit-city");
 }

 if(pending&&matches(state.profile,pending)){
  applied={...pending,draft:""};write(APPLIED,applied);setDraft(pending);pending=null;remove(KEY);openedForSelection=false;note.hidden=true;
 }
 banner.hidden=!pending;
 if(pending){
  title.textContent=label(pending);
  const loading=!!state.token&&!state.profile;
  use.disabled=loading||!!state.busy;
  use.textContent=loading?"Loading your saved profile…":state.profile?"Review destination":"Continue with this location";
  const c=coords(pending),suffix=c?"Approximate area centre for simulated delivery estimates, not a verified address.":"Uses the city centre for simulated delivery estimates.";
  const count=state.cart?.items?.length||0;
  description.textContent=suffix+(count?" Saving a changed profile will clear your existing cart for safety.":" Your saved diet, allergies and budget are not changed automatically.");
 }
 if(applied&&matches(state.profile,applied)&&$("location"))$("location").textContent=label(applied);
}
use.addEventListener("click",()=>{
 if(!pending||state.busy||(state.token&&!state.profile))return;
 // The existing profile form pre-fills the authenticated user's dietary preferences.
 openAuth(state.token?"profile":"demo");
 if(!$("auth-dialog").open)return;
 const c=coords(pending);
 $("city").value=pending.city;
 $("lat").value=c===null?"":String(c[0]);
 $("lng").value=c===null?"":String(c[1]);
 // Do not retain an address that might be in a different city or be misleadingly paired with approximate coordinates.
 $("address").value="";
 const details=$("lat").closest?.("details");if(details)details.open=true;
 note.textContent="Selected "+label(pending)+". "+(c?"Coordinates are an approximate centre derived from the challenge catalogue, not your actual address. ":"City-centre ETA will be used. ")+"You can edit the address or coordinates before saving. Your diet, allergens and budget remain as shown."+(state.token?" Saving a changed profile clears the current cart and request context.":"");
 note.hidden=false;openedForSelection=true;
});
keep.addEventListener("click",()=>{setDraft(pending);pending=null;remove(KEY);openedForSelection=false;note.hidden=true;refresh()});
$("auth-dialog").addEventListener("close",()=>{openedForSelection=false;note.hidden=true});
$("auth-form").addEventListener("submit",e=>{
 if(!openedForSelection||!pending)return;
 if(state.busy){e.preventDefault();e.stopImmediatePropagation();return}
 if(state.authMode==="profile"&&state.cart?.items?.length){
   if(!window.confirm("Saving this location will clear your current cart and request context for safety. Your past orders are retained. Continue only if you want to save the changed profile.")){e.preventDefault();e.stopImmediatePropagation()}
 }
},true);
document.addEventListener("twiggy:cart",refresh);document.addEventListener("twiggy:busy",refresh);
refresh();
})();

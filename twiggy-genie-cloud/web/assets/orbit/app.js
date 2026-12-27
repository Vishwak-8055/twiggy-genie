(()=>{
"use strict";
const $=id=>document.getElementById(id), data=window.ORBIT_DATA, root=$("orbit");let canvas=$("earth");
const TAU=Math.PI*2, R=Math.PI/180;
const asset=name=>window.ORBIT_ASSETS?.[name]||"assets/"+name;
const cityKey=name=>name.toLowerCase();
const format=n=>new Intl.NumberFormat("en-IN").format(n);
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
let reduce=reduced.matches, stage="india", selectedCity=null, selectedZone=null, active=false, noticeTimer=0;
const rendererMode="flat-map";let loadedHigh=false;
const restaurantMap=new Map(data.restaurants.map(r=>[r.id,r])), dishesByRestaurant=new Map();
for(const dish of data.dishes){if(!dishesByRestaurant.has(dish.restaurant_id))dishesByRestaurant.set(dish.restaurant_id,[]);dishesByRestaurant.get(dish.restaurant_id).push(dish)}
const zoneOrder=["Central","North","East","South","West"];
const pins=new Map(), cityButtons=new Map();
const offset={Mumbai:[-79,-25],Pune:[17,-2],Delhi:[15,-15],Hyderabad:[17,-23],Bengaluru:[-90,4],Chennai:[16,4]};
const mobileOffset={Mumbai:[-60,-23],Pune:[12,-4],Delhi:[12,-14],Hyderabad:[13,-20],Bengaluru:[-71,0],Chennai:[12,11]};
const titleCase=s=>s[0].toUpperCase()+s.slice(1);
function el(t,cls,txt){const x=document.createElement(t);if(cls)x.className=cls;if(txt!==undefined)x.textContent=txt;return x}
function imageFor(city){return asset("city-"+cityKey(city)+".jpg")}
function thumbnailFor(city){return asset("city-"+cityKey(city)+"-thumb.jpg")}
function setMessage(msg){$("notice").textContent=msg;$("notice").hidden=false;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$("notice").hidden=true,5500)}
function setMotion(value){reduce=value;root.classList.toggle("motion-off",value)}
setMotion(reduce);reduced.addEventListener?.("change",e=>setMotion(e.matches));
// Equirectangular India-region imagery, calibrated to geographic coordinates.
// The map is illustrative satellite imagery, not a street or legal boundary map.
const bounds={west:66,east:99,north:37,south:6};
let mapImage=null,mapReady=false,mapRegional=false,mapTier=0,mapRequested=0;
function resizeMap(){
 if(stage!=="india")return;
 const box=$("india-map"),rect=box.getBoundingClientRect(),w=Math.max(1,Math.round(rect.width)),h=Math.max(1,Math.round(rect.height));
 const dpr=Math.min(Math.max(devicePixelRatio||1,2),4,Math.sqrt(12000000/(w*h)));
 canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
 const ctx=canvas.getContext("2d");if(ctx){ctx.setTransform(dpr,0,0,dpr,0,0);ctx.fillStyle="#071320";ctx.fillRect(0,0,w,h);
 if(mapReady){const iw=mapImage.naturalWidth,ih=mapImage.naturalHeight;ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality="high";ctx.filter="none";if(mapRegional)ctx.drawImage(mapImage,0,0,iw,ih,0,0,w,h);else ctx.drawImage(mapImage,(bounds.west+180)/360*iw,(90-bounds.north)/180*ih,(bounds.east-bounds.west)/360*iw,(bounds.north-bounds.south)/180*ih,0,0,w,h);ctx.filter="none";}}
 for(const city of data.cities){const p=pins.get(city.name);if(!p)continue;p.style.left=((city.lng-bounds.west)/(bounds.east-bounds.west)*100)+"%";p.style.top=((bounds.north-city.lat)/(bounds.north-bounds.south)*100)+"%";const o=(w<520?mobileOffset:offset)[city.name];p.style.setProperty("--px",o[0]+"px");p.style.setProperty("--py",o[1]+"px");p.hidden=false}
}
function loadDay(name,high=false){
 const candidate=new Image();candidate.decoding="async";
 candidate.onload=()=>{if(mapReady&&mapTier>candidate.naturalWidth)return;mapImage=candidate;mapReady=true;mapRegional=false;mapTier=candidate.naturalWidth;loadedHigh=high&&mapTier>=8192;$("render-status").textContent="NASA daytime imagery · "+mapTier.toLocaleString("en-IN")+" px global source";resizeMap()};
 candidate.onerror=()=>{if(!mapReady&&!high){$("render-status").textContent="Satellite image unavailable · City list ready";resizeMap()}};
 candidate.src=asset(name);
}
loadDay("earth-day-medium.jpg");loadDay("earth-day.jpg",true);
function show(next,{focus=true}={}){
 stage=next;root.dataset.stage=stage;
 for(const name of ["india","areas","portal"])$(name).hidden=name!==stage;
 const step={india:1,areas:2,portal:3}[stage];
 document.querySelectorAll("[data-step]").forEach(e=>{const n=Number(e.dataset.step);e.classList.toggle("current",n===step);e.classList.toggle("done",n<step);if(n===step)e.setAttribute("aria-current","step");else e.removeAttribute("aria-current")});
 $("location-text").textContent=stage==="india"?"India · 6 cities":stage==="areas"?selectedCity.name+" · India":selectedCity.name+" · "+selectedZone;
 if(focus){const heading=$({india:"india-title",areas:"area-title",portal:"portal-title"}[next]);heading.tabIndex=-1;heading.focus({preventScroll:true});window.scrollTo({top:0,behavior:"auto"})}
 if(stage==="india")resizeMap();if(stage==="areas")drawZoneMap();
}
function reset(){active=false;selectedCity=null;selectedZone=null;for(const b of [...cityButtons.values(),...pins.values()])b.disabled=false;show("india")}
$("home").addEventListener("click",e=>{e.preventDefault();reset()});
const ro=new ResizeObserver(resizeMap);ro.observe($("india-map"));window.addEventListener("resize",resizeMap,{passive:true});
for(const c of data.cities){
 const restaurants=data.restaurants.filter(r=>r.city===c.name), open=restaurants.filter(r=>r.is_open).length;
 const b=el("button","city-button");b.type="button";const mini=el("span","city-mini");mini.style.backgroundImage='url("'+thumbnailFor(c.name)+'")';const text=el("span");text.append(el("strong","",c.name),el("small","",open+" open · "+restaurants.length+" restaurants"));b.append(mini,text,el("span","","↗"));b.onclick=()=>chooseCity(c);$("cities").append(b);cityButtons.set(c.name,b);
 const p=el("button","map-pin");p.type="button";p.setAttribute("aria-label","Explore "+c.name);p.append(el("span","pin-core"),el("span","pin-label",c.name));p.onclick=()=>chooseCity(c);$("pins").append(p);pins.set(c.name,p)
}
function chooseCity(c){
 if(active)return;
 // Low-priority same-origin prefetch reduces the navigation gap without running the app or touching profile/cart.
 if(isIntegrated()&&document.head&&!document.getElementById("orbit-prefetch")){const link=document.createElement("link");link.id="orbit-prefetch";link.rel="prefetch";link.href="/?orbit=return";document.head.append(link)}active=true;for(const b of [...cityButtons.values(),...pins.values()])b.disabled=true;selectedCity=c;selectedZone=null;
 $("cityscape").style.backgroundImage='url("'+imageFor(c.name)+'")';
 $("location-text").textContent="Approaching "+c.name;
 active=false;for(const b of [...cityButtons.values(),...pins.values()])b.disabled=false;renderAreas();show("areas")
}
function getZoneRestaurants(zone=selectedZone){return data.restaurants.filter(r=>r.city===selectedCity?.name&&(zone==="All city"||r.zone===zone))}
function zoneLabel(z){return z==="All city"?"All "+selectedCity.name:z+" "+selectedCity.name}
function renderAreas(){
 $("area-title").textContent=selectedCity.name;$("area-count").textContent=data.restaurants.filter(r=>r.city===selectedCity.name).length+" restaurants";
 const zones=$("zones");zones.replaceChildren();
 for(const z of ["All city",...zoneOrder]){const rs=getZoneRestaurants(z);if(!rs.length)continue;const b=el("button","zone");b.type="button";b.dataset.zone=z;b.setAttribute("aria-pressed",String(z===selectedZone));b.classList.toggle("active",z===selectedZone);const t=el("span");t.append(el("strong","",z==="All city"?"Whole city":z),el("small","",rs.filter(r=>r.is_open).length+" open · "+rs.length+" total"));const check=el("span","zone-select",z===selectedZone?"✓":"");b.append(t,check);b.onclick=()=>{selectedZone=z;for(const button of zones.querySelectorAll("button")){const yes=button.dataset.zone===z;button.classList.toggle("active",yes);button.setAttribute("aria-pressed",String(yes));button.querySelector(".zone-select").textContent=yes?"✓":""}$("enter").disabled=false;drawZoneMap();const profile=$("ordering-profile");if(profile){$("ordering-profile-title")?.focus({preventScroll:true});profile.scrollIntoView({block:"start",behavior:reduce?"auto":"smooth"})}};zones.append(b)}
 $("enter").disabled=!selectedZone;drawZoneMap()
}
function drawZoneMap(){
 if(!selectedCity)return;const c=$("zone-map"),ctx=c.getContext("2d");if(!ctx)return;
 const w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.fillStyle="#081624";ctx.fillRect(0,0,w,h);
 const cx=w*.5,cy=h*.53, rs=data.restaurants.filter(r=>r.city===selectedCity.name);
 const diff=r=>[(r.lng-selectedCity.lng)*111*Math.cos(selectedCity.lat*R),(r.lat-selectedCity.lat)*111];
 const max=Math.max(6,...rs.flatMap(r=>diff(r).map(Math.abs))), s=Math.min(w,h)*.39/max;
 ctx.strokeStyle="#25394b";ctx.lineWidth=1;for(let x=cx%32;x<w;x+=32){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke()}for(let y=cy%32;y<h;y+=32){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke()}
 ctx.strokeStyle="#7597b64b";ctx.setLineDash([5,6]);for(const a of [3,8,15]){ctx.beginPath();ctx.arc(cx,cy,a*s,0,TAU);ctx.stroke()}ctx.setLineDash([]);
 ctx.strokeStyle="#91a5be64";for(const a of [-Math.PI/4,Math.PI/4]){ctx.beginPath();ctx.moveTo(cx-Math.cos(a)*w,cy-Math.sin(a)*w);ctx.lineTo(cx+Math.cos(a)*w,cy+Math.sin(a)*w);ctx.stroke()}
 for(const r of rs){const [x,y]=diff(r), px=cx+x*s,py=cy-y*s, highlighted=(!selectedZone||selectedZone==="All city"||selectedZone===r.zone);if(highlighted&&r.is_open){ctx.shadowColor="#ff9c60";ctx.shadowBlur=14;}else ctx.shadowBlur=0;ctx.fillStyle=highlighted?(r.is_open?"#ffb77e":"#91a2b5"):"#3b4d63";ctx.beginPath();ctx.arc(px,py,highlighted?5.3:3.6,0,TAU);ctx.fill();ctx.shadowBlur=0}
 ctx.fillStyle="#cbd6e3";ctx.fillRect(cx-1,cy-7,2,14);ctx.fillRect(cx-7,cy-1,14,2);ctx.font="12px system-ui";ctx.fillStyle="#92a8c0";ctx.fillText("CITY CENTRE",cx+10,cy-10);ctx.fillStyle="#aebdcb";ctx.fillText("● Open",20,h-16);ctx.fillText("● Closed",90,h-16);
 const open=getZoneRestaurants(selectedZone||"All city").filter(r=>r.is_open).length;c.setAttribute("aria-label",selectedCity.name+" catalogue restaurant positions; "+open+" open in selected zone");
}
$("back-cities").onclick=()=>{active=false;selectedZone=null;show("india")};
$("enter").onclick=()=>{if(!selectedZone)return;if(isIntegrated()){safeHandoff();return}renderPortal();show("portal")};$("change-area").onclick=()=>{renderAreas();show("areas")};$("replay").onclick=reset;
function candidateDishes(query=""){
 const rs=getZoneRestaurants(), allowed=new Set(rs.filter(r=>r.is_open).map(r=>r.id));
 const q=query.toLowerCase().trim().split(/\s+/).filter(Boolean);
 return [...allowed].flatMap(id=>dishesByRestaurant.get(id)||[]).filter(d=>{const r=restaurantMap.get(d.restaurant_id);return q.every(word=>(d.name+" "+r.name+" "+r.cuisine).toLowerCase().includes(word))}).sort((a,b)=>b.rating-a.rating||a.price-b.price||a.name.localeCompare(b.name))
}
function renderResults(query=""){
 const list=$("results");list.replaceChildren();const all=candidateDishes(query), used=new Set();
 $("result-title").textContent=query?"Catalogue matches":"Around your area";
 $("local-stats").textContent=query?format(all.length)+" open-catalogue matches":getZoneRestaurants().filter(r=>r.is_open).length+" open restaurants · "+format(all.length)+" listed dishes";
 for(const d of all){if(used.size>=5)break;if(used.has(d.name))continue;used.add(d.name);const r=restaurantMap.get(d.restaurant_id);const box=el("article","result"),copy=el("div");copy.append(el("strong","",d.name),el("small","",r.name+" · "+r.cuisine+" · "+({"veg":"Vegetarian","nonveg":"Non-vegetarian","eggetarian":"Egg","egg":"Egg"}[d.veg_type]||d.veg_type)));const price=el("span","result-price","₹"+format(d.price));price.append(el("small","","★ "+Number(d.rating).toFixed(1)));box.append(copy,price);list.append(box)}
 if(!list.children.length)list.append(el("p","empty","No open catalogue matches in this zone. Try another dish or change the area."));
}
const isIntegrated=()=>/^https?:$/.test(location.protocol)&&/\/assets\/orbit\/(?:index\.html)?$/.test(location.pathname);
const skipGenie=$("skip-genie");
if(isIntegrated()){
 skipGenie.hidden=false;
 skipGenie.addEventListener("click",e=>{
   e.preventDefault();
   try{sessionStorage.setItem("twiggy_orbit_seen_v1","1");sessionStorage.removeItem("twiggy_orbit_selection")}catch{}
   location.replace("/?orbit=return");
 });
}
function safeHandoff(){
 if(root.dataset.stage==="arriving")return;
 // Selection is a suggestion only. No token access, profile mutation, cart update or order placement.
 if(isIntegrated()){
   try{
     sessionStorage.setItem("twiggy_orbit_seen_v1","1");
     sessionStorage.setItem("twiggy_orbit_selection",JSON.stringify({city:selectedCity.name,zone:selectedZone,source:"orbit",createdAt:Date.now(),draft:stage==="portal"?$("search-input").value.trim().slice(0,100):""}));
   }catch{setMessage("Location could not be carried in this browser. You can still choose it in Genie's profile.");}
   root.dataset.stage="arriving";$("enter").disabled=true;$("enter").textContent="Entering Genie…";
   // Same-origin document transition; no intermediate imitation of the live storefront.
   if(reduce)location.replace("/?orbit=return");else setTimeout(()=>location.replace("/?orbit=return"),260);return;
 }
 setMessage("Install this module under web/assets/orbit to open the live application.");
}
function renderPortal(){
 $("selected-place").textContent=zoneLabel(selectedZone);$("search-input").value="";renderResults();
 const suggestionList=$("suggestions");suggestionList.replaceChildren();const words=["biryani","dosa","paneer","pizza","noodles","idli","chaat"].filter(x=>candidateDishes(x).length).slice(0,4);for(const word of words){const b=el("button","suggestion",titleCase(word));b.type="button";b.onclick=()=>{$("search-input").value=word;renderResults(word)};suggestionList.append(b)}
 const integrated=/^https?:$/.test(location.protocol)&&/\/assets\/orbit\/(?:index\.html)?$/.test(location.pathname);
 $("open-genie").textContent=integrated?"Open live Genie ↗":"Live Genie connection ↗";
 $("handoff-note").textContent=integrated?"Continue to the working Genie. Review the selected area before applying it to your existing profile; your current cart is never changed automatically.":"Standalone entrance preview. Install alongside your existing app to enable the live handoff.";
}
$("search-form").addEventListener("submit",e=>{e.preventDefault();renderResults($("search-input").value.trim())});$("open-genie").onclick=safeHandoff;
show("india",{focus:false});
// Read-only diagnostics are useful for browser certification, not for application state mutation.
window.OrbitDiagnostics=Object.freeze({get stage(){return stage},get rendering(){return rendererMode},get highResolution(){return loadedHigh},get regionResolution(){return mapRegional?mapTier:0},get city(){return selectedCity?.name||null},get zone(){return selectedZone},get dataCount(){return {restaurants:data.restaurants.length,dishes:data.dishes.length,cities:data.cities.length}}});
})();

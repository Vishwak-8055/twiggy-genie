/* Three distinct ways to order. All commerce mutations are delegated to the existing live MCP-backed client. */
(()=>{
"use strict";
if(typeof state==="undefined"||state.preview||!window.ORBIT_DATA||!window.TrinityPhotos)return;
const home=$("home"),primary=document.querySelector(".nova-primary"),welcome=document.querySelector(".welcome");
if(!home||!primary||!welcome)return;
const data=window.ORBIT_DATA,photos=window.TrinityPhotos;
const make=(tag,text,cls)=>node(tag,text,cls);
const button=(label,cls,fn)=>{const b=make("button",label,cls);b.type="button";b.onclick=fn;return b};
const text=(x)=>String(x??"");
const money=fmt;
const dietName={veg:"Vegetarian",egg:"Egg",nonveg:"Non-vegetarian"};
const nameBase=photos.base;
const variants=n=>n.match(/\((Regular|Large|Special|Combo)\)$/)?.[1]||"Standard";
let mode="genie", scope="city", currentId=null, requestSeq=0, menuData=null, profileKey="", filter="", menuQuery="", eligibleOnly=false;
const navBar=make("nav",undefined,"trinity-nav");navBar.setAttribute("aria-label","Ways to order");
const tabs={};
for(const [key,symbol,label,sub] of [["genie","✦","Ask Genie","Talk naturally"],["restaurants","▤","Restaurants","Explore complete menus"],["marketplace","▦","Marketplace","Search & compare dishes"]]){
 const b=button("", "trinity-tab",()=>activate(key));b.dataset.mode=key;b.append(make("span",symbol,"tn-icon"));const c=make("span");c.append(make("strong",label),make("small",sub));b.append(c);tabs[key]=b;navBar.append(b);
}
welcome.parentElement.insertBefore(navBar,welcome);
const panel=make("section",undefined,"trinity-restaurants");panel.id="trinity-restaurants";panel.setAttribute("aria-label","Restaurant directory and menus");primary.insertBefore(panel,$("catalog-market"));
const strip=make("div",undefined,"trinity-profile");strip.setAttribute("role","status");welcome.after(strip);
function destination(){
 try{const v=JSON.parse(sessionStorage.getItem("twiggy_orbit_location_v1")||"null");if(!v||v.city!==state.profile?.city)return null;
  const rs=data.restaurants.filter(r=>r.city===v.city&&r.zone===v.zone);
  if(v.zone==="All city")return state.profile.lat===null&&state.profile.lng===null?v:null;
  if(!rs.length)return null;
  const avg=k=>Number((rs.reduce((n,r)=>n+r[k],0)/rs.length).toFixed(5));
  return Math.abs(state.profile.lat-avg("lat"))<1e-6&&Math.abs(state.profile.lng-avg("lng"))<1e-6?v:null;
 }catch{return null}
}
function updateProfile(){
 const p=state.profile;strip.replaceChildren();
 if(!p){strip.append(make("span",state.token?"Connecting to your saved profile…":"Choose your profile once to order."),button("Set up / sign in","ghost",()=>openAuth("demo")));return}
 const place=destination();const diet={veg:"Vegetarian",jain:"Jain",eggetarian:"Eggetarian",nonveg:"All diets"}[p.diet];
 for(const [icon,label] of [["⌖",p.city+(place&&place.zone!=="All city"?" · "+place.zone:"")],["◉",diet],["₹",money(p.budget)+" budget"],["⊙",p.allergens.length?"Avoid "+p.allergens.join(", ").replaceAll("_"," "):"No listed exclusions selected"]]){
  const pill=make("span",undefined,"trinity-profile-pill");pill.append(make("b",icon),make("span",label));strip.append(pill)
 }
 strip.append(button("Edit preferences","ghost",()=>openAuth("profile")));
}
function activate(key,scroll=true){
 if(!tabs[key])return;
 mode=key;home.dataset.experience=key;document.dispatchEvent(new CustomEvent("twiggy:experience",{detail:key}));
 for(const [id,b] of Object.entries(tabs)){b.classList.toggle("active",id===key);b.setAttribute("aria-pressed",String(id===key))}
 if(key==="restaurants"){if(currentId&&menuData)renderMenu();else renderDirectory();}
 if(key==="marketplace")document.dispatchEvent(new CustomEvent("twiggy:market-open",{detail:true}));
 if(scroll)navBar.scrollIntoView({block:"start",behavior:"auto"});
 if(key==="genie"&&scroll)$("message").focus({preventScroll:true});
}
function representative(r){return data.dishes.find(d=>d.restaurant_id===r.id)||null}
function image(name,cls){return photos.image(name,cls)}
function heading(kicker,title,desc){const h=make("header",undefined,"trinity-heading");h.append(make("small",kicker),make("h2",title),make("p",desc));return h}
function renderDirectory(){
 currentId=null;menuData=null;panel.replaceChildren();
 if(!state.profile){panel.append(heading("RESTAURANTS","Your local tables","Connect your ordering profile to see the catalogue in your city."),button("Continue / sign in","primary",()=>openAuth("demo")));return}
 const p=state.profile, dest=destination(), city=data.restaurants.filter(r=>r.city===p.city);
 if(!dest||dest.zone==="All city")scope="city";
 const hero=heading("RESTAURANT DIRECTORY",p.city+" / Find your next table","Explore every supplied restaurant in your city. Ratings and locations are from the competition catalogue; food imagery illustrates its menus.");
 panel.append(hero);
 const tools=make("div",undefined,"trinity-controls");
 const search=make("input");search.type="search";search.placeholder="Search restaurants or cuisines";search.value=filter;search.setAttribute("aria-label","Filter restaurants");
 const scopes=make("div",undefined,"trinity-scope");
 for(const [v,label] of [["city","All city"],["zone",dest?.zone&&dest.zone!=="All city"?dest.zone+" area":"Selected area"]]){
  if(v==="zone"&&(!dest||dest.zone==="All city"))continue;
  const b=button(label,"ghost",()=>{scope=v;renderDirectory()});b.setAttribute("aria-pressed",String(scope===v));scopes.append(b)
 }
 const sort=make("select");sort.setAttribute("aria-label","Restaurant sort order");
 for(const [v,label] of [["distance","Nearest"],["rating","Top rated"],["name","Name A–Z"],["open","Open first"]]){const o=make("option",label);o.value=v;sort.append(o)}
 tools.append(search,scopes,sort);panel.append(tools);
 const count=make("p",undefined,"trinity-count"),list=make("div",undefined,"trinity-restaurant-grid");panel.append(count,list);
 const dist=r=>{const c=data.cities.find(c=>c.name===p.city);const lat=p.lat??c.lat,lng=p.lng??c.lng;const rad=Math.PI/180;const a=Math.sin((r.lat-lat)*rad/2)**2+Math.cos(lat*rad)*Math.cos(r.lat*rad)*Math.sin((r.lng-lng)*rad/2)**2;return 6371*2*Math.asin(Math.sqrt(Math.min(1,a)))};
 function draw(){
  const q=filter.toLowerCase().trim(),rows=city.filter(r=>(scope==="city"||r.zone===dest?.zone)&&(!q||(r.name+" "+r.cuisine+" "+r.zone).toLowerCase().includes(q)));
  rows.sort(sort.value==="name"?(a,b)=>a.name.localeCompare(b.name):sort.value==="open"?(a,b)=>Number(b.is_open)-Number(a.is_open)||b.rating-a.rating:sort.value==="distance"?(a,b)=>Number(b.is_open)-Number(a.is_open)||dist(a)-dist(b):(a,b)=>b.rating-a.rating);
  count.textContent=rows.length+" of "+city.length+" catalogue restaurants · "+rows.filter(r=>r.is_open).length+" open";
  list.replaceChildren();if(!rows.length){list.append(make("p","No restaurants match this filter. Try another name or the whole city."));return}
  for(const r of rows){
   const card=button("","trinity-restaurant",()=>openMenu(r.id)), pic=make("div",undefined,"trinity-restaurant-pic");
   pic.append(image(representative(r),"trinity-restaurant-image"),make("span","Illustrative menu photo","trinity-photo-credit"),make("span",r.is_open?"Open":"Closed","trinity-open "+(r.is_open?"yes":"no")));
   const body=make("div",undefined,"trinity-restaurant-body"),row=make("div",undefined,"trinity-restaurant-title");
   row.append(make("h3",r.name),make("b","★ "+r.rating.toFixed(1),"trinity-rating"));
   body.append(row,make("p",r.cuisine+" · "+r.zone+" · "+dist(r).toFixed(1)+" km straight-line"),make("small","Catalogue location: "+r.lat.toFixed(5)+", "+r.lng.toFixed(5)),make("span","View complete menu ↗","trinity-menu-cta"));
   card.append(pic,body);const heart=window.OrbitProfile?.heart("restaurant",r.id,r.name);if(heart){const box=make("article",undefined,"hub-restaurant-wrap");box.append(card,heart);list.append(box)}else list.append(card)
  }
 }
 search.addEventListener("input",()=>{filter=search.value;draw()});search.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();window.GenieFlow?.restaurantResult(count)}});sort.onchange=draw;draw();
}
async function openMenu(id){
 if(!state.profile||!state.token){openAuth("demo");return}
 const restaurant=data.restaurants.find(r=>r.id===id&&r.city===state.profile.city);
 if(!restaurant){toast("This restaurant is not in your active city.");return}
 mode="restaurants";home.dataset.experience="restaurants";document.dispatchEvent(new CustomEvent("twiggy:experience",{detail:mode}));for(const [k,b] of Object.entries(tabs)){b.classList.toggle("active",k===mode);b.setAttribute("aria-pressed",String(k===mode))}
 currentId=id;menuData=null;menuQuery="";eligibleOnly=false;const req=++requestSeq, token=state.token;
 panel.replaceChildren(button("← All restaurants","ghost",()=>{++requestSeq;renderDirectory()}),heading("OPENING MENU",restaurant.name,"Loading live catalogue availability…"));
 navBar.scrollIntoView({block:"start",behavior:"auto"});
 try{
  const result=await api("/api/restaurants/"+encodeURIComponent(id)+"/menu?eligible_only=false");
  if(req!==requestSeq||token!==state.token||currentId!==id)return;
  menuData={...result,location:restaurant};renderMenu();
 }catch(e){if(req===requestSeq){panel.append(make("p",e.message,"trinity-error"),button("Retry menu","primary",()=>openMenu(id)))}}
}
window.TrinityOpenMenu=openMenu;
function reason(d){return (d.blocked_reasons||[]).map(r=>r==="DIET"?"Does not match your saved diet":r==="RESTAURANT_CLOSED"?"Restaurant closed":r.startsWith("ALLERGEN:")?"Contains listed allergen: "+r.split(":")[1].replaceAll("_"," "):r==="OUTSIDE_CITY"?"Outside your city":r).join(" · ")}
function renderMenu(){
 if(!menuData)return;
 const {restaurant:r,dishes,location:loc}=menuData;
 panel.replaceChildren();panel.append(button("← Restaurant directory","trinity-back",()=>{++requestSeq;renderDirectory()}));
 const cover=make("header",undefined,"trinity-menu-cover"),bg=image(representative(loc),"trinity-menu-cover-img"),copy=make("div",undefined,"trinity-menu-cover-copy");
 copy.append(make("small","CATALOGUE MENU · "+loc.city.toUpperCase()),make("h2",r.name),make("p",r.cuisine+" · "+loc.zone+" · ★ "+r.rating.toFixed(1)+" catalogue rating"),make("p",(r.is_open?"Open":"Closed")+" · "+text(r.open_hours)),make("p","Catalogue coordinates "+loc.lat.toFixed(5)+", "+loc.lng.toFixed(5)),make("span","Illustrative food photography; not original venue photography.","trinity-cover-note"));const fav=window.OrbitProfile?.heart("restaurant",r.id,r.name);if(fav)copy.append(fav);cover.append(bg,copy);panel.append(cover);
 const tools=make("div",undefined,"trinity-controls"),search=make("input");search.type="search";search.value=menuQuery;search.placeholder="Find a dish in this menu";search.setAttribute("aria-label","Search this restaurant menu");
 const label=make("label",undefined,"trinity-eligible-toggle"),checkbox=make("input");checkbox.type="checkbox";checkbox.checked=eligibleOnly;label.append(checkbox,make("span","Only dishes matching my profile"));tools.append(search,label);panel.append(tools);
 const meta=make("p",undefined,"trinity-count"), contents=make("div",undefined,"trinity-menu-pages");panel.append(meta,contents);
 const note=make("p","Full ingredients, serving weights, packaging and verified original photos are not supplied. Size labels are the catalogue's named variants. Allergy labels do not guarantee absence of cross-contact.","trinity-menu-note");panel.append(note);
 function draw(){
  const rows=dishes.filter(d=>(!eligibleOnly||d.eligible)&&(!menuQuery||d.name.toLowerCase().includes(menuQuery.toLowerCase().trim())));
  meta.textContent=rows.length+" of "+dishes.length+" menu entries · "+rows.filter(x=>x.eligible).length+" match saved diet/allergen/open-status checks";
  const group=new Map();for(const d of rows){const base=nameBase(d.name);if(!group.has(base))group.set(base,[]);group.get(base).push(d)}
  contents.replaceChildren();
  if(!rows.length){contents.append(make("p","No menu entries match. Try another search or turn off the profile filter to inspect blocked dishes."));return}
  for(const [base,items] of group){
   const section=make("article",undefined,"trinity-menu-page"),head=make("div",undefined,"trinity-dish-family"),img=image(items[0],"trinity-family-image"),desc=make("div");desc.append(make("small",items.length+" catalogue variant"+(items.length===1?"":"s")),make("h3",base),make("p","From "+money(Math.min(...items.map(d=>d.price)))),make("small","Illustrative dish image"));head.append(img,desc);section.append(head);
   for(const d of items.sort((a,b)=>a.price-b.price||a.id.localeCompare(b.id))){
    const row=make("div",undefined,"trinity-menu-item"),info=make("div"),top=make("div",undefined,"trinity-menu-item-title");
    top.append(make("strong",variants(d.name)),make("b",money(d.price)));info.append(top,make("small",dietName[d.veg_type]+(d.jain_friendly?" · Jain-friendly":"")+" · ★ "+d.rating.toFixed(1)),make("small",d.prep_minutes+" min prep · "+d.eta_minutes+" min estimated delivery · spice "+d.spice_level+"/5"),make("small","Listed allergens: "+(d.allergens.join(", ").replaceAll("_"," ")||"none listed")));
    const remaining=Math.min(state.profile?.budget||0,state.cart?.budget||state.profile?.budget||0)-(state.cart?.total||0);
    const block=reason(d)||(!d.eligible?"Not currently eligible":d.price>remaining?"Exceeds remaining profile budget":"");
    if(block)info.append(make("span",block,"trinity-block"));
    const b=button("Add +","trinity-add",async()=>{if(state.busy||!d.eligible)return;await window.addCatalogDish(d.id)});b.dataset.trinityAdd=d.id;b.disabled=!!block||state.busy;
    if(/biryani/i.test(d.name))row.append(image(d,"trinity-variant-thumb"));row.append(info,b);const heart=window.OrbitProfile?.heart("dish",d.id,d.name);if(heart)row.append(heart);section.append(row);
   }
   contents.append(section)
  }
 }
 search.addEventListener("input",()=>{menuQuery=search.value;draw()});search.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();window.GenieFlow?.restaurantResult(meta)}});checkbox.onchange=()=>{eligibleOnly=checkbox.checked;draw()};draw();
}
document.addEventListener("twiggy:cart",()=>{
 updateProfile();
 const key=state.token+JSON.stringify(state.profile);
 if(key!==profileKey){profileKey=key;++requestSeq;currentId=null;menuData=null;scope=destination()?.zone!=="All city"&&destination()?"zone":"city";if(mode==="restaurants")renderDirectory()}
 else if(mode==="restaurants"&&menuData)renderMenu();
});
document.addEventListener("twiggy:busy",()=>{if(mode==="restaurants"&&menuData)renderMenu()});

if($("browse-jump"))$("browse-jump").onclick=()=>activate("marketplace");
for(const b of document.querySelectorAll(".welcome-actions button,.welcome-actions a"))if(/explore food/i.test(b.textContent)){b.onclick=e=>{e.preventDefault();activate("marketplace")}}
profileKey=state.token+JSON.stringify(state.profile);scope=destination()&&destination().zone!=="All city"?"zone":"city";updateProfile();activate("genie",false);
try{
 if(sessionStorage.getItem("twiggy_orbit_login")==="1"){
  sessionStorage.removeItem("twiggy_orbit_login");const selected=JSON.parse(sessionStorage.getItem("twiggy_orbit_selection")||"null");
  if(!state.token){
   if(selected&&selected.city&&selected.zone){
    const rs=data.restaurants.filter(r=>r.city===selected.city&&r.zone===selected.zone),avg=k=>Number((rs.reduce((n,r)=>n+r[k],0)/rs.length).toFixed(5));
    $("city").value=selected.city;$("lat").value=rs.length?String(avg("lat")):"";$("lng").value=rs.length?String(avg("lng")):"";
   }
   openAuth("login");
  }
 }
}catch{}

})();

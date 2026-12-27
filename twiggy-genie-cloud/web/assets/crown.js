/* Crown: one foreground composer, nearby catalogue, address and checkout.
   No third-party location lookups or payment credentials. */
(()=>{
"use strict";
if(typeof state==="undefined"||state.preview||!$("live-composer"))return;
const home=$("home"),welcome=home.querySelector(".welcome"),title=welcome.querySelector("h1");
const left=title.parentElement;left.classList.add("crown-hero-copy");
const greeting=node("p","Welcome to Twiggy Genie","crown-greeting");left.prepend(greeting);
title.replaceChildren(document.createTextNode("What are you "),node("em","craving?"));
left.querySelector("p:not(.crown-greeting)")?.remove();
const composer=$("live-composer");
const dock=home.querySelector(".command-dock");dock.append(composer);
composer.classList.add("genie-bottom-composer");
left.append(node("p","Your AI food concierge","crown-hero-caption"));
const actions=welcome.querySelector(".welcome-actions"),strip=home.querySelector(".trinity-profile");
if(strip&&actions){
 const preferenceRow=node("div",undefined,"crown-preferences");
 strip.before(preferenceRow);preferenceRow.append(strip,actions);
}
$("message").placeholder="Ask Genie…";
welcome.dataset.crownCity="hyderabad";
const nearby=node("section",undefined,"crown-nearby");nearby.id="crown-nearby";
const heading=node("div",undefined,"crown-section-heading"),h=node("h2","Items near you"),all=node("button","See all →","ghost");all.type="button";all.onclick=()=>home.querySelector('[data-mode="marketplace"]')?.click();heading.append(h,all);
const nearButton=node("button","⌖ Items near you","hub-near-button");nearButton.type="button";nearButton.onclick=()=>{if(home.dataset.experience!=="genie")home.querySelector('[data-mode="genie"]')?.click();nearby.scrollIntoView({block:"start",behavior:"smooth"})};if(actions)actions.prepend(nearButton);
const status=node("p","Choose a delivery location to see nearby dishes.","crown-near-status");status.setAttribute("role","status");
const grid=node("div",undefined,"crown-near-grid");nearby.append(heading,status,grid);home.querySelector(".nova-grid").after(nearby);
const bar=node("section",undefined,"crown-cartbar hidden");bar.setAttribute("aria-label","Current basket");
const mini=node("div",undefined,"crown-cart-summary"),picture=node("div",undefined,"crown-cart-thumb"),cartText=node("div"),cartTitle=node("strong"),cartPrice=node("small"),remaining=node("span",undefined,"crown-cart-left");
cartText.append(cartTitle,cartPrice);mini.append(picture,cartText);
const checkout=node("button","Review order →","primary");checkout.type="button";checkout.onclick=()=>{if(state.busy)return;if(state.view!=="home")nav("home");sendMessage("preview order")};bar.append(mini,remaining,checkout);document.body.append(bar);
function renderCart(cart){
 const items=cart?.items||[];show(bar,!!items.length);
 if(!items.length)return;
 const first=items[0];picture.replaceChildren(window.TrinityPhotos.image(first,"crown-thumb-image"));cartTitle.textContent=first.quantity+" × "+first.name+(items.length>1?" + "+(items.length-1)+" more":"");cartPrice.textContent=fmt(cart.total);remaining.textContent=fmt(Math.max(0,(state.requestBudget??state.profile?.budget??0)-cart.total))+" left";checkout.disabled=state.busy;
}
document.addEventListener("twiggy:cart-updated",e=>renderCart(e.detail));renderCart(state.cart);
document.addEventListener("twiggy:busy",()=>{checkout.disabled=state.busy;grid.querySelectorAll("button").forEach(b=>b.disabled=state.busy)});
document.addEventListener("twiggy:name",e=>{greeting.textContent=greeting.textContent.split(",")[0]+(e.detail?", "+e.detail:"")});
let seq=0;
function nearbyConflict(d){
 const p=state.profile||{},r=state.requestConstraints||{},remaining=Math.min(p.budget??Infinity,r.budget??Infinity)-(state.cart?.total||0);
 if(r.unverified_exclusions?.length)return "Ingredient exclusion not verifiable";
 if((d.allergens||[]).some(a=>(r.exclude||[]).includes(a)))return "Conflicts with allergy restriction";
 if((r.diet==="veg"&&d.veg_type!=="veg")||(r.diet==="jain"&&!d.jain_friendly)||(r.diet==="eggetarian"&&d.veg_type==="nonveg")||(r.diet==="nonveg"&&d.veg_type!=="nonveg"))return "Conflicts with active diet";
 if((r.eta!=null&&d.eta_minutes>r.eta)||(r.min_spice!=null&&d.spice_level<r.min_spice)||(r.max_spice!=null&&d.spice_level>r.max_spice))return "Outside active time or spice limits";
 if(d.price>remaining)return "Over remaining budget";
 return "";
}
const nearbyCards=new WeakMap();
function syncNearby(){
 for(const card of grid.querySelectorAll(".crown-dish")){
  const d=nearbyCards.get(card);if(!d)continue;
  const hint=card.querySelector(".crown-eligibility");
  if(hint){const reason=nearbyConflict(d);hint.textContent=reason;hint.hidden=!reason}
 }
}
document.addEventListener("twiggy:cart-updated",syncNearby);
document.addEventListener("twiggy:request-rules",syncNearby);
async function near(){
 const p=state.profile,token=state.token,i=++seq;if(!token||!p)return;
 welcome.dataset.crownCity=p.city.toLowerCase();
 grid.replaceChildren();status.textContent="Finding available dishes near your delivery location…";
 const hour=Number(new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Kolkata",hour:"numeric",hourCycle:"h23"}).format(new Date()));
 h.textContent="Items near you";
 greeting.textContent=(hour<12?"Good morning":hour<17?"Good afternoon":"Good evening");
 try{const a=await api("/api/account");if(i===seq&&a.name)greeting.textContent+=", "+a.name}catch{}
 try{
  const r=await api("/api/restaurants?limit=120");if(i!==seq||token!==state.token)return;
  const rows=r.restaurants.flatMap(x=>x.matching_dishes.map(d=>({...d,restaurant:x.name,restaurant_id:x.id,cuisine:x.cuisine,restaurant_rating:x.rating,distance_km:x.distance_km,open_hours:x.open_hours,distance:x.distance_km})));
  window.GenieFlow?.hero(rows);rows.sort((a,b)=>(a.distance??Infinity)-(b.distance??Infinity)||a.eta_minutes-b.eta_minutes||b.rating-a.rating);
  const names=new Set(),chosen=[];rows.sort((a,b)=>Number(Boolean(nearbyConflict(a)))-Number(Boolean(nearbyConflict(b))));for(const d of rows){const base=window.TrinityPhotos.base(d.name);if(names.has(base))continue;names.add(base);chosen.push(d);if(chosen.length===4)break}
  grid.replaceChildren();status.textContent=chosen.length?(p.lat!=null?"Nearby profile-matching dishes · distance estimates":"Nearby profile-matching dishes · city-centre estimates")+" · illustrative photos":"No eligible dishes near this location.";
  for(const d of chosen){
   const card=node("article",undefined,"crown-dish"),img=window.TrinityPhotos.image(d,"crown-dish-photo"),body=node("div",undefined,"crown-dish-body"),name=node("h3",d.name),restaurant=node("small",d.restaurant),meta=node("div",undefined,"crown-dish-meta"),add=node("button","+ Add","primary");
   const eligibility=node("p","","crown-eligibility");eligibility.hidden=true;nearbyCards.set(card,d);
   const feedback=node("p","","crown-add-feedback");feedback.hidden=true;feedback.setAttribute("role","status");
   add.type="button";add.onclick=async()=>{
    if(state.busy){feedback.hidden=false;feedback.textContent="Genie is busy. Please try again.";return}
    add.disabled=true;add.textContent="Adding…";feedback.hidden=true;
    try{const result=await window.addCatalogDish(d.id,{stay:true});if(!result)return;
      const added=result.kind==="cart";feedback.hidden=false;feedback.textContent=added?"Added to cart · "+fmt(result.cart?.total||0)+" total":result.message;
      feedback.dataset.success=String(added);add.textContent=added?"✓ Added":"+ Add";
    }finally{add.disabled=false;if(add.textContent==="Adding…")add.textContent="+ Add"}
   };
   const dietLabel={veg:"Veg",egg:"Egg",nonveg:"Non-veg"}[d.veg_type]||"";
   const diet=node("span",dietLabel,"crown-diet");if(dietLabel)diet.dataset.diet=d.veg_type;
   meta.append(node("strong",fmt(d.price)),diet,node("span",d.eta_minutes+" min"),node("span","★ "+d.rating),add);
   const heart=window.OrbitProfile?.heart("dish",d.id,d.name);if(heart)meta.append(heart);body.append(name,restaurant,meta,eligibility,feedback);card.append(img,body);grid.append(card);
  }
  syncNearby();
 }catch(e){if(i===seq)status.textContent="Nearby catalogue unavailable. Retry from Marketplace."}
}
const dlg=$("crown-address"),pay=$("crown-payment");(home.querySelector(".crown-preferences")||welcome).after(pay);
let draft="",addressToken=null,coords=null,asking=false,promptedToken=null;
const addressStatus=$("crown-address-status"),conflict=node("div",undefined,"emerald-address-conflict");conflict.hidden=true;addressStatus.after(conflict);
function resetConflict(){conflict.hidden=true;conflict.replaceChildren()}
async function addressRequest(path,body,version=null){
 if(asking||addressToken!==state.token)return;if(state.busy){addressStatus.textContent="Please wait for Genie to finish, then retry delivery.";return}asking=true;resetConflict();
 const submit=$("crown-address-save"),fields=["crown-address-city","crown-address-text","crown-address-label","crown-geo"].map($);submit.disabled=true;fields.forEach(f=>f.disabled=true);addressStatus.textContent="Checking delivery and cart…";
 try{const suffix=version===null?"":"?clear_cart_version="+encodeURIComponent(version);const r=await api(path+suffix,"POST",body);if(addressToken===state.token)applyAddress(r)}
 catch(e){
  if(addressToken!==state.token||!dlg.open)return;
  addressStatus.textContent=e.message;
  if(e.code==="ADDRESS_CART_CONFLICT"||e.code==="STALE_CART"){
   try{const current=await api("/api/cart");if(addressToken!==state.token||!dlg.open)return;
    drawCart(current);
    const count=current.items.reduce((n,i)=>n+i.quantity,0);
    conflict.append(node("p",count?count+" item(s) · "+fmt(current.total)+". Switching may require clearing this cart. Your saved profile remains protected.":"Your cart changed. Review and retry the address."));
    const keep=node("button","Keep current address & cart","ghost");keep.type="button";keep.onclick=()=>{resetConflict();addressStatus.textContent="Current address and cart kept."};
    const apply=node("button",count?"Clear cart & switch delivery":"Retry delivery","primary");apply.type="button";
    apply.onclick=()=>addressRequest(path,body,current.version);
    conflict.append(keep,apply);conflict.hidden=false;
   }catch(err){addressStatus.textContent=err.message}
  }
 }finally{asking=false;submit.disabled=false;fields.forEach(f=>f.disabled=false)}
}
function closeDialog(d){if(d===pay){show(pay,false);return}if(d.open)d.close()}
function openAddress(value="",city=""){
 if(!state.token){openAuth("demo");return}
 if(dlg.open)return;
 closeDialog(pay);draft=value;addressToken=state.token;coords=null;
 $("crown-address-city").value=city||state.profile.city;
 $("crown-address-text").value=value||(city&&city!==state.profile.city?"":state.profile.address)||"";
 $("crown-address-label").value="Home";$("crown-geo-status").textContent="Use your location for more precise distance estimates, or enter your address manually.";
 resetConflict();$("crown-address-status").textContent="";dlg.showModal();
 api("/api/addresses").then(rows=>{if(addressToken!==state.token||!dlg.open)return;const list=$("crown-saved");list.replaceChildren();for(const a of rows){const b=node("button",a.label+" · "+a.address+" · "+a.city,"ghost");b.type="button";b.onclick=()=>useAddress(a.id);list.append(b)}}).catch(()=>{});
}
async function useAddress(id){return addressRequest("/api/addresses/"+encodeURIComponent(id)+"/activate",undefined)}
function applyAddress(r){
 resetConflict();state.profile=r.profile;state.requestBudget=r.constraints?.budget??null;approval(null);showAlternatives([]);showRequestRules(r.constraints||{});drawCart(r.cart);closeDialog(dlg);document.dispatchEvent(new CustomEvent("twiggy:profile-ready",{}));$("location").textContent=state.profile.city+" · "+state.profile.address;toast("Delivery address updated. Cart rechecked.");
}
$("crown-address-close").onclick=()=>closeDialog(dlg);
$("crown-address-city").onchange=()=>{resetConflict();coords=null;$("crown-geo-status").textContent="City changed; use location again if you are in this city."};
$("crown-address-text").addEventListener("input",resetConflict);$("crown-address-label").addEventListener("input",resetConflict);
$("crown-geo").onclick=()=>{resetConflict();
 if(!navigator.geolocation){$("crown-geo-status").textContent="Location is unavailable in this browser. Enter the address manually.";return}
 const token=state.token,city=$("crown-address-city").value;
 $("crown-geo-status").textContent="Waiting for location permission…";
 navigator.geolocation.getCurrentPosition(pos=>{
  if(!dlg.open||token!==state.token||city!==$("crown-address-city").value)return;
  coords={lat:pos.coords.latitude,lng:pos.coords.longitude};$("crown-geo-status").textContent="Location captured · estimated accuracy "+Math.round(pos.coords.accuracy)+" m. Confirm the street address and correct city.";
 },()=>{$("crown-geo-status").textContent="Location unavailable or not allowed. Enter the address manually."},{enableHighAccuracy:true,timeout:12000,maximumAge:0});
};
$("crown-address-form").onsubmit=async e=>{
 e.preventDefault();if(asking||addressToken!==state.token)return;
 const body={label:$("crown-address-label").value.trim(),address:$("crown-address-text").value.trim(),city:$("crown-address-city").value,lat:coords?.lat??null,lng:coords?.lng??null};
 return addressRequest("/api/addresses/use",body)
};
$("location").onclick=()=>state.token?openAddress():location.assign("/assets/orbit/index.html");
$("crown-payment-close").onclick=()=>closeDialog(pay);
for(const b of pay.querySelectorAll("[data-pay]"))b.onclick=()=>{closeDialog(pay);sendMessage("pay with "+b.dataset.pay)};
function result(data){
 if(data.kind==="payment_review"){show(pay,true);if(!window.GenieFlow)pay.scrollIntoView({block:"nearest",behavior:"smooth"})}
 else show(pay,false);
 
 if(data.kind==="address_request"||data.next_action==="delivery_address"){setTimeout(()=>openAddress(data.address_draft||"",data.address_city||""),0)}
 if(data.kind==="placed"){closeDialog(pay);disableHandsFree();cancelVoice()}
}
window.Crown={result,activateSaved:async a=>{openAddress(a.address,a.city);if(dlg.open)return useAddress(a.id)},showGenie:()=>{if(home.dataset.experience!=="genie")home.querySelector('[data-mode="genie"]')?.click()}};
document.addEventListener("twiggy:profile-ready",()=>{
 near();const p=state.profile;if(!p)return;
 setTimeout(()=>{if(state.profile!==p)return;$("location").textContent=p.city+(p.address?" · "+p.address:" · Set address");if(!p.address&&!$("auth-dialog").open&&!dlg.open&&promptedToken!==state.token){promptedToken=state.token;openAddress()}},100);
});
$("auth-dialog").addEventListener("close",()=>{if(state.token&&state.profile&&!state.profile.address&&promptedToken!==state.token&&!dlg.open){promptedToken=state.token;openAddress()}});
if(state.profile){document.dispatchEvent(new CustomEvent("twiggy:profile-ready",{}))}
document.querySelectorAll(".trinity-tab").forEach(b=>b.addEventListener("click",()=>{show(nearby,home.dataset.experience==="genie")}));
document.querySelector(".atlas-pay")?.classList.add("hidden");
})();

"use strict";
(() => {
 if(state.preview)return;
 const results=$("catalog-results"), status=$("catalog-status");
 let options=[], shown=12, seq=0, profileKey="", working=false, needsLoad=true;
 const marketVisible=()=>!$("home")?.dataset.experience||$("home").dataset.experience==="marketplace";
 const selected=new Map();
 const categories=[["Biryani","biryani"],["South Indian","dosa"],["North Indian","thali"],["Street Food","chaat"],["Healthy","khichdi"],["Chinese","noodles"],["Desserts","dessert"],["Seafood","seafood"]];
 const dietLabel=t=>t==="veg"?"Vegetarian":t==="egg"?"Egg":"Non-vegetarian";
 const heat=v=>v>=4?"Spicy":v===3?"Medium":"Mild";
 const allergens=d=>d.allergens.length?d.allergens.join(", ").replaceAll("_"," "):"None listed";
 function photoKind(d){
   const n=d.name.toLowerCase(),c=d.cuisine;
   if(/biryani/.test(n))return "biryani";
   if(/dosa/.test(n))return "dosa";
   if(/idli|vada/.test(n))return "idli";
   if(/paneer/.test(n))return "paneer";
   if(/chikki|custard|brownie|gulab jamun|rasmalai/.test(n))return "dessert";
   if(/prawn|crab|fish/.test(n))return "seafood";
   if(/chicken|mutton|rogan josh/.test(n))return "chicken";
   if(/egg/.test(n))return "egg";
   if(/noodles|manchurian/.test(n))return "noodles";
   if(/chaat|puri|pav|dabeli/.test(n))return "chaat";
   if(/khichdi|salad|rice|upma/.test(n))return "khichdi";
   return d.veg_type==="nonveg"?"chicken":d.veg_type==="egg"?"egg":c==="Desserts"?"dessert":"thali";
 }
 function photo(kind,dishName){const el=node("span",undefined,"food-photo "+kind);el.setAttribute("aria-hidden","true");if(window.TrinityPhotos?.url(dishName)){el.classList.add("trinity-real-photo");el.append(window.TrinityPhotos.image(dishName,"trinity-dish-photo"))}return el}
 function art(d,button=false){const out=node(button?"button":"div",undefined,button?"card-cover":"detail-art");if(button){out.type="button";out.setAttribute("aria-label","View details for "+d.name);out.onclick=()=>detail(d)}out.append(photo(photoKind(d),d),node("span","AI dish illustration","photo-caption"));return out}
 function setStatus(message){status.textContent=message}
 const sorts={distance:(a,b)=>(a.distance_km??Infinity)-(b.distance_km??Infinity)||a.eta_minutes-b.eta_minutes||b.rating-a.rating,rating:(a,b)=>b.rating-a.rating||a.eta_minutes-b.eta_minutes,price:(a,b)=>a.price-b.price||a.eta_minutes-b.eta_minutes,eta:(a,b)=>a.eta_minutes-b.eta_minutes||a.price-b.price};
 function filters(){
   const spice=$("catalog-spice").value;
   return {query:$("catalog-query").value.trim(),cuisine:$("catalog-cuisine").value,max_price:$("catalog-price").value,max_eta_minutes:$("catalog-eta").value,min_rating:$("catalog-rating").value,min_spice:spice==="spicy"?4:spice==="medium"?3:"",max_spice:spice==="mild"?2:spice==="medium"?3:""};
 }
 function button(text,cls,fn){const b=node("button",text,cls);b.type="button";b.onclick=fn;return b}
 function compareUpdate(){
   show($("compare-dock"),selected.size>0);
   $("compare-count").textContent=selected.size+" of 3 dishes selected";
   $("compare-open").disabled=selected.size<2;
 }
 function toggleCompare(d){
   if(selected.has(d.id))selected.delete(d.id);
   else if(selected.size<3)selected.set(d.id,d);
   else{toast("Compare up to three dishes at a time.");return}
   compareUpdate();render();
 }
 window.openGenieDish = d=>{if(state.token&&state.profile&&d?.id)return detail(d)};
 function detailRows(d,extra=false){
   const box=node("div",undefined,"detail-rows");
   const fields=[["Price",fmt(d.price)],["Dish rating",d.rating.toFixed(1)+" / 5"],["Estimated delivery",d.eta_minutes+" min"],["Preparation",d.prep_minutes+" min"],["Spice",heat(d.spice_level)+" · "+d.spice_level+"/5"],["Diet",dietLabel(d.veg_type)],["Jain-friendly",d.jain_friendly?"Yes":"No"],["Listed allergens",allergens(d)]];
   if(extra){fields.push(["Restaurant rating",d.restaurant_rating.toFixed(1)+" / 5"]);if(Number.isFinite(d.distance_km))fields.push(["Estimated distance",d.distance_km+" km"]);if(d.open_hours)fields.push(["Catalogue hours",d.open_hours]);}
   for(const [a,b] of fields)box.append(node("span",a),node("strong",b));return box;
 }
 async function detail(d){
   $("detail-title").textContent=d.name;
   const pane=$("dish-detail");pane.replaceChildren();const grid=node("div",undefined,"detail-grid"),body=node("div",undefined,"detail-text");grid.append(art(d),body);
   body.append(node("p",d.restaurant+" · "+d.cuisine+" · "+state.profile.city),detailRows(d,true));
   const remaining=Math.max(0,(state.profile?.budget||0)-(state.cart?.total||0));
   body.append(node("p",d.price<=remaining?"Fits remaining profile budget of "+fmt(remaining)+". Current chat restrictions are also checked by the server when adding.":"This dish exceeds the remaining cart budget of "+fmt(remaining)+".","detail-note"));
   body.append(node("p","Ratings are from the supplied catalogue. Serving weight, complete ingredient lists and original written reviews were not provided. Photos illustrate the cuisine, not the exact restaurant dish. Allergen labels do not establish absence of cross-contact.","detail-note"));
   const actions=node("div",undefined,"detail-buttons");
   const add=button("Add to table · "+fmt(d.price),"primary",async()=>{await addDish(d.id);if(state.cart?.items.some(x=>x.dish_id===d.id))$("dish-dialog").close()});add.disabled=state.busy||d.price>remaining;
   actions.append(add,button(selected.has(d.id)?"Remove comparison":"Compare","ghost",()=>{toggleCompare(d);$("dish-dialog").close()}),button("Restaurant menu","ghost",()=>{$("dish-dialog").close();restaurantMenu(d.restaurant_id,d.restaurant,d.cuisine)}));body.append(actions);pane.append(grid);
   if(!$("dish-dialog").open)$("dish-dialog").showModal();
   const reviewBox=node("section",undefined,"dish-reviews");reviewBox.append(node("h3","Simulated-order feedback"),node("p","Loading feedback…"));pane.append(reviewBox);
   try{
     const r=await api("/api/dishes/"+encodeURIComponent(d.id)+"/reviews");reviewBox.replaceChildren(node("h3","Simulated-order feedback"));
     if(!r.count)reviewBox.append(node("p","No simulated-order reviews yet. Leave feedback after a completed demo delivery."));
     else{
       reviewBox.append(node("p",r.average.toFixed(1)+" / 5 · "+r.count+" submitted reviews"));
       for(const x of r.reviews){const comment=node("article",undefined,"review-comment");comment.append(node("strong",x.stars+" / 5 · Simulated order"),node("p",x.comment||"No written comment."));reviewBox.append(comment)}
     }
   }catch(e){reviewBox.replaceChildren(node("h3","Simulated-order feedback"),node("p","Feedback could not be loaded. Try again later."))}

 }
 function compare(){
   const pane=$("compare-body");pane.replaceChildren();const grid=node("div",undefined,"comparison-grid");
   for(const d of selected.values()){
     const col=node("article",undefined,"comparison-column");col.append(photo(photoKind(d),d),node("small","AI dish illustration"),node("h3",d.name),node("p",d.restaurant),detailRows(d));
     col.append(button("Add · "+fmt(d.price),"primary",async()=>{await addDish(d.id);if(state.cart?.items.some(x=>x.dish_id===d.id))$("compare-dialog").close()}));grid.append(col);
   }
   pane.append(grid,node("p","Compare catalogue facts. Availability, allergy and budget are rechecked when adding.","detail-note"));
   $("compare-dialog").showModal();
 }
 function render(){
   results.replaceChildren();
   options.sort(sorts[$("catalog-sort").value]||sorts.rating);
   for(const d of options.slice(0,shown)){
     const card=node("article",undefined,"market-card");card.append(art(d,true));
     const body=node("div",undefined,"card-content"),top=node("div",undefined,"market-card-top");
     top.append(node("span",dietLabel(d.veg_type),"market-diet "+d.veg_type),node("span","★ "+d.rating.toFixed(1),"market-rating"));
     body.append(top,node("h3",d.name),node("small",d.restaurant+" · "+d.cuisine),node("p",d.eta_minutes+" min · "+heat(d.spice_level)+(d.jain_friendly?" · Jain-friendly":""),"market-meta card-time"),node("p","Allergens: "+allergens(d),"market-allergens"));
     const toggle=button(selected.has(d.id)?"✓ Selected to compare":"+ Compare","compare-toggle",()=>toggleCompare(d));toggle.setAttribute("aria-pressed",String(selected.has(d.id)));body.append(toggle);
     const foot=node("div",undefined,"market-card-bottom"),add=button("Add +","primary",()=>addDish(d.id));
     add.disabled=state.busy||d.price>(state.profile.budget-(state.cart?.total||0));
     foot.append(node("strong",fmt(d.price)),button("Menu","ghost",()=>restaurantMenu(d.restaurant_id,d.restaurant,d.cuisine)),add);const heart=window.OrbitProfile?.heart("dish",d.id,d.name);if(heart)foot.append(heart);body.append(foot);card.append(body);results.append(card);
   }
   show($("catalog-more"),options.length>shown);compareUpdate();
   for(const b of $("categories").children)b.setAttribute("aria-pressed",String(b.dataset.cuisine===$("catalog-cuisine").value));
 }
 function collect(rows){
   return rows.flatMap(r=>r.matching_dishes.map(d=>({...d,restaurant:r.name,cuisine:r.cuisine,restaurant_id:r.id,restaurant_rating:r.rating,distance_km:r.distance_km})));
 }
 async function search(reveal=false){
   if(!state.token){openAuth("demo");return}
   if(!state.profile){setStatus("Loading your profile…");return}
   const request=++seq;working=true;needsLoad=false;setStatus("Finding eligible dishes…");results.replaceChildren();show($("catalog-more"),false);
   try{
     const params=new URLSearchParams({limit:"120"});for(const [k,v] of Object.entries(filters()))if(v)params.set(k,v);
     const r=await api("/api/restaurants?"+params.toString());
     if(request!==seq)return;
     options=collect(r.restaurants);shown=12;render();
     setStatus(options.length?options.length+" matching dishes · "+r.restaurants.length+" open restaurants · "+state.profile.city:"No matches. Change your search, price, timing or spice filters. Your dietary safety profile remains active.");
   }catch(e){if(request===seq){needsLoad=true;setStatus("Could not load catalogue: "+e.message)}}
   finally{if(request===seq){working=false;if(reveal)window.GenieFlow?.catalogResult()}}
 }
 async function restaurantMenu(id,name,cuisine){
   if(window.TrinityOpenMenu){return window.TrinityOpenMenu(id)}
   if(!state.token)return;const request=++seq;working=true;setStatus("Loading "+name+"…");
   try{
     const r=await api("/api/restaurants/"+encodeURIComponent(id)+"/menu?eligible_only=true");
     if(request!==seq)return;
     const f=filters();
     options=r.dishes.filter(d=>d.price<=Math.min(state.profile.budget,Number(f.max_price)||state.profile.budget)&&(!f.max_eta_minutes||d.eta_minutes<=Number(f.max_eta_minutes))&&(!f.min_spice||d.spice_level>=Number(f.min_spice))&&(f.max_spice===""||d.spice_level<=Number(f.max_spice))).map(d=>({...d,restaurant:name,cuisine,restaurant_id:id,restaurant_rating:r.restaurant.rating,open_hours:r.restaurant.open_hours}));shown=12;render();
     setStatus(name+" · "+options.length+" eligible menu items. Use Find food to return to search.");
     $("catalog-market").scrollIntoView({block:"start"});
   }catch(e){if(request===seq)setStatus(e.message)}
   finally{if(request===seq)working=false}
 }
 async function addDish(id,{stay=false}={}){
   if(!state.token){openAuth("demo");return}
   if(state.busy)return {kind:"refused",message:"Genie is busy. Please try again."};
   const token=state.token;setBusy(true);approval(null);$("traces").replaceChildren();$("trace-count").textContent="0";
   try{
     const data=await api("/api/genie/catalog","POST",{dish_id:id,quantity:1});
     if(token!==state.token)return;
     for(const row of data.trace||[])trace(row);
     applyResult(data,{stay});setStatus(data.kind==="cart"?"Added to your table. Review your cart before ordering.":data.message);
     toast(data.kind==="cart"?"Added to your table.":data.message);return data;
   }catch(e){setStatus(e.message);toast(e.message);return {kind:"refused",message:e.message}}
   finally{setBusy(false);render()}
 }
 window.addCatalogDish=addDish;
 for(const [label,kind] of categories){const b=button("","category-button",()=>{$("catalog-cuisine").value=($("catalog-cuisine").value===label?"":label);$("catalog-query").value="";search(true)});b.dataset.cuisine=label;b.setAttribute("aria-pressed","false");b.append(photo(kind),node("span",label));$("categories").append(b)}
 $("catalog-form").onsubmit=e=>{e.preventDefault();search(true)};
 $("catalog-reset").onclick=()=>{for(const id of ["catalog-query","catalog-cuisine","catalog-price","catalog-eta","catalog-spice","catalog-rating"])$(id).value="";$("catalog-sort").value="distance";search()};
 $("catalog-sort").onchange=render;
 $("catalog-more").onclick=()=>{shown+=12;render()};
 $("compare-open").onclick=compare;$("compare-clear").onclick=()=>{selected.clear();render()};
 $("detail-close").onclick=()=>$("dish-dialog").close();$("compare-close").onclick=()=>$("compare-dialog").close();
 document.addEventListener("twiggy:busy",e=>{if(!e.detail&&!working&&state.profile&&marketVisible())render()});
 document.addEventListener("twiggy:market-open",()=>{if(!state.profile)return;if(needsLoad)search();else if(!working)render()});
 document.addEventListener("twiggy:cart",()=>{
   if(!state.profile){profileKey="";needsLoad=true;options=[];selected.clear();results.replaceChildren();compareUpdate();setStatus("Choose your profile to view eligible dishes.");return}
   const key=state.token+JSON.stringify(state.profile);
   $("catalog-city").textContent=state.profile.city;
   if(key!==profileKey){profileKey=key;selected.clear();++seq;working=false;needsLoad=true;options=[];if(marketVisible())search()}
   else if(!working&&marketVisible())render();
 });
 if(state.profile){profileKey=state.token+JSON.stringify(state.profile);$("catalog-city").textContent=state.profile.city;if(marketVisible())search()}
})();

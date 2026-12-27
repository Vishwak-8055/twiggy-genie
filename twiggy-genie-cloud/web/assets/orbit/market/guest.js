/* A single explicit, authenticated ordering profile before ORBIT hands off. */
(()=>{
"use strict";
if(!/^https?:$/.test(location.protocol)||!/\/assets\/orbit\/(?:index\.html)?$/.test(location.pathname))return;
const KEY="twiggy_token", $=id=>document.getElementById(id), diag=window.OrbitDiagnostics;
const panel=document.querySelector(".area-panel"), enter=$("enter");
if(!panel||!enter||!diag)return;
const make=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};
const diets={veg:"Vegetarian",nonveg:"Non-vegetarian / all foods",jain:"Jain",eggetarian:"Eggetarian"};
const areas=window.ORBIT_DATA.restaurants;
function coordinates(city,zone){
 if(zone==="All city")return [null,null];
 const rows=areas.filter(r=>r.city===city&&r.zone===zone);
 if(!rows.length)throw new Error("Choose an available zone.");
 return ["lat","lng"].map(k=>Number((rows.reduce((n,r)=>n+r[k],0)/rows.length).toFixed(5)));
}
function token(){return sessionStorage.getItem(KEY)||""}
async function request(path,method="GET",body,auth=token()){
 const headers={Accept:"application/json"};if(auth)headers.Authorization="Bearer "+auth;if(body!==undefined)headers["Content-Type"]="application/json";
 const response=await fetch(path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(12000)});
 let data;try{data=await response.json()}catch{throw new Error("The commerce service did not return a response. Try again.")}
 if(!response.ok){const e=new Error(typeof data.detail==="string"?data.detail:"Commerce request failed ("+response.status+").");e.status=response.status;throw e}return data;
}
let profile=null, loading=true, busy=false, failed=false;
const wrap=make("section",undefined,"orbit-guest"), title=make("h3","Your ordering profile"), description=make("p"), status=make("p",undefined,"orbit-guest-status");
wrap.id="ordering-profile";title.id="ordering-profile-title";title.tabIndex=-1;wrap.setAttribute("aria-labelledby",title.id);status.setAttribute("role","status");
const form=make("form",undefined,"orbit-guest-form");form.noValidate=true;form.addEventListener("submit",e=>{e.preventDefault();enter.click()});
const diet=make("select");diet.id="orbit-diet";diet.required=true;const opt=make("option","Choose your dietary preference");opt.value="";diet.append(opt);for(const [key,label] of Object.entries(diets)){const o=make("option",label);o.value=key;diet.append(o)}
const budget=make("input");budget.type="number";budget.min=1;budget.max=100000;budget.step=1;budget.value="500";budget.required=true;budget.id="orbit-budget";
const field=(name,x)=>{const l=make("label",name);l.htmlFor=x.id;l.append(x);return l};
const allergens=make("fieldset"),legend=make("legend","Allergens to avoid (select all that apply)");allergens.append(legend);
for(const a of ["peanut","tree_nut","dairy","gluten","soy","egg","shellfish"]){const l=make("label"),x=make("input");x.type="checkbox";x.value=a;l.append(x,make("span",a.replaceAll("_"," ")));allergens.append(l)}
const no=make("input");no.type="checkbox";no.id="orbit-allergy-confirm";const ack=make("label",undefined,"orbit-ack");ack.append(no,make("span","I reviewed the supported allergen labels. Exact ingredients and cross-contact are not verified."));
form.append(field("Diet",diet),field("Default budget (₹)",budget),allergens,ack);
const login=make("button","Sign in / create an account","quiet");login.type="button";
const retry=make("button","Retry profile connection","quiet");retry.type="button";retry.hidden=true;
wrap.append(title,description,form,status,retry,login);panel.insertBefore(wrap,panel.querySelector(".area-actions"));
function render(){
 if(loading){description.textContent="Checking whether you have a saved profile…";form.hidden=true;login.hidden=true;retry.hidden=true;return}
 if(failed){description.textContent="Your session was not changed. Restore the connection before continuing.";form.hidden=true;retry.hidden=false;login.hidden=true;return}
 retry.hidden=true;login.hidden=!!profile;
 if(profile){
  description.textContent="Review your saved preferences. Change them here if needed; an unchanged profile keeps your cart and account.";
  diet.value=profile.diet;budget.value=String(profile.budget);
  for(const field of allergens.querySelectorAll("input"))field.checked=profile.allergens.includes(field.value);
  no.checked=false;form.hidden=false;
 }else{description.textContent="Set your preferences. Genie, restaurants and the marketplace use the same protected profile. This creates an isolated simulated ordering session.";form.hidden=false;}
}
async function check(){
 loading=true;failed=false;render();status.textContent="";
 try{if(token())profile=await request("/api/profile");else profile=null}
 catch(e){if(e.status===401){sessionStorage.removeItem(KEY);profile=null;status.textContent="Your previous session expired. Set up a new session or sign in."}else{failed=true;status.textContent="Connection unavailable. "+e.message}}
 finally{loading=false;render()}
}
function handoff(){
 const selection={city:diag.city,zone:diag.zone,source:"orbit",createdAt:Date.now(),draft:""};
 sessionStorage.setItem("twiggy_orbit_selection",JSON.stringify(selection));
 sessionStorage.setItem("twiggy_orbit_seen_v1","1");
 location.replace("/?orbit=return");
}
login.onclick=()=>{if(!diag.zone||(!diag.city))return;sessionStorage.setItem("twiggy_orbit_login","1");handoff()};
retry.onclick=check;
enter.onclick=async()=>{
 if(busy||loading||failed||!diag.city||!diag.zone){status.textContent=loading?"Checking your saved profile…":"Select your zone and restore the profile connection.";return}
 const city=diag.city,zone=diag.zone;let next;busy=true;enter.disabled=true;
 try{
  const [lat,lng]=coordinates(city,zone);
  if(!diet.value||!Number.isInteger(Number(budget.value))||Number(budget.value)<1||Number(budget.value)>100000||!no.checked){status.textContent="Choose diet, enter a valid budget and review allergen labels before continuing.";return}
  const selections={diet:diet.value,budget:Number(budget.value),allergens:[...allergens.querySelectorAll("input:checked")].map(x=>x.value)};
  if(profile){
   const samePlace=profile.city===city&&profile.lat===lat&&profile.lng===lng;
   const samePreferences=profile.diet===selections.diet&&profile.budget===selections.budget&&JSON.stringify([...profile.allergens].sort())===JSON.stringify([...selections.allergens].sort());
   if(samePlace&&samePreferences){handoff();return}
   const reduced=profile.allergens.filter(a=>!selections.allergens.includes(a));
   if(reduced.length&&!confirm("Remove these saved allergy exclusions: "+reduced.join(", ").replaceAll("_"," ")+"? Only continue if this is intentional."))return;
   if(profile.diet!==selections.diet&&!confirm("Change your saved dietary preference from "+diets[profile.diet]+" to "+diets[selections.diet]+"?"))return;
   const existing=await request("/api/cart");
   if(existing.items.length&&!confirm("Changing delivery location or preferences clears your existing cart and invalidates the pending order review. Continue?"))return;
   next={...profile,city,lat,lng,address:samePlace?profile.address:null,...selections};
   if(!samePlace&&profile.address&&!confirm("The previous delivery address will be cleared because this is a new approximate area. Continue?"))return;
  }else{
   next={city,lat,lng,address:null,...selections};
  }
  busy=true;enter.disabled=true;status.textContent="Preparing your protected ordering session…";
  if(profile){await request("/api/profile","PUT",next);}
  else{const result=await request("/api/eval/token","POST",next,"");if(typeof result.token!=="string"||!result.token)throw new Error("No session token returned.");sessionStorage.setItem(KEY,result.token)}
  profile=await request("/api/profile");
  if(profile.city!==city||profile.lat!==next.lat||profile.lng!==next.lng||profile.diet!==next.diet||profile.budget!==next.budget||JSON.stringify([...profile.allergens].sort())!==JSON.stringify([...next.allergens].sort()))throw new Error("The saved profile did not match. Recheck it before entering.");
  if(diag.city!==city||diag.zone!==zone){status.textContent="Destination changed while saving. Select Enter Genie again.";render();return}
  handoff();
 }catch(e){status.textContent=e.status===404&&!profile?"Guest ordering is disabled. Use Sign in / create an account.":e.message; if(e.status===401){profile=null;sessionStorage.removeItem(KEY);render()}}
 finally{busy=false;enter.disabled=!diag.zone}
};
check();
})();

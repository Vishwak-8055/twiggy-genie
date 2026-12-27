/* First-visit entrance; preserve existing query links, group invites and all API routes. */
(()=>{
"use strict";
if(location.pathname!=="/"||location.hash)return;
// Paint the same city on the incoming page before the main UI loads.
// This cosmetic state is not the authenticated profile.
if(location.search==="?orbit=return"){
 try{
  const pending=JSON.parse(sessionStorage.getItem("twiggy_orbit_selection")||"null");
  const allowed=["Mumbai","Delhi","Bengaluru","Hyderabad","Chennai","Pune"];
  if(pending?.source==="orbit"&&allowed.includes(pending.city)&&Number.isFinite(pending.createdAt)&&Date.now()-pending.createdAt<86400000&&pending.createdAt<=Date.now()+60000&&document.documentElement){
   document.documentElement.dataset.orbitCity=pending.city.toLowerCase();
  }
 }catch{}
 return;
}
if(location.search)return;
try {
 if(sessionStorage.getItem("twiggy_orbit_seen_v1")||sessionStorage.getItem("twiggy_orbit_selection"))return;
 sessionStorage.setItem("twiggy_orbit_seen_v1","1");
 location.replace("/assets/orbit/index.html");
}catch{/* Storage blocked: leave the normal site available. */}
})();

/* Account and checkout affordances. No payment credentials collected. */
(()=>{
"use strict";
if(typeof state==="undefined"||state.preview||!$("atlas-cart"))return;
const labels={cod:"Cash on delivery",upi:"UPI",card:"Card",wallet:"Wallet",netbanking:"Net banking"};
const pay=$("atlas-payment"),message=$("atlas-payment-status");let current="cod",seq=0,changing=false;
function count(cart){const n=(cart?.items||[]).reduce((v,i)=>v+i.quantity,0);$("atlas-cart-count").textContent=String(n);$("atlas-cart").setAttribute("aria-label","Open cart, "+n+" items")}
$("atlas-cart").onclick=()=>{if(state.view!=="home")nav("home");document.querySelector(".table-area")?.scrollIntoView({block:"start",behavior:"smooth"})};
document.addEventListener("twiggy:cart-updated",e=>count(e.detail));count(state.cart);
function renderAccount(a){current=a?.payment_method||"cod";pay.value=current;const registered=a?.kind==="registered";$("atlas-account-name").textContent=a?.name||(registered?"Your account":a?"Guest ordering session":"Welcome to Genie");$("atlas-account-email").textContent=registered?a.email:a?"Guest session · no email registered":"Sign in or create an account.";$("atlas-avatar").textContent=a?.name?a.name.trim().slice(0,1).toUpperCase():"✦";$("atlas-name").value=a?.name||"";show($("atlas-name-form"),!!a);show($("atlas-signout"),!!a);show($("atlas-account-actions"),!registered);$("atlas-account-payment").textContent=a?"Checkout preference: "+labels[current]+" · Simulation only":"";$("profile-open").textContent=a?"Profile":"Sign in"}
async function loadAccount(){const id=++seq,token=state.token;if(!token){renderAccount(null);return}try{const a=await api("/api/account");if(id===seq&&state.token===token&&!changing)renderAccount(a)}catch(e){if(id===seq&&token===state.token)$("atlas-account-status").textContent="Account details unavailable. Retry from Account."}}
document.addEventListener("twiggy:profile-ready",loadAccount);
document.addEventListener("twiggy:payment-selected",e=>{if(labels[e.detail]){current=e.detail;pay.value=current;message.textContent=labels[current]+" selected · simulation only."}});
$("profile-open").onclick=()=>{nav("preferences");loadAccount();window.scrollTo?.({top:0,behavior:"smooth"})};
document.querySelectorAll('[data-view="preferences"]').forEach(b=>b.addEventListener("click",loadAccount));
$("atlas-orders").onclick=()=>nav("orders");$("atlas-signout").onclick=()=>$("logout").click();$("atlas-addresses").onclick=()=>$("address-panel").scrollIntoView({block:"start",behavior:"smooth"});$("atlas-change-location").onclick=()=>{location.href="/assets/orbit/index.html"};
$("location").onclick=()=>{if(!state.token){location.href="/assets/orbit/index.html";return}nav("preferences");$("address-panel").scrollIntoView({block:"start",behavior:"smooth"})};
function auth(mode){if(state.busy)return;if(state.token&&state.cart?.items.length&&!confirm("Switch to a separate account? Your guest cart will not transfer, and the guest session will no longer be accessible after switching."))return;openAuth(mode)}
$("atlas-login").onclick=()=>auth("login");$("atlas-signup").onclick=()=>auth("signup");
$("atlas-name-form").onsubmit=async e=>{e.preventDefault();if(state.busy||!state.token)return;try{const a=await api("/api/account/name","PUT",{name:$("atlas-name").value});renderAccount(a);document.dispatchEvent(new CustomEvent("twiggy:name",{detail:a.name}));$("atlas-account-status").textContent="Display name saved."}catch(e){$("atlas-account-status").textContent=e.message}};
pay.onchange=async()=>{if(changing||state.busy||!state.token){pay.value=current;message.textContent=state.busy?"Wait for Genie to finish.":"Set up an ordering profile first.";return}if(!labels[pay.value]){pay.value=current;return}const method=pay.value;changing=true;pay.disabled=true;setBusy(true);try{const r=await api("/api/account/payment","PUT",{method,expected_cart_version:state.cart?.version??null});current=r.payment_method;pay.value=current;approval(null);drawCart(r.cart);showAlternatives([]);message.textContent=labels[current]+" selected. Review again before ordering; no money will be charged.";$("atlas-account-payment").textContent="Checkout preference: "+labels[current]+" · Simulation only"}catch(e){pay.value=current;message.textContent=e.message}finally{changing=false;pay.disabled=false;setBusy(false)}};
loadAccount();
})();

/* Focused workspace: existing commerce nodes are moved, never cloned. */
(()=>{
"use strict";
if(typeof state==="undefined"||state.preview||!$("live-composer")||!$("atlas-cart"))return;
const home=$("home"),composer=$("live-composer"),table=document.querySelector(".table-area"),cart=$("atlas-cart"),pay=$("crown-payment"),form=$("chat-form");
if(!table||!form||!pay)return;
const root=document.documentElement;const layout=home.querySelector(".concierge-layout"),recommendations=$("recommendations");
const inGenie=()=>state.view==="home"&&home.dataset.experience==="genie"&&!home.classList.contains("hidden");
const reduce=()=>matchMedia("(prefers-reduced-motion: reduce)").matches;
const make=(tag,cls,text)=>{const e=document.createElement(tag);e.className=cls;if(text)e.textContent=text;return e};
const dock=home.querySelector(".command-dock"),studio=home.querySelector(".atlas-studio"),nearby=$("crown-nearby"),gridRoot=home.querySelector(".nova-grid");
const resultsPane=make("section","emerald-results-pane"),empty=make("div","emerald-results-empty");
empty.append(make("h2","","Find your next favourite"),make("p","","Ask Genie what you are craving. Matching dishes and your selected items will appear here."));
if(layout&&dock&&recommendations){resultsPane.append(empty,recommendations);layout.append(resultsPane,dock)}
if(studio&&nearby&&gridRoot){const lower=make("div","emerald-lower-grid");gridRoot.after(lower);lower.append(nearby,studio);studio.open=true}
const drawer=make("aside","flow-cart");drawer.id="flow-cart";drawer.hidden=true;drawer.setAttribute("aria-label","Shopping cart");drawer.setAttribute("role","region");
const header=make("header","flow-cart-header"),heading=make("h2","flow-cart-title","Your cart"),close=make("button","flow-close","×");close.type="button";close.setAttribute("aria-label","Close cart");header.append(heading,close);
const scroller=make("div","flow-cart-scroll");drawer.append(header,scroller);document.body.append(drawer);scroller.append(pay,table);
cart.setAttribute("aria-controls",drawer.id);cart.setAttribute("aria-expanded","false");
let lastTrigger=null;
function openCart(manual=false, target=null){
 if(!state.token){openAuth("demo");return}
 if(drawer.hidden){drawer.hidden=false;root.classList.add("flow-cart-open");cart.setAttribute("aria-expanded","true");lastTrigger=manual?document.activeElement:null;if(manual)close.focus({preventScroll:true})}
 if(target)requestAnimationFrame(()=>{if(!drawer.hidden&&!target.classList.contains("hidden"))target.scrollIntoView({block:"nearest",behavior:reduce()?"instant":"smooth"})});
}
function closeCart(restore=true){if(drawer.hidden)return;drawer.hidden=true;root.classList.remove("flow-cart-open");cart.setAttribute("aria-expanded","false");if(restore&&lastTrigger?.isConnected)lastTrigger.focus({preventScroll:true});lastTrigger=null}
cart.onclick=()=>drawer.hidden?openCart(true):closeCart();close.onclick=()=>closeCart();
const mini=make("button","flow-mini-cart");mini.type="button";mini.hidden=true;mini.setAttribute("aria-label","Open current cart");const miniName=make("strong","flow-mini-name"),miniTotal=make("span","flow-mini-total");mini.append(miniName,miniTotal);composer.append(mini);mini.onclick=()=>drawer.hidden?openCart(true):closeCart();
const preview=make("aside","emerald-cart-preview");preview.hidden=true;preview.setAttribute("aria-label","Current cart items");resultsPane.append(preview);
function refreshMini(c){const items=c?.items||[];mini.hidden=!items.length;root.classList.toggle("flow-has-cart",!!items.length);if(items.length){const n=items.reduce((t,i)=>t+i.quantity,0);miniName.textContent="Items: "+n;miniTotal.textContent=fmt(c.total);mini.setAttribute("aria-label","Open cart, "+n+" items, total "+fmt(c.total))}
 preview.hidden=!items.length;preview.replaceChildren();if(items.length){preview.append(make("h2","","Your selected items"));for(const i of items){const row=make("div","emerald-cart-row"),name=i.name||i.dish_name||"Menu item",url=window.TrinityPhotos?.url({...i,name});if(url){const image=make("img","");image.src=url;image.alt="Illustrative dish image";row.append(image)}row.append(make("strong","",name+" × "+i.quantity));preview.append(row)}const review=make("button","primary","View cart · "+fmt(c.total));review.type="button";review.onclick=()=>openCart(true);preview.append(review)}
}
document.addEventListener("twiggy:cart-updated",e=>refreshMini(e.detail));refreshMini(state.cart);
$("cart-jump").onclick=()=>openCart(true);
const more=make("button","flow-more-button","⋯");more.type="button";more.setAttribute("aria-label","Chat settings and quick actions");more.setAttribute("aria-expanded","false");more.setAttribute("aria-controls","flow-extras");more.title="Quick actions";
const extras=make("div","flow-extras");extras.id="flow-extras";extras.hidden=true;
const language=composer.querySelector(".genie-language-bar"),actions=$("context-actions");
if(language)extras.append(language);if(actions)extras.append(actions);composer.append(extras);
const lang=$("genie-language"),speakCheck=$("speak"),speaker=make("button","emerald-speak","🔊");
speaker.type="button";speaker.setAttribute("aria-label","Toggle spoken replies");
function syncSpeaker(){speaker.disabled=!$("crown-handsfree")?.checked;speaker.textContent=speakCheck.checked?"🔊":"🔇";speaker.setAttribute("aria-pressed",String(speakCheck.checked));speaker.title=speaker.disabled?"Enable hands-free to use spoken replies":speakCheck.checked?"Mute spoken replies":"Enable spoken replies"}
if(lang){form.append(lang);lang.setAttribute("aria-label","Chat and speech language")}
if(speakCheck){form.append(speaker);speaker.onclick=()=>{if(speaker.disabled)return;speakCheck.checked=!speakCheck.checked;speakCheck.dispatchEvent(new Event("change"));syncSpeaker()};speakCheck.addEventListener("change",syncSpeaker);document.addEventListener("twiggy:busy",syncSpeaker);$("handsfree-toggle")?.addEventListener("click",()=>setTimeout(syncSpeaker,0));syncSpeaker()}
form.append(more);
function setExtras(open){extras.hidden=!open;more.setAttribute("aria-expanded",String(open))}
more.onclick=()=>setExtras(extras.hidden);
document.addEventListener("keydown",e=>{if(e.key!=="Escape"||document.querySelector("dialog[open]"))return;if(!extras.hidden){setExtras(false);more.focus()}else if(!drawer.hidden)closeCart()});
document.addEventListener("pointerdown",e=>{if(!extras.hidden&&!composer.contains(e.target))setExtras(false)});
form.addEventListener("submit",()=>setExtras(false));$("send").addEventListener("click",()=>setExtras(false));
actions?.addEventListener("click",e=>{if(e.target.closest("button"))setExtras(false)});
function sync(){root.classList.toggle("flow-genie",inGenie());if(!inGenie())setExtras(false);if(!state.token)closeCart(false);const top=document.querySelector(".topbar");root.style.setProperty("--flow-header-height",(top?Math.ceil(top.getBoundingClientRect().height):72)+"px")}
const observer=new MutationObserver(sync);observer.observe(home,{attributes:true,attributeFilter:["class","data-experience"]});
document.addEventListener("twiggy:experience",sync);document.addEventListener("twiggy:cart-updated",sync);window.addEventListener("resize",sync);
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>{closeCart(false);sync()}));
$("logout")?.addEventListener("click",()=>closeCart(false));
let scrollEpoch=0,pendingReveal=null;
const heroBox=home.querySelector(".welcome"),heroLabel=make("button","flow-hero-label");heroLabel.type="button";heroLabel.hidden=true;heroLabel.setAttribute("aria-label","View featured dish");if(heroBox)heroBox.append(heroLabel);let currentHero=null,heroPaused=false;heroLabel.onclick=()=>{if(currentHero&&window.openGenieDish)window.openGenieDish(currentHero)};heroLabel.addEventListener("pointerenter",()=>heroPaused=true);heroLabel.addEventListener("pointerleave",()=>heroPaused=false);heroLabel.addEventListener("focus",()=>heroPaused=true);heroLabel.addEventListener("blur",()=>heroPaused=false);
let foodPool=[],foodKey="",heroIndex=0,heroTimer=null;
function changeHero(){
 if(!foodPool.length||!heroBox||document.hidden||!inGenie()||heroPaused||document.querySelector("dialog[open]"))return;
 const d=foodPool[heroIndex++%foodPool.length],url=window.TrinityPhotos?.url(d);
 if(url&&/^\/assets\/orbit\/market\/food(?:-v2)?\/[a-z0-9-]+\.webp$/.test(url)){
  heroBox.style.setProperty("--flow-hero-food",'url("'+url+'")');
  currentHero=d;heroBox.dataset.heroDish=d.name;heroLabel.textContent=d.name+" · View dish ↗";heroLabel.setAttribute("aria-label","View "+d.name+" details; illustrative image");heroLabel.hidden=false;
 }
}
function hero(rows){
 const names=new Set(),choices=[];
 for(const d of rows){const base=window.TrinityPhotos?.base(d.name);if(!base||names.has(base))continue;names.add(base);choices.push(d)}
 const key=choices.map(d=>d.id).join("|");if(key===foodKey)return;foodKey=key;
 foodPool=choices;heroIndex=choices.length?Math.floor(Math.random()*choices.length):0;
 clearInterval(heroTimer);if(!choices.length){heroLabel.hidden=true;heroBox?.style.removeProperty?.("--flow-hero-food")}changeHero();if(choices.length>1&&!reduce())heroTimer=setInterval(changeHero,2000);
}
document.addEventListener("twiggy:experience",changeHero);
document.addEventListener("twiggy:busy",e=>{if(!e.detail&&pendingReveal){const {target,scope}=pendingReveal;pendingReveal=null;reveal(target,scope)}});

function reveal(target,scope){
 if(state.busy){pendingReveal={target,scope};return}
 const epoch=++scrollEpoch;
 requestAnimationFrame(()=>requestAnimationFrame(()=>{
  if(epoch!==scrollEpoch||!target||!target.getClientRects().length||!scope())return;
  target.scrollIntoView({block:"start",behavior:reduce()?"instant":"smooth"});
 }));
}
function result(data,message,{stay=false}={}){
 if(stay){pendingReveal=null;++scrollEpoch;return}
 if(!state.token||(!inGenie()&&drawer.hidden))return;
 if(["payment_review","high_value_review","cancel_review"].includes(data.kind)){pendingReveal=null;++scrollEpoch;
  openCart(false,data.kind==="payment_review"?pay:$("confirm"));return
 }
 if(data.kind==="placed"){openCart(false,$("delivery"));return}
 if(data.kind==="preview"&&!drawer.hidden){openCart(false,$("confirm"));return}
 if(data.alternatives?.length&&!data.options_retained&&inGenie()){
  closeCart(false);reveal($("recommendations"),inGenie);return
 }
 // An add from the retained list must not bounce back to the top or hide it.
 if(data.options_retained&&data.alternatives?.length){const r=$("recommendations").getBoundingClientRect();if(r.bottom<0||r.top>(window.innerHeight||Infinity))reveal($("recommendations"),inGenie);return}
 if(message){const log=$("chatlog");log.scrollTop=log.scrollHeight;reveal(home.querySelector(".command-dock"),inGenie)}
}
function catalogResult(){reveal($("catalog-status"),()=>state.view==="home"&&home.dataset.experience==="marketplace")}
function restaurantResult(target){reveal(target,()=>state.view==="home"&&home.dataset.experience==="restaurants")}
window.GenieFlow={syncSpeaker,result,catalogResult,restaurantResult,openCart,closeCart,hero};
root.classList.add("genie-flow");sync();
})();

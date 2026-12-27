/* Clarity: viewport-safe composer, movable scoped assistant, local acoustic interruption.
   No audio is recorded, saved or transmitted by the level detector. Browser speech
   recognition retains its existing consent and provider behavior. */
(()=>{
"use strict";
const clamp=(n,lo,hi)=>Math.min(Math.max(n,lo),Math.max(lo,hi));
function speechGate(){
 let floor=.012,elapsed=0,above=0;
 return (rms,dt)=>{
  elapsed+=dt;
  if(elapsed<260){floor=clamp(floor*.82+rms*.18,.006,.065);return false}
  const threshold=Math.max(.016,floor*2.15+.003);
  if(rms>threshold){above+=dt;if(above>=210)return true}
  else{above=0;floor=clamp(floor*.985+rms*.015,.006,.065)}
  return false;
 }
}
function clampPosition(x,y,w,h,vw,vh){return {x:clamp(x,8,vw-w-8),y:clamp(y,8,vh-h-8)}}
if(typeof module!=="undefined"&&module.exports){module.exports={speechGate,clampPosition};return}
if(typeof state==="undefined"||state.preview)return;
const home=$("home"),composer=$("live-composer"),cart=document.querySelector(".crown-cartbar"),hand=$("crown-handsfree");
if(!home||!composer||!hand)return;
const root=document.documentElement;
const inGenie=()=>state.view==="home"&&home.dataset.experience==="genie"&&!document.hidden;
function measure(){
 root.style.setProperty("--genie-cart-height",(cart&&!cart.classList.contains("hidden")?Math.ceil(cart.getBoundingClientRect().height):0)+"px");
 root.style.setProperty("--genie-composer-height",Math.ceil(composer.getBoundingClientRect().height)+"px");
}
if(window.ResizeObserver){const observer=new ResizeObserver(measure);observer.observe(composer);if(cart)observer.observe(cart)}
window.addEventListener("resize",measure);
document.addEventListener("twiggy:experience",()=>requestAnimationFrame(measure));
document.addEventListener("twiggy:cart-updated",()=>requestAnimationFrame(measure));
measure();
function revealChat(){if(!inGenie())return;const dock=home.querySelector(".command-dock");if(dock){dock.scrollIntoView({block:"start",behavior:"instant"});const log=$("chatlog");log.scrollTop=log.scrollHeight}}
window.GenieClarity={revealChat};
// Movable button. Pointer capture prevents accidental opening while dragging;
// keyboard users can reposition with arrows and activate with Enter/Space.
const bubble=document.querySelector(".hub-assistant"),panel=document.querySelector(".hub-scope-panel");
if(bubble&&panel){
 let position=null,drag=null,ignoreClickUntil=0;
 try{const v=JSON.parse(sessionStorage.getItem("twiggy_genie_assistant_position_v1")||"null");if(v&&Number.isFinite(v.x)&&Number.isFinite(v.y))position=v}catch{}
 bubble.title="Drag to move · Click to open";bubble.setAttribute("aria-keyshortcuts","ArrowUp ArrowDown ArrowLeft ArrowRight");
 bubble.append(node("span","Move or tap","hub-drag-hint"));
 function bounds(){const b=bubble.getBoundingClientRect();return {w:b.width||64,h:b.height||64,vw:window.innerWidth,vh:window.innerHeight}}
 function placePanel(){
  if(panel.classList.contains("hidden"))return;
  const b=bubble.getBoundingClientRect(),r=panel.getBoundingClientRect(),vw=innerWidth,vh=innerHeight;
  const above=b.top-r.height-12,below=b.bottom+12;
  const y=above>=8?above:below+r.height<=vh-8?below:clamp(above,8,vh-r.height-8);
  const p=clampPosition(b.right-r.width,y,r.width,r.height,vw,vh);
  panel.style.left=p.x+"px";panel.style.top=p.y+"px";panel.style.right="auto";panel.style.bottom="auto";
 }
 function apply(x,y,save=false){
  if(bubble.classList.contains("hidden"))return;
  const q=bounds();position=clampPosition(x,y,q.w,q.h,q.vw,q.vh);
  bubble.style.left=position.x+"px";bubble.style.top=position.y+"px";bubble.style.right="auto";bubble.style.bottom="auto";
  if(save)try{sessionStorage.setItem("twiggy_genie_assistant_position_v1",JSON.stringify(position))}catch{}
  placePanel();
 }
 function restore(){if(position)apply(position.x,position.y);else placePanel()}
 bubble.addEventListener("pointerdown",e=>{
  if(e.button!==0||drag)return;
  const b=bubble.getBoundingClientRect();drag={id:e.pointerId,x:e.clientX,y:e.clientY,left:b.left,top:b.top,moved:false};
  bubble.setPointerCapture?.(e.pointerId)
 });
 bubble.addEventListener("pointermove",e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(!drag.moved&&Math.hypot(dx,dy)<7)return;
  drag.moved=true;bubble.classList.add("is-dragging");apply(drag.left+dx,drag.top+dy);e.preventDefault();
 });
 function end(e){if(!drag||drag.id!==e.pointerId)return;const moved=drag.moved;drag=null;bubble.classList.remove("is-dragging");
  if(moved&&position){apply(position.x,position.y,true);ignoreClickUntil=performance.now()+350}try{bubble.releasePointerCapture?.(e.pointerId)}catch{}}
 bubble.addEventListener("pointerup",end);bubble.addEventListener("pointercancel",end);bubble.addEventListener("lostpointercapture",end);
 bubble.addEventListener("click",e=>{if((e.detail!==0||e.pointerType)&&performance.now()<ignoreClickUntil){e.preventDefault();e.stopImmediatePropagation();return}requestAnimationFrame(placePanel)},true);
 bubble.addEventListener("keydown",e=>{const delta={ArrowLeft:[-24,0],ArrowRight:[24,0],ArrowUp:[0,-24],ArrowDown:[0,24]}[e.key];if(!delta)return;e.preventDefault();const b=bubble.getBoundingClientRect();apply(b.left+delta[0],b.top+delta[1],true)});
 window.addEventListener("resize",restore);window.visualViewport?.addEventListener("resize",restore);
 document.addEventListener("twiggy:experience",()=>requestAnimationFrame(restore));
 if(window.ResizeObserver)new ResizeObserver(placePanel).observe(panel);
 restore();
}
// Acoustic interruption uses echo/noise suppression on the browser input.
// Only active during a spoken Genie reply, after the user enables hands-free.
let generation=0,stream=null,context=null,analyser=null,timer=null,starting=false,reported=false,interruptionTimer=null,retryTimer=null,retries=0,gate=speechGate(),wasSpeaking=false,playing=false;
const allowed=()=>inGenie()&&hand.checked&&$("speak").checked&&!!state.token&&(typeof voiceConsent==="undefined"||voiceConsent)&&!document.querySelector("dialog[open]");
function releaseMonitor(keepContext=false){
 generation++;starting=false;clearInterval(timer);timer=null;clearTimeout(retryTimer);retryTimer=null;
 if(stream){for(const track of stream.getTracks())track.stop();stream=null}
 if(context&&!keepContext){const old=context;context=null;old.close().catch(()=>{})}
 analyser=null;gate=speechGate();wasSpeaking=false;
}
function stopMonitor(){playing=false;if(!allowed())releaseMonitor();else {gate=speechGate();wasSpeaking=false}}
function stop(){playing=false;retries=0;releaseMonitor();clearTimeout(interruptionTimer);interruptionTimer=null}
function trigger(){
 playing=false;releaseMonitor(true);clearTimeout(interruptionTimer);interruptionTimer=null;
 composerFeedback("I heard you — listening now…");
 const token=state.token,deadline=performance.now()+3000;
 function begin(){
  interruptionTimer=null;if(!allowed()||state.token!==token)return;
  if(state.busy){if(performance.now()<deadline)interruptionTimer=setTimeout(begin,100);else composerFeedback("Genie is ready. Tap Mic to continue.");return}
  startVoice(false,true)
 }
 // Short echo-tail gap; no recognition of the assistant's own ongoing speech.
 interruptionTimer=setTimeout(begin,100);window.speechSynthesis?.cancel();
}
function prime(){
 if(!allowed()||context)return;
 const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;
 try{context=new AC();if(context.state==="suspended")context.resume().catch(()=>{})}catch{}
}
function interrupt(){const token=state.token;if(!token||!inGenie())return;stop();const deadline=performance.now()+3000;function begin(){interruptionTimer=null;if(!inGenie()||state.token!==token)return;if(state.busy){if(performance.now()<deadline)interruptionTimer=setTimeout(begin,100);return}startVoice(false,true)}interruptionTimer=setTimeout(begin,100);window.speechSynthesis?.cancel();composerFeedback("Reply interrupted — listening…")}
async function watch(){
 if(!allowed()||starting||stream||reported)return;
 const AC=window.AudioContext||window.webkitAudioContext;
 if(!AC||!navigator.mediaDevices?.getUserMedia){if(!reported){reported=true;composerFeedback("Acoustic interruption unavailable here; tap Mic to interrupt.")}return}
 starting=true;const g=++generation,token=state.token;
 try{
  const media=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:false},video:false});
  if(g!==generation||!allowed()||token!==state.token){media.getTracks().forEach(t=>t.stop());return}
  stream=media;retries=0;reported=false;context=context||new AC();const ctx=context;
  if(ctx.state==="suspended")await ctx.resume();
  if(g!==generation||!allowed()||context!==ctx){if(g===generation)stop();return}
  analyser=ctx.createAnalyser();analyser.fftSize=1024;ctx.createMediaStreamSource(media).connect(analyser);
  const buffer=new Float32Array(analyser.fftSize);gate=speechGate();let previous=performance.now();
  timer=setInterval(()=>{
   if(!allowed()||token!==state.token){stop();return}
   if(stream.getTracks().every(t=>t.readyState==="ended")){releaseMonitor(true);watch();return}
   analyser.getFloatTimeDomainData(buffer);let sum=0;for(const v of buffer)sum+=v*v;
   const now=performance.now(),dt=clamp(now-previous,0,100);previous=now;
   const speaking=playing||!!window.speechSynthesis?.speaking;if(!speaking&&wasSpeaking)gate=speechGate();wasSpeaking=speaking;const hit=gate(Math.sqrt(sum/buffer.length),dt);if(speaking&&hit)trigger()
  },40);
 }catch(e){if(g===generation){releaseMonitor(true);if(allowed()&&!["NotAllowedError","SecurityError"].includes(e?.name)&&retries++<3){retryTimer=setTimeout(()=>{retryTimer=null;watch()},300)}else if(!reported){reported=true;composerFeedback("Acoustic interruption couldn't access your microphone. Tap Mic to interrupt.")}}}
 finally{if(g===generation)starting=false}
}
window.GenieBarge={watch,prime,interrupt,pauseCapture:()=>{playing=false;retries=0;releaseMonitor(true)},beginPlayback:()=>{playing=true;watch()},stop,stopMonitor,pending:()=>interruptionTimer!==null};
hand.addEventListener("change",()=>{if(!hand.checked)stop();else {reported=false;retries=0}});
$("speak").addEventListener("change",()=>{if(!$("speak").checked)stop()});
function stopOutside(){if(!inGenie()){if(hand.checked){hand.checked=false;hand.dispatchEvent(new Event("change"))}stop();window.speechSynthesis?.cancel()}}
document.addEventListener("twiggy:experience",stopOutside);
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>setTimeout(stopOutside,0)));
document.addEventListener("visibilitychange",()=>{if(document.hidden){stop();window.speechSynthesis?.cancel()}});
window.addEventListener("pagehide",stop);
})();

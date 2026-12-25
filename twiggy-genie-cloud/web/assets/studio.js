"use strict";
(() => {
  const scene = $("table-scene"), world = $("table-world");
  const statusText = {
    PLACED:["Order placed","The simulator has registered your confirmed order."],
    ACCEPTED:["Kitchen accepted","The restaurant has accepted the simulated order."],
    PREPARING:["In the kitchen","The simulator is preparing your meal."],
    OUT_FOR_DELIVERY:["On its way","The simulator has moved your meal into delivery."],
    DELIVERED:["At your door","Your simulated order is complete."],
    CANCELLED:["Order cancelled","The simulator confirms cancellation."]
  };
  const positions={PLACED:[84,120],ACCEPTED:[84,120],PREPARING:[84,120],OUT_FOR_DELIVERY:[245,120],DELIVERED:[326,185],CANCELLED:[84,120]};
  let angle=0, selected=null, latestOrder=null, previewStep=0, currentScene="food";
  const sceneSwitch=(next)=>{
    currentScene=next;
    show($("food-scene"),next==="food");show(scene,next==="table");show($("journey-scene"),next==="journey");
    for(const [key,id] of [["food","scene-food"],["table","scene-table"],["journey","scene-journey"]]){
      const el=$(id);el.classList.toggle("selected",key===next);el.setAttribute("aria-pressed",String(key===next));
    }
    renderMetrics(state.cart);document.dispatchEvent(new CustomEvent("twiggy:scene",{detail:next}));
  };
  $("scene-food").onclick=()=>sceneSwitch("food");
  $("scene-table").onclick=()=>sceneSwitch("table");$("scene-journey").onclick=()=>sceneSwitch("journey");
  const rotate=(n)=>{angle=n;world.style.setProperty("--angle",angle+"deg")};
  $("rotate-left").onclick=()=>rotate(angle-25);$("rotate-right").onclick=()=>rotate(angle+25);$("rotate-reset").onclick=()=>rotate(0);
  let pointer=null;
  scene.addEventListener("pointerdown",e=>{if(e.target.closest("button")||e.pointerType==="touch")return;pointer={x:e.clientX,angle};scene.setPointerCapture(e.pointerId)});
  scene.addEventListener("pointermove",e=>{if(pointer)rotate(pointer.angle+(e.clientX-pointer.x)*.45)});
  scene.addEventListener("pointerup",()=>{pointer=null});scene.addEventListener("pointercancel",()=>{pointer=null});
  function renderPassport(item){
    selected=item?.dish_id||null;
    const passport=$("dish-passport");passport.replaceChildren();show(passport,!!item);
    for(const p of $("plates").querySelectorAll(".plate")){p.classList.toggle("chosen",p.dataset.dish===selected);p.setAttribute("aria-pressed",String(p.dataset.dish===selected));}
    if(!item)return;
    const head=node("div",undefined,"passport-head"), close=node("button","Close","ghost");
    close.type="button";close.onclick=()=>renderPassport(null);head.append(node("strong",item.name),close);
    const info=node("div",undefined,"passport-info");
    const diet={veg:"Vegetarian",egg:"Contains egg",nonveg:"Non-vegetarian"}[item.veg_type]||item.veg_type;
    const listed=[...new Set([...(item.allergens||[]),...(item.veg_type==="egg"?["egg"]:[])])];
    for(const [label,value] of [["Restaurant",item.restaurant_name],["Price per portion",fmt(item.unit_price)],["Diet / Jain",diet+(item.jain_friendly?" · Jain-friendly":"")],["Spice rating",item.spice_level==null?"Not listed":item.spice_level+" / 5"],["Listed allergens",listed.length?listed.map(a=>a.replaceAll("_"," ")).join(", "):"None listed"],["Estimated arrival",item.eta_minutes+" min"]]){
      const metric=node("div");metric.append(node("b",label),node("span",value));info.append(metric);
    }
    passport.append(head,info,node("p","Catalogue facts, not a guarantee against cross-contact. Any food artwork is illustrative.","passport-note"));
  }
  function renderMetrics(cart){
    const orderSnapshot=currentScene==="journey"&&latestOrder?.cart;
    const displayCart=orderSnapshot||cart, items=displayCart?.items||[],budget=displayCart?.budget??state.profile?.budget,total=displayCart?.total||0;
    $("studio-eta").textContent=items.length&&Number.isFinite(displayCart.eta_minutes)?displayCart.eta_minutes+" min":"—";
    $("studio-budget").textContent=Number.isFinite(budget)?fmt(budget-total):"—";
    const diet=state.profile?.diet;
    $("studio-diet").textContent={veg:"Vegetarian",jain:"Jain",eggetarian:"Eggetarian",nonveg:"Non-veg"}[diet]||"—";
    const percent=budget>0?Math.min(100,Math.max(0,total/budget*100)):0;
    $("budget-fill").style.width=percent+"%";document.querySelector(".budget-track").setAttribute("aria-valuenow",String(Math.round(percent)));
    if(orderSnapshot)$("constraint-strip").textContent="Order snapshot · initial estimate, not live remaining time · "+fmt(total);
    else if(state.profile){
      const g=state.preview?displayCart?.constraints:null,a=g?.allergens||state.profile.allergens||[];
      const parts=[a.length?"Avoid: "+a.map(x=>x.replaceAll("_"," ")).join(", "):"No listed allergens selected"];
      if(g?.max_eta)parts.push("≤ "+g.max_eta+" min");if(g?.min_spice!=null)parts.push("Spice ≥ "+g.min_spice+"/5");if(g?.max_spice!=null)parts.push("Spice ≤ "+g.max_spice+"/5");
      parts.push("Catalogue labels only");$("constraint-strip").textContent=parts.join(" · ");
    }
  }
  function renderFacts(cart){
    const items=cart?.items||[];
    renderMetrics(cart);
    const count=$("plates").querySelectorAll(".plate").length;for(const p of $("plates").querySelectorAll(".plate"))p.classList.toggle("compact",count>3);
    if(items.length>6)$("scene-mode").textContent="First 6 dishes · inspect all below";else $("scene-mode").textContent=state.preview?"Local catalogue cart":"Your live cart";
    const food=$("food-items");food.replaceChildren();
    for(const item of items.slice(0,2)){
      const b=node("button",undefined,"food-item");b.type="button";b.append(node("strong",item.name),node("span",fmt(item.unit_price)+" · "+item.eta_minutes+" min · inspect ↗"));b.onclick=()=>{sceneSwitch("table");renderPassport(item);$("dish-passport").scrollIntoView({block:"nearest",behavior:"auto"})};food.append(b);
    }
    if(selected)renderPassport(items.find(i=>i.dish_id===selected)||null);
  }
  function renderJourney(order,force=false){
    if(!order)return;
    const newId=order.order_id!==latestOrder?.order_id, data=statusText[order.status];if(!data)return;
    latestOrder=order;renderMetrics(state.cart);
    $("journey-state").textContent=state.preview?"Local · "+order.status.replaceAll("_"," "):order.status.replaceAll("_"," ");
    $("journey-title").textContent=data[0];$("journey-copy").textContent=state.preview?"Local simulated order · no real delivery.":data[1];
    const [left,top]=positions[order.status], marker=$("journey-marker");
    marker.style.left=left+"px";marker.style.top=top+"px";marker.style.opacity=order.status==="CANCELLED"?"0":"1";
    document.dispatchEvent(new CustomEvent("twiggy:journey-status",{detail:order.status}));if(force||newId)sceneSwitch("journey");
  }
  document.addEventListener("twiggy:inspect",e=>{sceneSwitch("table");renderPassport(e.detail)});
  document.addEventListener("twiggy:cart",e=>renderFacts(e.detail));
  document.addEventListener("twiggy:order",e=>renderJourney(e.detail));
  renderFacts(state.cart);
  if(state.preview){
    $("connection").classList.add("offline");$("connection").lastChild.textContent=" Local demo";
    show($("preview-notice"),true);$("studio-preview").href="/";$("studio-preview").textContent="Live app";if(document.documentElement.dataset.previewOnly==="true"){show($("studio-preview"),false);show($("preview-notice").querySelector("a"),false);}
    $("start").textContent="Describe my meal →";$("start").onclick=()=>{$("message").focus();$("live-composer").scrollIntoView({block:"nearest",behavior:"auto"})};
    $("agent-status").textContent="Local catalogue engine · offline";
    $("chatlog").replaceChildren();addMessage("assistant","You're in the offline ordering demo. Try a new meal request, inspect a dish, change quantities, review, confirm a simulated order, and watch its journey. No real food or payment.");
    $("trace-toggle").firstChild.textContent="Local trace ";
    $("tracebox").querySelector("h3").textContent="Local execution · not MCP";
    show($("voice"),false);show($("speak").parentElement,false);show($("logout"),false);
    for(const b of document.querySelectorAll("[data-view]"))if(b.dataset.view==="group")show(b,false);
    show($("sample-controls"),true);show($("live-composer"),true);$("dock-title").textContent="Ask Genie";$("dock-subtitle").textContent="Local catalogue demo";
    const sampleButtons=$("sample-buttons");
    function applySample(s){
      selected=null;renderPassport(null);approval(null);showAlternatives([]);const c=window.GenieOffline.example(s);state.profile=window.GenieOffline.profile();$("location").textContent=state.profile.city;drawCart(c);
      for(const b of sampleButtons.querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.sample===s.id));
      $("sample-explain").textContent="Starting examples · changing one resets the current cart, not orders.";
      sceneSwitch("food");
    }
    for(const s of window.TWIGGY_SAMPLES){const b=node("button",s.label,"sample-button");b.type="button";b.dataset.sample=s.id;b.onclick=()=>applySample(s);sampleButtons.append(b)}
    applySample(window.TWIGGY_SAMPLE);composerFeedback("Genie is ready. Type your request and press Enter or the send arrow.");return;
  }
  fetch("/health",{cache:"no-store"}).then(r=>r.ok?r.json():null).then(x=>{
    const online=x?.ok===true&&x.service==="twiggy-genie";
    $("connection").classList.add(online?"online":"offline");$("connection").lastChild.textContent=online?" Commerce connected":" Frontend only";
    if(!online)$("agent-status").textContent="Backend offline · explore the 3D demo";
  }).catch(()=>{$("connection").classList.add("offline");$("connection").lastChild.textContent=" Frontend only";$("agent-status").textContent="Backend offline · explore the 3D demo"});
})();

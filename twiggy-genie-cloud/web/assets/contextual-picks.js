(() => {
  "use strict";
  const home=document.querySelector("#home"),anchor=home?.querySelector(".crown-preferences")||home?.querySelector(".welcome");
  if(!anchor)return;
  const el=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt!==undefined)x.textContent=txt;return x};
  const panel=el("section","context-picks");panel.id="context-picks";panel.setAttribute("aria-label","Food recommendations for you");
  const top=el("div","context-top"),weather=el("button","context-weather","Weather · checking…"),time=el("button","context-time","◷ Local-time picks"),head=el("div","context-heading","What suits your mood?");
  weather.type=time.type="button";weather.dataset.mode="weather";time.dataset.mode="time";top.append(weather,time);
  const choices=el("div","context-moods"),status=el("p","context-status"),grid=el("div","context-grid");status.setAttribute("role","status");
  const moods=[["happy","😊 Happy"],["comfort","🤍 Comfort"],["tired","😴 Tired"],["craving","🌶️ Spicy"],["celebration","🥳 Celebrating"],["fitness","💪 Fitness"],["stressed","🌿 Stressed"],["date","❤️ Date night"],["street","😋 Street food"],["sweet","🍫 Sweet"],["surprise","🎲 Surprise me"]];
  for(const [mode,label] of moods){const b=el("button","context-mood",label);b.type="button";b.dataset.mode=mode;choices.append(b)}
  panel.append(top,head,choices,status,grid);anchor.after(panel);
  let seq=0,wseq=0,chosen="time",controller,timer,weatherCity,weatherToken,weatherValue,weatherFetched=0;
  const icons={rainy:"🌧️",hot:"☀️",cold:"❄️",cloudy:"☁️",humid:"💧",clear:"☀️"};
  const fmt=n=>"₹"+Number(n).toLocaleString("en-IN");
  function active(){return !!state.token&&!state.preview&&!!state.profile}
  function buttons(){panel.querySelectorAll("button[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===chosen)))}
  function syncBusy(){grid.querySelectorAll(".context-add").forEach(b=>b.disabled=!!state.busy)}
  function showWeather(w,city){
    weather.textContent=w?icons[w.category]+" "+w.temperature+"°C · "+w.label+" · "+city:"Weather unavailable · "+city;
    weather.title=w?"Open-Meteo · city-centre reading · "+w.observed_at.replace("T"," ")+" IST":"Try weather again later; mood and time still work.";
  }
  async function loadWeather(force=false){
    if(!active())return;
    const city=state.profile.city,token=state.token;
    if(!force&&weatherCity===city&&weatherToken===token&&Date.now()-weatherFetched<(weatherValue?900000:60000))return;
    const i=++wseq;weatherCity=city;weatherToken=token;weatherFetched=Date.now();weather.textContent="Weather · "+city+"…";
    try{const r=await api("/api/contextual-weather");if(i!==wseq||token!==state.token||r.city!==state.profile?.city)return;weatherValue=r.weather;showWeather(r.weather,r.city)}
    catch{if(i===wseq&&token===state.token){weatherValue=null;showWeather(null,city)}}
  }
  async function refresh(){
    const i=++seq;controller?.abort();grid.replaceChildren();buttons();
    if(!active()){status.textContent="Sign in and choose a city for personalised recommendations.";weather.textContent="Weather · choose a city";weatherCity=null;return}
    const token=state.token,city=state.profile.city;controller=new AbortController();
    status.textContent="Finding available dishes…";
    loadWeather();
    try{
      const r=await api("/api/contextual-picks?mode="+encodeURIComponent(chosen),"GET",undefined,controller.signal);
      if(i!==seq||token!==state.token||r.city!==state.profile?.city)return;
      time.textContent="◷ "+r.period+" picks";
      if(r.weather)showWeather(r.weather,r.city);
      status.textContent=r.message;
      for(const d of r.items){
        const card=el("article","context-card"),body=el("div","context-card-body"),name=el("button","context-name",d.name);
        name.type="button";name.onclick=()=>window.openGenieDish?.(d);
        if(window.TrinityPhotos?.url(d)){const pic=window.TrinityPhotos.image(d,"context-photo");pic.alt="Illustrative "+d.name;card.append(pic)}
        const actions=el("div","context-actions"),add=el("button","context-add","+ Add");add.type="button";
        add.onclick=async()=>{if(state.busy||token!==state.token||city!==state.profile?.city)return;add.disabled=true;
          try{await window.addCatalogDish(d.id,{stay:true})}finally{syncBusy();schedule()}};
        actions.append(add);const heart=window.OrbitProfile?.heart("dish",d.id,d.name);if(heart)actions.append(heart);
        body.append(name,el("small","context-restaurant",d.restaurant),el("span","context-meta",fmt(d.price)+" · "+d.eta_minutes+" min · ★ "+d.rating),actions);card.append(body);grid.append(card);
      }
      syncBusy();
    }catch(e){if(i===seq&&e.name!=="AbortError")status.textContent="Recommendations temporarily unavailable. Try again."}
  }
  function schedule(){++seq;controller?.abort();grid.replaceChildren();clearTimeout(timer);timer=setTimeout(refresh,160)}
  panel.addEventListener("click",e=>{const b=e.target.closest("button[data-mode]");if(!b)return;chosen=b.dataset.mode;clearTimeout(timer);refresh()});
  for(const event of ["twiggy:profile-ready","twiggy:cart-updated","twiggy:request-rules"])document.addEventListener(event,schedule);
  document.addEventListener("twiggy:busy",syncBusy);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden&&active())loadWeather()});
  setInterval(()=>{if(!document.hidden&&active())loadWeather()},60000);
  refresh();
})();

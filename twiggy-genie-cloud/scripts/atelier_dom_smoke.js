/* DOM contract smoke against actual HTTP API and MCP. Not a visual browser test. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const web=path.join(__dirname,"..","web");
const exported=null;
const embedded=exported?[...exported.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]):null;
const html=exported?exported.replace(/<script>[\s\S]*?<\/script>/g,"").replace(/<style>[\s\S]*?<\/style>/g,""):fs.readFileSync(path.join(web,"index.html"),"utf8");
class Target{
 constructor(){this.listeners={}}
 addEventListener(n,f){(this.listeners[n]??=[]).push(f)}
 dispatchEvent(e){return Promise.all((this.listeners[e.type]||[]).map(f=>f(e)))}
}
let draws=0;
const ctx=new Proxy({}, {get(o,k){if(k==="createRadialGradient")return()=>({addColorStop(){}});if(k==="measureText")return t=>({width:t.length*6});if(k in o)return o[k];return (...a)=>{draws++}}});
class El extends Target{
 constructor(tag,attrs={}){super();this.tagName=tag;this.attrs={...attrs};this.children=[];this.parentElement=null;this.dataset={};this._text="";this.value=attrs.value||"";this.className=attrs.class||"";this.style={setProperty:(k,v)=>{this.style[k]=v}};for(const [k,v] of Object.entries(attrs))if(k.startsWith("data-"))this.dataset[k.slice(5).replace(/-([a-z])/g,(_,x)=>x.toUpperCase())]=v;
  this.classList={contains:k=>this.className.split(/\s+/).includes(k),toggle:(k,force)=>{const set=new Set(this.className.split(/\s+/).filter(Boolean));const yes=force??!set.has(k);yes?set.add(k):set.delete(k);this.className=[...set].join(" ");return yes},add:(k)=>this.classList.toggle(k,true),remove:(k)=>this.classList.toggle(k,false)};
 }
 append(...c){for(const el of c)if(el instanceof El)el.parentElement=this;this.children.push(...c)}
 replaceChildren(...c){this._text="";this.children=[];this.append(...c)}
 set textContent(v){this._text=String(v);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent||"").join("")}
 get firstElementChild(){return this.children.find(c=>c instanceof El)||null}
 get firstChild(){return this.children[0]||{textContent:this._text}}
 get lastChild(){return this.children.at(-1)||{textContent:this._text}}
 setAttribute(k,v){this.attrs[k]=String(v)}
 getAttribute(k){return this.attrs[k]??null}
 querySelectorAll(sel){const selectors=sel.split(",").map(s=>s.trim());let res=[];const match=(e,s)=>s[0]==="#"?e.attrs.id===s.slice(1):s[0]==="."?e.classList.contains(s.slice(1)):s[0]==="["?s.slice(1,-1) in e.attrs:e.tagName===s.replace(":checked","")&&(!s.endsWith(":checked")||e.checked);const visit=e=>{for(const c of e.children)if(c instanceof El){if(selectors.some(s=>match(c,s)))res.push(c);visit(c)}};visit(this);return res}
 querySelector(s){return this.querySelectorAll(s)[0]||null}
 scrollIntoView(){}
 focus(){}
 showModal(){this.open=true}
 close(){this.open=false}
 getBoundingClientRect(){return {width:1200,height:480,left:0,top:0}}
 getContext(){return ctx}
 click(){return this.onclick?.({preventDefault(){}})}
}
const root=new El("document"),stack=[root],voids=new Set("area base br col embed hr img input link meta param source track wbr".split(" "));const re=/<\/?[a-zA-Z][^>]*>|[^<]+/g;
for(const match of html.matchAll(re)){const part=match[0];if(part.startsWith("</")){stack.pop();continue}if(part.startsWith("<")){const tg=part.match(/^<([a-zA-Z][\w-]*)/);if(!tg)continue;const tag=tg[1],attrs={};for(const m of part.slice(tg[0].length).matchAll(/([\w:-]+)(?:="([^"]*)")?/g))attrs[m[1]]=m[2]??"";const e=new El(tag,attrs);stack.at(-1).append(e);if(!voids.has(tag))stack.push(e)}else if(part.trim())stack.at(-1).append({textContent:part})}

const base=process.argv[2]||"http://127.0.0.1:8000";
const doc=new Target();doc.documentElement=root.querySelector("html");doc.getElementById=id=>root.querySelector("#"+id);doc.querySelector=s=>root.querySelector(s);doc.querySelectorAll=s=>root.querySelectorAll(s);doc.createElement=t=>new El(t);doc.hidden=false;
for(const e of doc.querySelectorAll("select"))e.value=e.querySelector("option")?.attrs.value??e.querySelector("option")?.textContent??"";
const storage=new Map();
const env={document:doc,location:{search:"",hash:"",origin:base,pathname:"/"},URLSearchParams,structuredClone,CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}},matchMedia:()=>({matches:true}),ResizeObserver:class{observe(){}},requestAnimationFrame:()=>1,cancelAnimationFrame:()=>{},setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},confirm:()=>true,console,TextDecoder,AbortController,fetch:(path,options)=>fetch(new URL(path,base),options),sessionStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
env.window=env;env.devicePixelRatio=1;const v=vm.createContext(env);
const $=id=>doc.getElementById(id);const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitFor(fn){for(let i=0;i<120;i++){if(fn())return;await sleep(100)}throw Error("Timed out waiting for DOM state")}
(async()=>{
 const token=await fetch(base+"/api/eval/token",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({city:"Hyderabad",diet:"veg",budget:350,allergens:[]})}).then(r=>r.json());
 storage.set("twiggy_token",token.token);
 for(const f of ["orbit/market/photos.js","app.js","studio.js","city.js","experience.js","catalog.js"])vm.runInContext(fs.readFileSync(path.join(web,"assets",f),"utf8"),v,{filename:f});
 await waitFor(()=>$("catalog-results").children.length>0);
 assert.equal($("categories").children.length,8);
 const card=$("catalog-results").children[0];
 await card.querySelector(".card-cover").click();assert($("dish-dialog").open);assert($("dish-detail").textContent.includes("Dish rating"));$("detail-close").click();
 await card.querySelector(".compare-toggle").click();await $("catalog-results").children[1].querySelector(".compare-toggle").click();$("compare-open").click();assert($("compare-dialog").open);assert.equal($("compare-body").querySelectorAll(".comparison-column").length,2);$("compare-close").click();
 await vm.runInContext('sendMessage("chicken biryani")',v);
 assert.equal($("total").textContent,"₹0");
 assert($("chatlog").lastChild.textContent.includes("Vegetarian"));
 assert($("request-rules").textContent.includes("Profile: Vegetarian"));
 const profileReview=$("chatlog").lastChild.querySelector("button");
 assert(profileReview&&profileReview.textContent==="Review saved profile");
 profileReview.click();assert($("auth-dialog").open);
 $("close-dialog").onclick();await $("clear-cart").onclick();
 $("genie-language").value="te-IN";$("genie-language").onchange();
 await vm.runInContext('sendMessage("మసాలా దోస")',v);
 assert.equal($("total").textContent,"₹0");assert($("chatlog").lastChild.textContent.includes("ఎంపిక"));
 $("genie-language").value="auto";$("genie-language").onchange();
 await $("clear-cart").onclick();
 await vm.runInContext('sendMessage("Compare dosa and idli")',v);
 assert.equal($("total").textContent,"₹0");
 const options=$("recommendations").querySelectorAll(".option-card");
 assert.equal(options.length,2);assert(options[1].textContent.includes("Option 2"));assert(options.every(x=>x.querySelector("img")?.src.includes("/food-v2/")));assert($( "chatlog").lastChild.textContent.includes("Source: Twiggy commerce tools"));assert.equal($("recommendations").querySelectorAll(".genie-lens-card").length,3);
 options[1].querySelector("button").click();
 await waitFor(()=>!$("confirm").classList.contains("hidden")&&!$("send").disabled);
 assert.notEqual($("total").textContent,"₹0");
 await $("clear-cart").onclick();assert.equal($("total").textContent,"₹0");
 $("message").value="Surprise me with a delicious vegetarian dinner under ₹350 in Hyderabad. Nothing too spicy.";
 await $("chat-form").onsubmit({preventDefault(){}});
 assert(!$("confirm").classList.contains("hidden"));assert.notEqual($("total").textContent,"₹0");assert($("request-rules").textContent.includes("Spice ≤ 2"));assert($("chatlog").lastChild.textContent.includes("estimated"));
 const h={Authorization:"Bearer "+token.token};
 assert.deepEqual(await fetch(base+"/api/orders",{headers:h}).then(r=>r.json()),[]);
 await vm.runInContext('sendMessage("yes")',v);assert.equal($("total").textContent,"₹0");assert.equal((await fetch(base+"/api/orders",{headers:h}).then(r=>r.json())).length,1);
 assert($("receipt-body").textContent.includes("Simulated order"));
 // New controls are real DOM actions against authenticated APIs.
 assert.equal($("voice").textContent,"Mic");assert.equal($("send").textContent,"Send");
 await vm.runInContext('loadAddresses()',v);
 $("address-label").value="Home";$("address-text").value="Test address";$("address-city").value="Hyderabad";
 await $("address-form").onsubmit({preventDefault(){}});
 assert($("saved-addresses").textContent.includes("Home"));
 const addressRows=$("saved-addresses").querySelectorAll(".address-card");assert.equal(addressRows.length,1);
 await addressRows[0].querySelector("button").click();
 assert($("saved-addresses").textContent.includes("Current"));
 assert.equal((await fetch(base+"/api/profile",{headers:h}).then(r=>r.json())).address,"Test address");
 $("group-name").value="Friends tonight";await $("group-create").onclick();
 assert.equal($("group-title").textContent,"Friends tonight");assert($("group-participants").textContent.includes("Host"));
 await $("group-revoke").onclick();assert($("group-revoke").disabled);
 await $("group-rotate").onclick();assert(!$("group-revoke").disabled);
 assert($("group-invite").querySelector("input").value.includes("#join="));
 console.log("PASS: named group, invite revoke/rotate, participant display, address save/activate, order receipt and labeled composer through actual DOM handlers.");
 env.state?.trackController?.abort();vm.runInContext("state.trackController?.abort()",v);
 console.log("PASS: authenticated catalogue, photos/cards, dish detail, 2-dish comparison, profile conflict explanation and profile action, contextual chat option selection, exact reported prompt, parsed constraints, preview, explicit consent, order placement through live MCP/SSE (DOM stub, no layout).");
})().catch(e=>{console.error(e);process.exitCode=1;try{vm.runInContext("state.trackController?.abort()",v)}catch{}});

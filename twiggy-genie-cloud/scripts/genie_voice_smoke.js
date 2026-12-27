/* Tests the actual app's voice state machine with fake recognition events.
   Does not request a microphone or claim live browser speech recognition. */
"use strict";
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict"),path=require("node:path");
const source=fs.readFileSync(path.join(__dirname,"../web/assets/app.js"),"utf8");
let start=source.indexOf("// Voice capture starts only"),end=source.indexOf('document.addEventListener("visibilitychange"',start);
assert(start>=0&&end>start);end=source.indexOf("\n",end);
const code=source.slice(start,end), storage=new Map(), attrs={}, events={}, feedback=[];
const elems={voice:{classList:{add(){},remove(){}},setAttribute(k,v){attrs[k]=v}},message:{value:"",focus(){}}};
let consent=0,instances=[],sent=[];
class Recognition{constructor(){instances.push(this)}start(){this.onstart?.()}stop(){this.onend?.()}abort(){this.onend?.()}}
let selected="en-IN";const ctx={speechLocale:()=>selected,languageNames:{"en-IN":"English","hi-IN":"Hindi","te-IN":"Telugu"},window:{SpeechRecognition:Recognition,confirm(){consent++;return true},isSecureContext:true,addEventListener(k,f){events[k]=f}},document:{addEventListener(k,f){events[k]=f},hidden:false},localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},state:{busy:false,token:"isolated-test"},$:id=>elems[id],composerFeedback:s=>feedback.push(s),toast:s=>feedback.push(s),openAuth(){throw Error("Unexpected auth")},submitComposer:async()=>{sent.push(elems.message.value);elems.message.value=""},setTimeout:()=>1,clearTimeout(){}};
vm.runInNewContext(code,ctx);
elems.voice.onclick();assert.equal(consent,1);assert.equal(attrs["aria-pressed"],"true");
let r=instances[0];const result=[{transcript:"chicken biryani"}];result.isFinal=true;r.onresult({results:[result]});assert.equal(elems.message.value,"chicken biryani");
r.onend();assert.equal(attrs["aria-pressed"],"false");assert.deepEqual(sent,["chicken biryani"]);
elems.voice.onclick();assert.equal(consent,1);r=instances[1];r.onerror({error:"not-allowed"});assert(feedback.at(-1).includes("Microphone blocked"));assert.equal(attrs["aria-pressed"],"false");
elems.voice.onclick();r=instances[2];r.onerror({error:"network"});assert(feedback.at(-1).includes("Win + H"));assert.equal(consent,1);
elems.voice.onclick();elems.voice.onclick();assert.equal(attrs["aria-pressed"],"false");
elems.voice.onclick();events.pagehide();assert.equal(attrs["aria-pressed"],"false");
for(const lang of ["hi-IN","te-IN"]){selected=lang;elems.voice.onclick();assert.equal(instances.at(-1).lang,lang);instances.at(-1).onend()}
console.log("PASS: one-time consent, final transcript, stop, permission denial, network error, and pagehide cleanup. Final transcript auto-sent once.");

// Verify output voice selection without using a real speaker.
const speechCode=source.slice(source.indexOf("function speak("),source.indexOf('if("speechSynthesis" in window)window.speechSynthesis.getVoices();'));
const spoken=[], warnings=[];let voices=[{lang:"en-IN"},{lang:"hi-IN"},{lang:"te-IN"}];
const synth={cancel(){},getVoices:()=>voices,speak(msg){spoken.push(msg)}};
const speechContext={window:{speechSynthesis:synth},SpeechSynthesisUtterance:class{constructor(text){this.text=text}},$:()=>({checked:true}),toast:x=>warnings.push(x),languageNames:{"en-IN":"English","hi-IN":"Hindi","te-IN":"Telugu"}};
vm.runInNewContext(speechCode,speechContext);
for(const lang of ["en-IN","hi-IN","te-IN"]){speechContext.speak("test",lang);assert.equal(spoken.at(-1).lang,lang);assert.equal(spoken.at(-1).voice.lang,lang)}
voices=[{lang:"en-IN"}];speechContext.speak("test","te-IN");assert.equal(spoken.length,3);assert(warnings.at(-1).includes("Telugu"));
console.log("PASS: reply voice selection for English, Hindi, Telugu; missing voice reported, no wrong-language playback.");

// Hands-free: direct start, speak enabled, silence retries, explicit stop.
(async()=>{
 const hand={checked:true}, speak={checked:false}, tasks=new Map(), ev={};let next=0,watch=0,release=0;
 const controls={...elems,voice:{classList:{add(){},remove(){}},setAttribute(){}},message:{value:"",focus(){}}, "crown-handsfree":hand,speak};
 const sessions=[];class SR extends Recognition{constructor(){super();sessions.push(this)}}
 const scope={...ctx,$:id=>controls[id],window:{...ctx.window,SpeechRecognition:SR,GenieBarge:{watch(){watch++},stop(){release++},pending(){return false}}},document:{hidden:false,addEventListener(k,f){ev[k]=f}},setTimeout(f,ms){tasks.set(++next,{f,ms});return next},clearTimeout(i){tasks.delete(i)}};
 vm.runInNewContext(code,scope);
 hand.onchange();assert(speak.checked);assert.equal(sessions.length,1);assert.equal(watch,0,"no parallel mic capture during recognition");
 sessions[0].onerror({error:"no-speech"});assert(hand.checked,"silence must not disable explicit hands-free");
 const retry=[...tasks].find(([,t])=>t.ms===650);assert(retry);tasks.delete(retry[0]);retry[1].f();assert.equal(sessions.length,2);
 sessions[1].onend();assert(hand.checked,"empty cycle must retry");assert([...tasks.values()].some(t=>t.ms===650));
 hand.checked=false;hand.onchange();assert.equal(speak.checked,false);assert(release>0);assert.equal(tasks.size,0);
 console.log("PASS: hands-free starts speech input/output directly; silence and empty cycles retry; explicit stop releases microphone.");
})().catch(e=>{console.error(e);process.exitCode=1});

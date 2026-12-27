"use strict";
const assert=require("node:assert/strict"),{speechGate,clampPosition}=require("../web/assets/clarity.js");
let gate=speechGate();for(let i=0;i<40;i++)assert.equal(gate(.015,40),false,"background hum");
for(let i=0;i<4;i++)assert.equal(gate(.15,40),false,"short noise must not interrupt");
assert.equal(gate(.015,40),false);
for(let i=0;i<5;i++)assert.equal(gate(.12,40),false,"sustained threshold not yet reached");
assert.equal(gate(.12,40),true,"sustained speech energy interrupts");
gate=speechGate();for(let i=0;i<20;i++)gate(.007,40);for(let i=0;i<5;i++)assert.equal(gate(.022,40),false);assert.equal(gate(.022,40),true,"quiet close speech can interrupt");
gate=speechGate();for(let i=0;i<7;i++)assert.equal(gate(.065,40),false,"calibration rejects early leakage");
for(let i=0;i<15;i++)assert.equal(gate(.065,40),false,"stable leakage adapts");
assert.deepEqual(clampPosition(-20,900,64,64,390,844),{x:8,y:772});
assert.deepEqual(clampPosition(200,120,64,64,1440,900),{x:200,y:120});
assert.deepEqual(clampPosition(2000,-10,64,64,1440,900),{x:1368,y:8});
console.log("PASS: acoustic gate rejects short noise and stable background, detects sustained energy; desktop/mobile position clamps.");
// Exercise actual browser wiring using a fake media stream and timer clock.
// No real microphone access or audio data is requested.
const fs=require("node:fs"),vm=require("node:vm");
(async()=>{
 const src=fs.readFileSync(require.resolve("../web/assets/clarity.js"),"utf8");
 let tick=0,id=0,level=.012,stopped=0,closed=0,starts=0,cancelled=0;
 const tasks=new Map(),intervals=new Map();
 const el={checked:true,addEventListener(){},dispatchEvent(){},getBoundingClientRect(){return {height:100}},classList:{contains(){return false}}};
 const home={...el,dataset:{experience:"genie"},querySelector(){return null}};
 const doc={hidden:false,documentElement:{style:{setProperty(){}}},querySelector(){return null},querySelectorAll(){return[]},addEventListener(){}};
 const window={addEventListener(){},matchMedia(){return {matches:false}},speechSynthesis:{speaking:false,cancel(){this.speaking=false;cancelled++;window.GenieBarge.stopMonitor()}}};
 class AC{constructor(){this.state="running"}createAnalyser(){return {fftSize:1024,getFloatTimeDomainData(buf){buf.fill(level)}}}createMediaStreamSource(){return {connect(){}}}close(){closed++;return Promise.resolve()}}
 window.AudioContext=AC;
 const stream={getTracks(){return [{stop(){stopped++}}]}};
 const ctx={window,document:doc,state:{view:"home",token:"mock",busy:false,preview:false},navigator:{mediaDevices:{async getUserMedia(options){assert.equal(options.audio.echoCancellation,true);return stream}}},$:key=>key==="home"?home:el,
 performance:{now:()=>tick},requestAnimationFrame:f=>f(),setTimeout(f,ms){tasks.set(++id,{f,at:tick+ms});return id},clearTimeout(i){tasks.delete(i)},setInterval(f){intervals.set(++id,f);return id},clearInterval(i){intervals.delete(i)},startVoice(auto,interrupted){assert.equal(auto,false);assert.equal(interrupted,true);starts++},composerFeedback(){},console};
 vm.runInNewContext(src,ctx);
 await window.GenieBarge.watch();assert.equal(intervals.size,1);
 for(let j=0;j<10;j++){tick+=40;for(const f of [...intervals.values()])f()}
 assert.equal(cancelled,0,"prearmed microphone does not interrupt silence");window.speechSynthesis.speaking=true;
 level=.14;
 for(let j=0;j<7;j++){tick+=40;for(const f of [...intervals.values()])f()}
 assert.equal(cancelled,1);assert.equal(stopped,1);assert.equal(closed,0,"keep primed audio context across interruption");assert.equal(intervals.size,0);
 tick+=200;for(const [i,t] of [...tasks])if(t.at<=tick){tasks.delete(i);t.f()}
 assert.equal(starts,1,"cancelled speech onend must not cancel pending recognition");
 window.speechSynthesis.speaking=true;await window.GenieBarge.watch();window.GenieBarge.stop();assert.equal(stopped,2);assert.equal(closed,1);
 el.checked=false;window.speechSynthesis.speaking=true;await window.GenieBarge.watch();assert.equal(intervals.size,0);
 console.log("PASS: mock media lifecycle, sustained interruption, synthesis cancellation, delayed recognition handoff, and microphone tracks released.");
})().catch(e=>{console.error(e);process.exitCode=1});

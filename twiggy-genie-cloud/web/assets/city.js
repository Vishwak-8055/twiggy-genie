"use strict";
(() => {
 // An original, local, orthographic 3D renderer. The route is intentionally schematic.
 const canvas=$("city-canvas"), scene=$("journey-scene"), ctx=canvas.getContext("2d");
 if(!ctx){$("city-left").disabled=true;$("city-right").disabled=true;return;}
 scene.classList.add("city-ready");
 const reduced=matchMedia("(prefers-reduced-motion: reduce)");
 const PI=Math.PI;let yaw=-PI/5,goalYaw=yaw,progress=0,goalProgress=0,active=false,frame=0,last=0,status=null;
 const road=[[-5.8,-3],[-2.25,-3],[-.05,-3],[-.05,2.75],[3.7,2.75],[5.65,2.75]];
 const pathLengths=[];let distance=0;
 for(let i=1;i<road.length;i++){const len=Math.hypot(road[i][0]-road[i-1][0],road[i][1]-road[i-1][1]);distance+=len;pathLengths.push(distance)}
 function pathAt(t){const d=Math.max(0,Math.min(1,t))*distance;let i=pathLengths.findIndex(x=>x>=d);if(i<0)i=pathLengths.length-1;const start=i?pathLengths[i-1]:0,part=(d-start)/(pathLengths[i]-start);return [road[i][0]+(road[i+1][0]-road[i][0])*part,road[i][1]+(road[i+1][1]-road[i][1])*part]}
 const buildings=[];
 // Deterministic procedural city blocks, individually modeled as three-dimensional volumes.
 let seed=727;const rand=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296);
 for(const x of [-6.4,-4.3,-2.2,2.0,4.1,6.1]){
  for(const z of [-5.4,-.9,5.1]){
   if(x<-4&&z===-.9||x>4&&z===5.1)continue;
   const w=.65+rand()*.48,d=.65+rand()*.55,h=.55+rand()*1.9;
   buildings.push({x,z,w,d,h,kind:"tower",lit:rand()>.4});
  }
 }
 // Kitchen and home are landmarks, not real restaurant geometry or addresses.
 buildings.push({x:-5.8,z:-.9,w:1.6,d:1.2,h:.82,kind:"kitchen"},{x:5.65,z:4.6,w:1.35,d:1.2,h:.92,kind:"home"});
 let W=1,H=1,S=1,CX=0,CY=0,c=1,s=0;
 function p(x,z,y=0){const a=x*c-z*s,b=x*s+z*c;return [CX+a*S,CY+b*S*.50-y*S*.86,b]}
 function poly(points,fill,stroke=null,width=1){ctx.beginPath();for(const [i,v]of points.entries()){if(!i)ctx.moveTo(v[0],v[1]);else ctx.lineTo(v[0],v[1])}ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}}
 const quad=(x1,z1,x2,z2,y=0)=>[p(x1,z1,y),p(x2,z1,y),p(x2,z2,y),p(x1,z2,y)];
 function line(points,color,width=1){ctx.beginPath();for(let i=0;i<points.length;i++){const v=points[i];i?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1])}ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineJoin="round";ctx.lineCap="round";ctx.stroke()}
 function label(text,point,color="#31543c"){
  ctx.save();ctx.font="600 11px system-ui";ctx.textAlign="center";const w=ctx.measureText(text).width+17;
  ctx.fillStyle="#ffffffed";ctx.strokeStyle=color+"75";ctx.lineWidth=1;ctx.beginPath();
  if(ctx.roundRect)ctx.roundRect(point[0]-w/2,point[1]-24,w,19,5);else ctx.rect(point[0]-w/2,point[1]-24,w,19);
  ctx.fill();ctx.stroke();ctx.fillStyle=color;ctx.fillText(text,point[0],point[1]-11);ctx.restore();
 }
 function box(b){
   const {x,z,w,d,h,kind}=b,l=x-w/2,r=x+w/2,f=z-d/2,k=z+d/2;
   const isKey=kind!=="tower", roof=kind==="kitchen"?"#ee9251":kind==="home"?"#d0e0ca":"#cbd8d4";
   const wallA=kind==="kitchen"?"#d19b6e":kind==="home"?"#9cb99b":"#9aaea9";
   const wallB=kind==="kitchen"?"#e7b487":kind==="home"?"#b9cbb0":"#b3c4bd";
   const edges=[[l,f,r,f],[r,f,r,k],[r,k,l,k],[l,k,l,f]];
   const visible=edges.map(([a,b,u,v],i)=>({a,b,u,v,i,depth:p((a+u)/2,(b+v)/2)[2]})).sort((a,b)=>b.depth-a.depth).slice(0,2).sort((a,b)=>a.depth-b.depth);
   for(const e of visible){
     const q=[p(e.a,e.b,0),p(e.u,e.v,0),p(e.u,e.v,h),p(e.a,e.b,h)];
     poly(q,e.i%2?wallA:wallB,"#60766a45",.6);
     const rows=Math.max(1,Math.floor(h/.28)),cols=kind==="tower"?3:2;
     for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){
       const t0=(col+.23)/cols,t1=(col+.67)/cols,yy=.13+row*(h-.15)/rows;
       if(yy+.11>h-.04)continue;
       const xa=e.a+(e.u-e.a)*t0,za=e.b+(e.v-e.b)*t0,xb=e.a+(e.u-e.a)*t1,zb=e.b+(e.v-e.b)*t1;
       poly([p(xa,za,yy),p(xb,zb,yy),p(xb,zb,yy+.11),p(xa,za,yy+.11)],isKey?"#fcf6e8":(b.lit&&(row+col+e.i)%3!==0?"#fdf5d9":"#6d91886b"));
     }
   }
   poly(quad(l,f,r,k,h),roof,"#8da19578",.75);
   if(kind==="tower"&&h>1.25)poly(quad(x-.19,z-.18,x+.19,z+.18,h+.025),"#8aaba2","#678c7b80",.6);
   if(isKey){const q=quad(l-.06,f-.06,r+.06,k+.06,h+.025);line([...q,q[0]],"#e64c24",1.5)}
 }
 function size(){
  const rect=canvas.getBoundingClientRect();if(rect.width<2||rect.height<2)return false;
  const dpr=Math.min(1.6,window.devicePixelRatio||1),w=Math.round(rect.width*dpr),h=Math.round(rect.height*dpr);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  W=rect.width;H=rect.height;ctx.setTransform(dpr,0,0,dpr,0,0);
  S=Math.min((W-36)/19,(H-95)/9.7);S=Math.max(10,S);CX=W*.51;CY=H*.52+(W<600?14:7);return true;
 }
 function draw(){
  if(!size())return;
  c=Math.cos(yaw);s=Math.sin(yaw);ctx.clearRect(0,0,W,H);
  const glow=ctx.createRadialGradient(W*.52,H*.49,5,W*.52,H*.49,Math.max(W,H)*.64);
  glow.addColorStop(0,"#fff9e9");glow.addColorStop(.55,"#e6ece1");glow.addColorStop(1,"#d1e1d5");
  ctx.fillStyle=glow;ctx.fillRect(0,0,W,H);
  // The city is an elevated physical slab with chamfered visual edges and depth.
  const g=quad(-7.6,-6.5,7.6,6.5,-.35);poly(g,"#b5c5b1","#8b9e8a88",1);
  poly(quad(-7.6,-6.5,7.6,6.5,0),"#e1e8db","#95aa9380",1);
  for(let i=-7;i<=7;i++)line([p(i,-6.5,.005),p(i,6.5,.005)],"#8aa28f28",.7);
  for(let i=-6;i<=6;i++)line([p(-7.6,i,.005),p(7.6,i,.005)],"#8aa28f28",.7);
  for(const z of [-3,2.75]){poly(quad(-7.35,z-.56,7.35,z+.56,.012),"#b9c9c1","#8ba69b8f",.8);
   for(let x=-7;x<7;x+=.8)line([p(x,z,.02),p(x+.36,z,.02)],"#ffffffad",1)}
  poly(quad(-.6,-6.35,.6,6.35,.018),"#b9c9c1","#8ba69b8f",.8);
  for(let z=-6;z<6;z+=.72)line([p(0,z,.024),p(0,z+.34,.024)],"#ffffffad",1);
  const mapped=road.map(([x,z])=>p(x,z,.035));
  ctx.save();ctx.shadowColor="#f57937";ctx.shadowBlur=19;line(mapped,"#e64c2433",S*.21);line(mapped,"#e64c24",S*.045+1);ctx.restore();
  const sorted=buildings.slice().sort((a,b)=>p(a.x,a.z)[2]-p(b.x,b.z)[2]);
  for(const b of sorted){poly(quad(b.x-b.w*.58,b.z-b.d*.57,b.x+b.w*.7,b.z+b.d*.74,.025),"#5c78613b");box(b)}
  const marker=pathAt(progress),q=p(marker[0],marker[1],.18);
  if(status&&status!=="CANCELLED"){ctx.save();ctx.shadowColor="#f17937";ctx.shadowBlur=17;ctx.beginPath();ctx.arc(q[0],q[1],7,0,2*PI);ctx.fillStyle="#e64c24";ctx.fill();ctx.strokeStyle="#fff8e8";ctx.lineWidth=1.4;ctx.stroke();ctx.shadowBlur=0;ctx.beginPath();ctx.arc(q[0],q[1],12,0,2*PI);ctx.strokeStyle="#e64c2466";ctx.stroke();ctx.restore()}
  label("Kitchen",p(-5.8,-.9,1.15));label("Your door",p(5.65,4.6,1.25),"#327448");
  if(status==="OUT_FOR_DELIVERY")label("Simulated transit",p(marker[0],marker[1],.2));
 }
 function tick(now){
  frame=0;if(!active||document.hidden)return;
  if(now-last<30){frame=requestAnimationFrame(tick);return}
  last=now;const speed=reduced.matches?1:.12;yaw+=(goalYaw-yaw)*speed;progress+=(goalProgress-progress)*speed;
  if(Math.abs(goalYaw-yaw)<.002)yaw=goalYaw;if(Math.abs(goalProgress-progress)<.002)progress=goalProgress;
  draw();if(yaw!==goalYaw||progress!==goalProgress)frame=requestAnimationFrame(tick);
 }
 function schedule(){if(active&&!frame&&!document.hidden)frame=requestAnimationFrame(tick)}
 document.addEventListener("twiggy:scene",e=>{active=e.detail==="journey";if(active)schedule();else if(frame){cancelAnimationFrame(frame);frame=0}});
 document.addEventListener("twiggy:journey-status",e=>{status=e.detail;goalProgress={PLACED:0,ACCEPTED:0,PREPARING:0,OUT_FOR_DELIVERY:.58,DELIVERED:1,CANCELLED:0}[status]??0;schedule()});
 $("city-left").onclick=()=>{goalYaw-=PI/10;schedule()};$("city-right").onclick=()=>{goalYaw+=PI/10;schedule()};
 if(window.ResizeObserver)new ResizeObserver(()=>schedule()).observe(canvas);else window.addEventListener("resize",schedule);
 document.addEventListener("visibilitychange",()=>{if(document.hidden&&frame){cancelAnimationFrame(frame);frame=0}else schedule()});
})();

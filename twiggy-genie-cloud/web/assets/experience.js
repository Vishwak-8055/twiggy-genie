"use strict";
(() => {
 const food=$("food-scene"), image=food.querySelector(".food-image");
 const reduce=matchMedia("(prefers-reduced-motion: reduce)");
 // Parallax is decorative only; no sensor or permission access. Pointer work is bounded.
 food.addEventListener("pointermove",e=>{
   if(reduce.matches||e.pointerType==="touch")return;
   const box=food.getBoundingClientRect();
   image.style.setProperty("--px",((e.clientX-box.left)/box.width-.5)*-9+"px");
   image.style.setProperty("--py",((e.clientY-box.top)/box.height-.5)*-7+"px");
 });
 food.addEventListener("pointerleave",()=>{image.style.setProperty("--px","0px");image.style.setProperty("--py","0px")});
})();

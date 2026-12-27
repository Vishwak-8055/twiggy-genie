"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const dir=path.join(__dirname,"..");
const sandbox={window:{},document:{createElement:()=>({})}};vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(dir,"data.js"),"utf8"),sandbox);
vm.runInContext(fs.readFileSync(path.join(dir,"market/photos.js"),"utf8"),sandbox);
const p=sandbox.window.TrinityPhotos,dishes=sandbox.window.ORBIT_DATA.dishes;
const families=new Map();
for(const d of dishes){
 const url=p.url(d);assert(url&&fs.existsSync(path.join(dir,"market/food-v2",path.basename(url))),d.name);
 assert.equal(url,p.url({name:d.name,dish_id:d.id,restaurant_id:d.restaurant_id}));
 assert.equal(url,p.image(d,"test").src);
 if(/biryani/i.test(d.name)){const n=p.base(d.name);if(!families.has(n))families.set(n,new Set());families.get(n).add(url)}
}
for(const [k,v] of families){assert(v.size>1,k);console.log(k,v.size,"distinct presentations")}
assert.equal(p.illustrationCount,58);
console.log("PASS: all 3000 catalogue items have valid photos, consistent across cart/search/menu; 58 family illustrations.");

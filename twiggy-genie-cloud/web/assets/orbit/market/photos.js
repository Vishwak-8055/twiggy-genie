/* Generated, dish-family illustrations; not exact restaurant servings. */
(()=>{
"use strict";
const files={"Aloo Paratha":"aloo-paratha.webp","Bhel Puri":"bhel-puri.webp","Butter Chicken":"butter-chicken.webp","Chettinad Chicken":"chettinad-chicken.webp","Chicken Kathi Roll":"chicken-kathi-roll.webp","Chilli Paneer":"chilli-paneer.webp","Chocolate Brownie":"chocolate-brownie.webp","Chole Bhature":"chole-bhature.webp","Crab Masala":"crab-masala.webp","Dabeli":"dabeli.webp","Dal Makhani":"dal-makhani.webp","Egg Biryani":"egg-biryani.webp","Egg Fried Rice":"egg-fried-rice.webp","Fish Fry":"fish-fry.webp","Fruit Custard":"fruit-custard.webp","Grilled Chicken Bowl":"grilled-chicken-bowl.webp","Gulab Jamun":"gulab-jamun.webp","Hyderabadi Chicken Biryani":"hyderabadi-chicken-biryani.webp","Idli Sambar":"idli-sambar.webp","Jeera Rice":"jeera-rice.webp","Kadai Paneer":"kadai-paneer.webp","Kung Pao Chicken":"kung-pao-chicken.webp","Lemon Rice":"lemon-rice.webp","Masala Dosa":"masala-dosa.webp","Medu Vada":"medu-vada.webp","Millet Khichdi":"millet-khichdi.webp","Mutton Biryani":"mutton-biryani.webp","Mysore Masala Dosa":"mysore-masala-dosa.webp","Paneer Biryani":"paneer-biryani.webp","Paneer Butter Masala":"paneer-butter-masala.webp","Paneer Tikka Salad":"paneer-tikka-salad.webp","Pani Puri":"pani-puri.webp","Pav Bhaji":"pav-bhaji.webp","Peanut Chikki":"peanut-chikki.webp","Prawn Curry":"prawn-curry.webp","Quinoa Salad":"quinoa-salad.webp","Rasmalai":"rasmalai.webp","Rava Upma":"rava-upma.webp","Rogan Josh":"rogan-josh.webp","Schezwan Fried Rice":"schezwan-fried-rice.webp","Sprouts Chaat":"sprouts-chaat.webp","Vada Pav":"vada-pav.webp","Veg Dum Biryani":"veg-dum-biryani.webp","Veg Hakka Noodles":"veg-hakka-noodles.webp","Veg Manchurian":"veg-manchurian.webp","Veg Thali (Coastal)":"veg-thali-coastal-.webp"};
const base=n=>String(n||"").replace(/ \((?:Regular|Large|Special|Combo)\)$/,"");
const variants={
 "Hyderabadi Chicken Biryani":4,"Veg Dum Biryani":4,"Paneer Biryani":2,"Egg Biryani":1,"Mutton Biryani":1
};
function stableIndex(id,n){let h=2166136261;for(const c of String(id)){h=Math.imul(h^c.charCodeAt(0),16777619)}return (h>>>0)%n}
const identity=d=>typeof d==="object"&&d?d.dish_id||d.id||d.restaurant_id:null;
function url(d,id){
 const name=base(typeof d==="object"&&d?d.name:d);
 if(!Object.prototype.hasOwnProperty.call(files,name))return null;
 const file=files[name],key=id||identity(d),n=variants[name];
 // Consistent assignment across result, detail, menu and cart. Different
 // catalogue dishes can share an illustration; these are not venue photos.
 if(n&&key){const variant=stableIndex(key,n+1);if(variant)return "/assets/orbit/market/food-v2/"+file.replace(".webp","-v"+variant+".webp")}
 return "/assets/orbit/market/food-v2/"+file
}
function image(d,cls,id){const name=base(typeof d==="object"&&d?d.name:d);const img=document.createElement("img");if(cls)img.className=cls;img.alt="AI-generated illustrative image of "+name+"; not a verified restaurant serving";img.loading="lazy";img.decoding="async";const src=url(d,id);if(src){img.src=src;const fallback=url(name);img.onerror=()=>{if(fallback&&img.src!==fallback&&!img.dataset?.fallback){if(img.dataset)img.dataset.fallback="1";img.src=fallback;return}img.onerror=null;img.alt="Illustrative dish image unavailable";img.classList?.add("trinity-image-unavailable");img.removeAttribute?.("src")}}else img.alt="Dish image unavailable";return img}
window.TrinityPhotos=Object.freeze({base,url,image,count:Object.keys(files).length,illustrationCount:Object.keys(files).length+Object.values(variants).reduce((a,b)=>a+b,0)});
})();

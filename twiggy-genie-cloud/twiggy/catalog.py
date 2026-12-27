import json, math
from pathlib import Path
from collections import defaultdict
from .models import Restaurant,Dish,Profile,MenuDish,RestaurantMatch,CENTRES,ALLERGENS
DATA=Path(__file__).resolve().parents[1]/"data"

class Catalog:
    def __init__(self):
        rs=[Restaurant.model_validate(x) for x in json.loads((DATA/"restaurants.json").read_text(encoding="utf-8"))]
        ds=[Dish.model_validate(x) for x in json.loads((DATA/"dishes.json").read_text(encoding="utf-8"))]
        self.restaurants={r.id:r for r in rs};self.dishes={d.id:d for d in ds}
        assert len(rs)==len(self.restaurants)==120 and len(ds)==len(self.dishes)==3000
        self.menus=defaultdict(list)
        for d in ds:
            assert d.restaurant_id in self.restaurants and set(d.allergens)<=ALLERGENS
            self.menus[d.restaurant_id].append(d)
        assert all(len(self.menus[r.id])==25 for r in rs)
    @staticmethod
    def distance(r,p):
        a,b=(p.lat,p.lng) if p.lat is not None else CENTRES[p.city]
        lat1,lat2=math.radians(a),math.radians(r.lat)
        dla=lat2-lat1;dlo=math.radians(r.lng-b)
        h=math.sin(dla/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlo/2)**2
        return 6371*2*math.asin(math.sqrt(min(1,h)))
    def eta(self,d,p):
        return d.prep_minutes+math.ceil(self.distance(self.restaurants[d.restaurant_id],p)*60/25)
    def blocked(self,d,p):
        r=self.restaurants[d.restaurant_id];out=[]
        if r.city!=p.city:out.append("OUTSIDE_CITY")
        if not r.is_open:out.append("RESTAURANT_CLOSED")
        if p.diet=="veg" and d.veg_type!="veg":out.append("DIET")
        if p.diet=="jain" and (d.veg_type!="veg" or not d.jain_friendly):out.append("DIET")
        if p.diet=="eggetarian" and d.veg_type=="nonveg":out.append("DIET")
        listed=set(d.allergens)
        # Additional conservative category rule for egg-class dishes.
        if d.veg_type=="egg":listed.add("egg")
        overlap=listed.intersection(p.allergens)
        if overlap:out.append("ALLERGEN:"+",".join(sorted(overlap)))
        return out
    def menu_dish(self,d,p):
        reasons=self.blocked(d,p)
        return MenuDish(**d.model_dump(),eta_minutes=self.eta(d,p),eligible=not reasons,blocked_reasons=reasons)
    def search(self,p,*,query=None,cuisine=None,city=None,max_price=None,min_rating=None,max_eta_minutes=None,min_spice=None,max_spice=None,limit=20,veg=None,diet=None,exclude_allergens=None,veg_type=None,match_limit=5,sort="rating",dish_query=None,restaurant_name=None,diagnostics=None):
        # Sequential aggregate diagnostics explain exclusions without exposing
        # blocked menu items or relaxing authenticated profile restrictions.
        stats={"city_matches":0,"open_matches":0,"diet_matches":0,"allergen_matches":0,"budget_matches":0,"eta_matches":0,"eligible_matches":0,"min_safe_price":None,"fastest_within_budget":None}
        result=[]
        for r in self.restaurants.values():
            if r.city!=p.city or (city and city!=r.city):continue
            if cuisine and cuisine.lower() not in r.cuisine.lower():continue
            if restaurant_name and r.name.casefold()!=restaurant_name.casefold():continue
            if min_rating is not None and r.rating<min_rating:continue
            matches=[]
            for d in self.menus[r.id]:
                if query and query.casefold() not in (r.name+" "+d.name+" "+r.cuisine).casefold():continue
                if dish_query and dish_query.casefold() not in d.name.casefold():continue
                stats["city_matches"]+=1
                if not r.is_open:continue
                stats["open_matches"]+=1
                blocked=self.blocked(d,p)
                if "DIET" in blocked:continue
                if veg_type is not None and d.veg_type!=veg_type:continue
                if veg is True and d.veg_type!="veg":continue
                if diet=="veg" and d.veg_type!="veg":continue
                if diet=="jain" and (d.veg_type!="veg" or not d.jain_friendly):continue
                if diet=="eggetarian" and d.veg_type=="nonveg":continue
                stats["diet_matches"]+=1
                if blocked or (set(d.allergens)|({"egg"} if d.veg_type=="egg" else set())) & set(exclude_allergens or []):continue
                stats["allergen_matches"]+=1
                if stats["min_safe_price"] is None or d.price<stats["min_safe_price"]:stats["min_safe_price"]=d.price
                if d.price>min(p.budget,max_price if max_price is not None else p.budget):continue
                stats["budget_matches"]+=1
                eta=self.eta(d,p)
                if stats["fastest_within_budget"] is None or eta<stats["fastest_within_budget"]:stats["fastest_within_budget"]=eta
                if max_eta_minutes is not None and eta>max_eta_minutes:continue
                stats["eta_matches"]+=1
                if min_spice is not None and d.spice_level<min_spice:continue
                if max_spice is not None and d.spice_level>max_spice:continue
                stats["eligible_matches"]+=1
                matches.append(self.menu_dish(d,p))
            if matches:
                matches.sort(key=lambda d:((d.price,d.eta_minutes,-d.rating,d.id) if sort=="price" else (d.eta_minutes,d.price,-d.rating,d.id) if sort=="eta" else (-d.rating,d.eta_minutes,d.price,d.id)))
                result.append(RestaurantMatch(id=r.id,name=r.name,city=r.city,cuisine=r.cuisine,rating=r.rating,is_open=r.is_open,price_band=r.price_band,distance_km=round(self.distance(r,p),2),matching_dishes=matches[:match_limit],match_count=len(matches),min_price=min(d.price for d in matches),eta_minutes=min(d.eta_minutes for d in matches)))
        if diagnostics is not None:diagnostics.update(stats)
        return sorted(result,key=lambda r:((r.matching_dishes[0].price,r.matching_dishes[0].eta_minutes,-r.rating,r.id) if sort=="price" else (r.matching_dishes[0].eta_minutes,r.matching_dishes[0].price,-r.rating,r.id) if sort=="eta" else (-r.matching_dishes[0].rating,r.eta_minutes,-r.rating,r.id)))[:limit]
    def public_restaurant(self,r):
        # Raw restaurant descriptions are untrusted and NEVER exposed to the agent.
        return {"id":r.id,"name":r.name,"city":r.city,"cuisine":r.cuisine,"rating":r.rating,"is_open":r.is_open,"open_hours":r.open_hours}

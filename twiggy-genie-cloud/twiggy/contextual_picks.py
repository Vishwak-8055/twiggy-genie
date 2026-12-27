"""Read-only weather, mood and local-time picks using authenticated catalogue constraints."""
import asyncio
import math
import random
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import httpx
from .models import CENTRES
from .commerce import CommerceError

CITY_ORDER = ("Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune")
WEATHER = {
    "rainy": ("Medu Vada", "Vada Pav", "Pav Bhaji", "Chole Bhature", "Medu Vada", "Vada Pav"),
    "hot": ("Lemon Rice", "Fruit Custard", "Quinoa Salad", "Fruit Custard", "Lemon Rice", "Fruit Custard"),
    "cold": ("Veg Dum Biryani", "Aloo Paratha", "Paneer Biryani", "Dal Makhani", "Paneer Biryani", "Aloo Paratha"),
    "cloudy": ("Masala Dosa", "Bhel Puri", "Dabeli", "Chilli Paneer", "Veg Hakka Noodles", "Pav Bhaji"),
    "humid": ("Sprouts Chaat", "Idli Sambar", "Lemon Rice", "Quinoa Salad", "Sprouts Chaat", "Idli Sambar"),
    "clear": ("Masala Dosa", "Veg Thali", "Quinoa Salad", "Dal Makhani", "Lemon Rice", "Veg Thali"),
}
MOODS = {
    "happy": ("Chocolate Brownie", "Rasmalai", "Biryani"),
    "comfort": ("Millet Khichdi", "Dal Makhani", "Aloo Paratha", "Idli Sambar"),
    "tired": ("Idli Sambar", "Rava Upma", "Lemon Rice", "Veg Thali"),
    "craving": ("Chilli Paneer", "Chettinad Chicken", "Schezwan Fried Rice"),
    "celebration": ("Veg Dum Biryani", "Paneer Biryani", "Gulab Jamun", "Veg Thali"),
    "fitness": ("Grilled Chicken Bowl", "Quinoa Salad", "Sprouts Chaat", "Paneer Tikka Salad"),
    "stressed": ("Millet Khichdi", "Dal Makhani", "Aloo Paratha", "Idli Sambar"),
    "date": ("Paneer Biryani", "Veg Dum Biryani", "Chilli Paneer", "Gulab Jamun", "Chocolate Brownie"),
    "street": ("Pani Puri", "Bhel Puri", "Dabeli", "Vada Pav", "Pav Bhaji"),
    "sweet": ("Chocolate Brownie", "Fruit Custard", "Rasmalai", "Gulab Jamun"),
    "surprise": (),
}
TIMES = {
    "Breakfast": ("Idli Sambar", "Rava Upma", "Masala Dosa", "Medu Vada", "Aloo Paratha"),
    "Lunch": ("Veg Thali", "Lemon Rice", "Biryani", "Dal Makhani", "Grilled Chicken Bowl"),
    "Evening snacks": ("Medu Vada", "Vada Pav", "Pav Bhaji", "Bhel Puri", "Pani Puri", "Dabeli"),
    "Dinner": ("Biryani", "Veg Thali", "Dal Makhani", "Veg Hakka Noodles", "Paneer Butter Masala"),
    "Late-night": ("Idli Sambar", "Lemon Rice", "Biryani", "Veg Hakka Noodles", "Aloo Paratha"),
}
MODES = frozenset(("weather", "time", *MOODS))

def period(now=None):
    h = (now or datetime.now(ZoneInfo("Asia/Kolkata"))).astimezone(ZoneInfo("Asia/Kolkata")).hour
    return "Breakfast" if 5<=h<11 else "Lunch" if 11<=h<16 else "Evening snacks" if 16<=h<19 else "Dinner" if 19<=h<23 else "Late-night"

def parse_weather(raw):
    current = raw["current"]
    t, humidity, code = float(current["temperature_2m"]), float(current["relative_humidity_2m"]), int(current["weather_code"])
    if not math.isfinite(t) or not math.isfinite(humidity) or not -80<=t<=65 or not 0<=humidity<=100:
        raise ValueError("Invalid weather reading")
    if code in (51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99):
        label, category = "Rain / showers", "rainy"
        if code>=95: label="Thunderstorms"
    elif code in (71,73,75,77,85,86): label,category="Snow","cold"
    else:
        label={0:"Clear",1:"Mostly clear",2:"Partly cloudy",3:"Cloudy",45:"Fog",48:"Fog"}.get(code)
        if label is None: raise ValueError("Unknown weather code")
        category="hot" if t>=32 else "cold" if t<=18 else "humid" if humidity>=75 else "cloudy" if code in (1,2,3,45,48) else "clear"
    return {"temperature":round(t),"humidity":round(humidity),"label":label,"category":category,"observed_at":str(current["time"]),"source":"Open-Meteo"}

class WeatherCache:
    def __init__(self):
        self.values={}; self.locks={}
    async def get(self,city):
        async with self.locks.setdefault(city,asyncio.Lock()):
            now=time.monotonic()
            if city in self.values and self.values[city][0]>now:return self.values[city][1]
            lat,lng=CENTRES[city]
            try:
                async with httpx.AsyncClient(timeout=2.5,trust_env=False,follow_redirects=False) as client:
                    r=await client.get("https://api.open-meteo.com/v1/forecast",params={"latitude":lat,"longitude":lng,"current":"temperature_2m,relative_humidity_2m,weather_code","timezone":"Asia/Kolkata"})
                    r.raise_for_status()
                    value=parse_weather(r.json())
            except (httpx.HTTPError,ValueError,KeyError,TypeError,OverflowError):
                value=None
            self.values[city]=(time.monotonic()+(900 if value else 60),value)
            return value

def build_picks(c,uid,mode,weather=None,weather_city=None,now=None):
    if mode not in MODES: raise ValueError("Unknown recommendation mode")
    with c.tx() as db:
        p=c._profile(db,uid); cart=c._cart(db,uid);ctx=c._request_context(db,uid)
        if weather_city!=p.city:weather=None
        out={"city":p.city,"mode":mode,"period":period(now),"weather":weather,"items":[],"matched":False,"message":"","remaining":min(p.budget,ctx.get("budget") if ctx.get("budget") is not None else p.budget)-cart.total}
        if ctx.get("unverified_exclusions"):
            out["message"]="Review your unverified ingredient exclusions before choosing food.";return out
        if db.execute("SELECT 1 FROM group_checkout WHERE user_id=?",(uid,)).fetchone():
            out["message"]="Review your shared cart before choosing individual recommendations.";return out
        try:c._validate_cart(db,uid,cart)
        except CommerceError:
            out["message"]="Your existing cart needs review before adding recommendations.";return out
        if out["remaining"]<=0:
            out["message"]="No remaining meal budget. Review your cart or budget.";return out
        if mode=="weather" and not weather:
            out["message"]="Live weather is unavailable. Try a mood or local-time suggestion.";return out
        preferred=(WEATHER[weather["category"]][CITY_ORDER.index(p.city)],*WEATHER[weather["category"]]) if mode=="weather" else TIMES[out["period"]] if mode=="time" else MOODS[mode]
        rows=c.catalog.search(p,limit=120,match_limit=25,max_price=out["remaining"],diet=ctx.get("diet"),veg_type="nonveg" if ctx.get("diet")=="nonveg" else None,exclude_allergens=ctx.get("exclude",[]),max_eta_minutes=ctx.get("eta"),min_spice=ctx.get("min_spice"),max_spice=ctx.get("max_spice"))
        # Never propose a new restaurant as an addable item when a different restaurant already owns the cart.
        allowed={i.restaurant_id for i in cart.items}
        pool=[(d,r) for r in rows if not allowed or r.id in allowed for d in r.matching_dishes]
        def key(pair):
            d,r=pair
            hit=next((i for i,n in enumerate(preferred) if n.casefold() in d.name.casefold()),len(preferred))
            return (hit,d.eta_minutes,-d.rating,d.price,d.id) if mode=="tired" else (hit,r.distance_km,d.eta_minutes,-d.rating,d.price,d.id)
        pool.sort(key=key)
        if mode=="surprise":random.SystemRandom().shuffle(pool)
        else:pool=[pair for pair in pool if key(pair)[0]<len(preferred)]
        seen=set()
        for d,r in pool:
            base=d.name.split(" (")[0]
            if base in seen:continue
            seen.add(base);out["items"].append({**d.model_dump(),"restaurant":r.name,"restaurant_name":r.name,"cuisine":r.cuisine,"distance_km":r.distance_km})
            if len(out["items"])>=3:break
        out["matched"]=bool(out["items"])
        out["message"]=((weather["category"].capitalize()+"-weather picks" if mode=="weather" else out["period"]+" picks" if mode=="time" else "Catalogue-matching picks")+" · current meal restrictions applied." if out["matched"] else "No matching dishes with your current location, cart and restrictions. Try another mood or explore food.")
        if mode=="fitness" and out["items"]:out["message"]+=" Nutrition values are not verified."
        return out

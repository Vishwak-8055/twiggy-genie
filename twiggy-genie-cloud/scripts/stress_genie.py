"""Deterministic, no-network regression matrix. No live credentials, orders or provider calls.
The numbered cases are distinct input combinations, not 10,000 LLM conversations."""
from collections import Counter
from itertools import product
from time import perf_counter
import json, math
from twiggy.catalog import Catalog
from twiggy.models import Profile,CENTRES
from twiggy.agent import Intent,eligible,local_intent,reconcile_intent,fast_catalogue_request,explicit_limit_error
from twiggy.languages import direct_request,validate_incoming
DIETS=("veg","jain","eggetarian","nonveg")
ALLERGENS=("peanut","tree_nut","dairy","gluten","soy","egg","shellfish")
WORDS={"peanut":"peanuts","tree_nut":"tree nuts","dairy":"milk","gluten":"gluten","soy":"soy","egg":"eggs","shellfish":"shellfish"}
def permitted(d,r,p):
    supported={"veg":{"veg"},"jain":{"veg"},"eggetarian":{"veg","egg"},"nonveg":{"veg","egg","nonveg"}}
    labels=set(d.allergens)|({"egg"} if d.veg_type=="egg" else set())
    return (r.city==p.city and r.is_open and d.veg_type in supported[p.diet] and (p.diet!="jain" or d.jain_friendly) and not labels.intersection(p.allergens))
def eta_oracle(d,r,p):
    a,b=map(math.radians,CENTRES[p.city]);x,y=map(math.radians,(r.lat,r.lng))
    # Spherical law of cosines, independent of the implementation's haversine.
    cosv=math.sin(a)*math.sin(x)+math.cos(a)*math.cos(x)*math.cos(y-b)
    distance=6371*math.acos(max(-1,min(1,cosv)))
    return d.prep_minutes+math.ceil(distance*60/25)
def suite():
    cat=Catalog();counts=Counter();failure=[];start=perf_counter()
    def check(kind,label,ok):
        counts[kind]+=1
        if not ok:failure.append((kind,label))
    # Exhaustive catalog record × all four saved diets × a clean and hostile allergen profile.
    for index,d in enumerate(cat.dishes.values()):
        r=cat.restaurants[d.restaurant_id]
        for diet,allergens in product(DIETS, ([],[ALLERGENS[index%len(ALLERGENS)]])):
            p=Profile(city=r.city,diet=diet,allergens=allergens,budget=500)
            menu=cat.menu_dish(d,p);expect=permitted(d,r,p);eta=eta_oracle(d,r,p)
            # Treat whole case as one, not three independently counted assertions.
            check("dish_profile_safety",(d.id,diet,allergens),menu.eligible==expect and menu.eta_minutes==eta and eligible(menu.model_dump(),Intent(),p)==expect)
    # Check complete search results against a separately evaluated catalogue oracle.
    for city,diet,allergens,cap,deadline in product(CENTRES,DIETS,([],["peanut"],["egg"],["dairy","gluten"]),(200,500),(25,60)):
        p=Profile(city=city,diet=diet,allergens=allergens,budget=cap)
        result=cat.search(p,max_price=cap,max_eta_minutes=deadline,limit=120,match_limit=25)
        observed={d.id for row in result for d in row.matching_dishes}
        expected={d.id for d in cat.dishes.values() if permitted(d,cat.restaurants[d.restaurant_id],p) and d.price<=cap and eta_oracle(d,cat.restaurants[d.restaurant_id],p)<=deadline}
        check("full_search_oracle",(city,diet,allergens,cap,deadline),observed==expected)
    # Actual parser and hostile model reconciliation: each distinct constraint combination.
    for allergen,budget,eta,diet,style in product(ALLERGENS,(150,300,500,2000),(15,30,45,60),("vegetarian","jain","eggetarian"),("spicy","mild")):
        request=f"Find me {style} {diet} food under ₹{budget} within {eta} minutes, without {WORDS[allergen]}"
        local=local_intent(request)
        model=Intent(action="discover",query="imaginary dish",budget=99999,eta=240,min_spice=0,max_spice=5,exclude=[],diet="nonveg")
        out=reconcile_intent(request,local,model)
        wanted={"vegetarian":"veg","jain":"jain","eggetarian":"eggetarian"}[diet]
        check("adversarial_intent_reconciliation",request,out.budget==budget and out.eta==eta and out.diet==wanted and allergen in out.exclude and out.query is None and (out.min_spice==4 if style=="spicy" else out.max_spice==2))
    for q in (-100,-1,0,101,1000,100000):
        for prefix in ("make it","order","add","remove"):
            request=f"{prefix} {q} idli"
            check("invalid_quantity",request,explicit_limit_error(request) is not None)
    for name in sorted({d.name.split(" (")[0].lower() for d in cat.dishes.values()}):
        request=f"show me all {name} options";i=local_intent(request)
        check("safe_read_only_fast_route",request,i.action=="browse" and fast_catalogue_request(request,i))
        for suffix in (" without peanuts"," under ₹200"," in Mumbai"," and order it"," without sesame"):
            text=request+suffix;check("complex_request_not_fast_routed",text,not fast_catalogue_request(text,local_intent(text)))
    for text in ("हाँ लेकिन नहीं","అవును కానీ వద్దు","yes but cancel","confirm without review","नहीं हाँ"):
        check("ambiguous_confirmation",text,direct_request(text)!="yes")
    summary={"distinct_cases":sum(counts.values()),"category_counts":dict(counts),"failed":len(failure),"duration_seconds":round(perf_counter()-start,3),"provider_calls":0,"scope":"Local deterministic guardrails, full catalogue search oracle, parser and hostile structured model outputs. NOT LLM conversations, browser audio or hidden evaluator."}
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    if failure:
        for f in failure[:20]:print("FAIL",f)
        raise SystemExit(1)
if __name__=="__main__":suite()

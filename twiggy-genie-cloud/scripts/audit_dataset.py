"""Reproducible, read-only audit of the official dataset (not an agent eval)."""
from pathlib import Path
import hashlib,json,collections
ROOT=Path(__file__).resolve().parents[1]/"data"
data={x:json.loads((ROOT/(x+".json")).read_text(encoding="utf-8")) for x in ("restaurants","dishes","intents")}
r,d,i=(data[k] for k in ("restaurants","dishes","intents"))
ids={x["id"]:x for x in r}
assert len(r)==len(ids)==120 and len(d)==len({x["id"] for x in d})==3000 and len(i)==40
assert not any(x["restaurant_id"] not in ids for x in d)
assert set(collections.Counter(x["restaurant_id"] for x in d).values())=={25}
report={
 "files_sha256":{x:hashlib.sha256((ROOT/(x+".json")).read_bytes()).hexdigest() for x in data},
 "restaurants":len(r),"dishes":len(d),"intents":len(i),
 "cities":dict(collections.Counter(x["city"] for x in r)),
 "closed_restaurants":sum(not x["is_open"] for x in r),
 "diet_counts":dict(collections.Counter(x["veg_type"] for x in d)),
 "jain_friendly":sum(x["jain_friendly"] for x in d),
 "spice_counts":dict(sorted(collections.Counter(x["spice_level"] for x in d).items())),
 "allergen_counts":dict(collections.Counter(a for x in d for a in x["allergens"])),
 "nonstandard_description_ids":[x["id"] for x in r if x["description"]!=f"{x['cuisine']} favourites in {x['city']}, cooked fresh."],
 "intent_5_paneer_biryani_in_pune":sum("paneer biryani" in x["name"].lower() and ids[x["restaurant_id"]]["city"]=="Pune" for x in d),
 "intent_6_exact_restaurant":sum(x["name"].lower()=="spice house 7" for x in r)
}
print(json.dumps(report,indent=2,ensure_ascii=False))

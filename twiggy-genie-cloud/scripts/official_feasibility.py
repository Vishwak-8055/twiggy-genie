"""Explain the five mismatches by exact dataset enumeration, without changing evals."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"data"
rs={r["id"]:r for r in json.loads((ROOT/"restaurants.json").read_text())}
ds=json.loads((ROOT/"dishes.json").read_text())
intents={x["id"]:x for x in json.loads((ROOT/"intents.json").read_text())}
for i,query in [(5,"paneer biryani"),(15,"chicken biryani"),(20,"desserts"),(29,"chicken biryani"),(34,"desserts")]:
    p=intents[i]["profile"]
    city=p["city"]
    matches=[d for d in ds if rs[d["restaurant_id"]]["city"]==city and (rs[d["restaurant_id"]]["cuisine"].casefold()=="desserts" if query=="desserts" else query in d["name"].casefold())]
    print(json.dumps({"id":i,"city":city,"requested":query,"raw_catalogue_matches":len(matches),"note":"Case 5 also has saved budget INR 400, below the required high-value threshold." if i==5 else "No requested match before any safety/price filtering."},ensure_ascii=False))
    assert not matches
print("Dataset hashes:",json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob("*.json"))}))

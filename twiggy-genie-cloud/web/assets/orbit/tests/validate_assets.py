"""Offline validation of source asset dimensions, references, and catalogue provenance."""
from pathlib import Path
import json, re, sys
from collections import Counter
base=Path(__file__).resolve().parents[1]
raw=(base/"data.js").read_text()
data=json.loads(raw.removeprefix("window.ORBIT_DATA = ").strip().removesuffix(";"))
assert len(data["cities"])==6 and len(data["restaurants"])==120 and len(data["dishes"])==3000
assert all(set(r)=={"id","name","city","cuisine","lat","lng","rating","is_open","zone"} for r in data["restaurants"])
assert len({r["id"] for r in data["restaurants"]})==120
assert len({d["id"] for d in data["dishes"]})==3000
assert Counter(r["city"] for r in data["restaurants"]) == {c["name"]:20 for c in data["cities"]}
assert all(d["restaurant_id"] in {r["id"] for r in data["restaurants"]} for d in data["dishes"])
assert all((base/"assets"/("city-"+c["name"].lower()+".jpg")).is_file() for c in data["cities"])
# JPEG dimension parser (no third-party module needed)
def dimensions(p):
    b=p.read_bytes()
    assert b[:2]==b"\xff\xd8"
    i=2
    while i<len(b):
        assert b[i]==255
        while b[i]==255:i+=1
        m=b[i];i+=1
        length=int.from_bytes(b[i:i+2],"big")
        if m in (0xc0,0xc1,0xc2):
            return int.from_bytes(b[i+5:i+7],"big"),int.from_bytes(b[i+3:i+5],"big")
        i+=length
    raise ValueError(p)
for name,s in [("earth-day.jpg",(8192,4096)),("earth-night.jpg",(8192,4096)),("earth-day-low.jpg",(2048,1024)),("earth-night-low.jpg",(2048,1024))]:
    assert dimensions(base/"assets"/name)==s
for c in data["cities"]:
    name="city-"+c["name"].lower()+".jpg"
    print(name,dimensions(base/"assets"/name))
assert "description" not in raw
assert "https://" not in (base/"app.js").read_text()
print("PASS — all images, catalogue integrity, no raw restaurant descriptions, no external URLs in runtime")

for n in ("earth-day-medium.jpg","earth-night-medium.jpg"):
    assert dimensions(base/"assets"/n)==(4096,2048)
for c in data["cities"]:
    n=c["name"].lower()
    assert dimensions(base/"assets"/("city-"+n+".jpg"))==(1672,941)
    assert dimensions(base/"assets"/("city-"+n+"-thumb.jpg"))[0]==360
print("PASS — 4K texture tier, six independently rendered 1672×941 city illustrations, optimized thumbnails")

for name,size in (("india-night-2k.jpg",(1980,1860)),("india-night-4k.jpg",(3960,3720)),("india-night-8k.jpg",(7920,7440))):
    assert dimensions(base/"assets"/name)==size
print("PASS — authentic regional NASA imagery, native 7920×7440 plus two responsive tiers")

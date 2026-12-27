"""Isolated profile/Favourites tests. No existing DB, keys, model calls or charges."""
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from twiggy.server import create_app

def run(path):
    profile={"city":"Hyderabad","diet":"nonveg","allergens":["peanut"],"budget":5000,"address":"Test address"}
    with TestClient(create_app(path)) as c:
        def req(method,url,h=None,body=None,status=200):
            r=c.request(method,url,headers=h,json=body)
            assert r.status_code==status,(url,r.status_code,r.text[:300])
            return r.json()
        def guest():
            t=req("POST","/api/eval/token",body=profile)["token"]
            return {"Authorization":"Bearer "+t}
        a,b=guest(),guest()
        req("GET","/api/hub",status=401)
        before=req("GET","/api/cart",a)
        r=req("POST","/api/hub/search",a,{"scope":"marketplace","message":"chicken biryani"})
        assert r["restaurants"]
        d=r["restaurants"][0]["matching_dishes"][0];rid=d["restaurant_id"]
        for k,i in [("dish",d["id"]),("restaurant",rid)]:
            req("PUT",f"/api/hub/favourites/{k}/{i}",a)
            req("PUT",f"/api/hub/favourites/{k}/{i}",a)
        assert len(req("GET","/api/hub",a)["favourites"])==2
        assert not req("GET","/api/hub",b)["favourites"]
        req("DELETE",f"/api/hub/favourites/dish/{d['id']}",b)
        assert len(req("GET","/api/hub",a)["favourites"])==2
        req("PUT","/api/hub/favourites/dish/invalid",a,status=404)
        s=req("GET","/api/hub",a)["settings"];s.update(phone="+91 1234567890",contact_email="contact@example.test",birthday="2000-01-01",language="te-IN",appearance="dark",notifications=False)
        assert req("PUT","/api/hub/settings",a,s)==s
        assert req("GET","/api/hub",b)["settings"]!=s
        req("PUT","/api/hub/settings",a,{**s,"birthday":"2999-01-01"},status=400)
        req("POST","/api/hub/register",a,{"email":"user@example.test","password":"testPassword1"})
        assert req("GET","/api/account",a)["kind"]=="registered"
        login=req("POST","/api/auth/login",body={"email":"user@example.test","password":"testPassword1"})
        other={"Authorization":"Bearer "+login["token"]}
        req("POST","/api/hub/password",a,{"current":"wrong","new":"testPassword2"},status=403)
        req("POST","/api/hub/password",a,{"current":"testPassword1","new":"testPassword2"})
        req("GET","/api/hub",other,status=401)
        req("POST","/api/auth/login",body={"email":"user@example.test","password":"testPassword1"},status=401)
        req("POST","/api/auth/login",body={"email":"user@example.test","password":"testPassword2"})
        req("POST","/api/hub/support",a,{"kind":"feedback","message":"Test support request."})
        assert len(req("GET","/api/hub/activity",a)["tickets"])==1
        assert not req("GET","/api/hub/activity",b)["tickets"]
        code=req("GET","/api/hub/activity",a)["referral_code"]
        req("POST","/api/hub/referral",a,{"code":code},status=400)
        req("POST","/api/hub/referral",b,{"code":code})
        req("POST","/api/hub/referral",b,{"code":code},status=409)
        assert req("GET","/api/hub/activity",a)["points"]==10
        for q in ["checkout","remove one","make it two","chicken biryani","spicy vegetarian food under ₹300 within 30 minutes without peanuts"]:
            req("POST","/api/hub/search",a,{"scope":"restaurants","message":q})
        assert req("GET","/api/cart",a)==before
        assert not req("GET","/api/orders",a)
    with TestClient(create_app(path)) as c:
        assert len(req("GET","/api/hub",a)["favourites"])==2
        assert req("GET","/api/hub",a)["settings"]==s
        req("DELETE",f"/api/hub/favourites/dish/{d['id']}",a)
        assert len(req("GET","/api/hub",a)["favourites"])==1
    print("PASS: authenticated favourites, duplicate handling, isolation, persistence, profile settings, guest registration preserving data, password rotation and revocation, saved support requests, referral protections, and read-only search.")
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:run(str(Path(d)/"hub.sqlite"))

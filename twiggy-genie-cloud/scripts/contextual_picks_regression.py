"""Isolated HTTP recommendation checks; weather injected, no real orders."""
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient
from twiggy.server import create_app
from twiggy.contextual_picks import MODES, CITY_ORDER, WEATHER, parse_weather, period, WeatherCache

def main():
    assert [period(datetime(2026,12,27,h,tzinfo=ZoneInfo("Asia/Kolkata"))) for h in (7,13,17,20,1)]==["Breakfast","Lunch","Evening snacks","Dinner","Late-night"]
    def reading(code,t=24,h=45):
        return parse_weather({"current":{"temperature_2m":t,"relative_humidity_2m":h,"weather_code":code,"time":"2026-12-27T12:00"}})
    for code,t,h,expected in [(61,34,90,"rainy"),(0,34,40,"hot"),(0,12,90,"cold"),(3,24,40,"cloudy"),(0,27,90,"humid"),(0,24,40,"clear")]:
        assert reading(code,t,h)["category"]==expected
    n=0
    with tempfile.TemporaryDirectory() as tmp:
        app=create_app(db_path=str(Path(tmp)/"test.sqlite"),eval_enabled=True)
        with TestClient(app) as client:
            assert client.get("/api/contextual-picks").status_code==401
            for city in CITY_ORDER:
                for diet in ("veg","nonveg","jain","eggetarian"):
                    token=client.post("/api/eval/token",json={"city":city,"diet":diet,"allergens":["peanut"],"budget":300}).json()["token"]
                    headers={"Authorization":"Bearer "+token}
                    uid=app.state.commerce.authenticate(token)[0]
                    app.state.commerce.save_agent_context(uid,{"budget":250,"exclude":["tree_nut"],"eta":35})
                    before=client.get("/api/cart",headers=headers).json()
                    for mode in sorted(MODES):
                        with patch.object(WeatherCache,"get",return_value=reading(61)):
                            resp=client.get("/api/contextual-picks",params={"mode":mode},headers=headers)
                        assert resp.status_code==200,resp.text
                        data=resp.json()
                        assert data["city"]==city and len(data["items"])<=3
                        for d in data["items"]:
                            cat=app.state.commerce.catalog
                            assert cat.restaurants[d["restaurant_id"]].city==city and cat.restaurants[d["restaurant_id"]].is_open
                            assert not cat.blocked(cat.dishes[d["id"]],app.state.commerce.profile(uid))
                            assert d["price"]<=250 and d["eta_minutes"]<=35 and not {"peanut","tree_nut"}&set(d["allergens"])
                        n+=1
                    assert client.get("/api/cart",headers=headers).json()==before
                    assert client.get("/api/orders",headers=headers).json()==[]
                    with patch.object(WeatherCache,"get",return_value=None):
                        assert not client.get("/api/contextual-picks?mode=weather",headers=headers).json()["items"]
                    app.state.commerce.save_agent_context(uid,{"unverified_exclusions":["unknown"]})
                    assert not client.get("/api/contextual-picks?mode=surprise",headers=headers).json()["items"]
                    assert client.get("/api/contextual-picks?mode=invalid",headers=headers).status_code==422
                    client.post("/api/auth/logout",headers=headers)
            # Every weather category/city must be grounded in actual catalogue dishes.
            catalog=app.state.commerce.catalog
            for kind,names in WEATHER.items():
                for city,name in zip(CITY_ORDER,names):
                    if kind!="clear":assert any(name in d.name and catalog.restaurants[d.restaurant_id].city==city for d in catalog.dishes.values()),(kind,city,name)
    print(f"PASS: {n} authenticated recommendation scenarios, 24 weather-outage and unknown-allergen checks, local-time and weather classification, no order or cart modification.")
if __name__=="__main__":main()

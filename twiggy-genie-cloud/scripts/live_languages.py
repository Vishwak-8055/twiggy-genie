"""Opt-in actual model test via the running local Genie service; uses model quota.
Creates fresh evaluation users; no orders are placed; no personal profile or key read."""
import httpx
CASES=[
 ("hi-IN","मुझे 300 रुपये से कम में तीखा शाकाहारी खाना चाहिए, 30 मिनट के अंदर और मूंगफली के बिना।"),
 ("te-IN","300 రూపాయల లోపు, 30 నిమిషాల్లో వచ్చే కారంగా ఉన్న శాకాహార భోజనం కావాలి, పల్లీలు లేకుండా."),
]
def main():
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=120,trust_env=False) as c:
        c.get("/health").raise_for_status()
        for lang,request in CASES:
            token=c.post("/api/eval/token",json={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":300}).raise_for_status().json()["token"]
            h={"Authorization":"Bearer "+token}
            try:
                result=c.post("/api/genie/chat",headers=h,json={"message":request,"language":lang}).raise_for_status().json()
                print(lang,result["kind"],result.get("input_translation"),result.get("output_translation"),result["message"],flush=True)
                assert result.get("input_translation")=="model","Actual translation service did not succeed"
                assert result["language"]==lang
                assert result["parser"]=="llm","Actual intent model did not succeed"
                assert result["kind"]=="preview","Expected eligible preview"
                cart=c.get("/api/cart",headers=h).raise_for_status().json()
                assert cart["items"] and cart["total"]<=300 and cart["eta_minutes"]<=30
                assert all(x["veg_type"]=="veg" and "peanut" not in x["allergens"] and x["spice_level"]>=4 for x in cart["items"])
                assert not c.get("/api/orders",headers=h).raise_for_status().json()
            finally:
                c.delete("/api/cart",headers=h).raise_for_status()
                c.post("/api/auth/logout",headers=h).raise_for_status()
        print("PASS: actual Hindi and Telugu model interpretation, translated responses, safe MCP previews; no checkout.")
if __name__=="__main__":main()

"""Optional real Chromium end-to-end check. Uses an isolated evaluation account.
Run against a local test server, never against a real delivery system."""
import argparse,os,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument("--base",default="http://127.0.0.1:8000");p.add_argument("--screens",type=Path);args=p.parse_args()
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM_PATH") or None)
    for width,height in ((1440,900),(1024,768),(768,1024),(390,844)):
        page=browser.new_page(viewport={"width":width,"height":height})
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(args.base);page.wait_for_url("**/assets/orbit/index.html")
        page.locator("#india").wait_for()
        assert page.locator("#intro").count()==0
        assert page.locator("#cities button").count()==6
        assert page.locator("#pins button").count()==6
        page.wait_for_function("window.OrbitDiagnostics?.highResolution === true")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert "daytime" in page.locator("#render-status").inner_text().lower()
        assert page.locator(".map-full").count()==0
        if args.screens:
            args.screens.mkdir(parents=True,exist_ok=True);page.screenshot(path=args.screens/f"india-{width}.png",full_page=True)
        page.locator("#cities button").filter(has_text="Hyderabad").click()
        page.locator("#areas").wait_for()
        assert page.locator("#area-title").inner_text()=="Hyderabad"
        page.locator("#back-cities").click();page.locator("#india").wait_for()
        page.locator("#cities button").filter(has_text="Hyderabad").click()
        page.locator("#zones button").first.click()
        # Real guest form varies by auth state. Use authenticated isolated eval user
        # to validate live app without mutating any existing user.
        response=page.request.post(args.base+"/api/eval/token",data={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":350})
        assert response.ok
        token=response.json()["token"]
        page.evaluate("(token)=>{sessionStorage.setItem('twiggy_token',token);sessionStorage.setItem('twiggy_orbit_seen_v1','1')}",token)
        page.goto(args.base+"/?orbit=return")
        page.wait_for_function("typeof state!=='undefined' && state.profile?.city==='Hyderabad'")
        page.locator("#crown-address").wait_for(state="visible")
        page.locator("#crown-address-text").fill("Test building, Hyderabad 500001")
        page.locator("#crown-address-save").click()
        page.locator("#crown-address").wait_for(state="hidden")
        page.locator(".crown-dish").first.wait_for()
        page.locator("#message").fill("Show me all biryani options")
        page.locator("#message").press("Enter")
        page.wait_for_function("document.querySelectorAll('.option-card').length>0 && !document.getElementById('send').disabled")
        assert page.locator("#total").inner_text()=="₹0"
        assert page.locator(".option-card").count()>=2
        page.locator("#message").fill("select 1st option")
        page.locator("#message").press("Enter")
        page.wait_for_function("state.cart?.items?.length === 1 && !document.getElementById('send').disabled")
        assert page.locator("#total").inner_text()!="₹0"
        assert page.locator("#confirm").is_hidden()
        assert page.locator("#atlas-cart-count").inner_text()=="1"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), "Horizontal overflow after results"
        page.locator("#message").fill("review order")
        page.locator("#message").press("Enter")
        page.locator("#crown-payment").wait_for(state="visible")
        assert page.locator("#confirm").is_hidden()
        page.locator('[data-pay="upi"]').click()
        page.wait_for_function("!document.getElementById('confirm').classList.contains('hidden') && !document.getElementById('send').disabled")
        assert page.locator("#atlas-payment").input_value()=="upi"

        page.on("dialog",lambda d:d.accept())
        page.locator("#clear-cart").click()
        page.wait_for_function("state.cart?.items?.length === 0 && !document.getElementById('send').disabled")
        page.locator("#genie-language").select_option("te-IN")
        page.locator("#message").fill("మసాలా దోస")
        page.locator("#message").press("Enter")
        page.wait_for_function("document.getElementById('chatlog').lastElementChild.textContent.includes('ఎంపిక') && !document.getElementById('send').disabled")
        assert page.locator("#total").inner_text()=="₹0"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if args.screens:page.screenshot(path=args.screens/f"genie-{width}.png",full_page=True)
        assert errors==[],errors
        page.close()
        print(f"PASS: {width}×{height} real Chromium, India first, city/zone selection, authenticated browser search, ordinal cart preview, cart clear, Telugu response, no order, no horizontal overflow, no JS errors")
    browser.close()

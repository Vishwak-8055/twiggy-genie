"""Optional desktop/mobile pixel geometry and computed colours (requires Playwright Chromium)."""
import os
from scripts import stress_mcp_conversations as runner

async def test_all(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
        for width,height in [(1440,900),(390,844)]:
            p=await browser.new_page(viewport={"width":width,"height":height})
            errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
            r=await p.request.post(base+"/api/eval/token",data={"city":"Hyderabad","diet":"nonveg","allergens":[],"budget":5000,"address":"Test address"})
            token=(await r.json())["token"]
            await p.add_init_script(f"sessionStorage.setItem('twiggy_token',{token!r});sessionStorage.setItem('twiggy_orbit_seen_v1','1')")
            await p.goto(base+"/?orbit=return")
            await p.wait_for_function("typeof state!=='undefined' && state.profile?.city==='Hyderabad' && !!window.GenieClarity")
            await p.locator("#live-composer").wait_for()
            await p.evaluate("document.documentElement.dataset.hubAppearance='dark'")
            b=await p.locator("#live-composer").bounding_box()
            assert b and b["y"]+b["height"]>=height-12 and b["x"]>=0 and b["x"]+b["width"]<=width+1,b
            await p.evaluate("window.scrollTo(0,document.body.scrollHeight)")
            assert abs((await p.locator("#live-composer").bounding_box())["y"]-b["y"])<4
            await p.locator('[data-mode="restaurants"]').click()
            assert not await p.locator("#live-composer").is_visible()
            await p.locator(".trinity-restaurant").first.wait_for()
            assert await p.locator(".trinity-heading h2").evaluate("e=>getComputedStyle(e).color")=="rgb(19, 35, 45)"
            bubble=p.locator(".hub-assistant");await bubble.wait_for()
            old=await bubble.bounding_box();assert old
            await p.mouse.move(old["x"]+old["width"]/2,old["y"]+old["height"]/2)
            await p.mouse.down();await p.mouse.move(width*.30,height*.44,steps=10);await p.mouse.up()
            moved=await bubble.bounding_box();assert abs(moved["x"]-old["x"])>20
            assert not await p.locator(".hub-scope-panel").is_visible()
            await bubble.click();await p.locator(".hub-scope-panel").wait_for()
            panel=await p.locator(".hub-scope-panel").bounding_box()
            assert panel and panel["x"]>=0 and panel["y"]>=0 and panel["x"]+panel["width"]<=width+1 and panel["y"]+panel["height"]<=height+1
            await p.locator('[data-mode="marketplace"]').click()
            assert not await p.locator("#live-composer").is_visible()
            await p.locator('[data-mode="genie"]').click()
            assert await p.locator("#live-composer").is_visible()
            assert not await bubble.is_visible()
            assert not errors,errors
            print(f"PASS: browser {width}×{height}, fixed composer, drag versus click, panel containment and dark-surface contrast.",flush=True)
            await p.close()
        await browser.close()

if __name__=="__main__":
    runner.test_all=test_all
    runner.main()

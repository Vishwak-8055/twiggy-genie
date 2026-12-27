"""Real Chromium browser checks against an isolated backend. No external model or payments."""
import os
from scripts import stress_mcp_conversations as runner

async def test_all(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
        for width,height in [(1920,1080),(1440,900),(1280,720),(1024,768),(960,720),(768,1024),(390,844),(320,700)]:
            p=await browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
            errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
            r=await p.request.post(base+"/api/eval/token",data={"city":"Hyderabad","diet":"nonveg","allergens":[],"budget":5000,"address":"Test address"})
            token=(await r.json())["token"]
            await p.add_init_script(f"sessionStorage.setItem('twiggy_token',{token!r});sessionStorage.setItem('twiggy_orbit_seen_v1','1')")
            await p.goto(base+"/?orbit=return")
            await p.wait_for_function("typeof state!=='undefined' && state.profile?.city==='Hyderabad' && !!window.GenieFlow")
            assert not await p.locator("#flow-cart").is_visible()
            assert not await p.locator(".crown-cartbar").is_visible()
            b=await p.locator("#live-composer").bounding_box()
            assert b and b["height"]<155 and b["width"]<=850 and b["x"]>=0 and b["y"]+b["height"]<=height,b
            assert "blur" in await p.locator("#live-composer").evaluate("e=>getComputedStyle(e).backdropFilter")
            await p.locator(".flow-more-button").click()
            assert await p.locator("#genie-language").is_visible()
            await p.keyboard.press("Escape")
            assert await p.locator("#genie-language").is_visible()
            assert await p.locator(".emerald-speak").is_visible()
            await p.locator("#atlas-cart").click()
            assert await p.locator("#flow-cart").is_visible()
            assert await p.locator("#flow-cart .table-area").is_visible()
            await p.locator(".flow-close").click()
            assert not await p.locator("#flow-cart").is_visible()
            await p.locator("#message").fill("chicken biryani")
            await p.locator("#send").click()
            await p.wait_for_function("!state.busy && document.querySelectorAll('#recommendations .option-card').length>1")
            await p.wait_for_timeout(350)
            box=await p.locator("#recommendations").bounding_box()
            assert box and 0<=box["y"]<height-100,box
            assert not await p.locator("#flow-cart").is_visible()
            if width>=1000:
                chat=await p.locator(".command-dock").bounding_box()
                assert chat and box["x"]+box["width"]<=chat["x"]+2,(chat,box)
                near=await p.locator("#crown-nearby").bounding_box()
                studio=await p.locator(".atlas-studio").bounding_box()
                assert near and studio and near["x"]+near["width"]<=studio["x"]+2,(near,studio)
                assert await p.locator(".atlas-studio").evaluate("e=>e.open")
            await p.locator("#message").fill("add option 1")
            await p.locator("#send").click()
            await p.wait_for_function("!state.busy && state.cart?.items?.length===1")
            assert await p.locator("#recommendations .option-card").count()>1
            assert not await p.locator("#flow-cart").is_visible()
            mini=await p.locator(".flow-mini-cart").bounding_box()
            assert mini and mini["x"]>=0 and mini["x"]+mini["width"]<=width+1 and mini["y"]>=0 and mini["y"]+mini["height"]<=height+1,mini
            assert await p.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Horizontal page overflow after adding"
            if width<1000:
                chat=await p.locator(".command-dock").bounding_box()
                result=await p.locator("#recommendations").bounding_box()
                assert chat and result and chat["y"]+chat["height"]<=result["y"]+2,(chat,result)
            await p.locator("#atlas-cart").click()
            assert await p.locator("#cart-details").is_visible()
            assert await p.locator("#atlas-cart-count").inner_text()=="1"
            assert await p.locator(".flow-mini-name").inner_text()=="Items: 1"
            await p.locator(".flow-close").click()
            await p.locator('[data-mode="marketplace"]').click()
            await p.locator("#catalog-query").fill("dosa")
            await p.locator("#catalog-form button[type=submit]").click()
            await p.wait_for_function("document.querySelectorAll('#catalog-results .market-card').length>0 && document.querySelector('#catalog-status').textContent.includes('matching dishes')")
            await p.wait_for_timeout(350)
            box=await p.locator("#catalog-status").bounding_box()
            assert box and 0<=box["y"]<height-40,box
            assert not await p.locator("#live-composer").is_visible()
            assert not errors,errors
            print(f"PASS: {width}×{height} glass composer, compact controls, cart drawer, real MCP search/add retained results and Marketplace automatic scroll",flush=True)
            await p.close()
        await browser.close()
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()

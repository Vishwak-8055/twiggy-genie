"""Optional real Chromium profile / scoped assistant regression in isolated server."""
import os
from scripts import stress_mcp_conversations as runner
async def test_all(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
        for width,height in [(1440,900),(390,844)]:
            page=await browser.new_page(viewport={"width":width,"height":height})
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            r=await page.request.post(base+"/api/eval/token",data={"city":"Hyderabad","diet":"nonveg","allergens":["peanut"],"budget":5000,"address":"Test address"})
            token=(await r.json())["token"]
            await page.add_init_script(f"sessionStorage.setItem('twiggy_token',{token!r});sessionStorage.setItem('twiggy_orbit_seen_v1','1')")
            await page.goto(base+"/?orbit=return")
            await page.wait_for_function("typeof state!=='undefined' && state.profile?.city==='Hyderabad' && !!window.OrbitProfile")
            await page.locator(".crown-dish .hub-heart").first.wait_for()
            await page.locator(".crown-dish .hub-heart").first.click()
            await page.wait_for_function("document.querySelector('#hub-count').textContent==='1'")
            await page.locator("#hub-favs").click()
            await page.locator(".hub-favourite-card").first.wait_for()
            await page.locator(".hub-dialog .hub-close").click()
            await page.locator("#profile-open").click()
            await page.locator(".hub-menu-entry").filter(has_text="Personal details").click()
            await page.get_by_label("Display name").fill("Vivek")
            await page.get_by_role("button",name="Save changes").click()
            await page.locator(".hub-status").filter(has_text="Saved.").wait_for()
            await page.locator(".hub-dialog .hub-close").click()
            await page.locator(".crown-greeting").filter(has_text="Vivek").wait_for()
            await page.locator('[data-mode="restaurants"]').click()
            assert not await page.locator("#live-composer").is_visible()
            await page.locator(".hub-assistant").click()
            await page.get_by_label("Search this catalogue").fill("chicken biryani")
            await page.locator(".hub-scope-form button").click()
            await page.locator(".hub-scope-row").first.wait_for()
            assert "No cart changes" in await page.locator(".hub-scope-results").inner_text()
            await page.locator(".hub-scope-panel .hub-close").click()
            await page.locator('[data-mode="marketplace"]').click()
            assert not await page.locator("#live-composer").is_visible()
            await page.locator('[data-mode="genie"]').click()
            assert await page.locator("#live-composer").is_visible()
            assert await page.locator("#handsfree-toggle").is_visible()
            assert not errors,errors
            print(f"PASS: Chromium {width}x{height}, persistent hearts, profile edit and greeting, scoped assistant and composer placement.",flush=True)
            await page.close()
        await browser.close()
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()

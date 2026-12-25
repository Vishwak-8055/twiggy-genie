"""Optional desktop/mobile browser test. Needs playwright and a working Chromium.
Start Twiggy locally on port 8000 first. Creates an isolated simulated demo account."""
import os,argparse
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument("--base",default="http://127.0.0.1:8000");args=p.parse_args()
with sync_playwright() as pw:
    options={"headless":True}
    if os.getenv("CHROMIUM_PATH"):options["executable_path"]=os.environ["CHROMIUM_PATH"]
    browser=pw.chromium.launch(**options)
    page=browser.new_page(viewport={"width":1440,"height":1000})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(args.base)
    page.locator("#start").click()
    page.locator("#allergens input[value=peanut]").check()
    page.locator("#auth-submit").click()
    page.locator("#auth-dialog").wait_for(state="hidden")
    page.locator("[data-prompt]").first.click()
    page.locator("#confirm").wait_for(state="visible")
    page.wait_for_function("!document.getElementById('confirm').disabled")
    assert page.locator("#total").inner_text()!="₹0"
    page.screenshot(path="browser-desktop.png",full_page=True)
    page.locator("#confirm").click()
    page.wait_for_function("document.getElementById('order-details').textContent.includes('PLACED')")
    page.locator("[data-view=orders]").click()
    page.locator(".order-card").wait_for()
    page.locator("[data-view=preferences]").click()
    page.locator("#memory-enabled").check()
    page.wait_for_function("document.getElementById('toast').textContent.includes('saved')")
    page.locator("[data-view=home]").click()
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path="browser-mobile.png",full_page=True)
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    assert not errors,errors
    browser.close()
print("Browser smoke passed")

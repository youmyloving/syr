"""Start the real app and perform a mobile smoke test with Chromium/Playwright.

Optional (not a runtime dependency): pip install playwright; playwright install chromium.
Set CHROMIUM to an existing Chromium binary, or use Playwright's browser.
Run from the root: python3 tests/mobile_flow.py [--screenshots ./artifacts]
Requests are restricted to the temporary local service. No real messages/orders.
"""
import argparse
import os
import pathlib
import re
import shutil
import urllib.parse

from test_api import LocalServer
from playwright.sync_api import sync_playwright, expect


def run_flow(screenshots=None):
    if screenshots:
        screenshots=pathlib.Path(screenshots)
        screenshots.mkdir(parents=True,exist_ok=True)
    s=LocalServer()
    failures=[]
    outside=[]
    try:
        s.start()
        with sync_playwright() as pw:
            execpath=os.environ.get("CHROMIUM") or shutil.which("chromium")
            kwargs={"executable_path":execpath} if execpath else {}
            browser=pw.chromium.launch(headless=True, **kwargs)
            def context(width=390):
                ctx=browser.new_context(viewport={"width":width,"height":844},screen={"width":width,"height":844},
                    is_mobile=True,has_touch=True,device_scale_factor=1,locale="ru-RU",reduced_motion="reduce")
                def network(route):
                    h=urllib.parse.urlparse(route.request.url).hostname
                    if h in ("127.0.0.1",None): route.continue_()
                    else: outside.append(h); route.abort()
                ctx.route("**/*",network)
                def events(page):
                    page.on("pageerror",lambda e: failures.append(str(e)))
                    page.on("dialog",lambda dialog: dialog.accept())
                ctx.on("page",events)
                return ctx
            def shot(page,name):
                if screenshots:
                    page.screenshot(path=str(screenshots/(name+".png")),animations="disabled")
            def fitted(page):
                report=page.evaluate("""() => ({inner:window.innerWidth,body:document.body.scrollWidth,
                                      doc:document.documentElement.scrollWidth})""")
                assert max(report["body"],report["doc"])<=report["inner"]+1,report
            do_flow(s,browser,context,shot,fitted)
            browser.close()
        assert not failures,failures
        assert not outside,outside
    finally:
        s.close()


def do_flow(s,browser,context,shot,fitted):
    def nav(page,key):
        page.locator('#nav [data-go="'+key+'"]').click()
    def state(page,value):
        expect(page.locator("main .pill")).to_have_class(re.compile(r"\b"+value+r"\b"),timeout=20000)
    ctx=context(390); page=ctx.new_page()
    page.goto(s.base+"/")
    expect(page.locator(".card")).to_have_count(70)
    for width in (320,390,768,1280,390):
        page.set_viewport_size({"width":width,"height":844})
        fitted(page)
    shot(page,"01-storefront")
    page.locator("#searchBox").fill("моцарелла")
    expect(page.locator(".card")).to_have_count(1)
    page.locator('[data-fav="mozzarella"]').click()
    nav(page,"saved"); expect(page.locator(".card")).to_have_count(1)
    page.locator('.image-btn[data-product="mozzarella"]').click()
    expect(page.get_by_role("dialog")).to_be_visible()
    for _ in range(2): page.locator('#sheet [data-step="pick"][data-d="1"]').click()
    expect(page.locator("#pickQty")).to_contain_text("3")
    shot(page,"02-product"); fitted(page)
    page.locator("#pickBtn").click()
    # User's selection survives an ordinary browser reload.
    page.reload(); nav(page,"cart")
    expect(page.locator("#linePrice0")).to_contain_text(re.compile(r"1\s?140"))
    expect(page.locator(".basket-line .step")).to_contain_text("3")
    fitted(page); shot(page,"03-cart")
    page.locator('main [data-go="checkout"]').click()
    c=page.locator("#checkout")
    c.locator('[name="city"]').select_option(label="Москва")
    c.get_by_text("Доставка",exact=True).first.click()
    c.locator('[name="address"]').fill("Тестовая улица, 10")
    c.locator('[name="name"]').fill("Демо")
    c.locator('[name="phone"]').fill("+7 999 000-00-01")
    expect(page.locator("#quoteArea")).to_contain_text("По согласованию")
    fitted(page); shot(page,"04-checkout")
    # Simulate lost success response, after API actually persisted the order.
    # User should be able to retry, without an extra order in the operator list.
    def drop_one(route):
        if route.request.method=="POST":
            response=route.fetch()
            assert response.status==201
            response.dispose()
            route.abort("failed")
        else: route.continue_()
    page.route("**/api/orders",drop_one)
    page.locator("#submitOrder").click()
    expect(page.locator("#actionError")).to_be_visible()
    expect(page.locator("#submitOrder")).to_be_enabled()
    page.unroute("**/api/orders",drop_one)
    page.locator("#submitOrder").click()
    state(page,"new")
    page.set_viewport_size({"width":320,"height":740}); fitted(page)
    page.set_viewport_size({"width":390,"height":844})
    # Customer can correct quantities and contact before confirmation.
    page.locator('[data-act="editOrder"]').click()
    page.locator('[data-step="cart"][data-d="-1"]').click()
    page.locator('main [data-go="checkout"]').click()
    page.locator('#checkout [name="comment"]').fill("Проверка изменения")
    page.locator("#submitOrder").click()
    state(page,"new")
    expect(page.locator("main")).to_contain_text("Проверка изменения")
    expect(page.locator(".line-order")).to_contain_text("×2")
    # Independent operator context: no use of customer's session/cookies.
    opctx=context(390); op=opctx.new_page()
    op.goto(s.base+"/?operator=1")
    expect(op.locator("button[data-order]")).to_have_count(1)
    op.locator("button[data-order]").click()
    op.locator('[data-act="weigh"]').click()
    op.locator('#weighForm [name="g0"]').fill("405")
    op.locator('#weighForm [name="shipping"]').fill("250")
    fitted(op); shot(op,"05-operator")
    op.locator('#weighForm button[type="submit"]').click(); state(op,"awaiting")
    expect(op.locator('[data-order-action="dispatch"]')).to_have_count(0)
    # No manual refresh; buyer must see the operator's update via polling.
    state(page,"awaiting")
    expect(page.locator(".summary-total")).to_contain_text(re.compile(r"1\s?060"))
    fitted(page); shot(page,"06-confirmation")
    page.locator('[data-order-action="accept"]').click(); state(page,"confirmed")
    state(op,"confirmed")
    op.locator('[data-order-action="dispatch"]').click(); state(op,"dispatched")
    state(page,"dispatched")
    op.locator('[data-order-action="complete"]').click(); state(op,"done")
    state(page,"done")
    expect(page.locator(".timeline li")).to_have_count(6)
    # The historical alternate entry also serves the rebuilt store.
    mobile=context(320); alt=mobile.new_page(); alt.goto(s.base+"/index1.html")
    expect(alt.locator(".card")).to_have_count(70); fitted(alt)
    mobile.close();opctx.close();ctx.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--screenshots",help="Optional directory for synthetic screenshots")
    args=parser.parse_args()
    run_flow(args.screenshots)
    print("PASS: mobile browser flow, no external traffic or JavaScript errors.")

"""Debug: see what GoComet actually renders."""
import asyncio

async def debug():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        ctx = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        )
        page = await ctx.new_page()

        captured = []
        async def on_response(resp):
            try:
                if resp.status == 200 and "json" in resp.headers.get("content-type",""):
                    url = resp.url
                    if any(k in url.lower() for k in ("schedule","sailing","voyage","transit")):
                        body = await resp.json()
                        captured.append({"url": url, "data": body})
            except Exception:
                pass
        page.on("response", on_response)

        print("Navigating to GoComet...")
        await page.goto("https://www.gocomet.com/sailing-schedule", timeout=30000)
        print(f"URL after load: {page.url}")
        await page.wait_for_timeout(4000)

        # Screenshot
        await page.screenshot(path="gocomet_debug.png", full_page=False)
        print("Screenshot saved: gocomet_debug.png")

        # Find all inputs
        inputs = await page.query_selector_all("input")
        print(f"\nInputs found ({len(inputs)}):")
        for inp in inputs:
            ph = await inp.get_attribute("placeholder") or ""
            nm = await inp.get_attribute("name") or ""
            tp = await inp.get_attribute("type") or ""
            cl = await inp.get_attribute("class") or ""
            vis = await inp.is_visible()
            print(f"  type={tp!r} name={nm!r} placeholder={ph!r} class={cl[:40]!r} visible={vis}")

        # Find all buttons
        btns = await page.query_selector_all("button")
        print(f"\nButtons found ({len(btns)}):")
        for btn in btns[:10]:
            txt = (await btn.inner_text() or "").strip()[:50]
            tp = await btn.get_attribute("type") or ""
            print(f"  type={tp!r} text={txt!r}")

        # Page title
        title = await page.title()
        print(f"\nPage title: {title!r}")

        # Captured API calls
        print(f"\nCaptured API calls: {len(captured)}")
        for c in captured:
            print(f"  {c['url'][:100]}")

        await browser.close()

asyncio.run(debug())

"""BrowserManager - Playwright connect_over_cdp ke Chrome port 9222"""
import yaml
from pathlib import Path
from playwright.async_api import async_playwright

class BrowserManager:
    def __init__(self, config_path="config.yaml"):
        with open(config_path) as f:
            cfg = yaml.safe_load(f)
        self.cdp_url = cfg["chrome"]["cdp_url"]
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def connect(self):
        self.playwright = await async_playwright().start()
        print(f"[Browser] Connect CDP {self.cdp_url} ...")
        self.browser = await self.playwright.chromium.connect_over_cdp(self.cdp_url)
        contexts = self.browser.contexts
        if not contexts:
            raise RuntimeError("No browser context, pastikan Chrome punya tab")
        self.context = contexts[0]
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        print(f"[Browser] Connected: {self.page.url}")
        return self.page

    async def disconnect(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

"""Shared Playwright browser setup for JS-rendered pages."""

from contextlib import asynccontextmanager

from playwright.async_api import Browser, async_playwright

from .logging_config import get_logger
from .user_agent import USER_AGENT

log = get_logger(__name__)


@asynccontextmanager
async def get_browser():
    """Yield a headless Chromium browser instance."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        log.info("browser_launched")
        try:
            yield browser
        finally:
            await browser.close()
            log.info("browser_closed")


@asynccontextmanager
async def get_page(browser: Browser):
    """Yield a page with reasonable defaults."""
    context = await browser.new_context(user_agent=USER_AGENT)
    page = await context.new_page()
    try:
        yield page
    finally:
        await page.close()
        await context.close()

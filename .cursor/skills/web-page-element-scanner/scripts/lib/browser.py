from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


@dataclass
class BrowserSession:
    playwright: Playwright
    browser: Browser
    context: BrowserContext
    page: Page

    def close(self) -> None:
        try:
            self.context.close()
        finally:
            try:
                self.browser.close()
            finally:
                self.playwright.stop()


def launch_session(
    *,
    headless: bool = True,
    storage_state: str | Path | None = None,
    user_data_dir: str | Path | None = None,
    viewport: dict[str, int] | None = None,
) -> BrowserSession:
    """Launch Chromium. Prefer storage_state for login; never bypass auth."""
    pw = sync_playwright().start()
    viewport = viewport or {"width": 1440, "height": 900}

    if user_data_dir:
        context = pw.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=headless,
            viewport=viewport,
            locale="zh-CN",
        )
        browser = context.browser  # type: ignore[assignment]
        page = context.pages[0] if context.pages else context.new_page()
        return BrowserSession(pw, browser, context, page)  # type: ignore[arg-type]

    browser = pw.chromium.launch(headless=headless)
    ctx_kwargs: dict = {"viewport": viewport, "locale": "zh-CN"}
    if storage_state:
        path = Path(storage_state)
        if not path.is_file():
            pw.stop()
            raise FileNotFoundError(f"storage_state not found: {path}")
        ctx_kwargs["storage_state"] = str(path)
    context = browser.new_context(**ctx_kwargs)
    page = context.new_page()
    return BrowserSession(pw, browser, context, page)


@contextmanager
def browser_session(**kwargs) -> Iterator[BrowserSession]:
    session = launch_session(**kwargs)
    try:
        yield session
    finally:
        session.close()

from __future__ import annotations

import time
from typing import Any

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


def wait_for_page_stable(
    page: Page,
    *,
    extra_wait_ms: int = 0,
    network_idle_timeout_ms: int = 8000,
    render_timeout_ms: int = 10000,
    layout_settle_ms: int = 1200,
    max_layout_checks: int = 5,
) -> dict[str, Any]:
    """Open already navigated page: wait DOM + bounded network + render + layout settle.

    Never block forever on Network Idle (websockets / polling pages).
    """
    notes: list[str] = []
    stable = True

    try:
        page.wait_for_load_state("domcontentloaded", timeout=render_timeout_ms)
        notes.append("DOMContentLoaded ok")
    except PlaywrightTimeoutError:
        stable = False
        notes.append("DOMContentLoaded timeout")

    try:
        page.wait_for_load_state("networkidle", timeout=network_idle_timeout_ms)
        notes.append("networkidle ok")
    except PlaywrightTimeoutError:
        notes.append(
            "networkidle not reached within timeout "
            f"({network_idle_timeout_ms}ms); continue for WS/polling pages"
        )

    # fonts
    try:
        page.evaluate(
            """async () => {
              if (document.fonts && document.fonts.ready) {
                await Promise.race([
                  document.fonts.ready,
                  new Promise(r => setTimeout(r, 3000))
                ]);
              }
            }"""
        )
        notes.append("fonts ready (or timed out at 3s)")
    except Exception as exc:  # noqa: BLE001
        notes.append(f"font wait skipped: {exc}")

    # animations / transitions: wait a short fixed window
    page.wait_for_timeout(400)
    notes.append("brief animation settle 400ms")

    # main content heuristic
    try:
        page.wait_for_function(
            """() => {
              const body = document.body;
              if (!body) return false;
              const text = (body.innerText || '').trim();
              const nodes = body.querySelectorAll('*').length;
              return text.length > 20 || nodes > 30;
            }""",
            timeout=render_timeout_ms,
        )
        notes.append("main content heuristic ok")
    except PlaywrightTimeoutError:
        stable = False
        notes.append("main content heuristic timeout — page may be blank or blocked")

    # layout stability: compare document height / sample rects
    prev_sig: str | None = None
    for i in range(max_layout_checks):
        sig = page.evaluate(
            """() => {
              const h = Math.max(
                document.body ? document.body.scrollHeight : 0,
                document.documentElement ? document.documentElement.scrollHeight : 0
              );
              const sample = Array.from(document.querySelectorAll('header,nav,main,footer,[role=main],h1,h2'))
                .slice(0, 12)
                .map(el => {
                  const r = el.getBoundingClientRect();
                  return [el.tagName, Math.round(r.top), Math.round(r.left), Math.round(r.width), Math.round(r.height)].join(':');
                })
                .join('|');
              return h + '##' + sample;
            }"""
        )
        if prev_sig is not None and sig == prev_sig:
            notes.append(f"layout settled after check {i + 1}")
            break
        prev_sig = sig
        page.wait_for_timeout(layout_settle_ms)
    else:
        notes.append("layout still changing after max checks; scan may be incomplete")
        stable = False

    if extra_wait_ms > 0:
        page.wait_for_timeout(extra_wait_ms)
        notes.append(f"extra wait {extra_wait_ms}ms")

    return {
        "stable": stable,
        "notes": notes,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def navigate_and_wait(
    page: Page,
    url: str,
    *,
    navigation_timeout_ms: int = 45000,
    **wait_kwargs: Any,
) -> dict[str, Any]:
    notes: list[str] = []
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=navigation_timeout_ms)
        notes.append(f"navigated to {page.url}")
    except PlaywrightTimeoutError as exc:
        notes.append(f"navigation timeout: {exc}")
        return {"stable": False, "notes": notes, "error": "navigation_timeout"}

    result = wait_for_page_stable(page, **wait_kwargs)
    result["notes"] = notes + result["notes"]
    return result

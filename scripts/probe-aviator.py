#!/usr/bin/env python3
"""Read-only inspection of a manually opened, authorized Aviator page."""
import argparse
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, Error as PlaywrightError

INSPECT = r"""() => {
  const visible = e => e.getClientRects().length > 0 &&
    getComputedStyle(e).visibility !== 'hidden';
  const hint = e => ({
    tag: e.tagName.toLowerCase(),
    classes: [...e.classList].filter(c => /^[\w-]{1,80}$/.test(c)).slice(0, 8),
    attributes: [...e.attributes].map(a => a.name).filter(n =>
      n.startsWith('data-') || n === 'role' || n.startsWith('aria-')).slice(0, 16)
  });
  const candidates = new Map();
  const modes = [];
  let count = 0;
  for (const e of document.querySelectorAll('body *')) {
    if (e.children.length || !visible(e)) continue;
    const text = (e.textContent || '').trim();
    if (/^\d+(?:[.,]\d+)?\s*[xх×]$/i.test(text)) {
      count++;
      const chain = [];
      for (let p = e, i = 0; p && i < 4; p = p.parentElement, i++) chain.push(hint(p));
      const key = JSON.stringify(chain);
      if (!candidates.has(key) && candidates.size < 12) candidates.set(key, chain);
    }
    if (/^(demo( mode)?|real( mode)?|practice( mode)?|демо( режим)?|демо-режим|реальный режим)$/i.test(text) && modes.length < 8) {
      let controls = [];
      for (let p = e, i = 0; p && i < 5; p = p.parentElement, i++) {
        controls = [...p.querySelectorAll('input[type=checkbox],[role=switch],[aria-checked]')]
          .filter(visible).slice(0, 5).map(c => ({
            ...hint(c),
            checked: c.matches('input[type=checkbox]') ? c.checked : null,
            ariaChecked: ['true','false'].includes(c.getAttribute('aria-checked'))
                ? c.getAttribute('aria-checked') : null
          }));
        if (controls.length) break;
      }
      modes.push({label: text, elements: controls});
    }
  }
  return {coefficient_candidates: count, selector_hints: [...candidates.values()], mode_hints: modes};
}"""

def frame_origin(url):
    try:
        parsed = urlsplit(url)
        if parsed.scheme in ("http", "https") and parsed.hostname:
            return parsed.scheme + "://" + parsed.hostname
    except ValueError:
        pass
    return "local-or-opaque"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path.home() / "aviator-browser-profile")
    parser.add_argument("--seconds", type=int, default=300)
    args = parser.parse_args()
    if not 30 <= args.seconds <= 900:
        parser.error("--seconds must be between 30 and 900")
    if args.profile.resolve() == (Path.home() / "browser-profile").resolve():
        parser.error("Do not use the active Lucky Jet browser profile")
    args.profile.mkdir(mode=0o700, parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            str(args.profile), headless=False, chromium_sandbox=True,
            viewport=None, args=["--start-maximized"])
        try:
            print("Open the authorized Aviator page manually in the new Chromium window.", flush=True)
            print("No clicks, bets, credentials, requests or session tokens are recorded by this script.", flush=True)
            seen = set()
            deadline = time.monotonic() + args.seconds
            while time.monotonic() < deadline:
                pages = browser.pages
                if not pages:
                    break
                for page in pages:
                    for frame in page.frames:
                        try:
                            info = frame.evaluate(INSPECT)
                            if not info["selector_hints"] and not info["mode_hints"]:
                                continue
                            record = {"origin": frame_origin(frame.url), **info}
                            key = json.dumps(record, sort_keys=True, ensure_ascii=False)
                            if key not in seen and len(seen) < 80:
                                seen.add(key)
                                print(key, flush=True)
                        except PlaywrightError:
                            continue
                time.sleep(5)
            print("PROBE_FINISHED", flush=True)
        finally:
            browser.close()

if __name__ == "__main__":
    main()

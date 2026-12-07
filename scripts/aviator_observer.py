"""Conservative observations of visible completed-history UI, not verified round IDs."""
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

GAME_HOST = "aviator-next.spribegaming.com"
VALUE = re.compile(r"(\d+(?:[.,]\d{1,2})?)\s*[xх×]", re.I)
MIN_OVERLAP = 12
MAX_SHIFT = 10

def parse_values(labels):
    if not isinstance(labels, list) or not MIN_OVERLAP + 1 <= len(labels) <= 500:
        return None
    result = []
    for label in labels:
        match = VALUE.fullmatch(label.strip())
        if not match:
            return None
        number = float(match[1].replace(",", "."))
        if not 1 <= number <= 1_000_000:
            return None
        result.append(round(number * 100))
    return tuple(result)

def new_prefix(previous, current):
    """Match uniquely overlapping newest-first windows, including variable lengths."""
    if previous == current:
        return ()
    if not previous or not current:
        return None
    candidates = []
    for k in range(MAX_SHIFT + 1):
        overlap = min(len(previous), len(current) - k)
        if overlap < MIN_OVERLAP:
            continue
        if current[k:k + overlap] == previous[:overlap]:
            candidates.append(k)
    if len(candidates) != 1:
        return None
    return current[:candidates[0]]


def demo_off(page):
    switch = page.main_frame.locator(
        'input[data-testid="play-game-demo-switch"]'
    )
    if switch.count() != 1:
        return False
    if not switch.locator("..").is_visible():
        return False
    return not switch.is_checked(timeout=1000)


def aviator_page(page):
    u = urlsplit(page.url)
    return u.scheme == "https" and unquote(u.path).rstrip("/").endswith("/casino/play/v_spribe:aviator")

def read_history(page):
    def fail(reason):
        read_history.reason = reason
        return None

    switch = page.main_frame.locator(
        'input[data-testid="play-game-demo-switch"]'
    )
    if switch.count() != 1:
        return fail("DIAG: demo switch count=" + str(switch.count()))
    if not switch.locator("..").is_visible():
        return fail("DIAG: demo switch not visible")
    if switch.is_checked(timeout=1000):
        return fail("DIAG: demo mode enabled")

    frames = [
        f for f in page.frames
        if urlsplit(f.url).scheme == "https"
        and urlsplit(f.url).hostname in (GAME_HOST, "aviator-next.spribegaming116.click")
    ]
    if len(frames) != 1:
        return fail("DIAG: matching frames=" + str(len(frames)))
    frame = frames[0]
    data = frame.evaluate("""() => {
        const all = [...document.querySelectorAll('.payouts-block')];
        const blocks = all.filter(e => e.getClientRects().length > 0);
        return {
            total: all.length,
            visible: blocks.length,
            epoch: performance.timeOrigin,
            labels: blocks.length === 1
                ? [...blocks[0].querySelectorAll('.payout')].map(e => e.textContent.trim())
                : []
        };
    }""")
    if data["visible"] != 1:
        return fail(
            "DIAG: blocks=" + str(data["total"])
            + " visible=" + str(data["visible"])
        )
    if not demo_off(page):
        return fail("DIAG: demo mode recheck failed")
    values = parse_values(data["labels"])
    if not values:
        return fail(
            "DIAG: history parsing failed, items="
            + str(len(data["labels"]))
        )
    return frame, data["epoch"], values


class AviatorObserver:
    def __init__(self, home):
        self.path = Path(home) / "aviator.db"
        self.previous = None
        self.context = None
        self.state = None
        with sqlite3.connect(self.path, timeout=2) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS observations(
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                multiplier REAL NOT NULL CHECK(multiplier>=1),
                observed_at TEXT NOT NULL,
                batch_size INTEGER NOT NULL,
                source TEXT NOT NULL DEFAULT 'aviator_ui_observed'
            )""")

    def report(self, state):
        if self.state != state:
            print("AVIATOR:", state, flush=True)
            self.state = state

    def reset(self, state):
        self.previous = None
        self.context = None
        self.report(state)

    def poll(self, browser):
        try:
            pages = [page for page in browser.pages if aviator_page(page)]
            if len(pages) != 1:
                self.reset("waiting for exactly one authorized Aviator tab")
                return
            data = read_history(pages[0])
            if not data:
                self.reset(getattr(read_history, "reason", "History unavailable"))
                return
            frame, epoch, values = data
            context = (pages[0], frame, epoch)
            if context != self.context or self.previous is None:
                self.context, self.previous = context, values
                self.report("baseline established; historical backlog not imported")
                return
            added = new_prefix(self.previous, values)
            self.previous = values
            if added is None:
                self.report("ambiguous change or gap; baseline reset without writing")
                return
            if not added:
                return
            observed = datetime.now(timezone.utc).isoformat()
            with sqlite3.connect(self.path, timeout=2) as db:
                db.executemany("INSERT INTO observations(multiplier,observed_at,batch_size) VALUES(?,?,?)",
                               [(v/100, observed, len(added)) for v in reversed(added)])
            self.report("observing UI history")
            print("AVIATOR: new UI observations:", len(added), flush=True)
        except Exception as exc:
            # No session data, URL, token or raw page content in logs.
            self.reset("observation unavailable: " + type(exc).__name__)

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
    """Newest first; None means ambiguous/gap, () means unchanged.
    Strict equal-length windows and unique overlaps intentionally lose uncertain observations."""
    if previous == current:
        return ()
    if not previous or not current or len(previous) != len(current):
        return None
    candidates = [k for k in range(1, min(MAX_SHIFT, len(current)-MIN_OVERLAP)+1)
                  if current[k:] == previous[:-k]]
    return current[:candidates[0]] if len(candidates) == 1 else None

def demo_off(page):
    # Same visible checkbox convention as the existing collector, but scoped to Aviator.
    states = []
    for label in page.main_frame.get_by_text("Demo mode", exact=True).all():
        if label.is_visible():
            states.append(label.evaluate("""label => {
                for(let e=label,i=0;e&&i<5;e=e.parentElement,i++){
                    const boxes=e.querySelectorAll('input[type=checkbox]');
                    if(boxes.length===1)return boxes[0].checked;
                    if(boxes.length>1)return null;
                }
                return null;
            }"""))
    return states == [False]

def aviator_page(page):
    u = urlsplit(page.url)
    return u.scheme == "https" and unquote(u.path).rstrip("/").endswith("/casino/play/v_spribe:aviator")

def read_history(page):
    if not demo_off(page):
        return None
    frames = [frame for frame in page.frames
              if urlsplit(frame.url).scheme == "https" and urlsplit(frame.url).hostname == GAME_HOST]
    if len(frames) != 1:
        return None
    frame = frames[0]
    data = frame.evaluate("""() => {
        const blocks=document.querySelectorAll('.payouts-block');
        if(blocks.length!==1)return null;
        const items=[...blocks[0].querySelectorAll('.payout')];
        return {epoch:performance.timeOrigin, labels:items.map(e=>e.textContent.trim())};
    }""")
    if not data or not demo_off(page):
        return None
    values = parse_values(data["labels"])
    return (frame, data["epoch"], values) if values else None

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
                self.reset("waiting for visible non-demo history")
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

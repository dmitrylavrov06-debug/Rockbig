#!/usr/bin/env python3
"""Import completed Aviator rounds from an authorized export or HTTPS feed."""
import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

MAX_BYTES = 2_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def read_source(source, token_file=None):
    url = urlsplit(source)
    if url.scheme:
        if url.scheme != "https" or not url.hostname or url.username or url.password or url.fragment:
            raise ValueError("Use an authorized HTTPS feed without embedded credentials")
        headers = {"Accept": "application/json"}
        if token_file:
            token = Path(token_file).read_text().strip()
            if not token or "\n" in token or "\r" in token:
                raise ValueError("Invalid token file")
            headers["Authorization"] = "Bearer " + token
        with build_opener(NoRedirect()).open(Request(source, headers=headers), timeout=15) as response:
            raw = response.read(MAX_BYTES + 1)
    else:
        if token_file:
            raise ValueError("Token file only applies to HTTPS")
        with open(source, "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Source exceeds maximum size")
    return json.loads(raw)

def utc(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be ISO 8601")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Timezone required")
    return stamp.astimezone(timezone.utc)

def normalize(data, operator, room, now=None):
    now = now if now is not None else datetime.now(timezone.utc)
    if not isinstance(data, dict) or (data.get("game"), data.get("mode"), data.get("operator"), data.get("room")) != ("aviator", "real", operator, room):
        raise ValueError("Unexpected game, mode, operator or room")
    rounds = data.get("rounds")
    if not isinstance(rounds, list) or not rounds or len(rounds) > 10000:
        raise ValueError("Invalid round list")
    values = {}
    for row in rounds:
        if not isinstance(row, dict) or row.get("status") != "completed":
            raise ValueError("Only completed rounds are accepted")
        rid = row.get("id")
        if not isinstance(rid, str) or not rid or len(rid) > 200:
            raise ValueError("Invalid round ID")
        value = row.get("multiplier")
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value < 1:
            raise ValueError("Invalid multiplier")
        stamp = utc(row.get("completed_at"))
        if stamp > now:
            raise ValueError("Future round timestamp")
        entry = (stamp, float(value))
        if rid in values and values[rid] != entry:
            raise ValueError("Conflicting duplicate round")
        values[rid] = entry
    ordered = sorted(values.items(), key=lambda item: (item[1][0], item[0]), reverse=True)
    latest = ordered[0][1][0]
    return {"game": "aviator", "mode": "real", "operator": operator, "room": room,
            "updated_at": latest.isoformat(),
            "rounds": [[rid, value] for rid, (_, value) in ordered[:1000]]}

def publish(snapshot, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if any(previous.get(key) != snapshot[key] for key in ("game", "mode", "operator", "room")):
            raise ValueError("Existing snapshot has a different or unidentified source; archive it first")
        if utc(previous["updated_at"]) > utc(snapshot["updated_at"]):
            raise ValueError("Refusing to replace newer history")
        old = dict(previous["rounds"])
        if any(rid in old and old[rid] != value for rid, value in snapshot["rounds"]):
            raise ValueError("Previously recorded coefficient changed")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as stream:
            tmp = Path(stream.name)
            json.dump(snapshot, stream, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        tmp.chmod(0o644)
        tmp.replace(output)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=os.environ.get("AVIATOR_HISTORY_SOURCE"), required=not os.environ.get("AVIATOR_HISTORY_SOURCE"))
    parser.add_argument("--operator", default=os.environ.get("AVIATOR_OPERATOR"), required=not os.environ.get("AVIATOR_OPERATOR"))
    parser.add_argument("--room", default=os.environ.get("AVIATOR_ROOM"), required=not os.environ.get("AVIATOR_ROOM"))
    parser.add_argument("--token-file", default=os.environ.get("AVIATOR_TOKEN_FILE"))
    parser.add_argument("--output", default=os.environ.get("GOLDENKEF_AVIATOR_DATA", "/var/lib/aviator-history/round-view.json"))
    args = parser.parse_args()
    try:
        snapshot = normalize(read_source(args.source, args.token_file), args.operator, args.room)
        publish(snapshot, args.output)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        # Do not print URLs, tokens or raw source data.
        print("Aviator import rejected: " + type(exc).__name__, file=sys.stderr)
        return 1
    print(f"Imported {len(snapshot['rounds'])} completed Aviator observations; latest: {snapshot['updated_at']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

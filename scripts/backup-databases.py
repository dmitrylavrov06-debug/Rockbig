#!/usr/bin/env python3
import sqlite3
import os
import shutil
import tempfile
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/var/backups/luckyjet")
SOURCES = {"data.db": "/opt/luckyjet/data.db", "history.db": "/home/jetcollector/history.db"}

def main():
    os.umask(0o077)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    staging = Path(tempfile.mkdtemp(prefix=".partial-", dir=ROOT))
    try:
        for name, source in SOURCES.items():
            with closing(sqlite3.connect(f"file:{source}?mode=ro", uri=True, timeout=15)) as src:
                with closing(sqlite3.connect(staging / name)) as dst:
                    src.backup(dst, pages=128, sleep=0.1)
                    if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                        raise RuntimeError(f"Integrity check failed: {name}")
            print(f"Verified {name}", flush=True)
        staging.rename(ROOT / stamp)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    for path in ROOT.iterdir():
        try:
            date = datetime.strptime(path.name, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if path.is_dir() and not path.is_symlink() and time.time()-date.timestamp()>30*86400:
            shutil.rmtree(path)
    print(f"Backup complete: {stamp}", flush=True)

if __name__ == "__main__":
    main()

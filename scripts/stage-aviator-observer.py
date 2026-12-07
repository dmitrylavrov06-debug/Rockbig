#!/usr/bin/env python3
"""Stage a local observer into the known Lucky Jet browser script. Does not restart services."""
import argparse
import hashlib
import os
import shutil
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path

INIT = "    last_new = time.monotonic()\n\n    try:\n"
LOOP = '                raise RuntimeError("15 минут без новых подтверждённых раундов")\n            try:\n'
INIT_NEW = """    last_new = time.monotonic()
    aviator_observer = None
    try:
        from aviator_observer import AviatorObserver
        aviator_observer = AviatorObserver(home)
    except Exception as exc:
        print("AVIATOR initialization unavailable:", type(exc).__name__, flush=True)

    try:
"""
LOOP_NEW = """                raise RuntimeError("15 минут без новых подтверждённых раундов")
            if aviator_observer is not None:
                aviator_observer.poll(browser)
            try:
"""

NAV = """    game_page.goto(Path("/var/lib/luckyjet-admin/game-url.txt").read_text(encoding="utf-8").strip(), wait_until='commit', timeout=60000)"""
NAV_NEW = """    from playwright.sync_api import Error as PlaywrightError
    game_url = Path("/var/lib/luckyjet-admin/game-url.txt").read_text(encoding="utf-8").strip()
    for attempt in range(3):
        try:
            game_page.goto(game_url, wait_until="commit", timeout=60000)
            print("BROWSER NAVIGATION: OK", flush=True)
            break
        except PlaywrightError:
            print("BROWSER NAVIGATION RETRY:", attempt + 1, flush=True)
            if attempt == 2:
                raise
            time.sleep(5)
"""

def patch(source):
    if source.count(INIT) != 1 or source.count(LOOP) != 1:
        raise ValueError("Unexpected browser.py structure; no changes made")
    if "aviator_observer" in source:
        raise ValueError("Observer already present; no changes made")
    if source.count(NAV) != 1:
        raise ValueError("Unexpected navigation structure; no changes made")
    return source.replace(INIT, INIT_NEW, 1).replace(LOOP, LOOP_NEW, 1).replace(NAV, NAV_NEW, 1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-sha", required=True)
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error("Run as root")
    target = Path("/opt/jet-monitor/browser.py")
    module = target.with_name("aviator_observer.py")
    raw = target.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.expected_sha.lower():
        parser.error("browser.py checksum differs; no changes made")
    if module.exists():
        parser.error("aviator_observer.py already exists; no changes made")
    new = patch(raw.decode("utf-8"))
    module_source = Path(__file__).with_name("aviator_observer.py").read_text(encoding="utf-8")
    compile(new, str(target), "exec")
    compile(module_source, str(module), "exec")
    old_stat = target.stat()
    backup_dir = Path("/var/backups/aviator-observer")
    backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(backup_dir, 0o700)
    backup = backup_dir / ("browser.py.pre-aviator-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    if backup.exists():
        parser.error("Backup path exists")
    shutil.copy2(target, backup)
    os.chown(backup, old_stat.st_uid, old_stat.st_gid)
    def atomic_write(path, content, mode, uid, gid):
        fd, name = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.chown(name, uid, gid)
            os.chmod(name, mode)
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    atomic_write(module, module_source, 0o644, 0, 0)
    try:
        atomic_write(target, new, stat.S_IMODE(old_stat.st_mode), old_stat.st_uid, old_stat.st_gid)
    except Exception:
        module.unlink(missing_ok=True)
        raise
    print("STAGED; browser not restarted")
    print("Backup:", backup)
    print("Rollback before/after restart: cp --preserve=mode,ownership", backup, target, "(then restore original permissions if necessary)")
    print("To activate: systemctl restart jet-browser; reopen Aviator manually in the same browser")

if __name__ == "__main__":
    main()

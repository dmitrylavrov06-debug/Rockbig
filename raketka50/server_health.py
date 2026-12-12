import subprocess
import shutil
from pathlib import Path
from datetime import datetime, timezone

ALWAYS = ("jet-browser","jet-display","luckyjet-analytics","raketka50-bot","luckyjet-history","luckyjet-round-view","raketka50-web","nginx","luckyjet-monitor")
JOBS = ("luckyjet-average","luckyjet-mirror","luckyjet-backup")
TIMERS = ("luckyjet-average.timer","luckyjet-backup.timer")

def status(unit):
    try:
        p = subprocess.run(["systemctl","show",unit,"-p","LoadState","-p","ActiveState","-p","Result"],capture_output=True,text=True,timeout=5)
        d = dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)
        if p.returncode or d.get("LoadState") != "loaded":
            return "unknown"
        if d.get("Result","success") != "success":
            return "failed"
        return d.get("ActiveState","unknown")
    except (OSError,subprocess.TimeoutExpired):
        return "unknown"

def inspect():
    rows = {}
    for name in ALWAYS:
        s = status(name+".service")
        rows[name] = (s == "active", s)
    for name in JOBS:
        s = status(name+".service")
        rows[name] = (s in ("active","inactive","activating","deactivating"),s)
    for name in TIMERS:
        s = status(name)
        rows[name] = (s == "active",s)
    for name in ("latest.json","round-view.json"):
        try:
            age = datetime.now(timezone.utc).timestamp()-Path("/var/lib/luckyjet-history",name).stat().st_mtime
            rows[name] = (-30 <= age < 300, f"{age:.0f} сек.")
        except OSError:
            rows[name] = (False,"недоступен")
    disk = shutil.disk_usage("/")
    used = 100*(disk.total-disk.free)/disk.total
    rows["Диск"] = (used < 85,f"{used:.1f}% занято")
    return rows

def report():
    return "🛡 Состояние сервера\n\n"+"\n".join(("🟢 " if ok else "🔴 ")+name+": "+detail for name,(ok,detail) in inspect().items())

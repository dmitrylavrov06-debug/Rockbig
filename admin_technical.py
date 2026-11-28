import os
import shutil
import subprocess
from pathlib import Path
import server_health

def properties(unit, *names):
    try:
        p = subprocess.run(["systemctl","show",unit,*["-p"+n for n in names]],capture_output=True,text=True,timeout=3)
        return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line) if p.returncode == 0 else {}
    except (OSError,subprocess.TimeoutExpired):
        return {}

def resources():
    try:
        uptime = int(float(Path("/proc/uptime").read_text().split()[0]))
        mem = dict((line.split(":")[0],int(line.split()[1])) for line in Path("/proc/meminfo").read_text().splitlines() if len(line.split())>=2)
        total, available = mem["MemTotal"],mem["MemAvailable"]
        disk = shutil.disk_usage("/")
        load = os.getloadavg()
        return (f"💻 Ресурсы сервера\n\nАптайм: {uptime//86400} д. {uptime%86400//3600} ч.\n"
                f"CPU: {os.cpu_count()} логических ядер\nLoad average (1/5/15 мин): {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f}\n"
                f"RAM: {(total-available)/1024:.0f} / {total/1024:.0f} МБ\n"
                f"Диск: {disk.used/2**30:.1f} / {disk.total/2**30:.1f} ГиБ\nСвободно: {disk.free/2**30:.1f} ГиБ")
    except (OSError,ValueError,KeyError):
        return "Ресурсы недоступны."

def restarts():
    lines = ["🔄 Перезапуски служб (счётчики systemd)"]
    for name in server_health.ALWAYS:
        p = properties(name+".service","NRestarts","ActiveState","Result")
        lines.append(f"{name}: {p.get('NRestarts','—')} · {p.get('ActiveState','unknown')} · {p.get('Result','—')}")
    return "\n".join(lines)

def backups():
    p = properties("luckyjet-backup.service","Result","ExecMainExitTimestamp","ActiveState","ExecMainStatus")
    t = properties("luckyjet-backup.timer","ActiveState","NextElapseUSecRealtime")
    return ("💾 Резервное копирование\n\n"
            f"Последнее завершение: {p.get('ExecMainExitTimestamp') or 'неизвестно'}\n"
            f"Результат systemd: {p.get('Result','неизвестно')}\n"
            f"Код выхода: {p.get('ExecMainStatus','—')}\n"
            f"Таймер: {t.get('ActiveState','неизвестно')}\n"
            f"Следующий запуск: {t.get('NextElapseUSecRealtime') or 'неизвестно'}\n"
            "Расписание: каждые 6 часов UTC; хранение 30 дней.\n"
            "Файлы архивов закрыты для бота; наличие и восстановление здесь не проверяются.")

def errors():
    lines = ["⚠️ Состояние ошибок systemd (не журнал)"]
    for name in (*server_health.ALWAYS,*server_health.JOBS):
        p = properties(name+".service","ActiveState","Result")
        if not p or p.get("ActiveState")=="failed" or p.get("Result") not in (None,"success"):
            lines.append(f"{name}: {p.get('ActiveState','unknown')} / {p.get('Result','unknown')}")
    return "\n".join(lines) if len(lines)>1 else lines[0]+"\nОшибок по текущим статусам не обнаружено."

def report(command):
    routes = {"💻 Ресурсы":resources,"/resources":resources,"🔄 Перезапуски":restarts,"/restarts":restarts,
              "💾 Копии":backups,"/backups":backups,"⚠️ Ошибки":errors,"/errors":errors,
              "🛡 Сервер":server_health.report,"/server":server_health.report}
    fn = routes.get(command)
    return fn() if fn else None

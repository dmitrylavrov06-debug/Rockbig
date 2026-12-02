"""Read-only historical summaries for the public informational site."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape
import math
from pathlib import Path
import sqlite3
import statistics
from zoneinfo import ZoneInfo

KYIV = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc
BANDS = ((1, 2), (2, 5), (5, 10), (10, 50), (50, math.inf))
MIN_ROWS = 100
MIN_HOURS = 18


def collect_reports(database, *, now=None, days=90, min_rows=MIN_ROWS,
                    min_hours=MIN_HOURS):
    """Return eligible closed local days; never publish round IDs or raw rows."""
    if not 1 <= days <= 366 or min_rows < 1 or not 1 <= min_hours <= 24:
        raise ValueError("Invalid archive limits")
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("Timezone required")
    today = now.astimezone(KYIV).date()
    first = today - timedelta(days=days)
    groups = defaultdict(dict)
    conflicts = set()
    uri = Path(database).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        # Match the source label already used in the publisher. Parse offsets
        # in Python instead of relying on lexical ISO timestamp comparisons.
        for rid, raw, observed in db.execute(
                "SELECT round_id, multiplier, observed_at FROM rounds "
                "WHERE source = ?", ("luckyjet_real",)):
            try:
                if rid is None or not str(rid).strip():
                    continue
                value = float(raw)
                moment = datetime.fromisoformat(observed)
                if moment.tzinfo is None or not math.isfinite(value) or value < 1:
                    continue
                local = moment.astimezone(KYIV)
                day = local.date()
                if not first <= day < today:
                    continue
                item = (value, moment.astimezone(UTC))
                old = groups[day].get(str(rid))
                if old is not None and old != item:
                    conflicts.add(day)
                else:
                    groups[day][str(rid)] = item
            except (TypeError, ValueError, OverflowError):
                continue
    reports = {}
    for day, rows in sorted(groups.items(), reverse=True):
        if day in conflicts:
            continue
        values = [value for value, _ in rows.values()]
        times = [moment for _, moment in rows.values()]
        # Count distinct local clock hours; repeated DST hour counts once.
        hours = len({moment.astimezone(KYIV).hour for moment in times})
        if len(values) < min_rows or hours < min_hours:
            continue
        reports[day.isoformat()] = {
            "count": len(values), "hours": hours,
            "first": min(times).isoformat(), "last": max(times).isoformat(),
            "mean": statistics.mean(values), "median": statistics.median(values),
            "min": min(values), "max": max(values),
            "bands": [sum(lo <= v < hi for v in values) for lo, hi in BANDS],
        }
    return reports


def report_sections(report):
    count = report["count"]
    sections = [
        ("Количество и охват", f'{count} уникальных наблюдений; '
         f'{report["hours"]} различных местных часов с записями. '
         'Охват не подтверждает отсутствие пропусков.'),
        ("Среднее и медиана", f'{report["mean"]:.2f}× и {report["median"]:.2f}×.'),
        ("Минимум и максимум выборки", f'{report["min"]:.2f}× и {report["max"]:.2f}×.'),
        ("Время первой и последней записи (UTC)",
         f'{report["first"]} — {report["last"]}.'),
    ]
    for (lo, hi), n in zip(BANDS, report["bands"]):
        label = f'От {lo}× до {hi}× (не включая верхнюю границу)' if math.isfinite(hi) else f'От {lo}×'
        sections.append((label, f'{n} из {count} ({100*n/count:.1f}%)'))
    sections.append(("Ограничения", "Данные описывают только наблюдавшиеся раунды. "
                     "Источник и полнота не подтверждены независимо. "
                     "Историческая статистика не предсказывает следующий результат."))
    return sections


def archive_links(reports):
    if not reports:
        return ""
    items = "".join(f'<li><a href="/history/{escape(day)}/">{escape(day)}</a> — '
                    f'{report["count"]} наблюдений</li>'
                    for day, report in reports.items())
    return '<section class="card"><h2>Архив по датам (Киев)</h2><ul>' + items + '</ul></section>'

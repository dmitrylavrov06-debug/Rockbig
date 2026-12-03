#!/usr/bin/env python3
"""Private HTML report from an English Search Console CSV table export."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
import sys

DIMENSIONS = {"Top queries": "Поисковый запрос", "Top pages": "Страница",
              "Date": "Дата", "Dates": "Дата", "Query": "Поисковый запрос",
              "Page": "Страница"}


def number(value):
    result = Decimal(value.strip().replace(",", ""))
    if not result.is_finite() or result < 0:
        raise ValueError("Invalid nonnegative number")
    return result


def read_rows(filename):
    with Path(filename).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        dimensions = [key for key in fields if key in DIMENSIONS]
        if len(dimensions) != 1 or not {"Clicks", "Impressions", "Position"} <= set(fields):
            raise ValueError("Use an English Search Console table CSV with Clicks, Impressions and Position")
        key = dimensions[0]
        result = []
        seen = set()
        for line in reader:
            label = (line[key] or "").strip()
            clicks, impressions = number(line["Clicks"]), number(line["Impressions"])
            position = number(line["Position"])
            if not label or label in seen or clicks != int(clicks) or impressions != int(impressions) or clicks > impressions:
                raise ValueError("Invalid or duplicate dimension row")
            if impressions and position < 1:
                raise ValueError("Position must be at least 1 when impressions are present")
            seen.add(label)
            result.append((label, int(clicks), int(impressions), position))
        return DIMENSIONS[key], result


def report(dimension, rows):
    clicks = sum(row[1] for row in rows)
    impressions = sum(row[2] for row in rows)
    ctr = f"{100*clicks/impressions:.2f}%" if impressions else "—"
    # These sums describe only exported rows, not the complete property.
    position = (sum(row[2]*row[3] for row in rows)/impressions if impressions else None)
    position_label = f"{position:.2f}" if position is not None else "—"
    table = []
    for label, c, i, p in sorted(rows, key=lambda row: (-row[2], row[0])):
        rate = f"{100*c/i:.2f}%" if i else "—"
        pos = f"{p:.2f}" if i else "—"
        table.append(f"<tr><td>{escape(label)}</td><td>{c}</td><td>{i}</td><td>{rate}</td><td>{pos}</td></tr>")
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Локальный SEO-отчёт</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;background:#111827;color:#f3f4f6;margin:24px}}
main{{max-width:1100px;margin:auto}} .cards{{display:flex;flex-wrap:wrap;gap:12px}}
article{{padding:16px;background:#253247;border-radius:12px;min-width:140px}}
strong{{display:block;font-size:24px}} .table{{overflow:auto}} table{{border-collapse:collapse;width:100%}}
td,th{{padding:12px;text-align:left;border-bottom:1px solid #526078;overflow-wrap:anywhere}}
th{{background:#253247}} p{{max-width:78ch}} </style></head><body><main>
<h1>SEO-отчёт по экспортированным строкам</h1><p>Локальный отчёт. Только строки предоставленного файла,
не полная статистика ресурса. Период, фильтры и тип поиска определяются исходным экспортом.
Средняя позиция взвешена по показам и приблизительна из-за округления.</p>
<div class="cards"><article>Клики<strong>{clicks}</strong></article>
<article>Показы<strong>{impressions}</strong></article><article>CTR<strong>{ctr}</strong></article>
<article>Средняя позиция<strong>{position_label}</strong></article></div>
<h2>Строки: {len(rows)}</h2><div class="table"><table><thead><tr>
<th scope="col">{escape(dimension)}</th><th scope="col">Клики</th><th scope="col">Показы</th>
<th scope="col">CTR</th><th scope="col">Позиция</th></tr></thead>
<tbody>{"".join(table)}</tbody></table></div></main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("output")
    args = parser.parse_args()
    try:
        src, out = Path(args.csv), Path(args.output)
        if src.resolve() == out.resolve():
            raise ValueError("Input and output must differ")
        dimension, rows = read_rows(src)
        # Do not overwrite existing files; create with owner-only permissions.
        import os
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(report(dimension, rows))
        print("Private report created:", out)
    except (OSError, ValueError, InvalidOperation, KeyError, TypeError) as exc:
        sys.exit("Report failed: " + str(exc))


if __name__ == "__main__":
    main()

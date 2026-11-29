"""Read-only website registration diagnostics. Output excludes callback URLs and keys."""
import argparse
from collections import Counter
from contextlib import closing
import gzip
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlsplit


def diagnose(login, database, log_directory):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        row = conn.execute(
            """SELECT p.click_id, p.registered FROM site_accounts a
               LEFT JOIN site_partner_accounts p ON p.account_id=a.id WHERE a.login=?""",
            (login.lower(),),
        ).fetchone()
    if row is None:
        return "Аккаунт сайта с таким логином не найден."
    click, registered = row
    if not click:
        return "У аккаунта ещё нет метки перехода."
    print("Регистрация 1win в базе:", "подтверждена" if registered else "ожидается")
    counts = Counter()
    scanned = 0
    for path in sorted(log_directory.glob("*access*.log*")):
        if not path.is_file():
            continue
        opener = gzip.open if path.suffix == ".gz" else open
        try:
            with opener(path, "rt", errors="replace") as stream:
                for line in stream:
                    if "/api/partner/postback/registration" not in line or click not in line:
                        continue
                    match = re.search(r'"GET ([^ ]+) HTTP/[^"]+" (\d{3})', line)
                    if match:
                        url = urlsplit(match[1])
                        if (url.path == "/api/partner/postback/registration"
                                and click in parse_qs(url.query).get("sub1", [])):
                            counts[match[2]] += 1
            scanned += 1
        except (OSError, EOFError):
            continue
    print("Прочитано файлов access-лога:", scanned)
    if counts:
        return "Ответы на постбэк этой регистрации: " + ", ".join(
            f"HTTP {code} ({count})" for code, count in sorted(counts.items()))
    return "В прочитанных логах постбэк регистрации с меткой этого аккаунта не найден."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("login")
    args = parser.parse_args()
    try:
        print(diagnose(args.login, Path("/opt/luckyjet/data.db"), Path("/var/log/nginx")))
    except sqlite3.Error as error:
        raise SystemExit(f"Не удалось проверить базу сайта: {error}")

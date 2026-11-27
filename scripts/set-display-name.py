"""Set the Telegram display name using the installed service credentials."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

name = "GOLDEN KEF"
for language in ("", "ru", "uk"):
    payload = json.dumps({"name": name, "language_code": language}).encode()
    req = Request("https://api.telegram.org/bot" + os.environ["BOT_TOKEN"] + "/setMyName",
                  data=payload, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=15) as response:
            if not json.load(response).get("ok"):
                raise SystemExit("Telegram не подтвердил изменение имени.")
    except HTTPError as exc:
        raise SystemExit(f"Telegram вернул HTTP {exc.code}.") from None
    except URLError:
        raise SystemExit("Telegram API недоступен.") from None
print("Имя бота обновлено: GOLDEN KEF")

"""Interactive, access-controlled views of published real rounds."""
import json
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton as Button, InlineKeyboardMarkup, WebAppInfo

router = Router()
DATA = Path("/var/lib/luckyjet-history")
ACCESS = "file:/opt/luckyjet/data.db?mode=ro"


def button(label, page):
    return Button(text=label, callback_data="panel:" + page)


def active(uid):
    with closing(sqlite3.connect(ACCESS, uri=True)) as db:
        return bool(db.execute("SELECT 1 FROM users WHERE id=? AND active=1", (uid,)).fetchone())


def render(uid, page):
    app = Button(text="Открыть приложение", web_app=WebAppInfo(url="https://" + os.environ["DOMAIN"]))
    keys = []
    try:
        if not active(uid):
            text = "Открой приложение, чтобы проверить статус доступа и увидеть следующий шаг."
            keys = [[app], [button("Проверить доступ", "home")]]
        elif page == "home":
            text = "Lucky Jet · Статистика\nВыбери, что посмотреть."
            keys = [[button("История раундов", "history"), button("Среднее", "average")],
                    [button("Сравнить пороги", "level2")], [app]]
        elif page == "average":
            data = json.loads((DATA / "average.json").read_text())
            n = data["count"]
            text = "Подтверждённых раундов пока нет."
            if n:
                text = (f"Средний коэффициент · {data['mean']:.2f}×\n"
                        f"В выборке: {n} раундов\n"
                        f"Достигли среднего: {data['reached']} из {n} ({data['reached']/n:.1%})")
                if data["recent_count"] < n:
                    text += f"\nСреднее за последние {data['recent_count']}: {data['recent_mean']:.2f}×"
                text += "\nПоследняя запись (UTC): " + data["latest"][:19].replace("T", " ")
        elif page in {"history", "level2", "level5", "level10"}:
            rows = json.loads((DATA / "latest.json").read_text())
            values = [float(value) for _, value in rows]
            if page == "history":
                text = (f"Последние записанные раунды · {len(values)}\n"
                        + " · ".join(f"{v:.2f}×" for v in values)) if values else "История пока пуста."
            else:
                level = int(page[5:])
                hits = sum(v >= level for v in values)
                text = (f"Порог {level}× · последние {len(values)} раундов\n"
                        f"Достигли порога: {hits} из {len(values)} ({hits/len(values):.0%}).\n"
                        "Доля рассчитана по завершённым раундам.") if values else "История пока пуста."
                keys.append([button(("✓ " if k == level else "") + f"{k}×", f"level{k}") for k in (2, 5, 10)])
        else:
            return render(uid, "home")
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
        logging.exception("Ошибка отображения панели")
        text = "Данные временно недоступны. Попробуй обновить экран."
    if page == "home" and str(uid) == os.environ.get("ADMIN_ID"):
        keys.append([Button(text="Управление зеркалом", callback_data="lj:replace")])
    if page != "home" or not keys:
        keys.append([button("Обновить", page), button("В меню", "home")])
    return text, InlineKeyboardMarkup(inline_keyboard=keys)


@router.message(Command("menu"))
async def menu(message):
    if message.chat.type == "private" and message.from_user:
        text, keyboard = render(message.from_user.id, "home")
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("panel:"))
async def navigate(callback):
    if not callback.message or callback.message.chat.type != "private":
        await callback.answer("Открой личный чат с ботом.")
        return
    text, keyboard = render(callback.from_user.id, callback.data.split(":", 1)[1])
    try:
        if callback.message.photo:
            await callback.message.answer(text, reply_markup=keyboard)
        else:
            await callback.message.edit_text(text, reply_markup=keyboard)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise
        await callback.answer("На экране актуальные данные.")
    else:
        await callback.answer()

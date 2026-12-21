
import os
import re
import time
import asyncio
import random
import string
import logging
import requests

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1"
}

FORMATS = {
    "quad": "رباعي",
    "semi3": "شبه ثلاثي",
    "triple": "ثلاثي",
    "semi2": "شبه ثنائي",
    "double": "ثنائي"
}

LETTERS = string.ascii_lowercase
CHARS = string.ascii_lowercase + string.digits

SESSIONS = {}


def generate_username(kind):
    if kind == "quad":
        return ''.join(random.choices(CHARS, k=4))

    if kind == "semi3":
        a, b, c = random.choices(CHARS, k=3)
        return a + random.choice("._") + b + c

    if kind == "triple":
        return ''.join(random.choices(CHARS, k=3))

    if kind == "semi2":
        a, b = random.choices(CHARS, k=2)
        return a + random.choice("._") + b

    return ''.join(random.choices(LETTERS, k=2))


def check_username(username):
    url = f"https://www.tiktok.com/@{username}"

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=10,
            allow_redirects=True
        )

        if response.status_code == 404:
            return "غير موجود ظاهرياً"

        if response.status_code == 200:
            return "موجود أو غير محسوم"

        return "غير محسوم"

    except requests.RequestException:
        return "غير محسوم"


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("رباعي", callback_data="start_quad"),
            InlineKeyboardButton("شبه ثلاثي", callback_data="start_semi3")
        ],
        [
            InlineKeyboardButton("ثلاثي", callback_data="start_triple"),
            InlineKeyboardButton("شبه ثنائي", callback_data="start_semi2")
        ],
        [
            InlineKeyboardButton("ثنائي", callback_data="start_double")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def scan_controls():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("إيقاف الفحص", callback_data="stop"),
            InlineKeyboardButton("تحديث", callback_data="refresh")
        ]
    ])


def render_status(session):
    return (
        f"🔎 فحص يوزرات {session['label']}\n\n"
        f"الحالة: {'يبحث الآن' if session['running'] else 'متوقف'}\n"
        f"المفحوص: {session['total']}\n"
        f"غير موجود ظاهرياً: {session['missing']}\n"
        f"موجود أو غير محسوم: {session['present']}\n"
        f"تعذر الفحص: {session['errors']}\n\n"
        f"آخر يوزر: @{session['last'] or '---'}\n\n"
        "⚠️ غير موجود ظاهرياً لا يعني متاحاً للحجز."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أداة يوزرات تيك توك\n\nاختر التصنيف:",
        reply_markup=main_menu()
    )


async def scan_loop(app, chat_id, message_id, session):
    while session["running"]:
        username = generate_username(session["kind"])

        if username in session["checked"]:
            continue

        session["checked"].add(username)

        status = await asyncio.to_thread(
            check_username,
            username
        )

        session["total"] += 1
        session["last"] = username

        if status == "غير موجود ظاهرياً":
            session["missing"] += 1
            session["results"].append(
                f"🟡 @{username} — غير موجود ظاهرياً"
            )

        elif status == "موجود أو غير محسوم":
            session["present"] += 1
            session["results"].append(
                f"⚪ @{username} — موجود أو غير محسوم"
            )

        else:
            session["errors"] += 1
            session["results"].append(
                f"⚫ @{username} — تعذر الفحص"
            )

        if session["total"] % 3 == 0:
            recent = "\n".join(session["results"][-10:])

            text = render_status(session)

            if recent:
                text += "\n\nآخر النتائج:\n" + recent

            try:
                await app.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=text,
                    reply_markup=scan_controls()
                )
            except Exception:
                pass

        await asyncio.sleep(1.5)

    recent = "\n".join(session["results"][-10:])
    text = render_status(session)

    if recent:
        text += "\n\nآخر النتائج:\n" + recent

    try:
        await app.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("استكمال الفحص", callback_data="resume")],
                [InlineKeyboardButton("القائمة الرئيسية", callback_data="home")]
            ])
        )
    except Exception:
        pass


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data

    if data.startswith("start_"):
        kind = data.replace("start_", "")

        if user_id in SESSIONS:
            old = SESSIONS[user_id]
            old["running"] = False

        session = {
            "kind": kind,
            "label": FORMATS[kind],
            "running": True,
            "checked": set(),
            "results": [],
            "total": 0,
            "missing": 0,
            "present": 0,
            "errors": 0,
            "last": "",
            "task": None
        }

        SESSIONS[user_id] = session

        await query.edit_message_text(
            render_status(session),
            reply_markup=scan_controls()
        )

        session["task"] = asyncio.create_task(
            scan_loop(
                context.application,
                query.message.chat_id,
                query.message.message_id,
                session
            )
        )

    elif data == "stop":
        session = SESSIONS.get(user_id)

        if session:
            session["running"] = False

        await query.answer("تم إيقاف الفحص")

    elif data == "refresh":
        session = SESSIONS.get(user_id)

        if session:
            await query.edit_message_text(
                render_status(session),
                reply_markup=scan_controls()
            )

    elif data == "resume":
        session = SESSIONS.get(user_id)

        if session and not session["running"]:
            session["running"] = True

            session["task"] = asyncio.create_task(
                scan_loop(
                    context.application,
                    query.message.chat_id,
                    query.message.message_id,
                    session
                )
            )

            await query.edit_message_text(
                render_status(session),
                reply_markup=scan_controls()
            )

    elif data == "home":
        await query.edit_message_text(
            "اختر تصنيف اليوزر:",
            reply_markup=main_menu()
        )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في Secrets")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callbacks))

    app.run_polling()


if __name__ == "__main__":
    main()

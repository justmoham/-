
import os
import re
import asyncio
import random
import string
import logging
import requests

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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
    "quad": ("رباعي", 4),
    "semi3": ("شبه ثلاثي", 4),
    "triple": ("ثلاثي", 3),
    "semi2": ("شبه ثنائي", 3),
    "double": ("ثنائي", 2)
}

LETTERS = string.ascii_lowercase
CHARS = string.ascii_lowercase + string.digits


def generate_username(kind):
    if kind == "quad":
        name = ''.join(random.choices(CHARS, k=4))

    elif kind == "semi3":
        a, b, c = random.choices(CHARS, k=3)
        symbol = random.choice("._")
        name = a + symbol + b + c

    elif kind == "triple":
        name = ''.join(random.choices(CHARS, k=3))

    elif kind == "semi2":
        a, b = random.choices(CHARS, k=2)
        symbol = random.choice("._")
        name = a + symbol + b

    else:
        name = ''.join(random.choices(LETTERS, k=2))

    return name


def check_username(username):
    url = f"https://www.tiktok.com/@{username}"

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=12,
            allow_redirects=True
        )

        if response.status_code == 404:
            return "غير موجود ظاهرياً"

        if response.status_code == 200:
            return "صفحة مستجيبة - يلزم التحقق"

        if response.status_code in (403, 429):
            return "تعذر الفحص - تقييد من تيك توك"

        return "غير محسوم"

    except requests.RequestException:
        return "غير محسوم"


def menu():
    keyboard = [
        [
            InlineKeyboardButton("رباعي", callback_data="quad"),
            InlineKeyboardButton("شبه ثلاثي", callback_data="semi3")
        ],
        [
            InlineKeyboardButton("ثلاثي", callback_data="triple"),
            InlineKeyboardButton("شبه ثنائي", callback_data="semi2")
        ],
        [
            InlineKeyboardButton("ثنائي", callback_data="double")
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "مرحباً بك في أداة يوزرات تيك توك\n\nاختر نوع اليوزر:",
        reply_markup=menu()
    )


async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    kind = query.data

    if kind not in FORMATS:
        return

    label, length = FORMATS[kind]

    checked = set()
    results = {
        "missing": [],
        "present": [],
        "unknown": []
    }

    total = 0
    limit = 100

    await query.edit_message_text(
        f"بدأ البحث عن يوزرات {label}\n\n"
        "🔄 جاري الفحص...\n"
        "المفحوص: 0"
    )

    while total < limit:
        username = generate_username(kind)

        if username in checked:
            continue

        checked.add(username)

        status = await asyncio.to_thread(
            check_username, username
        )

        total += 1

        if status == "غير موجود ظاهرياً":
            results["missing"].append(username)

        elif status == "صفحة مستجيبة - يلزم التحقق":
            results["present"].append(username)

        else:
            results["unknown"].append(username)

        if total % 5 == 0 or total == limit:
            progress = (
                f"🔎 فحص يوزرات {label}\n\n"
                f"المفحوص: {total}/{limit}\n"
                f"غير موجود ظاهرياً: {len(results['missing'])}\n"
                f"صفحات مستجيبة: {len(results['present'])}\n"
                f"غير محسوم: {len(results['unknown'])}\n\n"
                "⚠️ النتائج لا تؤكد إمكانية حجز الاسم."
            )

            try:
                await query.edit_message_text(progress)
            except Exception:
                pass

        await asyncio.sleep(0.5)

    missing = results["missing"][:25]
    present = results["present"][:15]
    unknown = results["unknown"][:15]

    final = (
        f"✅ انتهى فحص {label}\n\n"
        f"إجمالي المفحوص: {total}\n\n"
        "🟡 غير موجود ظاهرياً:\n"
        + ("\n".join("@" + x for x in missing) or "لا يوجد")
        + "\n\n🔵 صفحات مستجيبة:\n"
        + ("\n".join("@" + x for x in present) or "لا يوجد")
        + "\n\n⚪ غير محسوم:\n"
        + ("\n".join("@" + x for x in unknown) or "لا يوجد")
        + "\n\n⚠️ غير موجود ظاهرياً لا يعني متاحاً للحجز. "
        "التأكيد النهائي من تيك توك."
    )

    await query.message.reply_text(
        final,
        reply_markup=menu()
    )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN غير موجود")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(scan))

    app.run_polling()


if __name__ == "__main__":
    main()

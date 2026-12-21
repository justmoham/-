
import logging
import random
import string
import requests

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

import os
TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

def generate_username(length):
    chars = string.ascii_lowercase + string.digits + "._"
    return ''.join(random.choices(chars, k=length))

def check_username(username):
    url = f"https://www.tiktok.com/@{username}"

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10
        )

        if response.status_code == 404:
            return "محتمل التوفر"

        if response.status_code == 200:
            return "موجود أو محجوز"

        return "تعذّر الفحص"

    except requests.RequestException:
        return "تعذّر الفحص"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("ثنائي", callback_data="2"),
            InlineKeyboardButton("ثلاثي", callback_data="3"),
            InlineKeyboardButton("رباعي", callback_data="4")
        ]
    ]

    await update.message.reply_text(
        "أهلاً بك في أداة يوزرات تيك توك\n\nاختر طول اليوزر:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def generate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    length = int(query.data)

    await query.edit_message_text("جاري توليد وفحص اليوزرات...")

    results = []
    checked = set()

    for _ in range(20):
        username = generate_username(length)

        if username in checked:
            continue

        checked.add(username)
        status = check_username(username)

        if status == "محتمل التوفر":
            results.append("@" + username)

    if results:
        text = "اليوزرات المحتمل توفرها:\n\n" + "\n".join(results)
    else:
        text = "ما ظهرت يوزرات محتمل توفرها في هذه الدفعة."

    text += "\n\nملاحظة: النتائج غير مؤكدة. تحقق من تيك توك قبل اعتماد اليوزر."

    await query.message.reply_text(text)


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(generate))

    app.run_polling()


if __name__ == "__main__":
    main()

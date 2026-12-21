
import os
import logging
import random
import string
import asyncio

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

def generate_username(length):
    chars = string.ascii_lowercase + string.digits + "._"
    return ''.join(random.choices(chars, k=length))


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

    await query.edit_message_text("جاري توليد اليوزرات...")

    results = set()

    while len(results) < 20:
        results.add(generate_username(length))

    text = "اليوزرات المولّدة:\n\n"
    text += "\n".join("@" + username for username in sorted(results))
    text += (
        "\n\n⚠️ حالة التوفر: غير محسومة."
        "\nلم يتم التأكد من توفر هذه الأسماء لدى تيك توك."
    )

    await query.message.reply_text(text)


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في GitHub Secrets")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(generate))

    app.run_polling()


if __name__ == "__main__":
    main()

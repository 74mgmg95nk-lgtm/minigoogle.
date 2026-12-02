
import os
import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
BRAVE_KEY = os.getenv("BRAVE_KEY")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🌐 Сайты", callback_data="web"),
         InlineKeyboardButton("📰 Новости", callback_data="news")],
        [InlineKeyboardButton("🖼 Картинки", callback_data="images")]
    ]
    await update.message.reply_text(
        "🔎 Добро пожаловать в MiniGoogle!\n\nНапиши, что хочешь найти.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text
    context.user_data["query"] = query
    await do_search(update, context, "web")

async def do_search(update, context, kind):
    query = context.user_data.get("query")
    message = await update.effective_message.reply_text("🔍 Ищу...")

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"https://api.search.brave.com/res/v1/{kind}/search",
                headers={"X-Subscription-Token": BRAVE_KEY},
                params={"q": query, "count": 5}
            )
            response.raise_for_status()
            data = response.json()

        if kind == "web":
            results = data.get("web", {}).get("results", [])
        else:
            results = data.get(kind, {}).get("results", [])

        text = "🔎 Результаты:\n\n"

        for i, item in enumerate(results[:5], 1):
            title = item.get("title", "Без названия")
            url = item.get("url", "")
            description = item.get("description", "")
            if url.startswith(("https://", "http://")):
                text += f"{i}. {title}\n{description[:250]}\n{url}\n\n"

        if not results:
            text = "Ничего не найдено."

        await message.edit_text(text[:4000])

    except Exception as e:
        print(e)
        await message.edit_text("Ошибка поиска. Проверь настройки API.")

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await do_search(update, context, query.data)

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search))
    app.run_polling()

if __name__ == "__main__":
    main()

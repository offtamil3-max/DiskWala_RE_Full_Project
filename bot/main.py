"""Entry point for the DiskWala / video downloader Telegram bot."""

from telegram.ext import ApplicationBuilder, MessageHandler, filters

from diskwala_bot.config import CONFIG
from diskwala_bot.handlers import Controller, message_handler


def build_application():
    application = ApplicationBuilder().token(CONFIG.BOT_TOKEN).build()
    controller = Controller(application)
    application.bot_data["controller"] = controller
    application.add_handler(MessageHandler(filters.TEXT, message_handler))
    return application


def main():
    application = build_application()
    application.run_polling()


if __name__ == "__main__":
    main()

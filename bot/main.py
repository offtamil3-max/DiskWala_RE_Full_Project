"""Entry point for the DiskWala Telegram bot on Render Web Services.

Telegram long polling does not open an HTTP port. Render Web Services require
one, so a tiny health endpoint runs alongside the bot on the assigned PORT.
"""

import logging

from telegram.ext import ApplicationBuilder, MessageHandler, filters

from diskwala_bot.config import CONFIG
from diskwala_bot.handlers import Controller, message_handler
from diskwala_bot.health_server import start_health_server

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_application():
    if not CONFIG.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is required")

    application = ApplicationBuilder().token(CONFIG.BOT_TOKEN).build()
    controller = Controller(application)
    application.bot_data["controller"] = controller
    application.add_handler(MessageHandler(filters.TEXT, message_handler))
    return application


def main():
    health_server, health_thread = start_health_server()
    logger.info("Render health server listening on port %s", health_server.server_address[1])

    try:
        application = build_application()
        application.run_polling(
            drop_pending_updates=False,
            close_loop=False,
        )
    finally:
        health_server.shutdown()
        health_server.server_close()
        health_thread.join(timeout=2)


if __name__ == "__main__":
    main()

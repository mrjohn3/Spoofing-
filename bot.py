import logging
import os
import re
from html import escape

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ConversationHandler, MessageHandler,
    ContextTypes, filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GROUP_URL = "https://t.me/THEUNDERGROUNDDD"
DEVELOPER = "JOHN"

TO, SENDER, SUBJECT, MESSAGE = range(4)
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("spoofer-bot")


def credits_text() -> str:
    return (
        "<b>⚡ SPOOFER EMAIL DRAFT BOT ⚡</b>\n\n"
        f"📢 <b>Telegram Group:</b> <a href=\"{GROUP_URL}\">THEUNDERGROUNDDD</a>\n"
        f"👨‍💻 <b>Developer:</b> {DEVELOPER}\n\n"
        "<i>Educational email-drafting assistant. This bot creates drafts only; "
        "it does not spoof sender identities or send emails.</i>"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "<b>⚡ SPOOFER EMAIL DRAFT BOT ⚡</b>\n\n"
        "Create a formatted email draft in a few steps.\n"
        "This bot does not send email or impersonate another sender.\n\n"
        "Use /new to create a draft.\n"
        "Use /credits to view credits."
    )
    await update.effective_message.reply_text(text, parse_mode=ParseMode.HTML)


async def new_draft(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.effective_message.reply_text(
        "📧 Enter the recipient email address:"
    )
    return TO


async def get_recipient(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value = update.effective_message.text.strip()
    if len(value) > 254 or not EMAIL_RE.fullmatch(value):
        await update.effective_message.reply_text("❌ That email address doesn't look valid. Try again:")
        return TO
    context.user_data["to"] = value
    await update.effective_message.reply_text("👤 Enter your sender/display name:")
    return SENDER


async def get_sender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value = update.effective_message.text.strip()
    if not value or len(value) > 100 or "\n" in value:
        await update.effective_message.reply_text("❌ Enter a name up to 100 characters, on one line:")
        return SENDER
    context.user_data["sender"] = value
    await update.effective_message.reply_text("📝 Enter the email subject:")
    return SUBJECT


async def get_subject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value = update.effective_message.text.strip()
    if not value or len(value) > 200 or "\n" in value:
        await update.effective_message.reply_text("❌ Subject must be 1–200 characters on one line:")
        return SUBJECT
    context.user_data["subject"] = value
    await update.effective_message.reply_text("💬 Enter the email message:")
    return MESSAGE


async def get_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value = update.effective_message.text.strip()
    if not value or len(value) > 5000:
        await update.effective_message.reply_text("❌ Message must be between 1 and 5,000 characters. Try again:")
        return MESSAGE

    context.user_data["message"] = value
    data = context.user_data
    preview = (
        "<b>✉️ EMAIL DRAFT PREVIEW</b>\n\n"
        f"<b>To:</b> <code>{escape(data['to'])}</code>\n"
        f"<b>From name:</b> {escape(data['sender'])}\n"
        f"<b>Subject:</b> {escape(data['subject'])}\n\n"
        f"<b>Message:</b>\n{escape(data['message'])}\n\n"
        "<i>Draft only — nothing has been sent.</i>"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Create another draft", callback_data="new_draft")]
    ])
    await update.effective_message.reply_text(
        preview, parse_mode=ParseMode.HTML, reply_markup=keyboard
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.effective_message.reply_text("Draft cancelled. Use /new whenever you need another one.")
    return ConversationHandler.END


async def credits(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(credits_text(), parse_mode=ParseMode.HTML)


async def new_draft_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("Use /new to start another email draft.")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled bot error", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")

    app = Application.builder().token(BOT_TOKEN).build()
    conversation = ConversationHandler(
        entry_points=[CommandHandler("new", new_draft)],
        states={
            TO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_recipient)],
            SENDER: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_sender)],
            SUBJECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_subject)],
            MESSAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_message)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("credits", credits))
    app.add_handler(conversation)
    app.add_handler(CallbackQueryHandler(new_draft_button, pattern="^new_draft$"))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_error_handler(error_handler)
    logger.info("Starting Telegram bot polling")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

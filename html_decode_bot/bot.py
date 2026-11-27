"""
HTML Decode Bot — Telegram
--------------------------
HTML entities / JavaScript escape / URL percent-encoding ডিকোড করার সম্পূর্ণ Telegram bot।

Library : python-telegram-bot v21+ (async)
Run     : python3 bot.py
Author  : MD ALAMIN ISLAM (BD ALAMIN) — Ayan Agent
"""

from __future__ import annotations

import logging
import os
import re
import sys
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.helpers import escape_markdown

import decoder

# ---------------------------------------------------------------------------
# Optional .env auto-load
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv না থাকলে environment variable সরাসরি ব্যবহার হবে
    pass

# ---------------------------------------------------------------------------
# Config  (call-time এ পড়া হয়, তাই .env পরে লোড করলেও কাজ করে)
# ---------------------------------------------------------------------------
MAX_TELEGRAM_LEN = 4000
DEFAULT_MODE = "auto"
SUPPORTED_MODES = decoder.SUPPORTED_MODES

logging.basicConfig(
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("html-decode-bot")


def get_token() -> str:
    """Environment থেকে bot token পড়ে।"""
    return os.environ.get("BOT_TOKEN", "").strip()


def get_admin_ids() -> set[int]:
    """কমা/স্পেস দিয়ে আলাদা করা অ্যাডমিন আইডি parse করে।"""
    raw = os.environ.get("ADMIN_IDS", "")
    return {int(x) for x in re.split(r"[,\s]+", raw) if x.strip().isdigit()}


# ---------------------------------------------------------------------------
# Per-user session state (in-memory)
# ---------------------------------------------------------------------------
USER_STATE: dict[int, dict] = {}


def get_state(user_id: int) -> dict:
    return USER_STATE.setdefault(user_id, {"mode": DEFAULT_MODE, "last": ""})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def chunks(text: str, size: int = MAX_TELEGRAM_LEN) -> list[str]:
    """লম্বা টেক্সটকে Telegram message limit অনুযায়ী ভাগ করে।"""
    if len(text) <= size:
        return [text]
    return [text[i : i + size] for i in range(0, len(text), size)]


def escape_md(text: str) -> str:
    """MarkdownV2-এর জন্য official Telegram rules অনুযায়ী escape করে।"""
    return escape_markdown(text, version=2)


def code_block(text: str) -> str:
    """Monospace code block বানায় (backtick conflict এড়াতে `` ` `` -> ` ́`)."""
    safe = text.replace("```", "'''").replace("`", " ́")
    return f"```\n{safe}\n```"


def mode_keyboard(active: str) -> InlineKeyboardMarkup:
    """ডিকোড মোড সিলেক্ট করার inline keyboard।"""
    labels = [
        ("auto", "🤖 অটো"),
        ("entities", "🔤 HTML Entity"),
        ("js", "🧩 JS Escape"),
        ("unicode", "🌐 Unicode"),
        ("percent", "🔗 URL %"),
        ("quotes", "❝ Quotes"),
    ]
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for key, label in labels:
        prefix = "✅ " if key == active else ""
        row.append(InlineKeyboardButton(f"{prefix}{label}", callback_data=f"mode:{key}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("🧹 রিসেট", callback_data="act:reset")])
    return InlineKeyboardMarkup(rows)


def result_keyboard() -> InlineKeyboardMarkup:
    """ডিকোড রেজাল্টের নিচের action buttons।"""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📊 এনালাইজ", callback_data="act:analyze"),
                InlineKeyboardButton("🏷 প্লেইন টেক্সট", callback_data="act:plain"),
            ],
            [
                InlineKeyboardButton("🔁 আবার ডিকোড", callback_data="act:redecode"),
                InlineKeyboardButton("⚙️ মোড বদলান", callback_data="act:modes"),
            ],
        ]
    )


async def safe_send(message, text: str, *, markdown: bool = False, keyboard=None) -> None:
    """Markdown ব্যর্থ হলে plain-text fallback দিয়ে পাঠায় — message হারায় না।"""
    try:
        await message.reply_text(
            text,
            parse_mode=ParseMode.MARKDOWN_V2 if markdown else None,
            reply_markup=keyboard,
        )
    except TelegramError as exc:
        logger.warning("markdown send failed (%s) -> plain fallback", exc)
        plain = re.sub(r"[*_`]", "", text)
        await message.reply_text(plain[:MAX_TELEGRAM_LEN], reply_markup=keyboard)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "👋 *HTML Decode Bot*\n\n"
        "যেকোনো encoded টেক্সট পাঠান — আমি ডিকোড করে দেবো।\n\n"
        "*যা ডিকোড করা যায়:*\n"
        "• `&amp;`  `&#2319;`  `&#x094d;` — HTML entities\n"
        "• `\\u09A4`  `\\n` — JavaScript escape\n"
        "• `%E0%A6%86` — URL percent encoding\n"
        "• `<b>ট্যাগ</b>` — শুধু প্লেইন টেক্সট এক্সট্রাক্ট\n\n"
        "*কমান্ড:*\n"
        "`/mode` — মোড বদলান\n"
        "`/decode <text>` — সরাসরি ডিকোড\n"
        "`/info` — সেটিংস\n"
        "`/help` — সম্পূর্ণ সাহায্য"
    )
    await safe_send(update.effective_message, text, markdown=True)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "📖 *সাহায্য*\n\n"
        "১\\. যেকোনো encoded টেক্সট সাধারণ মেসেজ হিসেবে পাঠান\n"
        "২\\. রেজাল্টের নিচের বাটন দিয়ে আরও অপশন নিন\n\n"
        "*মোড ব্যাখ্যা:*\n"
        "• *auto* — সব ডিকোডার একসাথে\n"
        "• *entities* — শুধু HTML entity\n"
        "• *js* — শুধু JavaScript escape\n"
        "• *unicode* — `\\uXXXX` / `\\xXX`\n"
        "• *percent* — URL percent encoding\n"
        "• *quotes* — quote entity → আসল কোট\n\n"
        "*উদাহরণ:*\n"
        "`&lt;b&gt;Hello&lt;/b&gt;` → `<b>Hello</b>`\n"
        "`&#2319;` → `ऋ`\n"
        "`&amp;amp;` → `&`"
    )
    await safe_send(update.effective_message, text, markdown=True)


async def cmd_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = get_state(update.effective_user.id)
    await update.effective_message.reply_text(
        f"⚙️ বর্তমান মোড: *{state['mode']}*\nনতুন মোড বেছে নিন:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=mode_keyboard(state["mode"]),
    )


async def cmd_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = get_state(update.effective_user.id)
    last = state.get("last", "")
    preview = (last[:50] + "...") if len(last) > 50 else (last or "—")
    text = (
        "i️ *আপনার সেটিংস*\n\n"
        f"• মোড: `{state['mode']}`\n"
        f"• সর্বশেষ ইনপুট: `{escape_md(preview)}`\n"
        f"• সার্ভার সময়: `{datetime.now():%Y-%m-%d %H:%M}`"
    )
    await safe_send(update.effective_message, text, markdown=True)


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    USER_STATE[update.effective_user.id] = {"mode": DEFAULT_MODE, "last": ""}
    await safe_send(update.effective_message, "✅ সেটিংস রিসেট হয়েছে\\. মোড এখন *auto*", markdown=True)


# ---------------------------------------------------------------------------
# Core decode flow
# ---------------------------------------------------------------------------
async def send_decoded(message, user_id: int, source: str) -> None:
    """টেক্সট ডিকোড করে রেজাল্ট + action buttons পাঠায়।"""
    state = get_state(user_id)
    mode = state["mode"]
    state["last"] = source

    if len(source) > 50_000:
        await message.reply_text("⚠️ টেক্সট অনেক বড় (সর্বোচ্চ ৫০,০০০ অক্ষর)।")
        return

    try:
        decoded, applied = decoder.decode(source, mode=mode)
    except ValueError as exc:
        await message.reply_text(f"⚠️ {exc}")
        return

    if not applied:
        await safe_send(
            message,
            "🤔 কোনো encoded অংশ পাওয়া যায়নি\\.\n"
            "টেক্সটটি হয়তো আগেই প্লেইন — মোড বদলে দেখুন `/mode`",
            markdown=True,
            keyboard=result_keyboard(),
        )
        return

    parts = chunks(decoded)
    header = (
        "✅ " + escape_md("ডিকোড সম্পন্ন") + "\n"
        + escape_md(f"মোড: {mode} | ধাপ: {', '.join(applied)}") + "\n\n"
    )
    for index, piece in enumerate(parts):
        prefix = header if index == 0 else ""
        keyboard = result_keyboard() if index == len(parts) - 1 else None
        await safe_send(message, prefix + code_block(piece), markdown=True, keyboard=keyboard)


async def cmd_decode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    payload = " ".join(context.args) if context.args else ""
    if not payload:
        await safe_send(
            update.effective_message,
            "ব্যবহার: `/decode &amp;#2319;`",
            markdown=True,
        )
        return
    await send_decoded(update.effective_message, update.effective_user.id, payload)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message or not message.text:
        return
    await send_decoded(message, update.effective_user.id, message.text)


# ---------------------------------------------------------------------------
# Button callbacks
# ---------------------------------------------------------------------------
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()

    user_id = query.from_user.id
    state = get_state(user_id)
    data = query.data or ""

    if data.startswith("mode:"):
        new_mode = data.split(":", 1)[1]
        if new_mode not in SUPPORTED_MODES:
            await query.message.reply_text("⚠️ অজানা মোড।")
            return
        state["mode"] = new_mode
        await query.edit_message_reply_markup(reply_markup=mode_keyboard(new_mode))
        await safe_send(query.message, f"✅ মোড সেট: *{new_mode}*", markdown=False)
        return

    if data == "act:modes":
        await query.message.reply_text("⚙️ মোড বেছে নিন:", reply_markup=mode_keyboard(state["mode"]))
        return

    if data == "act:reset":
        state["mode"] = DEFAULT_MODE
        state["last"] = ""
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("🧹 রিসেট হয়েছে। মোড: auto", reply_markup=mode_keyboard(DEFAULT_MODE))
        return

    source = state.get("last", "")
    if not source:
        await query.message.reply_text("⚠️ আগে একটি টেক্সট পাঠান, তারপর বাটন চাপুন।")
        return

    if data == "act:analyze":
        report = decoder.describe(source)
        entities = ", ".join(report["entities"]) or "—"
        text = (
            "📊 " + escape_md("এনালাইসিস রিপোর্ট") + "\n\n"
            + escape_md(
                f"• অক্ষর: {report['length']}\n"
                f"• লাইন: {report['lines']}\n"
                f"• entity (মোট): {report['entity_count']}\n"
                f"• entity (unique): {report['unique_entity_count']}\n"
                f"• JS escape আছে: {report['has_js_escape']}\n"
                f"• URL % encoding: {report['has_percent']}\n"
                f"• encoded মনে হচ্ছে: {report['is_likely_encoded']}"
            )
            + "\n\n"
            + escape_md(f"entity গুলো: {entities}")
        )
        await safe_send(query.message, text, markdown=True)

    elif data == "act:plain":
        try:
            decoded, _ = decoder.decode(source, mode=state["mode"])
        except ValueError as exc:
            await query.message.reply_text(f"⚠️ {exc}")
            return
        plain = decoder.to_plain_text(decoded) or "(কোনো দৃশ্যমান টেক্সট নেই)"
        await safe_send(
            query.message,
            "🏷 " + escape_md("প্লেইন টেক্সট:") + "\n" + code_block(plain[:3000]),
            markdown=True,
        )

    elif data == "act:redecode":
        await send_decoded(query.message, user_id, source)


# ---------------------------------------------------------------------------
# Global error handler
# ---------------------------------------------------------------------------
async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled error: %s", context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text("❌ একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।")
        except TelegramError:
            pass


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def build_application() -> Application:
    """Application বানায় এবং সব handler রেজিস্টার করে।"""
    token = get_token()
    if not token:
        raise SystemExit(
            "❌ BOT_TOKEN সেট করা নেই।\n"
            "   .env.example কপি করে .env বানান, অথবা চালান:\n"
            '   export BOT_TOKEN="123456:ABC-xxxx"'
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("mode", cmd_mode))
    app.add_handler(CommandHandler("info", cmd_info))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("decode", cmd_decode))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_error_handler(on_error)
    return app


def main() -> None:
    logger.info("HTML Decode Bot চালু হচ্ছে... অ্যাডমিন: %s", get_admin_ids() or "—")
    app = build_application()
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, SystemExit) as exc:
        print(f"🛑 বন্ধ হচ্ছে: {exc}", file=sys.stderr)

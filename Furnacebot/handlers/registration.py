from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
import sheets
from config import NAME, DIETARY, PAYMENT, CONFIRM, CANCEL_REASON, PAYMENT_OPTIONS, RULES_URL, ADMIN_GROUP_ID
from handlers.admin import member_only


def _dietary_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("No restrictions", callback_data="dietary:No restrictions")
    ]])


def _payment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(opt, callback_data=f"payment:{opt}")]
        for opt in PAYMENT_OPTIONS
    ])


@member_only
async def cmd_register(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    event = sheets.get_event()
    if not event or event.get("status") != "open":
        await update.message.reply_text("Registration isn't open right now. Use /info to check event status.")
        return ConversationHandler.END

    existing = sheets.get_registration(update.effective_user.id)
    if existing:
        await update.message.reply_text(
            f"You're already registered as *{existing['name']}*.\n"
            "Send your name again to update your registration, or /stopregistration to stop.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            "Let's get you signed up 🔥\n\n"
            "What's your full name?\n\n"
            "_Send /stopregistration at any point to stop._",
            parse_mode="Markdown",
        )
    return NAME


async def received_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["reg_name"] = update.message.text.strip()
    await update.message.reply_text(
        "Any dietary requirements or allergies?\n\n"
        "Tap a quick option or type your own (e.g. _nut allergy, shellfish allergy_).\n\n"
        "_Send /stopregistration to stop._",
        reply_markup=_dietary_keyboard(),
        parse_mode="Markdown",
    )
    return DIETARY


async def received_dietary_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["reg_dietary"] = query.data.split(":", 1)[1]
    await query.edit_message_text(
        f"Dietary: _{context.user_data['reg_dietary']}_\n\n"
        "How will you be paying?\n\n"
        "_Send /stopregistration to stop._",
        reply_markup=_payment_keyboard(),
        parse_mode="Markdown",
    )
    return PAYMENT


async def received_dietary_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["reg_dietary"] = update.message.text.strip()
    await update.message.reply_text(
        f"Dietary: _{context.user_data['reg_dietary']}_\n\n"
        "How will you be paying?\n\n"
        "_Send /stopregistration to stop._",
        reply_markup=_payment_keyboard(),
        parse_mode="Markdown",
    )
    return PAYMENT


async def received_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["reg_payment"] = query.data.split(":", 1)[1]

    rules_text = f"[house rules]({RULES_URL})" if RULES_URL else "house rules in the rules channel"
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("I agree ✅", callback_data="confirm:agree")
    ]])
    await query.edit_message_text(
        f"Almost done! Please confirm that you have read and agree to the {rules_text} "
        f"before completing your registration.\n\n"
        "_Send /stopregistration to stop._",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    return CONFIRM


async def received_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    user = query.from_user
    name: str = context.user_data["reg_name"]
    dietary: str = context.user_data["reg_dietary"]
    payment: str = context.user_data["reg_payment"]

    is_new = sheets.add_registration(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        name=name,
        dietary=dietary,
        payment=payment,
    )

    action = "registered" if is_new else "updated"
    await query.edit_message_text(
        f"You're {action} ✅\n\n"
        f"*Name:* {name}\n"
        f"*Dietary:* {dietary}\n"
        f"*Payment:* {payment}\n\n"
        "See you at FURNACE 🔥",
        parse_mode="Markdown",
    )
    context.user_data.clear()
    return ConversationHandler.END


@member_only
async def cmd_mystatus(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    reg = sheets.get_registration(update.effective_user.id)
    if not reg:
        await update.message.reply_text("You're not registered yet. Use /register to sign up.")
        return

    await update.message.reply_text(
        f"*Your registration:*\n\n"
        f"*Name:* {reg['name']}\n"
        f"*Dietary:* {reg['dietary']}\n"
        f"*Payment:* {reg['payment']}",
        parse_mode="Markdown",
    )


async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Registration stopped.")
    return ConversationHandler.END


@member_only
async def cmd_cancelregistration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    reg = sheets.get_registration(update.effective_user.id)
    if not reg:
        await update.message.reply_text("You're not currently registered.")
        return ConversationHandler.END

    await update.message.reply_text(
        f"You're registered as *{reg['name']}*.\n\n"
        "Please provide a reason for cancelling your registration:",
        parse_mode="Markdown",
    )
    return CANCEL_REASON


async def received_cancel_reason(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    reason: str = update.message.text.strip()
    reg = sheets.get_registration(user.id)

    if not reg:
        await update.message.reply_text("Couldn't find your registration. Nothing was changed.")
        return ConversationHandler.END

    sheets.remove_registration(user.id)
    await update.message.reply_text("Your registration has been cancelled. Hope to see you at a future FURNACE 🔥")

    if ADMIN_GROUP_ID:
        display = f"@{user.username}" if user.username else user.first_name
        await context.bot.send_message(
            chat_id=ADMIN_GROUP_ID,
            text=(
                f"⚠️ *Registration cancelled*\n\n"
                f"*Name:* {reg['name']}\n"
                f"*User:* {display}\n"
                f"*Reason:* {reason}"
            ),
            parse_mode="Markdown",
        )

    return ConversationHandler.END

from typing import Any, Callable
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest
from telegram.ext import ContextTypes, ConversationHandler
from functools import wraps
import sheets
from config import ADMIN_IDS, GROUP_IDS

# Conversation states for /setevent
SET_NAME, SET_DATE, SET_LOCATION, SET_DESC = range(10, 14)


def member_only(func: Callable) -> Callable:
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any) -> Any:
        if not GROUP_IDS:
            return await func(update, context, *args, **kwargs)
        user_id: int = update.effective_user.id
        for group_id in GROUP_IDS:
            try:
                member = await context.bot.get_chat_member(group_id, user_id)
                if member.status not in ("left", "kicked", "banned"):
                    return await func(update, context, *args, **kwargs)
            except Exception:
                continue
        await update.effective_message.reply_text("This bot is for FURNACE event members only.")
        return ConversationHandler.END
    return wrapper


def admin_only(func: Callable) -> Callable:
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any) -> Any:
        user_id: int = update.effective_user.id
        all_admins: set[int] = set(ADMIN_IDS) | sheets.get_admin_ids()
        if user_id not in all_admins:
            await update.message.reply_text("You don't have permission to do that.")
            return ConversationHandler.END
        return await func(update, context, *args, **kwargs)
    return wrapper


# ---------- Set event flow ----------

@admin_only
async def cmd_setevent(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Creating a new event.\n\nWhat's the event name?")
    return SET_NAME


async def setevent_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ev_name"] = update.message.text.strip()
    await update.message.reply_text("Date? (e.g. Saturday, 14 June 2025 · 8pm onwards)")
    return SET_DATE


async def setevent_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ev_date"] = update.message.text.strip()
    await update.message.reply_text("Location?")
    return SET_LOCATION


async def setevent_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ev_location"] = update.message.text.strip()
    await update.message.reply_text("Description / vibe for the event?")
    return SET_DESC


async def setevent_desc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name: str = context.user_data["ev_name"]
    date: str = context.user_data["ev_date"]
    location: str = context.user_data["ev_location"]
    description: str = update.message.text.strip()

    sheets.set_event(name, date, location, description)
    context.user_data.clear()
    await update.message.reply_text(
        f"Event set ✅\n\n*{name}*\n{date}\n{location}\n\n{description}\n\n"
        "Use /openregistration or /openinterest when ready.",
        parse_mode="Markdown",
    )
    return ConversationHandler.END


async def setevent_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


# ---------- Status toggles ----------

@admin_only
async def cmd_openinterest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    sheets.set_event_status("interest")
    await update.message.reply_text("Event status set to *interest phase*.", parse_mode="Markdown")


@admin_only
async def cmd_openregistration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    sheets.set_event_status("open")
    await update.message.reply_text("Registration is now *open* ✅", parse_mode="Markdown")


@admin_only
async def cmd_closeregistration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    sheets.set_event_status("closed")
    await update.message.reply_text("Registration is now *closed*.", parse_mode="Markdown")


# ---------- Lists ----------

@admin_only
async def cmd_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    regs: list[dict] = sheets.get_registrations()
    if not regs:
        await update.message.reply_text("No registrations yet.")
        return

    lines: list[str] = [f"*Registrations ({len(regs)}):*\n"]
    for i, r in enumerate(regs, 1):
        lines.append(f"{i}. {r['name']} — {r['dietary']} — {r['payment']}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


@admin_only
async def cmd_interested(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    sheet_data: list[dict] = sheets.get_sheet("interest").get_all_records()
    if not sheet_data:
        await update.message.reply_text("Nobody has responded yet.")
        return

    buckets: dict[str, list[str]] = {"keen": [], "maybe": [], "cant": []}
    for r in sheet_data:
        status: str = r.get("status", "keen")
        if status in buckets:
            buckets[status].append(r.get("first_name") or r.get("username") or str(r["user_id"]))

    lines: list[str] = []
    if buckets["keen"]:
        lines.append(f"🙋 *Keen ({len(buckets['keen'])}):*")
        lines += [f"  {n}" for n in buckets["keen"]]
    if buckets["maybe"]:
        lines.append(f"\n🤔 *Maybe ({len(buckets['maybe'])}):*")
        lines += [f"  {n}" for n in buckets["maybe"]]
    if buckets["cant"]:
        lines.append(f"\n❌ *Can't go ({len(buckets['cant'])}):*")
        lines += [f"  {n}" for n in buckets["cant"]]

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ---------- Broadcast ----------

@admin_only
async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return

    message: str = " ".join(context.args)
    regs: list[dict] = sheets.get_registrations()
    sent, failed = 0, 0

    for r in regs:
        try:
            await context.bot.send_message(
                chat_id=int(r["user_id"]),
                text=f"🔥 *FURNACE Update*\n\n{message}",
                parse_mode="Markdown",
            )
            sent += 1
        except Exception:
            failed += 1

    await update.message.reply_text(f"Broadcast sent: {sent} delivered, {failed} failed.")


# ---------- Post interest message to group ----------

def _interest_keyboard(counts: dict[str, int]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(f"🙋 Keen ({counts['keen']})", callback_data="interest:keen"),
        InlineKeyboardButton(f"🤔 Maybe ({counts['maybe']})", callback_data="interest:maybe"),
        InlineKeyboardButton(f"❌ Can't go ({counts['cant']})", callback_data="interest:cant"),
    ]])


@admin_only
async def cmd_postinterest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    event = sheets.get_event()
    if not event:
        await update.message.reply_text("No event set. Use /setevent first.")
        return

    counts: dict[str, int] = sheets.get_interest_counts()
    await update.message.reply_text(
        f"🔥 *FURNACE — {event['name']}* is coming up!\n\n"
        f"📅 {event['date']}\n"
        f"📍 {event['location']}\n\n"
        "This is an interest check for date and time, so no commitment yet! "
        "Just let us know if you're keen, maybe, or can't make it.\n\n",
        reply_markup=_interest_keyboard(counts),
        parse_mode="Markdown",
    )


@member_only
async def handle_interest_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = query.from_user
    status: str = query.data.split(":")[1]

    result: str = sheets.set_interest(user.id, user.username, user.first_name, status)

    answers: dict[tuple[str, str], str] = {
        ("keen", "added"): "You're in as keen 🔥",
        ("keen", "removed"): "Removed your response.",
        ("maybe", "added"): "Marked as maybe 🤔",
        ("maybe", "removed"): "Removed your response.",
        ("cant", "added"): "Noted, you can't make it ❌",
        ("cant", "removed"): "Removed your response.",
    }
    await query.answer(answers.get((status, result), "Updated!"))

    counts: dict[str, int] = sheets.get_interest_counts()
    try:
        await query.edit_message_reply_markup(reply_markup=_interest_keyboard(counts))
    except BadRequest:
        pass


# ---------- Add admin ----------

@admin_only
async def cmd_addadmin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text("Usage: /addadmin <user_id>")
        return
    try:
        new_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Invalid user ID.")
        return

    added: bool = sheets.add_admin(new_id, "")
    if added:
        await update.message.reply_text(f"Admin {new_id} added.")
    else:
        await update.message.reply_text("Already an admin.")

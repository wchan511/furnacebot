from telegram import Update
from telegram.ext import ContextTypes
import sheets
from handlers.admin import member_only


async def cmd_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    event = sheets.get_event()
    if not event:
        await update.message.reply_text("No event is currently scheduled. Stay tuned!")
        return

    status_label: str = {
        "open": "Registration is OPEN",
        "closed": "Registration is CLOSED",
        "interest": "Interest phase — registration not yet open",
    }.get(event.get("status", ""), event.get("status", ""))

    text = (
        f"🔥 *FURNACE — {event['name']}*\n\n"
        f"📅 {event['date']}\n"
        f"📍 {event['location']}\n\n"
        f"{event['description']}\n\n"
        f"_{status_label}_"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    name: str = update.effective_user.first_name or "there"
    await update.message.reply_text(
        f"Hey {name}, welcome to *Stoker* — the FURNACE events bot 🔥\n\n"
        "Send /help to see everything I can do.",
        parse_mode="Markdown",
    )


@member_only
async def cmd_mystatus_interest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id: int = update.effective_user.id
    record = sheets.get_interest_record(user_id)
    event = sheets.get_event()
    event_name: str = f"FURNACE — {event['name']}" if event else "the upcoming event"

    status_text: dict[str, str] = {
        "keen": "You're marked as *keen* 🔥",
        "maybe": "You're marked as *maybe* 🤔",
        "cant": "You're marked as *can't go* ❌",
    }

    if record:
        status: str = record.get("status", "keen")
        await update.message.reply_text(
            f"{status_text.get(status, 'You have a response on record.')} for *{event_name}*.\n\n"
            "This is just an interest check — it doesn't mean you're registered. "
            "Watch out for when registration opens and use /register to secure your spot.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            f"You haven't responded yet for *{event_name}*.\n\n"
            "Tap the button in the group chat to show your interest. "
            "Note that this is not a registration — you'll need to /register separately when it opens.",
            parse_mode="Markdown",
        )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from config import ADMIN_IDS

    user_id: int = update.effective_user.id
    all_admins: set[int] = set(ADMIN_IDS) | sheets.get_admin_ids()
    is_admin: bool = user_id in all_admins

    public: str = (
        "🔥 *Stoker — FURNACE Events Bot*\n\n"
        "*Event info*\n"
        "/info — Current event details\n"
        "/myinterest — Check if you've shown interest\n\n"
        "*Registration*\n"
        "/register — Sign up for the event\n"
        "/cancelregistration — Cancel your registration\n"
        "/mystatus — Check your registration status\n"
        "/stopregistration — Stop an in-progress registration\n"
    )

    admin: str = (
        "\n*Admin commands*\n"
        "/setevent — Create or update event details\n"
        "/openinterest — Open the interest phase\n"
        "/openregistration — Open registration\n"
        "/closeregistration — Close registration\n"
        "/postinterest — Post the 'I'm keen' button in the group\n"
        "/interested — See who's interested\n"
        "/list — See all registrations\n"
        "/broadcast `<msg>` — DM all registrants\n"
        "/addadmin `<user_id>` — Add a new admin\n"
    )

    await update.message.reply_text(
        public + (admin if is_admin else ""),
        parse_mode="Markdown",
    )

from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)
from config import BOT_TOKEN, NAME, DIETARY, PAYMENT, CONFIRM, CANCEL_REASON
from handlers.info import cmd_start, cmd_info, cmd_help, cmd_mystatus_interest
from handlers.registration import (
    cmd_register, received_name, received_dietary_button, received_dietary_text,
    received_payment, received_confirm, cmd_mystatus, cmd_cancel,
    cmd_cancelregistration, received_cancel_reason,
)
from handlers.admin import (
    cmd_setevent, setevent_name, setevent_date, setevent_location, setevent_desc, setevent_cancel,
    cmd_openinterest, cmd_openregistration, cmd_closeregistration,
    cmd_list, cmd_interested, cmd_broadcast, cmd_postinterest,
    handle_interest_callback, cmd_addadmin,
    SET_NAME, SET_DATE, SET_LOCATION, SET_DESC,
)


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Registration conversation
    reg_conv = ConversationHandler(
        entry_points=[CommandHandler("register", cmd_register)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_name)],
            DIETARY: [
                CallbackQueryHandler(received_dietary_button, pattern="^dietary:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, received_dietary_text),
            ],
            PAYMENT: [CallbackQueryHandler(received_payment, pattern="^payment:")],
            CONFIRM: [CallbackQueryHandler(received_confirm, pattern="^confirm:agree$")],
        },
        fallbacks=[CommandHandler("stopregistration", cmd_cancel)],
        per_chat=False,
    )

    # Set event conversation (admin)
    setevent_conv = ConversationHandler(
        entry_points=[CommandHandler("setevent", cmd_setevent)],
        states={
            SET_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, setevent_name)],
            SET_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, setevent_date)],
            SET_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, setevent_location)],
            SET_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, setevent_desc)],
        },
        fallbacks=[CommandHandler("cancel", setevent_cancel)],
        per_chat=False,
    )

    # Cancel registration conversation
    cancel_reg_conv = ConversationHandler(
        entry_points=[CommandHandler("cancelregistration", cmd_cancelregistration)],
        states={
            CANCEL_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_cancel_reason)],
        },
        fallbacks=[CommandHandler("stopregistration", cmd_cancel)],
        per_chat=False,
    )
    app.add_handler(cancel_reg_conv)

    # Public commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("info", cmd_info))
    app.add_handler(CommandHandler("mystatus", cmd_mystatus))
    app.add_handler(CommandHandler("myinterest", cmd_mystatus_interest))
    app.add_handler(reg_conv)

    # Admin commands
    app.add_handler(setevent_conv)
    app.add_handler(CommandHandler("openinterest", cmd_openinterest))
    app.add_handler(CommandHandler("openregistration", cmd_openregistration))
    app.add_handler(CommandHandler("closeregistration", cmd_closeregistration))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("interested", cmd_interested))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("postinterest", cmd_postinterest))
    app.add_handler(CommandHandler("addadmin", cmd_addadmin))

    # Inline button callbacks
    app.add_handler(CallbackQueryHandler(handle_interest_callback, pattern="^interest:"))

    print("Stoker is running 🔥")
    app.run_polling()


if __name__ == "__main__":
    main()

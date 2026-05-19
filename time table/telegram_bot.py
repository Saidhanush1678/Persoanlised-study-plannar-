from telegram import Bot
from telegram.ext import Updater, CommandHandler, CallbackContext
import logging
import schedule
import time
import threading

# Your bot token
TOKEN = "7783406324:AAEKNAO-m349oh9esVCK7CwADIa67OEzHnk"

# Your personal chat_id or user's chat_id (Get this from /start)
USER_CHAT_ID = None

# Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Bot setup
bot = Bot(token=TOKEN)

def start(update, context: CallbackContext):
    global USER_CHAT_ID
    USER_CHAT_ID = update.effective_chat.id
    update.message.reply_text("Hello! I will remind you when it's time for your task!")

def remind_now(context: CallbackContext):
    if USER_CHAT_ID:
        context.bot.send_message(chat_id=USER_CHAT_ID, text="⏰ Reminder: It's time to work on your task!")

def set_reminder(update, context: CallbackContext):
    update.message.reply_text("✅ Reminder set for 1 minute from now.")
    context.job_queue.run_once(remind_now, when=60)

# Schedule regular reminders (optional)
def schedule_reminders():
    schedule.every().day.at("21:00").do(lambda: bot.send_message(chat_id=USER_CHAT_ID, text="Daily Reminder 🔔: Don’t forget to check your tasks!"))
    while True:
        schedule.run_pending()
        time.sleep(1)

def main():
    updater = Updater(token=TOKEN, use_context=True)
    dispatcher = updater.dispatcher

    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CommandHandler("remindme", set_reminder))

    # Start reminder thread
    threading.Thread(target=schedule_reminders, daemon=True).start()

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()

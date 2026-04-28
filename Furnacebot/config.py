import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
GROUP_IDS = [int(x) for x in os.getenv("GROUP_IDS", "").split(",") if x.strip()]

DIETARY_OPTIONS = ["No restrictions", "Vegetarian", "Vegan", "Halal", "Kosher", "Other"]
PAYMENT_OPTIONS = ["Cash", "Cashless", "Other"]

RULES_URL = os.getenv("RULES_URL", "")
ADMIN_GROUP_ID = int(os.getenv("ADMIN_GROUP_ID", "0"))

# Conversation states
NAME, DIETARY, PAYMENT, CONFIRM, CANCEL_REASON = range(5)

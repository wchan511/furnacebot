import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from config import GOOGLE_CREDENTIALS_FILE, SPREADSHEET_ID

SCOPES: list[str] = ["https://www.googleapis.com/auth/spreadsheets"]

_client: gspread.Client | None = None
_spreadsheet: gspread.Spreadsheet | None = None


def get_sheet(tab_name: str) -> gspread.Worksheet:
    global _client, _spreadsheet
    if _client is None:
        creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
        _client = gspread.authorize(creds)
    if _spreadsheet is None:
        _spreadsheet = _client.open_by_key(SPREADSHEET_ID)
    return _spreadsheet.worksheet(tab_name)


# ---------- Event ----------

def get_event() -> dict | None:
    sheet = get_sheet("event")
    records: list[dict] = sheet.get_all_records()
    return records[0] if records else None


def set_event(name: str, date: str, location: str, description: str) -> None:
    sheet = get_sheet("event")
    sheet.clear()
    sheet.append_row(["name", "date", "location", "description", "status"])
    sheet.append_row([name, date, location, description, "open"])


def set_event_status(status: str) -> None:
    sheet = get_sheet("event")
    records: list[dict] = sheet.get_all_records()
    if not records:
        return
    sheet.update_cell(2, 5, status)


# ---------- Interest ----------

def get_interest_record(user_id: int) -> dict | None:
    records: list[dict] = get_sheet("interest").get_all_records()
    for r in records:
        if int(r["user_id"]) == user_id:
            return r
    return None


def get_interest_counts() -> dict[str, int]:
    records: list[dict] = get_sheet("interest").get_all_records()
    counts: dict[str, int] = {"keen": 0, "maybe": 0, "cant": 0}
    for r in records:
        status = r.get("status", "keen")
        if status in counts:
            counts[status] += 1
    return counts


def set_interest(user_id: int, username: str, first_name: str, status: str) -> str:
    """Returns 'added', 'updated', or 'removed'."""
    sheet = get_sheet("interest")
    if not sheet.get_all_values():
        sheet.append_row(["user_id", "username", "first_name", "status", "timestamp"])

    records: list[dict] = sheet.get_all_records()
    for i, r in enumerate(records, start=2):
        if int(r["user_id"]) == user_id:
            if r.get("status") == status:
                sheet.delete_rows(i)
                return "removed"
            sheet.update(f"D{i}:E{i}", [[status, datetime.utcnow().isoformat()]])
            return "updated"

    sheet.append_row([user_id, username or "", first_name or "", status, datetime.utcnow().isoformat()])
    return "added"


# ---------- Registrations ----------

def get_registered_ids() -> set[int]:
    sheet = get_sheet("registrations")
    records: list[dict] = sheet.get_all_records()
    return {int(r["user_id"]) for r in records}


def get_registrations() -> list[dict]:
    return get_sheet("registrations").get_all_records()


def add_registration(
    user_id: int,
    username: str,
    first_name: str,
    name: str,
    dietary: str,
    payment: str,
) -> bool:
    sheet = get_sheet("registrations")
    if not sheet.get_all_values():
        sheet.append_row(["user_id", "username", "first_name", "name", "dietary", "payment", "timestamp"])
    if user_id in get_registered_ids():
        records: list[dict] = sheet.get_all_records()
        for i, r in enumerate(records, start=2):
            if int(r["user_id"]) == user_id:
                sheet.update(f"D{i}:G{i}", [[name, dietary, payment, datetime.utcnow().isoformat()]])
                return False
    sheet.append_row([user_id, username or "", first_name or "", name, dietary, payment, datetime.utcnow().isoformat()])
    return True


def remove_registration(user_id: int) -> bool:
    sheet = get_sheet("registrations")
    records: list[dict] = sheet.get_all_records()
    for i, r in enumerate(records, start=2):
        if int(r["user_id"]) == user_id:
            sheet.delete_rows(i)
            return True
    return False


def get_registration(user_id: int) -> dict | None:
    records: list[dict] = get_sheet("registrations").get_all_records()
    for r in records:
        if int(r["user_id"]) == user_id:
            return r
    return None


# ---------- Admins ----------

def get_admin_ids() -> set[int]:
    sheet = get_sheet("admins")
    records: list[dict] = sheet.get_all_records()
    return {int(r["user_id"]) for r in records}


def add_admin(user_id: int, username: str) -> bool:
    sheet = get_sheet("admins")
    if not sheet.get_all_values():
        sheet.append_row(["user_id", "username"])
    ids = get_admin_ids()
    if user_id not in ids:
        sheet.append_row([user_id, username or ""])
        return True
    return False

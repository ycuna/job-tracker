import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def send_telegram(vacancy, bot_token, chat_id):
    try:
        import requests

        salary = vacancy.get("salary", "не указана")
        msg = (
            f"\U0001f195 Новая вакансия для подростка!\n\n"
            f"\U0001f4bc {vacancy['title']}\n"
            f"\U0001f3e2 {vacancy['company']}\n"
            f"\U0001f4cd Москва\n"
            f"\U0001f4b0 {salary}\n"
            f"\U0001f550 {vacancy.get('_schedule', 'неизвестно')}\n"
            f"\U0001f4dd {vacancy.get('_reason', '')}\n"
            f"\U0001f517 {vacancy['url']}"
        )

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        resp = requests.post(url, json={
            "chat_id": chat_id,
            "text": msg,
            "disable_web_page_preview": False,
        }, timeout=10)
        resp.raise_for_status()
        logger.info("Telegram: отправлено %s", vacancy["title"])
        return True

    except Exception as e:
        logger.error("Telegram send error: %s", e)
        return False


def save_to_sheets(vacancy, sheets_id, credentials_path):
    try:
        import gspread

        gc = gspread.service_account(filename=credentials_path)
        sheet = gc.open_by_key(sheets_id).sheet1

        row = [
            datetime.now().strftime("%d.%m.%Y %H:%M"),
            vacancy.get("title", ""),
            vacancy.get("company", ""),
            vacancy.get("salary", "не указана"),
            vacancy.get("_schedule", vacancy.get("schedule", "не указан")),
            vacancy.get("_reason", vacancy.get("reason", "")),
            vacancy.get("url", ""),
        ]
        sheet.append_row(row, value_input_option="USER_ENTERED")
        logger.info("Sheets: сохранено %s", vacancy["title"])
        return True

    except Exception as e:
        logger.error("Sheets error: %s", e)
        return False


class Notifier:
    def __init__(self, sheets_id=None, credentials_path=None):
        self.sheets_id = sheets_id
        self.credentials_path = credentials_path

    def save_to_sheets(self, vacancy):
        sid = self.sheets_id
        cpath = self.credentials_path
        if not sid or not cpath:
            from os import getenv
            sid = sid or getenv("GOOGLE_SHEETS_ID")
            cpath = cpath or getenv("GOOGLE_CREDENTIALS_JSON")
        return save_to_sheets(vacancy, sid, cpath)

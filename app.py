import os
import sys
import logging
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler

from scrapers import hh_scraper, trudvsem_scraper
from analyzer import analyze_vacancy
from storage import JobStorage
from notifier import send_telegram, save_to_sheets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

storage = JobStorage()
groq_key = os.getenv("GROQ_API_KEY")
tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
tg_chat = os.getenv("TELEGRAM_CHAT_ID")
sheets_id = os.getenv("GOOGLE_SHEETS_ID")
sheets_creds_path = os.getenv("GOOGLE_CREDENTIALS_JSON")


def run_search():
    if not groq_key:
        logger.error("GROQ_API_KEY не задан")
        return

    all_vacancies = []
    all_vacancies.extend(hh_scraper.search_vacancies())
    all_vacancies.extend(trudvsem_scraper.search_vacancies())

    logger.info("Всего собрано вакансий: %d", len(all_vacancies))

    new_vacancies = [v for v in all_vacancies if storage.is_new(v["id"])]
    logger.info("Новых вакансий: %d", len(new_vacancies))

    for vac in new_vacancies:
        storage.mark_seen(vac["id"])

        result = analyze_vacancy(vac, groq_key)
        vac["_reason"] = result.get("reason", "")
        vac["_schedule"] = result.get("schedule", "неизвестно")

        if not result.get("suitable", False):
            logger.info("Пропуск (не подходит): %s", vac["title"])
            continue

        if tg_token and tg_chat:
            send_telegram(vac, tg_token, tg_chat)

        if sheets_id and sheets_creds_path:
            save_to_sheets(vac, sheets_id, sheets_creds_path)

    logger.info("Готово. Обработано новых вакансий: %d", len(new_vacancies))


if __name__ == "__main__":
    if "--clear" in sys.argv:
        storage.clear()
        print("История очищена")

    logger.info("Первый запуск поиска вакансий...")
    run_search()

    scheduler = BlockingScheduler(timezone="Europe/Moscow")
    scheduler.add_job(run_search, "interval", hours=3)
    logger.info("Планировщик запущен. Следующий поиск через 3 часа.")

    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Агент остановлен.")
        scheduler.shutdown()

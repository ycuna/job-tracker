import re
import logging
from urllib.parse import quote
import feedparser

logger = logging.getLogger(__name__)

HH_RSS_URL = "https://hh.ru/search/vacancy/rss"

SEARCH_QUERIES = [
    "от 16 лет",
    "без опыта студент",
    "курьер подросток",
    "промоутер от 16",
    "кассир без опыта",
    "аниматор подросток",
    "расклейщик объявлений",
    "помощник склад студент",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
}


def search_vacancies(text="", per_page=20):
    queries = [text] if text else SEARCH_QUERIES
    all_vacancies = []
    seen_ids = set()

    try:
        direct_url = "https://hh.ru/search/vacancy/rss?text=курьер&area=1"
        logger.info("HH RSS: тест прямого URL: %s", direct_url)
        test_feed = feedparser.parse(direct_url, request_headers=HEADERS)
        logger.info("HH RSS: прямой URL — entries=%d, status=%s", len(test_feed.entries), getattr(test_feed, "status", "N/A"))
    except Exception as e:
        logger.error("HH RSS: ошибка прямого URL: %s", e)

    for query in queries:
        params = {
            "text": query,
            "area": 1,
            "per_page": per_page,
        }

        try:
            url = _build_url(params)
            logger.info("HH RSS URL: %s", url)

            feed = feedparser.parse(url, request_headers=HEADERS)
            logger.info("HH RSS: статус feed.status = %s", getattr(feed, "status", "N/A"))
            logger.info("HH RSS: найдено entries: %d", len(feed.entries))

            for entry in feed.entries[:2]:
                logger.info("HH RSS Item dump:")
                for key, value in entry.items():
                    logger.info("  Field: %s = %s", key, str(value)[:200])
            logger.info("HH RSS: bozo = %s, bozo_exception = %s", feed.bozo, feed.bozo_exception)

            if feed.bozo and not feed.entries:
                logger.warning("HH RSS: ошибка для запроса '%s': %s", query, feed.bozo_exception)
                continue

            for entry in feed.entries:
                item_id = _extract_id(entry.get("link", ""))
                if not item_id or item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                title = entry.get("title", "Без названия")
                description_html = entry.get("description", "")
                description_text = re.sub(r"<[^>]+>", " ", description_html).strip()
                description_clean = re.sub(r"\s+", " ", description_text)[:300]

                all_vacancies.append({
                    "id": f"hh_{item_id}",
                    "title": title,
                    "company": _extract_company(description_html),
                    "salary": _extract_salary(title),
                    "url": entry.get("link", ""),
                    "description": description_clean,
                    "source": "hh.ru",
                })

        except Exception as e:
            logger.error("HH RSS error for '%s': %s", query, e)

    logger.info("HH RSS: найдено %d вакансий (по %d запросам)", len(all_vacancies), len(queries))
    return all_vacancies


def _build_url(params):
    text = quote(params.pop("text"))
    rest = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{HH_RSS_URL}?text={text}&{rest}"


def _extract_id(link):
    m = re.search(r"/vacancy/(\d+)", link)
    return m.group(1) if m else None


def _extract_company(description):
    m = re.search(r"Вакансия компании[:\s]*([^<]+)", description)
    if m:
        return m.group(1).strip()
    m = re.search(r"Компания[:\s]*([^<]+)", description)
    if m:
        return m.group(1).strip()
    m = re.search(r"<b>([^<]+)</b>", description)
    if m:
        return m.group(1).strip()
    return "Не указана"


def _extract_salary(title):
    m = re.search(r"\(([^)]*\d[^)]*)\)", title)
    if m:
        text = m.group(1).strip()
        if any(c.isdigit() for c in text):
            return text
    m = re.search(r"з/п[:\s]*([^,]+)", title, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return "не указана"

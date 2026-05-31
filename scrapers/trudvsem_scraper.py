import requests
import logging

logger = logging.getLogger(__name__)

TRUDVSEM_API_URL = "http://opendata.trudvsem.ru/api/v1/vacancies"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "ru-RU,ru;q=0.9",
}


def search_vacancies(text="", limit=20):
    queries = [text] if text else ["без опыта", "студент"]
    all_vacancies = []
    seen_ids = set()

    for query in queries:
        params = {
            "text": query,
            "regionCode": "77",
            "limit": min(limit, 100),
            "offset": 0,
        }

        try:
            url = _build_url(params)
            logger.info("Trudvsem URL: %s", url)

            resp = requests.get(TRUDVSEM_API_URL, params=params, headers=HEADERS, timeout=15)
            logger.info("Trudvsem status: %s", resp.status_code)
            logger.info("Trudvsem response: %s", resp.text[:500])

            resp.raise_for_status()
            data = resp.json()

            results = data.get("results", {}).get("vacancies", [])

            for item in results:
                vac = item.get("vacancy", {})
                item_id = vac.get("id", "")
                if not item_id or item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                salary_from = vac.get("salary_min")
                salary_to = vac.get("salary_max")
                salary_str = _format_salary(salary_from, salary_to)

                company = vac.get("company", {}).get("name", "Не указана")

                all_vacancies.append({
                    "id": f"trud_{item_id}",
                    "title": vac.get("job-name", "Без названия"),
                    "company": company,
                    "salary": salary_str,
                    "url": vac.get("vac_url", ""),
                    "description": vac.get("duty", ""),
                    "source": "trudvsem.ru",
                })

        except requests.RequestException as e:
            logger.error("Trudvsem API error: %s", e)
        except (KeyError, ValueError) as e:
            logger.error("Trudvsem parse error: %s", e)

    logger.info("Trudvsem: найдено %d вакансий (по %d запросам)", len(all_vacancies), len(queries))
    return all_vacancies


def _build_url(params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{TRUDVSEM_API_URL}?{query}"


def _format_salary(salary_from, salary_to):
    parts = []
    if salary_from is not None:
        parts.append(f"от {int(salary_from)}")
    if salary_to is not None:
        parts.append(f"до {int(salary_to)}")
    return " ".join(parts) + " ₽" if parts else "не указана"

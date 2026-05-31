import logging
from groq import Groq

logger = logging.getLogger(__name__)

SKIP_KEYWORDS = [
    "водитель", "водительские права", "категория b", "категория c",
    "стаж вождения", "медицинская книжка", "водительское удостоверение",
    "санкнижка", "лицензия на оружие", "высшее образование",
    "диплом", "водительский стаж", "ночные смены",
]


def _quick_skip(vacancy):
    text = f"{vacancy['title']} {vacancy['description']}".lower()
    for word in SKIP_KEYWORDS:
        if word in text:
            logger.info("Быстрый пропуск: %s (ключевое слово: %s)", vacancy["title"], word)
            return True
    return False


def analyze_vacancy(vacancy, api_key):
    if _quick_skip(vacancy):
        return {
            "suitable": False,
            "reason": "Вакансия содержит требования, неподходящие для подростка 16 лет.",
            "schedule": "неизвестно",
        }

    prompt = (
        "Ты помощник по поиску работы для подростков. Оцени вакансию.\n\n"
        "Отвечай suitable: true если вакансия:\n"
        "- Не требует высшего образования\n"
        "- Не требует вождения автомобиля\n"
        "- Физически доступна для подростка 16 лет\n"
        "- Любая работа руками, с людьми, на складе, в торговле, курьер, промоутер, "
        "аниматор, уборщик, подсобный рабочий, официант, кассир — всё подходит\n\n"
        "Отвечай suitable: false ТОЛЬКО если вакансия:\n"
        "- Прямо требует диплом о высшем образовании\n"
        "- Требует водительские права категории B и выше\n\n"
        "Ответь строго в формате JSON:\n"
        '{"suitable": true/false, "reason": "одно предложение почему подходит или нет", "schedule": "предполагаемый график работы"}\n\n'
        f"Вакансия: {vacancy['title']} | {vacancy['company']} | {vacancy['description']}\n"
    )

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
        )

        text = response.choices[0].message.content.strip()

        import json
        text = text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)

        logger.info(
            "Groq анализ: %s -> %s",
            vacancy["title"],
            "подходит" if result.get("suitable") else "не подходит",
        )
        return result

    except Exception as e:
        logger.error("Groq analysis error for %s: %s", vacancy["title"], e)
        return {"suitable": True, "reason": "Не удалось проанализировать.", "schedule": "неизвестно"}

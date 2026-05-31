import os
from dotenv import load_dotenv
from notifier import Notifier
from datetime import datetime

load_dotenv()

notifier = Notifier()

# Тестовая вакансия
test_vacancy = {
    "id": "test_123",
    "title": "Тестовая вакансия — промоутер",
    "company": "ООО Тест",
    "salary": "30000 руб",
    "url": "https://hh.ru/vacancy/123",
    "reason": "Подходит для подростка от 16 лет",
    "schedule": "Гибкий график"
}

result = notifier.save_to_sheets(test_vacancy)
print(f"Результат: {result}")

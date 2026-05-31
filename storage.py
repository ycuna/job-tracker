import json
import os
import logging

logger = logging.getLogger(__name__)

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "seen_jobs.json")


class JobStorage:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        self._seen = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            logger.info("seen_jobs.json не найден, создаётся новый")
            return set()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            seen = set(data.get("seen_ids", []))
            logger.info("Загружено %d вакансий из seen_jobs.json", len(seen))
            return seen
        except (json.JSONDecodeError, OSError) as e:
            logger.error("Ошибка загрузки %s: %s", self.path, e)
            return set()

    def _save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"seen_ids": list(self._seen)}, f, ensure_ascii=False)
        except OSError as e:
            logger.error("Ошибка сохранения %s: %s", self.path, e)

    def is_new(self, job_id):
        if job_id in self._seen:
            logger.info("Пропуск (уже видено): %s", job_id)
            return False
        return True

    def mark_seen(self, job_id):
        self._seen.add(job_id)
        self._save()

    def count(self):
        return len(self._seen)

    def clear(self):
        self._seen = set()
        self._save()
        logger.info("seen_jobs.json очищен")

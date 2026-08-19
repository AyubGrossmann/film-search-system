"""Центральная конфигурация проекта.

Все настройки проекта находятся здесь. Секретные данные не записываются
в исходный код: при локальном запуске они берутся из переменных окружения
или из локального файла .env. Файл .env добавлен в .gitignore.

Так в проекте остаётся только один конфигурационный модуль — config.py.
local_settings.py не используется.
"""

import os
from pathlib import Path


def _load_local_env():
    """Простой загрузчик .env без дополнительной зависимости.

    Это позволяет запускать проект локально после заполнения .env,
    но не требует хранить логины и пароли в config.py.
    """
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_local_env()

# MySQL: база Sakila используется для чтения данных о фильмах.
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", ""),
    "user": os.getenv("MYSQL_USER", ""),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "sakila"),
}

# MongoDB: READ используется для статистики, WRITE — для сохранения истории поиска.
MONGODB_URL_READ = os.getenv("MONGODB_URL_READ", "")
MONGODB_URL_WRITE = os.getenv("MONGODB_URL_WRITE", "")

# Целевая база и коллекция, куда записывается история поиска.
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "ich_edit")
MONGO_COLLECTION = os.getenv(
    "MONGO_COLLECTION",
    "final_project_060326_Ayub_Dzhabrailov",
)

# На одной странице браузера/консоли показываем 10 фильмов.
PAGE_SIZE = 10

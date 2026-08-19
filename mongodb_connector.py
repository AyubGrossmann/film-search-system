"""Работа с MongoDB: чтение статистики и отдельная запись истории запросов."""

from datetime import datetime

try:
    from pymongo import MongoClient
except ImportError:  # pragma: no cover - зависит от окружения
    MongoClient = None

from config import (
    MONGO_COLLECTION,
    MONGO_DATABASE,
    MONGODB_URL_READ,
    MONGODB_URL_WRITE,
)

_read_client = None
_write_client = None
_target_database = None
_stats_client = None


def _create_client(uri):
    return MongoClient(uri, serverSelectionTimeoutMS=5000)


def _get_authenticated_roles(client):
    """Возвращает роли текущего MongoDB-пользователя, если сервер их отдаёт."""
    try:
        status = client.admin.command("connectionStatus")
        return status.get("authInfo", {}).get("authenticatedUserRoles", [])
    except Exception:
        return []


def _resolve_database_from_write_user(client):
    """Определяет БД по ролям WRITE-пользователя без записи данных.

    authSource — это БД аутентификации, а не обязательно БД приложения.
    Поэтому нельзя просто подставлять authSource как имя целевой БД.
    """
    # В финальной конфигурации база задана явно в config.py.
    if MONGO_DATABASE:
        return MONGO_DATABASE

    roles = _get_authenticated_roles(client)
    role_dbs = [role.get("db") for role in roles if role.get("db")]

    # Сначала предпочитаем типичную write-БД учебного сервера.
    for preferred in ("ich_edit", "ich"):
        if preferred in role_dbs:
            return preferred

    # Если сервер вернул ровно одну прикладную БД — используем её.
    unique_dbs = []
    for db_name in role_dbs:
        if db_name not in {"admin", "local", "config"} and db_name not in unique_dbs:
            unique_dbs.append(db_name)
    if len(unique_dbs) == 1:
        return unique_dbs[0]

    # Без информации о ролях оставляем безопасный fallback.
    return "ich"


def _can_read_database(client, database):
    """Проверяет доступ к БД без изменения данных."""
    try:
        client[database].command("ping")
        return True
    except Exception:
        return False


def connect_mongodb():
    """Подключает READ и WRITE и выбирает целевую БД по правам WRITE."""
    global _read_client, _write_client, _target_database, _stats_client

    if MongoClient is None:
        print("⚠ Пакет pymongo не установлен. Выполните: pip install -r requirements.txt")
        return None

    try:
        _read_client = _create_client(MONGODB_URL_READ)
        _read_client.admin.command("ping")

        _write_client = _create_client(MONGODB_URL_WRITE)
        _write_client.admin.command("ping")

        _target_database = _resolve_database_from_write_user(_write_client)

        # Статистика должна читать ту же БД, куда сохраняется история.
        # Если READ-пользователь не имеет доступа к ней, используем WRITE
        # для чтения статистики. Это лучше, чем показывать пустую/неверную статистику.
        if _can_read_database(_read_client, _target_database):
            _stats_client = _read_client
            stats_mode = "READ"
        else:
            _stats_client = _write_client
            stats_mode = "WRITE fallback"

        print(
            f"✅ MongoDB подключена: READ + WRITE "
            f"(целевая БД: {_target_database}, статистика: {stats_mode})"
        )
        return _stats_client[_target_database]
    except Exception as error:
        close_mongodb()
        print("❌ Не удалось подключить MongoDB READ/WRITE.")
        print(f"Ошибка: {error}")
        print("Проверьте интернет, логины/пароли и права пользователей.")
        return None


def close_mongodb():
    """Закрывает оба MongoDB-соединения."""
    global _read_client, _write_client, _target_database, _stats_client

    if _read_client is not None:
        _read_client.close()
        _read_client = None
    if _write_client is not None:
        _write_client.close()
        _write_client = None
    _target_database = None
    _stats_client = None


def _collection(db):
    return db[MONGO_COLLECTION]


def _write_collection():
    """Возвращает коллекцию через WRITE-соединение."""
    if _write_client is None or _target_database is None:
        return None
    return _write_client[_target_database][MONGO_COLLECTION]


def save_search(db, search_type, params, results_count):
    """Сохраняет один реальный поисковый запрос через WRITE-пользователя."""
    collection = _write_collection()
    if collection is None:
        print("⚠ MongoDB WRITE недоступна: история не сохранена.")
        return False

    document = {
        "timestamp": datetime.now(),
        "search_type": search_type,
        "params": params,
        "results_count": results_count,
    }
    try:
        collection.insert_one(document)
        print("✅ Поисковый запрос сохранён в MongoDB.")
        return True
    except Exception as error:
        print(f"❌ Ошибка сохранения истории: {error}")
        return False


def show_popular_queries(db, limit=5):
    """Показывает пять самых частых уникальных запросов."""
    if db is None:
        print("⚠ MongoDB статистика недоступна.")
        return

    pipeline = [
        {"$match": {
            "search_type": {"$in": ["keyword", "genre__years_range"]},
            "params": {"$type": "object"},
        }},
        {"$sort": {"timestamp": -1}},
        {
            "$group": {
                "_id": {"search_type": "$search_type", "params": "$params"},
                "frequency": {"$sum": 1},
                "timestamp": {"$first": "$timestamp"},
                "results_count": {"$first": "$results_count"},
            }
        },
        {"$sort": {"frequency": -1, "timestamp": -1}},
        {"$limit": limit},
    ]
    try:
        print_query_list(list(_collection(db).aggregate(pipeline)), popular=True)
    except Exception as error:
        print(f"❌ Ошибка получения популярных запросов: {error}")


def show_recent_unique_queries(db, limit=5):
    """Показывает пять последних уникальных запросов."""
    if db is None:
        print("⚠ MongoDB статистика недоступна.")
        return

    pipeline = [
        {"$match": {
            "search_type": {"$in": ["keyword", "genre__years_range"]},
            "params": {"$type": "object"},
        }},
        {"$sort": {"timestamp": -1}},
        {
            "$group": {
                "_id": {"search_type": "$search_type", "params": "$params"},
                "timestamp": {"$first": "$timestamp"},
                "results_count": {"$first": "$results_count"},
            }
        },
        {"$sort": {"timestamp": -1}},
        {"$limit": limit},
    ]
    try:
        print_query_list(list(_collection(db).aggregate(pipeline)))
    except Exception as error:
        print(f"❌ Ошибка получения последних запросов: {error}")


def print_query_list(rows, popular=False):
    if not rows:
        print("\nСтатистика пока пуста.")
        return

    for index, row in enumerate(rows, start=1):
        query = row.get("_id", {})
        print(f"\n{index}. Тип: {query.get('search_type', '-')}")
        print(f"   Параметры: {query.get('params', {})}")
        print(f"   Результатов: {row.get('results_count', '-')}")
        print(f"   Время: {row.get('timestamp', '-')}")
        if popular:
            print(f"   Частота: {row.get('frequency', 0)}")


def show_statistics_menu(db):
    """Меню статистики."""
    while True:
        print("\n===== Статистика =====")
        print("1. 5 самых популярных запросов")
        print("2. 5 последних уникальных запросов")
        print("0. Назад")
        choice = input("Выберите пункт: ").strip()
        if choice == "1":
            show_popular_queries(db)
        elif choice == "2":
            show_recent_unique_queries(db)
        elif choice == "0":
            return
        else:
            print("Ошибка: выберите 1, 2 или 0.")

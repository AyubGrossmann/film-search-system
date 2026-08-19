"""Работа с MySQL и SQL-запросами к базе Sakila."""

try:
    import pymysql
except ImportError:  # pragma: no cover - зависит от окружения
    pymysql = None

from config import MYSQL_CONFIG


def connect_mysql():
    """Создаёт подключение к MySQL."""
    if pymysql is None:
        print("❌ Пакет pymysql не установлен. Выполните: pip install -r requirements.txt")
        return None

    try:
        return pymysql.connect(
            host=MYSQL_CONFIG["host"],
            user=MYSQL_CONFIG["user"],
            password=MYSQL_CONFIG["password"],
            database=MYSQL_CONFIG["database"],
            cursorclass=pymysql.cursors.DictCursor,
        )
    except pymysql.MySQLError as error:
        print("❌ Не удалось подключиться к MySQL.")
        print(f"Ошибка: {error}")
        print("Проверьте доступ к серверу и настройки подключения.")
        return None


def _fetchall(connection, sql, params=()):
    """Выполняет SELECT и возвращает все строки."""
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка выполнения SQL-запроса: {error}")
        return []


def get_categories(connection):
    """Возвращает все жанры из таблицы category."""
    sql = """
        SELECT category_id, name
        FROM category
        ORDER BY name
    """
    return _fetchall(connection, sql)


def get_year_range(connection):
    """Возвращает минимальный и максимальный год в таблице film."""
    sql = """
        SELECT MIN(release_year) AS min_year,
               MAX(release_year) AS max_year
        FROM film
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            row = cursor.fetchone()
            if not row:
                return None, None
            return row["min_year"], row["max_year"]
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка получения диапазона годов: {error}")
        return None, None


def count_by_keyword(connection, keyword):
    """Считает все фильмы по ключевому слову без LIMIT/OFFSET."""
    sql = "SELECT COUNT(*) AS total FROM film WHERE title LIKE %s"
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, (f"%{keyword}%",))
            row = cursor.fetchone()
            return row["total"] if row else 0
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка подсчёта результатов: {error}")
        return None


def search_by_keyword(connection, keyword, limit=10, offset=0):
    """Получает одну страницу результатов поиска по названию."""
    sql = """
        SELECT film_id, title, release_year
        FROM film
        WHERE title LIKE %s
        ORDER BY title, film_id
        LIMIT %s OFFSET %s
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, (f"%{keyword}%", limit, offset))
            return cursor.fetchall()
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка поиска: {error}")
        return []


def count_by_genre_and_years(connection, category_id, start_year, end_year):
    """Считает все фильмы жанра в указанном диапазоне годов."""
    sql = """
        SELECT COUNT(*) AS total
        FROM film AS f
        JOIN film_category AS fc ON f.film_id = fc.film_id
        WHERE fc.category_id = %s
          AND f.release_year BETWEEN %s AND %s
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, (category_id, start_year, end_year))
            row = cursor.fetchone()
            return row["total"] if row else 0
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка подсчёта результатов: {error}")
        return None


def search_by_genre_and_years(
    connection,
    category_id,
    start_year,
    end_year,
    limit=10,
    offset=0,
):
    """Получает одну страницу фильмов по жанру и годам."""
    sql = """
        SELECT f.film_id, f.title, f.release_year, c.name AS category
        FROM film AS f
        JOIN film_category AS fc ON f.film_id = fc.film_id
        JOIN category AS c ON fc.category_id = c.category_id
        WHERE fc.category_id = %s
          AND f.release_year BETWEEN %s AND %s
        ORDER BY f.title, f.film_id
        LIMIT %s OFFSET %s
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                sql,
                (category_id, start_year, end_year, limit, offset),
            )
            return cursor.fetchall()
    except pymysql.MySQLError as error:
        print(f"❌ Ошибка поиска по жанру и годам: {error}")
        return []

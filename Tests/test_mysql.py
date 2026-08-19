"""Тесты SQL-логики с поддельным соединением, без реального MySQL."""

import mysql_connector


class FakeCursor:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row
        self.executed = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql, params=()):
        self.executed = (sql, params)

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor

    def cursor(self):
        return self.fake_cursor


def test_count_by_keyword_uses_parameterized_like():
    cursor = FakeCursor(row={"total": 12})
    connection = FakeConnection(cursor)

    assert mysql_connector.count_by_keyword(connection, "star") == 12
    sql, params = cursor.executed
    assert "COUNT(*)" in sql
    assert "LIMIT" not in sql.upper()
    assert params == ("%star%",)


def test_search_by_keyword_has_deterministic_pagination():
    cursor = FakeCursor(rows=[{"film_id": 1, "title": "Star", "release_year": 2000}])
    connection = FakeConnection(cursor)

    rows = mysql_connector.search_by_keyword(connection, "star", 10, 20)
    assert rows[0]["film_id"] == 1
    sql, params = cursor.executed
    assert "ORDER BY title, film_id" in sql
    assert "LIMIT %s OFFSET %s" in sql
    assert params == ("%star%", 10, 20)


def test_genre_year_search_uses_join_and_range():
    cursor = FakeCursor(rows=[])
    connection = FakeConnection(cursor)

    mysql_connector.search_by_genre_and_years(connection, 3, 2005, 2010, 10, 0)
    sql, params = cursor.executed
    assert "JOIN film_category" in sql
    assert "BETWEEN %s AND %s" in sql
    assert params == (3, 2005, 2010, 10, 0)


def test_get_year_range_returns_database_values():
    cursor = FakeCursor(row={"min_year": 2006, "max_year": 2020})
    connection = FakeConnection(cursor)
    assert mysql_connector.get_year_range(connection) == (2006, 2020)

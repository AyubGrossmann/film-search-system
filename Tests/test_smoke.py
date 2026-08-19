"""Автоматические тесты без подключения к реальным БД."""

from datetime import datetime

import formatter
import mongodb_connector
import mysql_connector
from validation import get_int, get_non_empty_text, get_year_range_input


def test_project_imports():
    assert formatter is not None
    assert mongodb_connector is not None
    assert mysql_connector is not None


def test_year_range_accepts_valid_values(monkeypatch):
    answers = iter(["2005", "2012"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_year_range_input(2000, 2020) == (2005, 2012)


def test_year_range_rejects_reverse_range(monkeypatch, capsys):
    answers = iter(["2012", "2005", "2005", "2012"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_year_range_input(2000, 2020) == (2005, 2012)
    assert "обратный диапазон невозможен" in capsys.readouterr().out


def test_get_int_rejects_invalid_then_accepts(monkeypatch, capsys):
    answers = iter(["abc", "0", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_int("Число: ", 1, 10) == 5
    output = capsys.readouterr().out
    assert "целое число" in output
    assert "меньше 1" in output


def test_get_non_empty_text_rejects_empty(monkeypatch, capsys):
    answers = iter(["   ", " Matrix "])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_non_empty_text("Поиск: ") == "Matrix"
    assert "не может быть пустым" in capsys.readouterr().out


def test_formatter_print_movies(capsys):
    movies = [
        {"title": "Avatar", "release_year": 2009},
        {"title": "Batman", "release_year": 1989},
    ]
    formatter.print_movies(movies, start_number=11)
    output = capsys.readouterr().out
    assert "11. Avatar (2009)" in output
    assert "12. Batman (1989)" in output


def test_formatter_empty_movies(capsys):
    formatter.print_movies([])
    assert "Фильмы не найдены" in capsys.readouterr().out


def test_formatter_page_info(capsys):
    formatter.print_page_info(offset=10, count=10, total=25)
    assert "11-20 из 25" in capsys.readouterr().out


def test_save_search_inserts_document(monkeypatch):
    inserted = {}

    class FakeCollection:
        def insert_one(self, document):
            inserted.update(document)

    class FakeDb:
        def __getitem__(self, name):
            assert name == mongodb_connector.MONGO_COLLECTION
            return FakeCollection()

    class FakeWriteDb:
        def __getitem__(self, name):
            return FakeCollection()

    class FakeWriteClient:
        def __getitem__(self, name):
            return FakeWriteDb()

    mongodb_connector._write_client = FakeWriteClient()
    mongodb_connector._target_database = "ich_edit"
    try:
        assert mongodb_connector.save_search(FakeDb(), "keyword", {"keyword": "star"}, 3)
        assert inserted["search_type"] == "keyword"
        assert inserted["params"] == {"keyword": "star"}
        assert inserted["results_count"] == 3
        assert isinstance(inserted["timestamp"], datetime)
    finally:
        mongodb_connector._write_client = None
        mongodb_connector._target_database = None


def test_popular_pipeline_uses_latest_result_count(monkeypatch):
    captured = {}

    class FakeCollection:
        def aggregate(self, pipeline):
            captured["pipeline"] = pipeline
            return []

    class FakeDb:
        def __getitem__(self, name):
            return FakeCollection()

    mongodb_connector.show_popular_queries(FakeDb())
    pipeline = captured["pipeline"]
    assert pipeline[0]["$match"]["search_type"]["$in"] == ["keyword", "genre__years_range"]
    assert pipeline[1] == {"$sort": {"timestamp": -1}}
    assert pipeline[2]["$group"]["results_count"] == {"$first": "$results_count"}
